#!/usr/bin/env python3
"""Build OMIT/SYN/EXPL training degradations with optional tolerant alignment.

The default is the Phase 6 word-alignment recipe.  ``--tolerant-alignment``
adds sentence-window alignment and relaxes only structural eligibility; all
generated texts still go through the selected Phase 6 CoLA and NLI checks.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from wordfreq import zipf_frequency

from phase6_degraded_corpus.src.common.contracts import read_jsonl, stable_key, write_jsonl
from phase6_degraded_corpus.src.common.languages import load_nlp
from phase6_degraded_corpus.src.evaluation.score_fose_candidates import score
from phase6_degraded_corpus.src.generation.build_degradation_smoke import checker_config, sample
from phase6_degraded_corpus.src.generation.generate_fose_rules import (
    WORD_RE, alignment, detokenize, explanatory_pattern, span_is_balanced, tokens,
)
from phase6_degraded_corpus.src.selection.select_fose_pools import (
    MARKUP, eligible_rule_sites, name_like, structural_features, touches_quotes,
)

AXES = ("OMIT", "SYN", "EXPL")
CONTENT_POS = {"NOUN", "VERB", "ADJ", "ADV"}


def _content(doc):
    return [t for t in doc if t.pos_ in CONTENT_POS and not t.is_stop and WORD_RE.match(t.text)]


def sentence_ranges(items: list[str]) -> list[tuple[int, int]]:
    """Token ranges for sentence-like units (robust to corpus token spacing)."""
    out, start = [], 0
    for i, item in enumerate(items):
        if item in {".", "!", "?", ";"}:
            if i + 1 > start:
                out.append((start, i + 1))
            start = i + 1
    if start < len(items):
        out.append((start, len(items)))
    return out or [(0, len(items))]


def _lemmas(items: list[str], nlp) -> set[str]:
    return {t.lemma_.casefold() for t in nlp(detokenize(items))
            if t.pos_ in CONTENT_POS | {"PROPN"} and not t.is_stop}


def local_ops(original: str, simple: str, nlp) -> list[tuple[str, int, int, int, int]]:
    """Align each original sentence to its best 1--3 positive-sentence window."""
    left, right, _ = alignment(original, simple)
    lr, rr = sentence_ranges(left), sentence_ranges(right)
    right_lemmas = [_lemmas(right[a:b], nlp) for a, b in rr]
    found = set()
    for li1, li2 in lr:
        ll = _lemmas(left[li1:li2], nlp)
        choices = []
        for start in range(len(rr)):
            for width in range(1, min(3, len(rr) - start) + 1):
                merged = set().union(*right_lemmas[start:start + width])
                shared = len(ll & merged)
                similarity = shared / max(1, len(ll | merged))
                choices.append((shared, similarity, -width, start, width))
        if not choices:
            continue
        shared, similarity, _, start, width = max(choices)
        if not shared:
            continue
        rj1, rj2 = rr[start][0], rr[start + width - 1][1]
        _, _, ops = alignment(detokenize(left[li1:li2]), detokenize(right[rj1:rj2]))
        for tag, i1, i2, j1, j2 in ops:
            if tag != "equal":
                found.add((tag, li1 + i1, li1 + i2, rj1 + j1, rj1 + j2))
    return sorted(found, key=lambda x: x[1:])


def _tolerant_expl_pattern(left, inserted, right) -> str | None:
    pattern = explanatory_pattern(left, inserted, right, "en")
    if pattern:
        return pattern
    text = " ".join(inserted).casefold()
    if re.search(r"\b(?:means?|refers? to|known as|called|in other words|that is|which is)\b", text):
        return "definitional_cue"
    if inserted[:1] == ["("] and inserted[-1:] == [")"]:
        return "parenthetical_gloss"
    return None


def tolerant_sites(axis: str, original: str, simple: str, nlp, *, ops=None,
                   original_lemmas=None, simple_lemmas=None, feats=None) -> list[tuple[int, int, int, int]]:
    """Return conservative local sites without the legacy pair-level edit cap."""
    left, right, _ = alignment(original, simple)
    feats = feats or structural_features(original, simple)
    sites = set(tuple(s) for s in eligible_rule_sites(axis, feats, nlp, "en"))
    if touches_quotes(feats):
        return sorted(sites)
    original_lemmas = original_lemmas or _lemmas(left, nlp)
    simple_lemmas = simple_lemmas or _lemmas(right, nlp)
    for tag, i1, i2, j1, j2 in (ops if ops is not None else local_ops(original, simple, nlp)):
        old, new = left[i1:i2], right[j1:j2]
        if axis == "OMIT" and tag == "delete" and 2 <= len(old) <= 20:
            doc = nlp(detokenize(old))
            novel = [t for t in _content(doc) if t.lemma_.casefold() not in simple_lemmas]
            if novel and span_is_balanced(old) and not MARKUP & set(old):
                sites.add((i1, i2, j1, j2))
        elif axis == "SYN" and tag == "replace":
            # Split broad rewrite blocks into aligned content-word candidates.
            old_words = [(i, nlp(left[i])[0]) for i in range(i1, i2) if WORD_RE.match(left[i])]
            new_words = [(j, nlp(right[j])[0]) for j in range(j1, j2) if WORD_RE.match(right[j])]
            for i, ot in old_words:
                if ot.pos_ not in CONTENT_POS or ot.is_stop or name_like(left, i):
                    continue
                candidates = []
                for j, nt in new_words:
                    if nt.pos_ not in CONTENT_POS or nt.is_stop or name_like(right, j):
                        continue
                    if ot.lemma_.casefold() == nt.lemma_.casefold() or ot.pos_ != nt.pos_:
                        continue
                    gap = zipf_frequency(nt.text, "en") - zipf_frequency(ot.text, "en")
                    if gap >= .5:
                        candidates.append((abs((i-i1) / max(1, i2-i1) - (j-j1) / max(1, j2-j1)), -gap, j))
                if candidates:
                    j = min(candidates)[2]
                    sites.add((i, i + 1, j, j + 1))
        elif axis == "EXPL" and tag == "insert" and len(new) >= 2:
            doc = nlp(detokenize(new))
            pattern = _tolerant_expl_pattern(right[:j1], new, right[j2:])
            novel = {t.lemma_.casefold() for t in _content(doc)} - original_lemmas
            if pattern and novel and span_is_balanced(new):
                sites.add((i1, i2, j1, j2))
    return sorted(sites)


def legacy_rejection(axis: str, original: str, simple: str, nlp) -> str:
    """One exhaustive, ordered reason for every legacy-ineligible pair."""
    f = structural_features(original, simple)
    if f["overlap"] < .4: return "overlap_below_0.4"
    if not .5 <= f["len_ratio"] <= 1.6: return "length_ratio_outside_0.5_1.6"
    if f["edit_blocks"] > (8 if axis == "EXPL" else 4): return "too_many_edit_blocks"
    if touches_quotes(f): return "edit_touches_quote"
    tag = {"OMIT": "delete", "SYN": "replace", "EXPL": "insert"}[axis]
    if not any(op[0] == tag for op in f["ops"]): return f"no_{tag}_block"
    if axis == "OMIT" and any(op[0] == "insert" for op in f["ops"]): return "omit_has_positive_insertion"
    return "no_axis_specific_site"


def select_rows(positives: Path, size: int | None, seed: int) -> list[dict]:
    rows = read_jsonl(positives)
    return sample(rows, seed, size) if size is not None else rows


def choose_sites(sites: list[tuple[int, int, int, int]], axis: str, seed: int, key: str) -> list[tuple[int, int, int, int]]:
    """Choose up to two non-overlapping edits deterministically."""
    chosen = []
    for site in sorted(set(map(tuple, sites)), key=lambda s: stable_key(seed, f"{axis}:{key}:{s}")):
        i1, i2, j1, j2 = site
        conflict = any(not (i2 <= a or b <= i1) or not (j2 <= c or d <= j1)
                       or (axis == "OMIT" and j1 == c) for a, b, c, d in chosen)
        if not conflict:
            chosen.append(site)
        if len(chosen) == 2:
            break
    return chosen


def prepare(positives: Path, run: Path, seed: int, size: int | None, tolerant: bool) -> dict:
    nlp = load_nlp("en", disable=("ner",))
    selected = select_rows(positives, size, seed)
    plans, diagnostics = [], []
    eligibility = defaultdict(Counter)
    rejection = defaultdict(Counter)
    for r in selected:
        base = {"positive_id": r["positive_id"], "canonical_pair_id": r["positive_id"],
                "canonical_original_id": r["canonical_original_id"], "positive_source": r["positive_source"],
                "corpus": r["positive_source"], "split": r["split"], "original": r["original"],
                "clean_simplification": r["simple"]}
        feats = structural_features(r["original"], r["simple"])
        tolerant_context = None
        if tolerant:
            left, right = feats["left"], feats["right"]
            tolerant_context = {"ops": local_ops(r["original"], r["simple"], nlp),
                                "original_lemmas": _lemmas(left, nlp), "simple_lemmas": _lemmas(right, nlp),
                                "feats": feats}
        for axis in AXES:
            old = eligible_rule_sites(axis, feats, nlp, "en")
            sites = tolerant_sites(axis, r["original"], r["simple"], nlp, **tolerant_context) if tolerant else old
            reason = None if old else legacy_rejection(axis, r["original"], r["simple"], nlp)
            if r["positive_source"] != "human" and reason:
                rejection[(axis, r["positive_source"])][reason] += 1
                diagnostics.append({**base, "axis": axis, "legacy_rejection_reason": reason,
                                    "selection_features": {k: feats[k] for k in ("overlap", "len_ratio", "edit_blocks")}})
            if sites:
                eligibility[axis][r["positive_source"]] += 1
                ordered = choose_sites(sites, axis, seed, r["positive_id"])
                plans.append({**base, "target_axis": axis, "eligible_sites": ordered,
                              "alignment_mode": "tolerant" if tolerant else "legacy"})
    write_jsonl(run / "plans.jsonl", plans)
    write_jsonl(run / "legacy_rejections.jsonl", diagnostics)
    cfg = checker_config(); (run / "checker_config.json").write_text(json.dumps(cfg, indent=2) + "\n")
    report = {"alignment_mode": "tolerant" if tolerant else "legacy", "pairs": len(selected),
              "originals": len({r["canonical_original_id"] for r in selected}),
              "by_source": dict(Counter(r["positive_source"] for r in selected)),
              "eligible": {a: dict(eligibility[a]) for a in AXES},
              "legacy_rejections_llm": {f"{a}|{s}": dict(c) for (a, s), c in sorted(rejection.items())}}
    (run / "prepare_report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


def apply_sites(plan: dict, sites: list[tuple[int, int, int, int]]) -> dict:
    axis, original, simple = plan["target_axis"], plan["original"], plan["clean_simplification"]
    left, right, _ = alignment(original, simple)
    values = list(right)
    for i1, i2, j1, j2 in sorted(sites, key=lambda s: s[2], reverse=True):
        if axis == "OMIT": values[j1:j1] = left[i1:i2]
        elif axis == "SYN": values[j1:j2] = left[i1:i2]
        else: del values[j1:j2]
    degraded = detokenize(values)
    first = sites[0]; i1, i2, j1, j2 = first
    if axis == "OMIT": return {"degraded": degraded, "span": left[i1:i2], "site": first, "sites": sites}
    if axis == "SYN": return {"degraded": degraded, "restored": left[i1:i2], "simple_span": right[j1:j2], "site": first, "sites": sites}
    return {"degraded": degraded, "removed": right[j1:j2], "site": first, "sites": sites,
            "expl_pattern": _tolerant_expl_pattern(right[:j1], right[j1:j2], right[j2:])}


def score_plans(run: Path, device: str) -> dict:
    from phase6_degraded_corpus.src.evaluation.score_mmi_candidates import Checkers
    cfg, plans = json.loads((run / "checker_config.json").read_text()), read_jsonl(run / "plans.jsonl")
    ck = Checkers(cfg, device)
    clean = [p["clean_simplification"] for p in plans]
    clean_acc = ck.acceptability(clean)
    rows = []
    for plan, ca in zip(plans, clean_acc):
        versions = [("A", [plan["eligible_sites"][0]])]
        if len(plan["eligible_sites"]) > 1:
            versions += [("B", [plan["eligible_sites"][1]]), ("AB", plan["eligible_sites"])]
        for version, sites in versions:
            output = apply_sites(plan, sites)
            rows.append({**plan, "canonical_pair_id": f'{plan["positive_id"]}#{plan["target_axis"]}#{version}',
                         "version": version, "rule_output": output, "degraded_simplification": output["degraded"],
                         "clean_acceptability": ca})
    score(rows, cfg, device, checker=ck)
    write_jsonl(run / "scored.jsonl", rows)
    return {"candidates": len(rows), "valid": sum(r["valid"] for r in rows),
            "by_axis_version": dict(Counter(f'{r["target_axis"]}|{r["version"]}|{r["valid"]}' for r in rows))}


def _output(plan: dict, level: str, target: float, text: str, checks: dict) -> dict:
    return {"positive_id": plan["positive_id"], "axis": plan["target_axis"], "level": level,
            "target_score": target, "text": text, "method": "tolerant_sentence_clause_alignment_v1",
            "checks": checks}


def materialize(run: Path, output: Path, seed: int) -> dict:
    plans = {(p["positive_id"], p["target_axis"]): p for p in read_jsonl(run / "plans.jsonl")}
    versions = defaultdict(dict)
    for r in read_jsonl(run / "scored.jsonl"):
        versions[(r["positive_id"], r["target_axis"])][r["version"]] = r
    outputs = {a: [] for a in AXES}; group_status = []
    for key, plan in plans.items():
        vv = versions[key]
        singles = [vv[x] for x in ("A", "B") if x in vv and vv[x]["valid"]]
        graded = len(singles) == 2 and vv.get("AB", {}).get("valid") and vv["AB"]["degraded_simplification"] not in {x["degraded_simplification"] for x in singles}
        if graded:
            mild = min(singles, key=lambda r: stable_key(seed, f'mild:{r["positive_id"]}:{r["version"]}'))
            chosen = [("clean", 1.0, plan["clean_simplification"], {"clean_acceptability": mild["clean_acceptability"]}),
                      ("mild", .5, mild["degraded_simplification"], mild["checks"]),
                      ("major", 0.0, vv["AB"]["degraded_simplification"], vv["AB"]["checks"])]
        elif singles:
            major = singles[0]
            chosen = [("clean", 1.0, plan["clean_simplification"], {"clean_acceptability": major["clean_acceptability"]}),
                      ("major", 0.0, major["degraded_simplification"], major["checks"])]
        else:
            chosen = []
        outputs[plan["target_axis"]] += [_output(plan, *x) for x in chosen]
        group_status.append({**plan, "produced": bool(chosen), "graded": graded,
                             "candidate_validity": {k: v["valid"] for k, v in vv.items()}})
    output.mkdir(parents=True, exist_ok=True)
    for axis, rows in outputs.items(): write_jsonl(output / f"{axis.lower()}.jsonl", rows)
    write_jsonl(run / "group_status.jsonl", group_status)
    stats = {a: {"rows": len(rows), "groups": len({r["positive_id"] for r in rows}),
                 "levels": dict(Counter(r["level"] for r in rows))} for a, rows in outputs.items()}
    (run / "materialize_report.json").write_text(json.dumps(stats, indent=2) + "\n")
    return stats


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("prepare", "score", "materialize")); p.add_argument("--run", type=Path, required=True)
    p.add_argument("--positives", type=Path); p.add_argument("--output", type=Path); p.add_argument("--size", type=int)
    p.add_argument("--seed", type=int, default=20261118); p.add_argument("--device", default="cuda")
    p.add_argument("--tolerant-alignment", action="store_true", help="enable local tolerant alignment (default: legacy)")
    args = p.parse_args(); args.run.mkdir(parents=True, exist_ok=True)
    if args.stage == "prepare": result = prepare(args.positives, args.run, args.seed, args.size, args.tolerant_alignment)
    elif args.stage == "score": result = score_plans(args.run, args.device)
    else: result = materialize(args.run, args.output, args.seed)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__": main()
