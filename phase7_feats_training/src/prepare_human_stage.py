"""Prepare SimpEval-ASSET split and audit overlap with evaluation/training originals."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from contracts import atomic_json, jaccard, read_jsonl, strong_key, write_jsonl
from evaluation_loaders import load_simpeval_2022
from human_stage_common import load_asset


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset-csv", required=True, type=Path)
    parser.add_argument("--simpeval-csv", required=True, type=Path)
    parser.add_argument("--synthetic-data", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args()
    train, dev = load_asset(args.asset_csv, args.seed)
    asset_originals = {strong_key(row["original"]): row["original"] for row in train + dev}
    test_originals = {strong_key(row["original"]): row["original"] for row in load_simpeval_2022(args.simpeval_csv)}
    exact = sorted(set(asset_originals) & set(test_originals))
    near = [(a, b, jaccard(a_text, b_text)) for a, a_text in asset_originals.items()
            for b, b_text in test_originals.items() if jaccard(a_text, b_text) >= 0.8]
    synthetic_paths = ([args.synthetic_data] if args.synthetic_data.is_file() else
                       [args.synthetic_data / name for name in ("train.jsonl", "dev.jsonl")])
    synthetic_keys = {strong_key(row["original"]) for path in synthetic_paths for row in read_jsonl(path)}
    synthetic_overlap = sorted(set(asset_originals) & synthetic_keys)
    if exact or near:
        raise ValueError(f"SimpEval-ASSET/Test leakage: {len(exact)} exact, {len(near)} near")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(args.output_dir / "train.jsonl", train)
    write_jsonl(args.output_dir / "dev.jsonl", dev)
    payload = {"schema": "feats-human-stage-data-v1", "seed": args.seed, "target_scale": "mean_rating_z_score",
               "train_rows": len(train), "dev_rows": len(dev), "train_originals": 80, "dev_originals": 20,
               "test_originals": len(test_originals), "exact_test_overlap": len(exact),
               "jaccard_0_8_test_overlap": len(near), "synthetic_training_original_overlap": len(synthetic_overlap)}
    atomic_json(args.output_dir / "manifest.json", payload)
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
