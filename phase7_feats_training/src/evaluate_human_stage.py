"""Fit ASSET axis weights and evaluate synthetic or human-stage checkpoints."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import kendalltau

from contracts import AXES, atomic_json, read_jsonl, write_jsonl
from evaluate_pipeline import bootstrap
from evaluation_loaders import load_simpeval_2022
from human_stage_common import OVERALL, load_asset, load_human_model, predict


def axis_scores(parts, rows: list[dict], batch_size: int) -> list[dict]:
    expanded = [{**row, "axis": axis} for row in rows for axis in AXES]
    scores = predict(parts, expanded, batch_size)
    result = []
    for offset, row in enumerate(rows):
        values = scores[offset * len(AXES):(offset + 1) * len(AXES)]
        result.append({**row, **dict(zip(AXES, values)), "axis_mean": float(np.mean(values))})
    return result


def choose_weights(train: list[dict], dev: list[dict]) -> dict:
    x_train = np.asarray([[row[axis] for axis in AXES] for row in train])
    y_train = np.asarray([row["target_score"] for row in train])
    x_dev = np.asarray([[row[axis] for axis in AXES] for row in dev])
    y_dev = np.asarray([row["target_score"] for row in dev])
    candidates = (0.01, 0.1, 1.0, 10.0, 100.0, 1000.0)
    trials = []

    def fit(x: np.ndarray, y: np.ndarray, alpha: float) -> tuple[np.ndarray, float]:
        x_mean, y_mean = x.mean(axis=0), float(y.mean())
        centered = x - x_mean
        coef = np.linalg.solve(centered.T @ centered + alpha * np.eye(centered.shape[1]),
                               centered.T @ (y - y_mean))
        return coef, y_mean - float(x_mean @ coef)

    for alpha in candidates:
        coef, intercept = fit(x_train, y_train, alpha)
        tau = kendalltau(y_dev, x_dev @ coef + intercept).statistic
        trials.append({"alpha": alpha, "dev_kendall_tau": float(tau)})
    alpha = max(trials, key=lambda row: row["dev_kendall_tau"])["alpha"]
    all_rows = train + dev
    coef, intercept = fit(np.asarray([[row[a] for a in AXES] for row in all_rows]),
                          np.asarray([row["target_score"] for row in all_rows]), alpha)
    return {"alpha": alpha, "coef": coef.tolist(), "intercept": intercept, "trials": trials}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--model-config", required=True, type=Path)
    parser.add_argument("--asset-csv", required=True, type=Path)
    parser.add_argument("--simpeval-csv", required=True, type=Path)
    parser.add_argument("--cache-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--baseline-scored", type=Path)
    parser.add_argument("--weights-results", type=Path,
                        help="reuse ASSET weights (normally from the source synthetic checkpoint)")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--bootstrap-reps", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args()
    import torch

    meta = json.loads((args.checkpoint / "model.json").read_text(encoding="utf-8"))
    is_human = bool(meta.get("human_stage"))
    parts = list(load_human_model(str(args.checkpoint), args.model_config, args.cache_dir, trainable=False))
    parts[3] = parts[3].to("cuda"); parts[4] = parts[4].to("cuda")
    asset_train, asset_dev = load_asset(args.asset_csv, args.seed)
    if args.weights_results:
        weights = json.loads(args.weights_results.read_text(encoding="utf-8"))["axis_weights"]
    else:
        scored_train = axis_scores(parts, asset_train, args.batch_size)
        scored_dev = axis_scores(parts, asset_dev, args.batch_size)
        weights = choose_weights(scored_train, scored_dev)

    test = load_simpeval_2022(args.simpeval_csv)
    scored = axis_scores(parts, test, args.batch_size)
    coef = np.asarray(weights["coef"])
    for row in scored:
        row["asset_weighted"] = float(np.dot(coef, [row[a] for a in AXES]) + weights["intercept"])
    if is_human:
        overall_rows = [{**row, "axis": OVERALL} for row in test]
        for row, value in zip(scored, predict(parts, overall_rows, args.batch_size)):
            row["overall"] = value
        asset_all = asset_train + asset_dev
        asset_predictions = predict(parts, asset_all, args.batch_size)
        overall_dev = float(kendalltau([row["target_score"] for row in asset_dev],
                                       asset_predictions[len(asset_train):]).statistic)
    else:
        overall_dev = None
    if args.baseline_scored:
        baseline = {row["evaluation_id"]: row for row in read_jsonl(args.baseline_scored)}
        for row in scored:
            source = baseline[row["evaluation_id"]]
            for key, value in source.items():
                if isinstance(value, (int, float)) and key not in row and key != "human_score":
                    row[key] = value
    fields = list(AXES) + ["axis_mean", "asset_weighted"] + (["overall"] if is_human else [])
    baseline_fields = sorted(set.intersection(*[{k for k, v in row.items() if isinstance(v, (int, float))}
                                                for row in scored]) - set(fields) - {"human_score"})
    metrics = {field: bootstrap(scored, field, args.bootstrap_reps, args.seed) for field in fields + baseline_fields}
    payload = {"schema": "feats-human-stage-evaluation-v1", "checkpoint": str(args.checkpoint),
               "human_stage": is_human, "target_scale": "mean_rating_z_score", "axis_weights": weights,
               "asset_dev_overall_kendall_tau": overall_dev, "simpeval_items": len(scored),
               "metrics": metrics, "baseline_fields": baseline_fields}
    args.output_dir.mkdir(parents=True, exist_ok=True)
    atomic_json(args.output_dir / "results.json", payload)
    write_jsonl(args.output_dir / "simpeval_scored.jsonl", scored)
    print(json.dumps({"human_stage": is_human, "asset_dev_tau": overall_dev,
                      "simpeval_tau": {field: metrics[field]["kendall_tau"]["estimate"] for field in fields}}, indent=2))
    del parts
    torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
