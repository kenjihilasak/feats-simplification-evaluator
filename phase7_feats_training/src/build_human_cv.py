"""Build 6 rotating 4-1-1 folds (by original) over SimpEval-ASSET, Simplicity-DA and Human-Likert.

Experiment B. Targets per row:
- SimpEval-ASSET -> axis OVERALL, mean of the five per-rater z-scores.
- Simplicity-DA / Human-Likert meaning -> axis MEANING, fluency -> axis FLUENCY, raw 0-100 rating / 100.
- simplicity -> axis SIMPLICITY (pseudo-axis): ranked against the mean of the 7 strategy axes, or only evaluated.
Fold k: test = part k, dev = part k+1 (mod 6), train = the other 4, in every dataset.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

from contracts import atomic_json, write_jsonl

N_FOLDS = 6
ASPECT_AXIS = {"meaning": "MEANING", "fluency": "FLUENCY", "simplicity": "SIMPLICITY"}


def asset_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return [{"dataset": "simpeval_asset", "aspect": "overall", "axis": "OVERALL",
                 "original_id": f"simpeval_asset:{r['original_id']}", "original": r["original"],
                 "candidate": r["generation"], "system": r["system"],
                 "evaluation_id": f"simpeval_asset:{r['original_id']}:{r['system']}",
                 "target_score": mean(float(r[f"rating_{i}_z_score"]) for i in range(1, 6))}
                for r in csv.DictReader(handle)]


def da_rows(path: Path) -> list[dict]:
    out = []
    with path.open(newline="", encoding="utf-8") as handle:
        for r in csv.DictReader(handle):
            for aspect, axis in ASPECT_AXIS.items():
                out.append({"dataset": "simplicity_da", "aspect": aspect, "axis": axis,
                            "original_id": f"simplicity_da:{r['sent_id']}", "original": r["orig_sent"],
                            "candidate": r["simp_sent"], "system": r["sys_name"],
                            "evaluation_id": f"simplicity_da:{r['sent_id']}:{r['sys_name']}",
                            "target_score": float(r[aspect]) / 100})
    return out


def likert_rows(path: Path) -> list[dict]:
    grouped: dict[tuple, list[float]] = defaultdict(list)
    source = {}
    with path.open(newline="", encoding="utf-8") as handle:
        for r in csv.DictReader(handle):
            key = (r["sentence_id"], r["system_name"], r["simplification"], r["aspect"].strip().casefold())
            grouped[key].append(float(r["rating"]))
            source[r["sentence_id"]] = r["source"]
    return [{"dataset": "human_likert", "aspect": aspect, "axis": ASPECT_AXIS[aspect],
             "original_id": f"human_likert:{sid}", "original": source[sid], "candidate": cand, "system": system,
             "evaluation_id": f"human_likert:{sid}:{system}:{hashlib.sha256(cand.encode()).hexdigest()[:12]}",
             "target_score": mean(vals) / 100}
            for (sid, system, cand, aspect), vals in sorted(grouped.items())]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--asset-csv", type=Path, required=True)
    p.add_argument("--simplicity-da-csv", type=Path, required=True)
    p.add_argument("--human-likert-csv", type=Path, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--seed", type=int, default=17)
    a = p.parse_args()
    rows = asset_rows(a.asset_csv) + da_rows(a.simplicity_da_csv) + likert_rows(a.human_likert_csv)
    part: dict[str, int] = {}
    for dataset in ("simpeval_asset", "simplicity_da", "human_likert"):
        ids = sorted({r["original_id"] for r in rows if r["dataset"] == dataset})
        random.Random(a.seed).shuffle(ids)
        part.update({oid: i % N_FOLDS for i, oid in enumerate(ids)})
    manifest = {"n_folds": N_FOLDS, "seed": a.seed, "folds": {}}
    for k in range(N_FOLDS):
        split = {"test": [], "dev": [], "train": []}
        for r in rows:
            q = part[r["original_id"]]
            split["test" if q == k else "dev" if q == (k + 1) % N_FOLDS else "train"].append(r)
        d = a.output_dir / f"fold_{k}"
        d.mkdir(parents=True, exist_ok=True)
        counts = {}
        for name, rs in split.items():
            write_jsonl(d / f"{name}.jsonl", rs)
            c = defaultdict(int)
            for r in rs:
                c[f"{r['dataset']}:{r['axis']}"] += 1
            counts[name] = dict(sorted(c.items()))
        manifest["folds"][k] = counts
    atomic_json(a.output_dir / "manifest.json", manifest)
    print(manifest["folds"][0])


if __name__ == "__main__":
    main()
