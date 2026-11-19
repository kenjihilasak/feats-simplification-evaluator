"""Build grouped pipeline_v1 training rows from the Phase 6 corpus."""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

from contracts import atomic_json, read_jsonl, sha256, strong_key, word_set, write_jsonl


AXES = ("OMIT", "SYN", "EXPL", "COMP", "SYNT", "MOD", "ILLOC", "MEANING", "FLUENCY")
STRATEGY_AXES = AXES[:7]
REQUIRED = ("example_id", "canonical_original_id", "positive_id", "positive_source", "source_corpus",
            "domain", "language", "original", "candidate", "axis", "level", "target_score",
            "group_id", "split", "label_source", "method")


def normalized_similarity(a: str, b: str) -> float:
    norm = lambda s: " ".join(s.casefold().split())
    return SequenceMatcher(None, norm(a), norm(b), autojunk=False).ratio()


def load_jsonl_map(path: Path, key: str) -> dict[str, dict]:
    return {str(row[key]): row for row in read_jsonl(path)}


def evaluation_originals(path: Path) -> list[str]:
    if path.suffix == ".jsonl":
        return [str(row["original"]) for row in read_jsonl(path)]
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def leakage_audit(rows: list[dict], evaluation_texts: list[str], threshold: float = 0.8) -> dict:
    """Exact and word-set Jaccard gate, using an inverted index to avoid a full cross product."""
    evaluation = [(strong_key(text), text, word_set(text)) for text in evaluation_texts]
    exact_map = {key: text for key, text, _ in evaluation}
    postings: dict[str, set[int]] = defaultdict(set)
    for i, (_, _, words) in enumerate(evaluation):
        for word in words:
            postings[word].add(i)
    originals = {row["canonical_original_id"]: row["original"] for row in rows}
    exact, near = [], []
    for oid, text in originals.items():
        key = strong_key(text)
        if key in exact_map:
            exact.append({"canonical_original_id": oid, "training_original": text,
                          "evaluation_original": exact_map[key]})
            continue
        words = word_set(text)
        candidates: set[int] = set()
        for word in words:
            candidates.update(postings.get(word, ()))
        for index in candidates:
            _, other, other_words = evaluation[index]
            union = words | other_words
            score = len(words & other_words) / len(union) if union else 1.0
            if score >= threshold:
                near.append({"canonical_original_id": oid, "jaccard": score,
                             "training_original": text, "evaluation_original": other})
    return {"schema": "feats-pipeline-v1-leakage-v1", "threshold": threshold,
            "training_originals": len(originals), "evaluation_originals": len(evaluation),
            "exact_hits": exact, "near_duplicate_hits": near, "passed": not exact and not near}


