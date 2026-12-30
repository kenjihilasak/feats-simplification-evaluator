"""Stage 05: build multilingual training rows from the production degradations (one row per candidate, grouped
by positive x axis).

Differences from build_pipeline_dataset.py (pipeline_v1, EN only):
  * several languages, each with its own positives and degradation directories;
  * a (positive, axis) group comes from ONE degradation file: the first listed source that has it (the graded LLM
    job before the rules job), so Synonymy, Omission and Explanation are not counted twice; repeated candidate
    texts inside a group are dropped;
  * outside English, a degraded candidate that gains an English article absent from its clean simplification is
    dropped (rule leak, e.g. "An arquitectos ...");
  * the easy/difficult mark comes from the positive or, when missing, from the marked pool;
  * neutral pairs (easy original or near-copy simplification -> 1.0 on strategy axes without a group) are capped
    at 10 % of each (language, split, axis);
  * an optional per-(language, axis) cap on train rows keeps complete groups.
"""

from __future__ import annotations

import argparse
import glob
import json
import random
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

from contracts import atomic_json, read_jsonl, sha256, strong_key, write_jsonl

AXES = ("OMIT", "SYN", "EXPL", "COMP", "SYNT", "MOD", "ILLOC", "MEANING", "FLUENCY")
STRATEGY_AXES = AXES[:7]
FILE_AXIS = {"omit": "OMIT", "syn": "SYN", "expl": "EXPL", "comp": "COMP", "synt": "SYNT", "mod": "MOD",
             "illoc": "ILLOC", "meaning": "MEANING", "fluency": "FLUENCY"}
ENGLISH_ARTICLE = re.compile(r"(?:^|\s)(?:An|The|an|the)\s")  # not "a": a Romance preposition
CJK = re.compile(r"[぀-ヿ㐀-鿿]")


def similarity(a: str, b: str) -> float:
    norm = lambda s: " ".join(s.casefold().split())
    return SequenceMatcher(None, norm(a), norm(b), autojunk=False).ratio()


def tokens(text: str) -> set[str]:
    text = text.casefold()
    if CJK.search(text):
        chars = [c for c in text if c.isalnum()]
        return {a + b for a, b in zip(chars, chars[1:])}
    return set(re.findall(r"\w+", text))


def leakage_audit(originals: dict[str, str], evaluation_texts: list[str], threshold: float) -> dict:
    evaluation = [(strong_key(t), t, tokens(t)) for t in evaluation_texts]
    exact_map = {k: t for k, t, _ in evaluation}
    postings: dict[str, set[int]] = defaultdict(set)
    for i, (_, _, words) in enumerate(evaluation):
        for w in words:
            postings[w].add(i)
    exact, near = [], []
    for oid, text in originals.items():
        if strong_key(text) in exact_map:
            exact.append({"canonical_original_id": oid, "training_original": text})
            continue
        words = tokens(text)
        for i in {i for w in words for i in postings.get(w, ())}:
            other_words = evaluation[i][2]
            union = words | other_words
            score = len(words & other_words) / len(union) if union else 1.0
            if score >= threshold:
                near.append({"canonical_original_id": oid, "jaccard": round(score, 3), "training_original": text,
                             "evaluation_original": evaluation[i][1]})
    return {"threshold": threshold, "training_originals": len(originals), "evaluation_originals": len(evaluation),
            "exact_hits": exact, "near_duplicate_hits": near}


def choose_groups(rows: list[dict], limit: int, seed: int) -> list[dict]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        groups[row["group_id"]].append(row)
    ids = sorted(groups)
    random.Random(seed).shuffle(ids)
    chosen, count = [], 0
    for gid in ids:
        if count + len(groups[gid]) <= limit:
            chosen.extend(groups[gid])
            count += len(groups[gid])
    return chosen


