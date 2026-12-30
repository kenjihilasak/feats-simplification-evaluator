"""Convert the SimpEval 2022 CSV used by SARI to Phase 5 input."""

import argparse
import csv
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    rows = {}
    with args.csv.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            pair_id = f"simpeval_2022:{row['original_id']}:{row['system']}"
            if pair_id in rows:
                raise ValueError(f"Duplicate SimpEval ID: {pair_id}")
            rows[pair_id] = {
                "canonical_pair_id": pair_id,
                "evaluation_id": pair_id,
                "language": "en",
                "original": row["original"],
                "simple": row["generation"],
            }
    if not rows:
        raise ValueError("Empty SimpEval input.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        for row in rows.values():
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
