"""Evaluate pipeline_v1 checkpoints on English S1 annotations and SimpEval 2022."""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.stats import kendalltau, pearsonr

from contracts import AXES, atomic_json, read_jsonl, write_jsonl
from evaluation_loaders import load_simpeval_2022
from train_pipeline_model import load_checkpoint, score_rows


def load_s1(items_and_keys: list[tuple[Path, Path]], export: Path) -> list[dict]:
    items, keys = {}, {}
    for items_path, keys_path in items_and_keys:
        items.update({row["case_id"]: row for row in read_jsonl(items_path)})
        payload = json.loads(keys_path.read_text(encoding="utf-8"))
        keys.update({row["case_id"]: row for row in payload})
    submitted = {row["case_id"]: row for row in read_jsonl(export) if row.get("state") == "submitted"}
    result = []
    for case_id in sorted(set(items) & set(keys) & set(submitted)):
        item, key, answer = items[case_id], keys[case_id], submitted[case_id].get("human_final") or {}
        human = {}
        if "ranks" in answer:
            human = {version: -float(rank) for version, rank in answer["ranks"].items()}
        elif answer.get("choice") == "Same":
            human = {version: 0.0 for version in item["versions"]}
        elif answer.get("choice") in item["versions"]:
            human = {version: float(version == answer["choice"]) for version in item["versions"]}
        if set(human) != set(item["versions"]):
            continue
        result.append({"case_id": case_id, "original_id": key["canonical_original_id"], "axis": key["axis"],
                       "original": item["original"], "versions": item["versions"], "human_scores": human,
                       "format": item["format"]})
    return result


def grouped_s1_metrics(cases: list[dict]) -> dict:
    by_axis: dict[str, list[dict]] = defaultdict(list)
    for case in cases:
        by_axis[case["axis"]].append(case)
    result = {}
    for axis, axis_cases in sorted(by_axis.items()):
        wins, total, taus = 0.0, 0, []
        for case in axis_cases:
            versions = sorted(case["versions"])
            human = [case["human_scores"][v] for v in versions]
            model = [case["model_scores"][v] for v in versions]
            tau = kendalltau(human, model).statistic
            if np.isfinite(tau):
                taus.append(float(tau))
            for a, b in combinations(range(len(versions)), 2):
                hd, md = human[a] - human[b], model[a] - model[b]
                if hd:
                    wins += float((md > 0) == (hd > 0)); total += 1
        result[axis] = {"cases": len(axis_cases), "comparisons": total,
                        "pairwise_agreement": wins / total if total else None,
                        "kendall_tau": float(np.mean(taus)) if taus else None}
    return result


def correlation(rows: list[dict], field: str) -> dict:
    x, y = [float(row[field]) for row in rows], [float(row["human_score"]) for row in rows]
    p, k = pearsonr(x, y).statistic, kendalltau(x, y).statistic
    return {"pearson": float(p) if np.isfinite(p) else None,
            "kendall_tau": float(k) if np.isfinite(k) else None}


def bootstrap(rows: list[dict], field: str, reps: int, seed: int) -> dict:
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        groups[row["original_id"]].append(row)
    ids, rng = sorted(groups), np.random.default_rng(seed)
    values = {"pearson": [], "kendall_tau": []}
    for _ in range(reps):
        sample = [row for oid in rng.choice(ids, len(ids), replace=True) for row in groups[oid]]
        metrics = correlation(sample, field)
        for name, value in metrics.items():
            if value is not None:
                values[name].append(value)
    point = correlation(rows, field)
    return {name: {"estimate": point[name], "ci95": [float(x) for x in np.quantile(vals, [0.025, 0.975])] if vals else None}
            for name, vals in values.items()}


def load_baselines(paths: list[Path]) -> dict[str, dict[str, float]]:
    result: dict[str, dict[str, float]] = defaultdict(dict)
    for path in paths:
        if not path.exists():
            continue
        for row in read_jsonl(path):
            key = row.get("evaluation_id") or row.get("pair_id")
            if not key:
                continue
            for name, value in row.items():
                if name not in {"evaluation_id", "pair_id", "original_id"} and isinstance(value, (int, float)):
                    result[str(key)][name] = float(value)
    return result


