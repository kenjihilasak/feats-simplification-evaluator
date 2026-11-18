#!/usr/bin/env python3
"""Render the positive-filter and degradation-smoke evidence report."""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from phase6_degraded_corpus.src.common.contracts import read_jsonl

KNOWN = {
    "CrISIS / creationism": "original:en:e8a2cf4dda79c095f00235650ff7e7c5e239bc697f48c3edddaa9c044a3861ba",
    "Obama / ruling class": "original:en:93d8647cbd0c9d2d3159be7e4800142f3a14d76230a80ad76fa8dddf331b9042",
    "Rice / security": "original:en:9153335e5a79b29f1f49bffd9e8c856fbac0800e538ae8fbcabba9221b0bf4b3",
    "Your Anon News": "original:en:64c1552debb66df7540c13d46e5d26e34e2b076bba8820e926ea14b05a0e4301",
}
SOURCES = ("human", "gemini", "openai")
AXES = ("MEANING", "FLUENCY", "OMIT", "SYN", "EXPL", "MOD", "ILLOC")


def esc(text: str, limit: int = 240) -> str:
    text = " ".join(text.split()).replace("|", "\\|")
    return text if len(text) <= limit else text[:limit - 1] + "…"


def gpu_hours(job_ids: list[str]) -> dict[str, float]:
    import subprocess
    out = {}
    for jid in job_ids:
        raw = subprocess.run(["sacct", "-j", jid, "--noheader", "--parsable2", "-o", "JobIDRaw,ElapsedRaw,State"],
                             check=True, capture_output=True, text=True).stdout
        root = next((line.split("|") for line in raw.splitlines() if line.split("|")[0] == jid), None)
        if root:
            out[jid] = int(root[1]) / 3600
    return out