def choose_groups(rows: list[dict], limit: int, seed: int) -> list[dict]:
    """Keep complete groups while staying at or below a row limit."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        groups[row["group_id"]].append(row)
    ids = sorted(groups)
    random.Random(seed).shuffle(ids)
    chosen, count = [], 0
    for group_id in ids:
        group = groups[group_id]
        if count + len(group) <= limit:
            chosen.extend(group)
            count += len(group)
    return chosen


def validate_rows(rows: list[dict]) -> None:
    for i, row in enumerate(rows):
        missing = [key for key in REQUIRED if key not in row]
        if missing:
            raise ValueError(f"row {i} missing fields: {missing}")
        if row["axis"] not in AXES or row["split"] not in {"train", "dev"}:
            raise ValueError(f"row {i} has invalid axis/split")
        if not 0.0 <= float(row["target_score"]) <= 1.0:
            raise ValueError(f"row {i} target is outside [0, 1]")


def build(config_path: Path, output_root: Path, originals: int | None = None,
          degradation_root: Path | None = None) -> dict:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    corpus = Path(config["corpus_root"])
    paths = {
        "pool": corpus / config["pool"],
        "source_quality": corpus / config["source_quality"],
        "positives": corpus / config["positives"],
        "evaluation_originals": Path(config["evaluation_originals"]),
    }
    deg_root = degradation_root or corpus / config["degradation_root"]
    if degradation_root:
        degradation_paths = sorted(deg_root.glob("*.jsonl"))
    else:
        degradation_paths = sorted({path for pattern in config.get("degradation_inputs", [config["degradation_root"] + "/*.jsonl"])
                                    for path in corpus.glob(pattern)})
    if not degradation_paths:
        raise FileNotFoundError(f"no degradation JSONL files in {deg_root}")
    pool = load_jsonl_map(paths["pool"], "canonical_original_id")
    quality = load_jsonl_map(paths["source_quality"], "canonical_original_id")
    positive_paths = [paths["positives"]] + [corpus / value for value in config.get("positive_fallbacks", [])]
    positives: dict[str, dict] = {}
    # Fallbacks make the historical all-axis smoke corpus usable; the current v2 file wins.
    for path in reversed(positive_paths):
        positives.update(load_jsonl_map(path, "positive_id"))
    level_scores = {key.casefold(): float(value) for key, value in config["level_scores"].items()}

    selected_train_ids = {oid for oid, row in pool.items() if row["split"] == "train"}
    if originals is not None:
        if originals <= 0:
            raise ValueError("--originals must be positive")
        ids = sorted(selected_train_ids)
        random.Random(int(config["seed"])).shuffle(ids)
        selected_train_ids = set(ids[:originals])

    rows: list[dict] = []
    positive_axes: set[tuple[str, str]] = set()
    for path in degradation_paths:
        for item in read_jsonl(path):
            axis = str(item["axis"]).upper()
            if axis not in AXES:
                raise ValueError(f"unsupported axis {axis} in {path}")
            positive = positives.get(str(item["positive_id"]))
            if positive is None:
                raise ValueError(f"unknown positive_id {item['positive_id']} in {path}")
            oid = str(positive["canonical_original_id"])
            source = pool.get(oid)
            if source is None or (source["split"] == "train" and oid not in selected_train_ids):
                continue
            split = "dev" if source["split"] in {"dev", "validation"} else "train"
            q = quality.get(oid, {})
            cleanups = q.get("spacy", {}).get("cleanups", [])
            original = q.get("cleaned_original") if cleanups else source["original"]
            level = str(item["level"]).casefold()
            if level not in level_scores:
                raise ValueError(f"unmapped level {level!r} in {path}")
            group_id = f"{positive['positive_id']}:{axis}"
            rows.append({
                "example_id": f"{group_id}:{level}:{len(rows)}",
                "canonical_original_id": oid, "positive_id": positive["positive_id"],
                "positive_source": positive.get("positive_source", positive.get("model", "unknown")),
                "source_corpus": source["source_corpus"], "domain": source["domain"],
                "language": source.get("language", config.get("language", "en")),
                "original": original, "candidate": item["text"], "axis": axis, "level": level,
                "target_score": level_scores[level], "group_id": group_id, "split": split,
                "label_source": "synthetic", "method": item.get("method", "unknown"),
                "provenance": {"raw_original": source["original"], "cleanup_recorded": bool(cleanups),
                               "degradation_file": str(path), "checks": item.get("checks")},
            })
            positive_axes.add((str(positive["positive_id"]), axis))

    # A positive is a neutral strategy example when its original is easy or it is a near-copy.
    candidates: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for positive in positives.values():
        oid = str(positive["canonical_original_id"])
        source = pool.get(oid)
        if source is None or (source["split"] == "train" and oid not in selected_train_ids):
            continue
        q = quality.get(oid, {})
        easy = q.get("decision") == "keep_easy_quota"
        if not easy and normalized_similarity(source["original"], positive["simple"]) < float(config["neutral_similarity"]):
            continue
        split = "dev" if source["split"] in {"dev", "validation"} else "train"
        cleanups = q.get("spacy", {}).get("cleanups", [])
        original = q.get("cleaned_original") if cleanups else source["original"]
        for axis in STRATEGY_AXES:
            if (str(positive["positive_id"]), axis) in positive_axes:
                continue
            group_id = f"{positive['positive_id']}:{axis}"
            candidates[(axis, split)].append({
                "example_id": f"{group_id}:neutral", "canonical_original_id": oid,
                "positive_id": positive["positive_id"],
                "positive_source": positive.get("positive_source", positive.get("model", "unknown")),
                "source_corpus": source["source_corpus"], "domain": source["domain"],
                "language": source.get("language", config.get("language", "en")), "original": original,
                "candidate": positive["simple"], "axis": axis, "level": "neutral", "target_score": level_scores["neutral"],
                "group_id": group_id, "split": split, "label_source": "synthetic", "method": "neutral_rule",
                "provenance": {"raw_original": source["original"], "cleanup_recorded": bool(cleanups),
                               "neutral_reason": "easy" if easy else "near_copy"},
            })
    rng = random.Random(int(config["seed"]))
    for (axis, split), axis_candidates in sorted(candidates.items()):
        rng.shuffle(axis_candidates)
        base = sum(row["axis"] == axis and row["split"] == split for row in rows)
        neutral_limit = base // 9  # n / (base + n) <= 10%
        rows.extend(axis_candidates[:neutral_limit])

    validate_rows(rows)
    before = Counter((row["split"], row["axis"]) for row in rows)
    capped: list[dict] = []
    for axis in AXES:
        train = [row for row in rows if row["axis"] == axis and row["split"] == "train"]
        dev = [row for row in rows if row["axis"] == axis and row["split"] == "dev"]
        capped.extend(choose_groups(train, int(config["max_rows_per_axis"]), int(config["seed"]) + AXES.index(axis)))
        capped.extend(dev)
    rows = sorted(capped, key=lambda row: (row["split"], row["axis"], row["group_id"], row["example_id"]))
    after = Counter((row["split"], row["axis"]) for row in rows)

    leakage = leakage_audit(rows, evaluation_originals(paths["evaluation_originals"]),
                            float(config["near_duplicate_threshold"]))
    output_root.mkdir(parents=True, exist_ok=True)
    atomic_json(output_root / "leakage_check.json", leakage)
    if not leakage["passed"]:
        raise RuntimeError("STOP: training/evaluation leakage detected; see leakage_check.json")
    write_jsonl(output_root / "train.jsonl", (row for row in rows if row["split"] == "train"))
    write_jsonl(output_root / "dev.jsonl", (row for row in rows if row["split"] == "dev"))
    input_paths = list(paths.values()) + positive_paths[1:] + degradation_paths + [config_path]
    manifest = {
        "schema": "feats-pipeline-v1-data-manifest-v1", "experiment_id": config["experiment_id"],
        "originals_option": originals, "degradation_root": str(deg_root),
        "inputs": [{"path": str(path), "sha256": sha256(path)} for path in input_paths],
        "available_axes": sorted({row["axis"] for row in rows}),
        "counts_before_cap": {f"{split}/{axis}": n for (split, axis), n in sorted(before.items())},
        "counts_after_cap": {f"{split}/{axis}": n for (split, axis), n in sorted(after.items())},
        "rows": len(rows), "groups": len({row["group_id"] for row in rows}),
    }
    atomic_json(output_root / "manifest.json", manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--output-root", required=True, type=Path)
    parser.add_argument("--originals", type=int)
    parser.add_argument("--degradation-root", type=Path)
    args = parser.parse_args()
    result = build(args.config.resolve(), args.output_root.resolve(), args.originals,
                   args.degradation_root.resolve() if args.degradation_root else None)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
