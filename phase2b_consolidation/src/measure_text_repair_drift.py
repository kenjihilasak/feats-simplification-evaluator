#!/usr/bin/env python3
"""Measure Phase 2a LaBSE score drift after deterministic text repair."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_ID = "sentence-transformers/LaBSE"
MODEL_REVISION = "836121a0533e5664b21c7aacc5d22951f2b8b25b"
SEED = 20260930


def stable_key(pair_id: str) -> str:
    return hashlib.sha256(f"{SEED}:{pair_id}".encode()).hexdigest()


def load_sample(path: Path, size: int, language: str, repair_rule: str | None) -> list[dict]:
    repaired = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            rules = {repair.get("rule") for repair in row.get("text_repairs", [])}
            if (row.get("language") == language and row.get("text_repaired")
                    and (repair_rule is None or repair_rule in rules)):
                repaired.append(row)
    qualifier = f" with {repair_rule}" if repair_rule else ""
    if len(repaired) < size:
        raise ValueError(
            f"requested {size} rows but only {len(repaired)} repaired {language} rows{qualifier} exist"
        )
    return sorted(repaired, key=lambda row: stable_key(row["canonical_pair_id"]))[:size]


def similarities(model: SentenceTransformer, originals: list[str], simples: list[str], batch_size: int) -> np.ndarray:
    left = model.encode(originals, batch_size=batch_size, convert_to_numpy=True,
                        normalize_embeddings=True, show_progress_bar=True)
    right = model.encode(simples, batch_size=batch_size, convert_to_numpy=True,
                         normalize_embeddings=True, show_progress_bar=True)
    return np.einsum("ij,ij->i", left, right)


def side(score: float, lower: float, upper: float) -> str:
    if score < lower:
        return "below"
    if score > upper:
        return "above"
    return "inside"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--json-report", type=Path, required=True)
    parser.add_argument("--md-report", type=Path, required=True)
    parser.add_argument("--cache", type=Path, default=Path("cache/huggingface"))
    parser.add_argument("--sample-size", type=int, default=500)
    parser.add_argument("--language", default="en")
    parser.add_argument("--repair-rule", choices=("R1_glued_sentence", "R2_ptb_bracket"))
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--lower", type=float, default=0.62)
    parser.add_argument("--upper", type=float, default=0.95)
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()

    rows = load_sample(args.input, args.sample_size, args.language, args.repair_rule)
    model = SentenceTransformer(MODEL_ID, revision=MODEL_REVISION,
                                cache_folder=str(args.cache), device=args.device)
    raw = similarities(model, [r["original_raw"] for r in rows],
                       [r["simple_raw"] for r in rows], args.batch_size)
    repaired = similarities(model, [r["original"] for r in rows],
                            [r["simple"] for r in rows], args.batch_size)
    delta = np.abs(repaired - raw)
    crossings = [
        {"canonical_pair_id": row["canonical_pair_id"], "raw": float(a),
         "repaired": float(b), "raw_band": side(float(a), args.lower, args.upper),
         "repaired_band": side(float(b), args.lower, args.upper)}
        for row, a, b in zip(rows, raw, repaired)
        if side(float(a), args.lower, args.upper) != side(float(b), args.lower, args.upper)
    ]
    report = {
        "schema": "feats-text-repair-labse-drift-v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "model_id": MODEL_ID, "model_revision": MODEL_REVISION,
        "language": args.language, "repair_rule": args.repair_rule,
        "seed": SEED, "sample_size": len(rows), "lower_threshold": args.lower,
        "upper_threshold": args.upper, "mean_absolute_delta": float(delta.mean()),
        "maximum_absolute_delta": float(delta.max()),
        "threshold_crossings": len(crossings), "crossing_rows": crossings,
    }
    args.json_report.parent.mkdir(parents=True, exist_ok=True)
    args.json_report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = [
        "# Phase 2a LaBSE drift after text repair", "",
        f"- Model: `{MODEL_ID}` at `{MODEL_REVISION}`",
        f"- Deterministic sample: **{len(rows)}** repaired `{args.language}` pairs (seed `{SEED}`)",
        f"- Required repair rule: `{args.repair_rule or 'any'}`",
        f"- Mean absolute score delta: **{report['mean_absolute_delta']:.8f}**",
        f"- Maximum absolute score delta: **{report['maximum_absolute_delta']:.8f}**",
        f"- Pairs crossing the {args.lower:.2f}/{args.upper:.2f} Phase 2a thresholds: **{len(crossings)}**", "",
        "This is a drift measurement only; Phase 2a scores and filtering decisions are not changed.", "",
    ]
    if crossings:
        lines += ["## Threshold crossings", "", "| Pair | Raw | Repaired | Change |",
                  "|---|---:|---:|---|"]
        for row in crossings:
            lines.append(f"| `{row['canonical_pair_id']}` | {row['raw']:.6f} | {row['repaired']:.6f} | {row['raw_band']} → {row['repaired_band']} |")
        lines.append("")
    args.md_report.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
