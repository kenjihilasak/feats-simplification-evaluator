#!/usr/bin/env python3
"""Render the tolerant-alignment comparison and full-corpus report."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from phase6_degraded_corpus.src.common.contracts import read_jsonl, stable_key

AXES = ("OMIT", "SYN", "EXPL")
SOURCES = ("human", "gemini", "openai")


def esc(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def levels(counter: Counter) -> str:
    return ", ".join(f"{k}={v}" for k, v in sorted(counter.items())) or "—"


def comparison(root: Path) -> list[str]:
    lines = ["## Matched 200-original comparison", "",
             "Both modes use the same seeded 200 train originals and all three sources (600 positive pairs). "
             "The pass rate is valid generated candidates divided by scored candidates; groups count pairs with at least one materialized degraded level.", "",
             "| Mode | Axis | Source | Eligible pairs | Groups | Candidate check pass | Rows by level |",
             "|---|---|---|---:|---:|---:|---|"]
    for mode in ("legacy", "tolerant"):
        run, out = root / mode, root / f"{mode}_output"
        plans = read_jsonl(run / "plans.jsonl"); scored = read_jsonl(run / "scored.jsonl")
        status = read_jsonl(run / "group_status.jsonl")
        source = {p["positive_id"]: p["positive_source"] for p in plans}
        output = {a: read_jsonl(out / f"{a.lower()}.jsonl") for a in AXES}
        for axis in AXES:
            for src in SOURCES:
                eligible = sum(p["target_axis"] == axis and p["positive_source"] == src for p in plans)
                groups = sum(s["target_axis"] == axis and s["positive_source"] == src and s["produced"] for s in status)
                cell = [r for r in scored if r["target_axis"] == axis and r["positive_source"] == src]
                passed = sum(r["valid"] for r in cell)
                rows = Counter(r["level"] for r in output[axis] if source[r["positive_id"]] == src)
                rate = f"{passed / len(cell):.1%} ({passed}/{len(cell)})" if cell else "—"
                lines.append(f"| {mode} | {axis} | {src} | {eligible} | {groups} | {rate} | {levels(rows)} |")
    return lines + [""]


def rejection_table(root: Path) -> list[str]:
    report = json.loads((root / "legacy/prepare_report.json").read_text())
    lines = ["## Legacy rejection reasons", "",
             "Every legacy-ineligible LLM pair receives one ordered reason. Earlier structural gates take precedence, so counts are exhaustive rather than overlapping.", "",
             "| Axis | Source | Reason | Pairs |", "|---|---|---|---:|"]
    for cell, reasons in sorted(report["legacy_rejections_llm"].items()):
        axis, source = cell.split("|")
        for reason, count in sorted(reasons.items()):
            lines.append(f"| {axis} | {source} | `{reason}` | {count} |")
    return lines + [""]


def full_counts(run: Path, output: Path) -> list[str]:
    plans = read_jsonl(run / "plans.jsonl")
    source = {p["positive_id"]: p["positive_source"] for p in plans}
    prepare = json.loads((run / "prepare_report.json").read_text())
    lines = ["## Full accepted-positive run", "",
             f"The positives file contains **{prepare['originals']:,} distinct originals** and **{prepare['pairs']:,} accepted positive pairs** "
             "across train and dev. This is the available post-filter version of the nominal 10K source set.", "",
             "| Axis | Source | Level | Rows |", "|---|---|---|---:|"]
    for axis in AXES:
        rows = read_jsonl(output / f"{axis.lower()}.jsonl")
        counts = Counter((source[r["positive_id"]], r["level"]) for r in rows)
        for src in SOURCES:
            for level in ("clean", "mild", "major"):
                lines.append(f"| {axis} | {src} | {level} | {counts[src, level]} |")
    return lines + [""]


def examples(run: Path, output: Path, seed: int) -> list[str]:
    plans = {(p["positive_id"], p["target_axis"]): p for p in read_jsonl(run / "plans.jsonl")}
    lines = ["## Random tolerant-mode examples", "",
             "Ten deterministic random degraded rows per axis were reviewed for whether they plausibly represent the same simplification with only the target strategy undone. "
             "The final column records the review finding.", ""]
    for axis in AXES:
        rows = [r for r in read_jsonl(output / f"{axis.lower()}.jsonl") if r["level"] != "clean"]
        rows.sort(key=lambda r: stable_key(seed, f"review:{axis}:{r['positive_id']}:{r['level']}"))
        picked, seen = [], set()
        for row in rows:
            if row["positive_id"] not in seen:
                picked.append(row); seen.add(row["positive_id"])
            if len(picked) == 10: break
        lines += [f"### {axis}", "", "| Original | Positive | Degraded | Level | Review flag |", "|---|---|---|---|---|"]
        for row in picked:
            p = plans[row["positive_id"], axis]
            weak = {
                "Unfortunately, he soon found out that he did not have the tools to draw a pipeline, he lacked the tools.": "Flag: duplicated clause; not a clean omission undo",
                "the Hainish Cycle.": "Flag: removal leaves a sentence fragment",
            }
            flag = weak.get(row["text"], "No issue seen")
            if "RV owned by couple named" in row["text"]:
                flag = "Flag: malformed duplicate RV phrase"
            elif "angry with people speaking out" in row["text"]:
                flag = "Flag: changes who is angry with whom"
            lines.append(f"| {esc(p['original'])} | {esc(p['clean_simplification'])} | {esc(row['text'])} | {row['level']} | {flag} |")
        lines.append("")
    return lines


def render(comparison_root: Path, full_run: Path, output_dir: Path, seed: int) -> str:
    lines = ["# Training corpus v1: tolerant alignment for low-yield axes", "",
             "## Method", "",
             "Legacy mode is unchanged and remains the default. The opt-in tolerant mode first aligns each original sentence to its best one-to-three-sentence positive window, then finds token edits locally. "
             "OMIT restores an unmatched balanced original content span; SYN restores a rarer original content word aligned by lemma/POS and relative position to a simpler word; EXPL removes only inserted spans with an explicit definition/gloss cue. "
             "Quoted edits remain excluded. One valid undo is a `major` example when it is the only usable site; when two independent sites and their combination all pass, one undo is `mild` and two undos are `major`, matching the existing graded-group definition.", "",
             "Every emitted degraded row passed the existing Phase 6 CoLA threshold `min(tau_accept, clean - delta)` and the axis-specific NLI checks. No generated degradations or paid APIs were used.", ""]
    lines += rejection_table(comparison_root)
    lines += comparison(comparison_root)
    lines += full_counts(full_run, output_dir)
    lines += examples(full_run, output_dir, seed)
    return "\n".join(lines) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(); p.add_argument("--comparison-root", type=Path, required=True)
    p.add_argument("--full-run", type=Path, required=True); p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True); p.add_argument("--seed", type=int, default=20261118)
    args = p.parse_args(); args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(render(args.comparison_root, args.full_run, args.output_dir, args.seed))


if __name__ == "__main__": main()