def build_language(lang: str, spec: dict, config: dict, report: dict) -> list[dict]:
    level_scores = {k.casefold(): float(v) for k, v in config["level_scores"].items()}
    positives: dict[str, dict] = {}
    for pattern in spec["positives"]:
        for path in sorted(glob.glob(pattern)):
            for row in read_jsonl(Path(path)):
                if row.get("language", lang) == lang and (not config.get("positive_sources") or row.get("positive_source") in config["positive_sources"]):
                    positives[row["positive_id"]] = row
    difficulty = {}
    if spec.get("marked_pool"):
        for row in read_jsonl(Path(spec["marked_pool"])):
            difficulty[row["canonical_original_id"]] = row.get("difficulty")
    stats = Counter()
    rows: list[dict] = []
    seen_groups: dict[str, str] = {}
    group_rows: dict[str, list[dict]] = defaultdict(list)
    for source in spec["degradations"]:  # listed in priority order
        paths = sorted(p for pattern in source["globs"] for p in glob.glob(pattern))
        for path in paths:
            axis = FILE_AXIS.get(Path(path).stem)
            if axis is None:
                continue
            for item in read_jsonl(Path(path)):
                pos = positives.get(item["positive_id"])
                if pos is None:
                    stats["unknown_positive"] += 1
                    continue
                gid = f"{item['positive_id']}:{axis}"
                owner = seen_groups.setdefault(gid, source["name"])
                if owner != source["name"]:
                    stats[f"dup_group_dropped/{axis}"] += 1
                    continue
                level = str(item["level"]).casefold()
                if level not in level_scores:
                    raise ValueError(f"unmapped level {level!r} in {path}")
                text = item["text"]
                if lang != "en" and level != "clean" and ENGLISH_ARTICLE.search(text) and not ENGLISH_ARTICLE.search(pos["simple"]):
                    stats[f"english_leak_dropped/{axis}"] += 1
                    continue
                if any(r["candidate"] == text for r in group_rows[gid]):
                    stats[f"dup_text_dropped/{axis}"] += 1
                    continue
                group_rows[gid].append({
                    "example_id": f"{gid}:{level}:{len(group_rows[gid])}", "group_id": gid,
                    "canonical_original_id": pos["canonical_original_id"], "positive_id": pos["positive_id"],
                    "positive_source": pos.get("positive_source", "unknown"), "language": lang,
                    "original": pos["original"], "candidate": text, "axis": axis, "level": level,
                    "target_score": level_scores[level], "split": pos.get("split", "train"),
                    "label_source": "synthetic", "method": item.get("method", "unknown"),
                    "degradation_source": source["name"]})
    covered: set[tuple[str, str]] = set()
    for gid, group in group_rows.items():
        scores = {r["target_score"] for r in group}
        if len(group) < 2 or len(scores) < 2:  # a group must rank something
            stats[f"single_level_group_dropped/{group[0]['axis']}"] += 1
            continue
        rows.extend(group)
        covered.add((group[0]["positive_id"], group[0]["axis"]))

    neutral: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for pid, pos in positives.items():
        diff = pos.get("original_difficulty") or difficulty.get(pos["canonical_original_id"])
        stats[f"difficulty/{diff}"] += 1
        easy = diff == "easy"
        if not easy and similarity(pos["original"], pos["simple"]) < float(config["neutral_similarity"]):
            continue
        for axis in STRATEGY_AXES:
            if (pid, axis) in covered:
                continue
            gid = f"{pid}:{axis}"
            neutral[(axis, pos.get("split", "train"))].append({
                "example_id": f"{gid}:neutral", "group_id": gid, "canonical_original_id": pos["canonical_original_id"],
                "positive_id": pid, "positive_source": pos.get("positive_source", "unknown"), "language": lang,
                "original": pos["original"], "candidate": pos["simple"], "axis": axis, "level": "neutral",
                "target_score": level_scores["neutral"], "split": pos.get("split", "train"), "label_source": "synthetic",
                "method": "neutral_easy" if easy else "neutral_near_copy", "degradation_source": "neutral"})
    rng = random.Random(int(config["seed"]))
    base = Counter((r["axis"], r["split"]) for r in rows)
    for key, cands in sorted(neutral.items()):
        rng.shuffle(cands)
        rows.extend(cands[: base[key] // 9])

    cap = config.get("max_train_rows_per_language_axis")
    if cap:
        kept = [r for r in rows if r["split"] != "train"]
        for axis in AXES:
            kept.extend(choose_groups([r for r in rows if r["split"] == "train" and r["axis"] == axis], int(cap),
                                      int(config["seed"]) + AXES.index(axis)))
        rows = kept
    report[lang] = {"positives": len(positives), "rows": len(rows), "stats": dict(sorted(stats.items())),
                    "by_split_axis": {f"{s}/{a}": n for (s, a), n in sorted(Counter((r["split"], r["axis"]) for r in rows).items())},
                    "by_level": dict(Counter(r["level"] for r in rows))}
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--output-root", type=Path, required=True)
    ap.add_argument("--languages", help="comma-separated subset of the config's languages")
    ap.add_argument("--positive-sources", help="comma-separated positive_source values to keep (e.g. gemma4_31b_b1)")
    a = ap.parse_args()
    config = json.loads(a.config.read_text(encoding="utf-8"))
    langs = a.languages.split(",") if a.languages else list(config["languages"])
    if a.positive_sources:
        config["positive_sources"] = a.positive_sources.split(",")
    out = a.output_root
    out.mkdir(parents=True, exist_ok=True)
    report: dict = {}
    evaluation = [l.strip() for l in Path(config["evaluation_originals"]).read_text(encoding="utf-8").splitlines() if l.strip()]
    originals: dict[str, str] = {}
    with (out / "train.jsonl.tmp").open("w", encoding="utf-8") as tr, (out / "dev.jsonl.tmp").open("w", encoding="utf-8") as dv:
        for lang in langs:
            rows = build_language(lang, config["languages"][lang], config, report)
            for r in rows:
                originals.setdefault(r["canonical_original_id"], r["original"])
                (dv if r["split"] == "dev" else tr).write(json.dumps(r, ensure_ascii=False) + "\n")
            print(lang, json.dumps(report[lang]["by_split_axis"]), flush=True)
    leak = leakage_audit(originals, evaluation, float(config["near_duplicate_threshold"]))
    bad = {h["canonical_original_id"] for h in leak["exact_hits"] + leak["near_duplicate_hits"]}
    atomic_json(out / "leakage_check.json", leak)
    for split in ("train", "dev"):  # leaked originals are removed, not fatal: the pool is large
        tmp = out / f"{split}.jsonl.tmp"
        write_jsonl(out / f"{split}.jsonl", (r for r in read_jsonl(tmp) if r["canonical_original_id"] not in bad))
        tmp.unlink()
    manifest = {"schema": "feats-production-v1-data-manifest", "experiment_id": config["experiment_id"],
                "languages": langs, "config": str(a.config), "config_sha256": sha256(a.config),
                "leaked_originals_removed": len(bad), "per_language": report}
    atomic_json(out / "manifest.json", manifest)


if __name__ == "__main__":
    main()
