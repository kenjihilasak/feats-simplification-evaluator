"""Compare aligned predictions against human ratings and medical direction."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import kendalltau, pearsonr


def load(path):
    by_id = {}
    with path.open() as handle:
        for line in handle:
            row = json.loads(line)
            key = row["canonical_pair_id"]
            if key in by_id:
                raise ValueError(f"Duplicate ID {key} in {path}")
            by_id[key] = row
    return by_id


def correlations(rows, predictions, reps):
    y = np.array([target for _, _, target in rows])
    groups = defaultdict(list)
    for i, (_, group, _) in enumerate(rows):
        groups[group].append(i)
    groups = list(groups.values())
    rng = np.random.default_rng(17)
    draws = [np.concatenate([groups[i] for i in rng.integers(len(groups), size=len(groups))])
             for _ in range(reps)]
    result = {}
    for name, values in predictions.items():
        x = np.array(values)
        result[name] = {}
        for label, statistic in (("pearson", pearsonr), ("kendall", kendalltau)):
            point = statistic(y, x).statistic
            sampled = [statistic(y[draw], x[draw]).statistic for draw in draws]
            result[name][label] = dict(value=float(point),
                                      ci95=np.nanquantile(sampled, [0.025, 0.975]).tolist())
    return dict(items=len(rows), groups=len(groups), scores=result)


def medical(rows, fields, reps):
    pairs = defaultdict(dict)
    for key, row in rows.items():
        pairs[row["group"]][row["targets"]["direction"]] = key
    result = {}
    rng = np.random.default_rng(17)
    draws = rng.integers(len(pairs), size=(reps, len(pairs)))
    for name, scores in fields.items():
        wins = np.array([float(scores[pair[1]] > scores[pair[0]]) for pair in pairs.values()])
        result[name] = dict(accuracy=float(wins.mean()),
                            ci95=np.quantile(wins[draws].mean(axis=1), [0.025, 0.975]).tolist())
    return dict(pairs=len(pairs), scores=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--feats", type=Path, help="Optional FEATS predictions path")
    parser.add_argument("--reps", type=int, default=1000)
    args = parser.parse_args()
    run = args.run
    inputs = load(run / "inputs.jsonl")
    feats = load(args.feats or run / "feats.jsonl")
    baselines = {}
    for name in ("simple_base", "simple_large", "referee", "lens_salsa"):
        data = load(run / "metrics" / name / "predictions.jsonl")
        if data.keys() != inputs.keys():
            raise ValueError(f"Input IDs differ for {name}")
        baselines[name] = {key: row["score"] for key, row in data.items()}
    if feats.keys() != inputs.keys():
        raise ValueError("Input IDs differ for FEATS")
    datasets = defaultdict(dict)
    excluded = defaultdict(int)
    for key, row in inputs.items():
        if row["training_overlap"]:
            excluded[row["dataset"]] += 1
        else:
            datasets[row["dataset"]][key] = row
    report = {"excluded_rows": dict(excluded), "bootstrap_reps": args.reps}
    axes = {"meaning": "MEANING", "adequacy": "MEANING", "fluency": "FLUENCY", "grammaticality": "FLUENCY"}
    for dataset, data in datasets.items():
        overall = {key: feats[key]["OVERALL"] for key in data}
        if dataset == "med_easi":
            report[dataset] = medical(data, {**baselines, "FEATS_OVERALL": overall}, args.reps)
            continue
        report[dataset] = {}
        for target in sorted({target for row in data.values() for target in row["targets"]}):
            rows = [(key, row["group"], row["targets"][target]) for key, row in data.items()
                    if target in row["targets"]]
            fields = {**baselines, "FEATS_OVERALL": overall}
            axis = axes.get(target)
            if axis and all(axis in feats[key] for key, _, _ in rows):
                fields[f"FEATS_{axis}"] = {key: feats[key][axis] for key, _, _ in rows}
            report[dataset][target] = correlations(
                rows, {name: [values[key] for key, _, _ in rows] for name, values in fields.items()},
                args.reps,
            )
    output = run / "report.json"
    with output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, allow_nan=False)
        handle.write("\n")
    print(output)


if __name__ == "__main__":
    main()
