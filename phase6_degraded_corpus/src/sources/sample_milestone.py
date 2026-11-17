#!/usr/bin/env python3
"""Select the deterministic 30,000-original English training milestone."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import statistics
from collections import Counter
from pathlib import Path
from typing import Iterable

from phase6_degraded_corpus.src.sources.build_source_pool import read_jsonl, sha256


WIKIPEDIA_SOURCES = {"WikiAutoEN", "ASSET", "Wikipedia-Vikidia"}
MANDATORY_SOURCES = {"ASSET", "Wikipedia-Vikidia"}
HALF_SIZE = 15_000
HUMAN_PAIR_TARGET = 10_500


def word_count(row: dict) -> int:
    return len(str(row["original"]).split())


def assign_terciles(rows: list[dict]) -> dict[str, int]:
    """Assign equally sized rank terciles, with stable tie breaking."""
    ordered = sorted(rows, key=lambda row: (word_count(row), row["canonical_original_id"]))
    size = len(ordered)
    return {
        row["canonical_original_id"]: min(2, index * 3 // size)
        for index, row in enumerate(ordered)
    }


def bucket_targets(total: int) -> list[int]:
    base, remainder = divmod(total, 3)
    return [base + (index < remainder) for index in range(3)]


def shuffled(rows: Iterable[dict], seed: int) -> list[dict]:
    result = sorted(rows, key=lambda row: row["canonical_original_id"])
    random.Random(seed).shuffle(result)
    return result


def select_wikipedia(rows: list[dict], seed: int) -> list[dict]:
    if len(rows) < HALF_SIZE:
        raise ValueError(f"Need {HALF_SIZE} Wikipedia-domain rows, found {len(rows)}")
    tercile = assign_terciles(rows)
    targets = bucket_targets(HALF_SIZE)
    mandatory = [row for row in rows if row["source_corpus"] in MANDATORY_SOURCES]
    if len(mandatory) > HALF_SIZE:
        raise ValueError("ASSET and Wikipedia-Vikidia rows do not fit in the Wikipedia half")

    selected = list(mandatory)
    selected_ids = {row["canonical_original_id"] for row in selected}
    used = Counter(tercile[row["canonical_original_id"]] for row in selected)
    if any(used[bucket] > targets[bucket] for bucket in range(3)):
        raise ValueError("Mandatory rows do not fit the length-tercile quotas")

    optional = [row for row in rows if row["canonical_original_id"] not in selected_ids]

    def add_from(candidates: Iterable[dict], maximum_total: int | None = None) -> None:
        for row in candidates:
            if maximum_total is not None and len(selected) >= maximum_total:
                return
            if row["canonical_original_id"] in selected_ids:
                continue
            bucket = tercile[row["canonical_original_id"]]
            if used[bucket] >= targets[bucket]:
                continue
            selected.append(row)
            selected_ids.add(row["canonical_original_id"])
            used[bucket] += 1

    human_needed = max(0, HUMAN_PAIR_TARGET - sum(row["level"] == "human_pair" for row in selected))
    add_from(
        shuffled((row for row in optional if row["level"] == "human_pair"), seed + 1),
        len(selected) + human_needed,
    )
    add_from(shuffled((row for row in optional if row["level"] == "original_only"), seed + 2))
    add_from(shuffled((row for row in optional if row["level"] == "human_pair"), seed + 3))
    if len(selected) != HALF_SIZE or [used[index] for index in range(3)] != targets:
        raise ValueError("Could not fill the stratified Wikipedia half")
    if len(selected_ids) != len(selected):
        raise AssertionError("Wikipedia selection contains duplicate IDs")
    return selected


def select_web(rows: list[dict], seed: int) -> list[dict]:
    if len(rows) < HALF_SIZE:
        raise ValueError(f"Need {HALF_SIZE} web rows, found {len(rows)}")
    tercile = assign_terciles(rows)
    targets = bucket_targets(HALF_SIZE)
    selected: list[dict] = []
    for bucket, target in enumerate(targets):
        candidates = (row for row in rows if tercile[row["canonical_original_id"]] == bucket)
        chosen = shuffled(candidates, seed + 10 + bucket)[:target]
        if len(chosen) != target:
            raise ValueError(f"Could not fill web length tercile {bucket}")
        selected.extend(chosen)
    return selected


def split_for(canonical_original_id: str) -> str:
    value = int(hashlib.sha256(canonical_original_id.encode("utf-8")).hexdigest(), 16)
    return "train" if value % 10 < 9 else "dev"


def length_stats(rows: list[dict]) -> dict:
    lengths = sorted(word_count(row) for row in rows)
    return {
        "minimum": lengths[0],
        "maximum": lengths[-1],
        "mean": round(statistics.fmean(lengths), 3),
        "median": statistics.median(lengths),
        "tercile_counts": bucket_targets(len(rows)),
    }


def nested_counts(rows: list[dict], field: str) -> dict[str, int]:
    return dict(sorted(Counter(str(row[field]) for row in rows).items()))


def source_level_split_counts(rows: list[dict]) -> dict:
    counts: dict[str, dict[str, dict[str, int]]] = {}
    for row in rows:
        source = str(row["source_corpus"])
        level = str(row["level"])
        split = str(row["split"])
        level_counts = counts.setdefault(source, {}).setdefault(level, {})
        level_counts[split] = level_counts.get(split, 0) + 1
    return counts


def sample_milestone(input_path: Path, output_path: Path, seed: int,
                     manifest_path: Path | None = None) -> dict:
    rows = list(read_jsonl(input_path))
    wikipedia = [row for row in rows if row.get("source_corpus") in WIKIPEDIA_SOURCES]
    web = [row for row in rows if row.get("source_corpus") == "openwebtext"]
    selected_wikipedia = select_wikipedia(wikipedia, seed)
    selected_web = select_web(web, seed)
    selected = [dict(row, split=split_for(str(row["canonical_original_id"])))
                for row in selected_wikipedia + selected_web]
    selected = shuffled(selected, seed)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        for row in selected:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")

    halves = {
        "wikipedia": [row for row in selected if row["source_corpus"] in WIKIPEDIA_SOURCES],
        "web": [row for row in selected if row["source_corpus"] == "openwebtext"],
    }
    manifest = {
        "schema": "feats-training-milestone-sample-v1",
        "seed": seed,
        "input": {"path": str(input_path), "sha256": sha256(input_path), "rows": len(rows)},
        "counts": {
            "total": len(selected),
            "by_source": nested_counts(selected, "source_corpus"),
            "by_level": nested_counts(selected, "level"),
            "by_split": nested_counts(selected, "split"),
            "by_half": {name: len(half_rows) for name, half_rows in halves.items()},
            "by_source_level_split": source_level_split_counts(selected),
        },
        "length_tokens": {name: length_stats(half_rows) for name, half_rows in halves.items()},
        "output": {"path": str(output_path), "sha256": sha256(output_path)},
    }
    manifest_path = manifest_path or output_path.with_suffix(".manifest.json")
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--seed", type=int, default=20261116)
    args = parser.parse_args()
    manifest = sample_milestone(args.input.resolve(), args.output.resolve(), args.seed, args.manifest)
    print(json.dumps(manifest["counts"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