def evaluate(run_root: Path, cache_dir: Path, simpeval_csv: Path, s1: list[dict], baseline_paths: list[Path],
             reps: int, seed: int, runs_glob: str = "smoke/*/seed_17/run.json",
             output_name: str = "evaluation") -> dict:
    import torch
    simpeval_base = load_simpeval_2022(simpeval_csv)
    baselines = load_baselines(baseline_paths)
    output = {"schema": "feats-pipeline-v1-evaluation-v1", "runs_glob": runs_glob,
              "s1_cases": len(s1), "simpeval_items": len(simpeval_base), "models": {}}
    if runs_glob.startswith("smoke/"):
        output["smoke_warning"] = "plumbing only; numbers are not substantive"
    for run_json in sorted(run_root.glob(runs_glob)):
        # e.g. "10k/e5/seed_17" for train/10k/e5/seed_17/run.json; the model name for smoke runs.
        rel = run_json.parent.relative_to(run_root).parts
        model_key = "/".join(rel[1:]) if rel[0] == "train" else run_json.parents[1].name
        parts = load_checkpoint(run_json.parent / "checkpoint", cache_dir)
        scored_s1 = json.loads(json.dumps(s1))
        flat = [{"axis": case["axis"], "original": case["original"], "candidate": text}
                for case in scored_s1 for text in case["versions"].values()]
        predictions = iter(score_rows(parts, flat))
        for case in scored_s1:
            case["model_scores"] = {version: next(predictions) for version in case["versions"]}
        s1_metrics = grouped_s1_metrics(scored_s1)

        expanded = [{**row, "axis": axis} for row in simpeval_base for axis in AXES]
        scores = score_rows(parts, expanded)
        per_pair: dict[str, dict] = {}
        for row, score in zip(expanded, scores):
            entry = per_pair.setdefault(row["evaluation_id"], {**row, "axis_scores": {}})
            entry["axis_scores"][row["axis"]] = score
        simpeval = []
        for row in per_pair.values():
            for axis, score in row.pop("axis_scores").items():
                row[axis] = score
            row["axis_mean"] = float(np.mean([row[axis] for axis in AXES]))
            row.update(baselines.get(row["evaluation_id"], {}))
            simpeval.append(row)
        fields = list(AXES) + ["axis_mean"]
        baseline_fields = sorted(set.intersection(*[{key for key, value in row.items() if isinstance(value, (int, float))}
                                                    for row in simpeval]) - {"human_score"})
        baseline_fields = [field for field in baseline_fields if field not in fields]
        metrics = {field: bootstrap(simpeval, field, reps, seed) for field in fields + baseline_fields}
        model_out = {"run": json.loads(run_json.read_text()), "s1": s1_metrics, "simpeval": metrics,
                     "baseline_fields": baseline_fields}
        output["models"][model_key] = model_out
        write_jsonl(run_root / output_name / model_key / "s1_scored.jsonl", scored_s1)
        write_jsonl(run_root / output_name / model_key / "simpeval_scored.jsonl", simpeval)
        del parts
        torch.cuda.empty_cache()
    atomic_json(run_root / output_name / "results.json", output)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-root", required=True, type=Path)
    parser.add_argument("--cache-dir", required=True, type=Path)
    parser.add_argument("--simpeval-csv", required=True, type=Path)
    parser.add_argument("--s1-export", required=True, type=Path)
    parser.add_argument("--s1", nargs=2, action="append", metavar=("ITEMS", "KEYS"), required=True, type=Path)
    parser.add_argument("--baseline", action="append", default=[], type=Path)
    parser.add_argument("--bootstrap-reps", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=20261119)
    parser.add_argument("--runs-glob", default="smoke/*/seed_17/run.json",
                        help="run.json files to evaluate, relative to --run-root (e.g. 'train/*/*/seed_*/run.json')")
    parser.add_argument("--output-name", default="evaluation", help="results folder under --run-root")
    args = parser.parse_args()
    s1 = load_s1([(pair[0], pair[1]) for pair in args.s1], args.s1_export)
    result = evaluate(args.run_root, args.cache_dir, args.simpeval_csv, s1, args.baseline, args.bootstrap_reps, args.seed,
                      args.runs_glob, args.output_name)
    print(json.dumps({"models": sorted(result["models"]), "s1_cases": len(s1), "simpeval_items": result["simpeval_items"]}, indent=2))


if __name__ == "__main__":
    main()