def render(data: Path, output: Path, job_ids: list[str]) -> None:
    pos = data / "positives/en"; smoke = data / "degradations_smoke/en"; work = smoke / "work"
    kept, dropped = read_jsonl(pos / "positives.jsonl"), read_jsonl(pos / "dropped.jsonl")
    prep = json.loads((pos / "prepare_report.json").read_text())
    filt = json.loads((pos / "filter_report.json").read_text())
    base = {r["positive_id"]: r for r in read_jsonl(work / "scored_clean.jsonl")}
    structural = read_jsonl(work / "structural.jsonl")
    outputs = {a: read_jsonl(smoke / f"{a.lower()}.jsonl") for a in AXES}
    lines = ["# Training corpus v1: positive filter and degradation smoke", "",
             "English smoke run, 200 seeded train originals with all three positive sources (600 positive pairs). "
             "Checker thresholds and model revisions are the selected Phase 6 methodology values.", "",
             "## Positive filter", "", "### Counts", "", "| Source | Prepared | Kept | Dropped: status/empty | Dropped: forward NLI |", "|---|---:|---:|---:|---:|"]
    pre_drop = Counter(r["positive_source"] for r in prep["pre_nli_dropped"])
    kept_c, drop_c = Counter(r["positive_source"] for r in kept), Counter(r["positive_source"] for r in dropped)
    for s in SOURCES:
        lines.append(f"| {s} | {prep['prepared'].get(s, 0):,} | {kept_c[s]:,} | {pre_drop[s]:,} | {drop_c[s]:,} |")
    lines += ["", f"Human rows are retained even when flagged: **{filt['human_flagged']:,}/{kept_c['human']:,} "
              f"({filt['human_flag_rate']:.1%})** fell below forward entailment 0.5. Backward entailment is logged but never gates a positive.", "",
              "### Known meaning errors", "", "| Example | Source | Forward entailment | NLI caught? |", "|---|---|---:|---|"]
    all_rows = {(r["canonical_original_id"], r["positive_source"]): r for r in kept + dropped}
    dropped_keys = {(r["canonical_original_id"], r["positive_source"]) for r in dropped}
    for label, oid in KNOWN.items():
        row = all_rows.get((oid, "gemini"))
        if row:
            lines.append(f"| {label} | gemini | {row['filter']['entailment_original_to_simple']:.3f} | {'yes' if (oid, 'gemini') in dropped_keys else 'no'} |")
        else: lines.append(f"| {label} | gemini | — | not present |")
    lines += ["", "### Twenty dropped LLM examples", "", "| Source | ID | Forward entailment | Simplification |", "|---|---|---:|---|"]
    for r in sorted(dropped, key=lambda x: (x["filter"]["entailment_original_to_simple"], x["positive_id"]))[:20]:
        lines.append(f"| {r['positive_source']} | `{r['canonical_original_id'][-12:]}` | {r['filter']['entailment_original_to_simple']:.3f} | {esc(r['simple'])} |")
    near = sorted((r for r in kept if r["positive_source"] != "human"), key=lambda x: (x["filter"]["entailment_original_to_simple"], x["positive_id"]))[:10]
    lines += ["", "### Ten near-threshold kept LLM examples", "", "| Source | ID | Forward entailment | Simplification |", "|---|---|---:|---|"]
    for r in near:
        lines.append(f"| {r['positive_source']} | `{r['canonical_original_id'][-12:]}` | {r['filter']['entailment_original_to_simple']:.3f} | {esc(r['simple'])} |")

    lines += ["", "## Degradation results", "", "COMP and SYNT are **missing**: Phase 6 has no selected method for either axis, so this task deliberately generated neither.", "",
              "Eligibility is strategy evidence in the clean positive. For MEANING and FLUENCY every pair is eligible; rule axes require aligned evidence; MOD and ILLOC require their structural hosts. “Groups” counts positive pairs with at least one accepted degraded level.", ""]
    elig = defaultdict(Counter)
    for r in structural:
        s = r["positive_source"]
        elig["MEANING"][s] += 1; elig["FLUENCY"][s] += 1
        for a in ("OMIT", "SYN", "EXPL"):
            elig[a][s] += bool(r["eligible_sites"].get(a))
        elig["MOD"][s] += bool(r["mod_host"]); elig["ILLOC"][s] += bool(r["illoc_host"])
    lines += ["| Axis | Source | Eligible pairs | Groups produced | Check/selection pass | Rows by level |", "|---|---|---:|---:|---:|---|"]
    for axis in AXES:
        groups_by = defaultdict(set); levels_by = defaultdict(Counter)
        for r in outputs[axis]:
            s = base[r["positive_id"]]["positive_source"]
            if r["level"] not in {"clean", "also_trim", "direct_control"}: groups_by[s].add(r["positive_id"])
            levels_by[s][r["level"]] += 1
        for s in SOURCES:
            e, g = elig[axis][s], len(groups_by[s])
            levels = ", ".join(f"{k}={v}" for k, v in sorted(levels_by[s].items())) or "—"
            lines.append(f"| {axis} | {s} | {e} | {g} | {(g/e if e else 0):.1%} | {levels} |")

    lines += ["", "## Examples", ""]
    for axis in AXES:
        lines += [f"### {axis}", "", "| Source | Original | Positive | Accepted levels |", "|---|---|---|---|"]
        grouped = defaultdict(list)
        for r in outputs[axis]: grouped[r["positive_id"]].append(r)
        chosen = []
        for s in SOURCES:
            item = next(((pid, vals) for pid, vals in sorted(grouped.items()) if base[pid]["positive_source"] == s and any(v["level"] not in {"clean", "also_trim", "direct_control"} for v in vals)), None)
            if item: chosen.append(item)
        used = {pid for pid, _ in chosen}
        for pid, vals in sorted(grouped.items()):
            if len(chosen) >= 3: break
            if pid not in used and any(v["level"] not in {"clean", "also_trim", "direct_control"} for v in vals):
                chosen.append((pid, vals)); used.add(pid)
        for pid, vals in chosen[:3]:
            b = base[pid]
            levels = "<br>".join(f"**{v['level']} ({v['target_score']:g})**: {esc(v['text'], 180)}" for v in vals)
            lines.append(f"| {b['positive_source']} | {esc(b['original'], 180)} | {esc(b['clean_simplification'], 180)} | {levels} |")
        lines.append("")

    hours = gpu_hours(job_ids)
    positive_h = hours.get(job_ids[0], 0.0) if job_ids else 0.0
    smoke_h = hours.get(job_ids[-1], 0.0) if len(job_ids) > 1 else 0.0
    total_rows = sum(len(v) for v in outputs.values())
    lines += ["## Full-10K projection", "", f"The smoke produced **{total_rows:,} rows** from 200 originals; linear projection is **{total_rows * 50:,} rows** for 10,000 originals. "
              f"The positive NLI pass covered the actual 10K input and used {positive_h:.2f} GPU-hours. The degradation smoke used {smoke_h:.2f} GPU-hours; a linear 10K projection is {smoke_h * 50:.1f} GPU-hours, or {positive_h + smoke_h * 50:.1f} including the positive filter.", "",
              "This is a capacity projection, not a yield promise: eligibility varies with the positive source and full-corpus batching will change throughput.", "",
              "## Adapter findings", "",
              "- Heavily rewritten machine positives reduce aligned OMIT/SYN/EXPL eligibility. Gemini and OpenAI rewrites often split the evidence across more edit blocks than human positives.",
              "- MOD requires both a long sentence and a dependent adjacent sentence pair, so short or aggressively split positives are ineligible.",
              "- ILLOC remains intentionally scarce because only direct questions, directives, or reader address are valid hosts.",
              "- The adapters only map `original`/`simple`, IDs, source, and checker metadata into existing Phase 6 contracts. Generation rules, prompts, models, and thresholds were not rewritten.", ""]
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__); p.add_argument("--data", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True); p.add_argument("--job-id", action="append", default=[])
    a = p.parse_args(); render(a.data, a.output, a.job_id)


if __name__ == "__main__": main()
