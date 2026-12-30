#!/usr/bin/env python3
"""Create a deterministic, human-readable review sample of anchored candidates."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from build_single_strategy_gold_candidates import read_jsonl


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ROOT = (
    PROJECT_ROOT
    / "phase3a_strategy_detection"
    / "gold_candidates"
    / "2026-08-31_single_strategy_gemma_anchored_strict_v1"
)
FOCUS_LANGUAGES = ("ar", "es", "ja", "ur")
STRATEGIES = ("SYN", "MOD", "COMP", "EXPL", "SYNT", "OMIT")
LIMIT = 5
QWEN = "qwen2p5_7b_pairwise_qlora"


def primary_source(record: dict[str, Any]) -> str:
    values = [str(value) for value in record.get("sources", []) if str(value)]
    return "; ".join(sorted(set(values)))


def primary_corpus(record: dict[str, Any]) -> str:
    values = {
        str(item.get("corpus", ""))
        for item in record.get("corpora", [])
        if isinstance(item, dict) and str(item.get("corpus", ""))
    }
    return "; ".join(sorted(values))


def stable_rank(bucket: str, pair_id: str) -> str:
    return hashlib.sha256(f"feats-qualitative-v1\0{bucket}\0{pair_id}".encode()).hexdigest()


def markdown_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def sample(candidate_root: Path) -> dict[str, Any]:
    candidate_root = candidate_root.resolve()
    buckets: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    for path in sorted((candidate_root / "data").glob("*/single_strategy_candidates.jsonl")):
        for record in read_jsonl(path):
            pair_id = str(record["canonical_pair_id"])
            language = str(record["language"])
            strategy = str(record["candidate_strategy_code"])
            confirmers = [str(value) for value in record["confirming_models"]]
            keys = [f"strategy:{strategy}"]
            if language in FOCUS_LANGUAGES:
                if confirmers == [QWEN]:
                    keys.append(f"focus:{language}:only_gemma_qwen")
                if len(confirmers) == 2:
                    keys.append(f"focus:{language}:two_confirmers")
                if len(confirmers) == 3:
                    keys.append(f"focus:{language}:three_confirmers")
            for bucket in keys:
                values = buckets[bucket]
                values.append((stable_rank(bucket, pair_id), record))
                values.sort(key=lambda item: item[0])
                del values[LIMIT:]

    selected: dict[str, dict[str, Any]] = {}
    reasons: dict[str, set[str]] = defaultdict(set)
    bucket_counts: dict[str, int] = {}
    for bucket in sorted(buckets):
        bucket_counts[bucket] = len(buckets[bucket])
        for _, record in buckets[bucket]:
            pair_id = str(record["canonical_pair_id"])
            selected[pair_id] = record
            reasons[pair_id].add(bucket)

    rows = []
    for pair_id, record in selected.items():
        predictions = record["model_predictions"]
        rows.append(
            {
                "canonical_pair_id": pair_id,
                "sample_reasons": "; ".join(sorted(reasons[pair_id])),
                "language": record["language"],
                "original": record["original"],
                "simplification": record["simple"],
                "strategy": record["candidate_strategy_code"],
                "confirming_models": "; ".join(record["confirming_models"]),
                "gemma_codes": "; ".join(
                    predictions[record["anchor_model"]]["predicted_codes"]
                ),
                "e5_codes": "; ".join(
                    predictions["multilingual_e5_large_bce"]["predicted_codes"]
                ),
                "qwen_codes": "; ".join(
                    predictions[QWEN]["predicted_codes"]
                ),
                "xlmr_codes": "; ".join(
                    predictions["xlmr_large_focal"]["predicted_codes"]
                ),
                "corpus": primary_corpus(record),
                "source": primary_source(record),
            }
        )
    rows.sort(key=lambda row: (row["language"], row["strategy"], row["sample_reasons"]))
    reports = candidate_root / "reports"
    csv_path = reports / "qualitative_review_sample.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# Qualitative review sample",
        "",
        "Deterministic sample from the strict Gemma-anchored candidates. Pair IDs",
        "and complete four-model predictions remain in the accompanying CSV; this",
        "table prioritizes direct reading of the sentence pairs.",
        "",
        f"Sampled pairs: {len(rows)}.",
        "",
        "| Original | Simplification | Strategy | Confirming models | Language | Corpus | Source |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            "| "
            + " | ".join(
                markdown_cell(row[key])
                for key in (
                    "original",
                    "simplification",
                    "strategy",
                    "confirming_models",
                    "language",
                    "corpus",
                    "source",
                )
            )
            + " |"
        )
    md_path = reports / "qualitative_review_sample.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    result = {
        "schema": "feats-gemma-anchored-qualitative-sample-v1",
        "candidate_id": candidate_root.name,
        "sample_pairs": len(rows),
        "per_bucket_limit": LIMIT,
        "focus_languages": list(FOCUS_LANGUAGES),
        "bucket_counts": bucket_counts,
        "markdown": md_path.relative_to(candidate_root).as_posix(),
        "csv": csv_path.relative_to(candidate_root).as_posix(),
    }
    (reports / "qualitative_review_sample.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    print(json.dumps(sample(args.candidate_root), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
