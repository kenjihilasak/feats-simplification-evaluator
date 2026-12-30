#!/usr/bin/env python3
"""Analyze strict and inclusive single-strategy consensus anchored in Gemma."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from itertools import zip_longest
from pathlib import Path
from typing import Any, Iterable

from analyze_full_run import (
    CODE_LABELS,
    CODES,
    canonical_id,
    normalize_prediction,
    percent,
    provenance_groups,
    read_jsonl,
)
from experiment_config import load_json, project_path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = (
    PROJECT_ROOT
    / "phase3a_strategy_detection"
    / "configs"
    / "experiments"
    / "four_models_phase2b_full_v1.json"
)
GEMMA_ALIAS = "gemma3_12b_pairwise_qlora"
VARIANTS = ("strict", "inclusive")
START_MARKER = "<!-- gemma-anchored-consensus:start -->"
END_MARKER = "<!-- gemma-anchored-consensus:end -->"


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"Refusing to write an empty report: {path}")
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=list(rows[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def confirming_models(
    predictions: dict[str, Any],
    gemma_code: str,
    variant: str,
) -> list[str]:
    if variant not in VARIANTS:
        raise ValueError(f"Unknown consensus variant: {variant}")
    if variant == "strict":
        return sorted(
            alias
            for alias, prediction in predictions.items()
            if prediction.codes == {gemma_code}
        )
    return sorted(
        alias
        for alias, prediction in predictions.items()
        if gemma_code in prediction.codes
    )


def summary_row(
    variant: str,
    values: Counter[str],
    dimensions: dict[str, str] | None = None,
) -> dict[str, Any]:
    input_pairs = values["input_pairs"]
    gemma_single = values["gemma_single_pairs"]
    retained = values["retained_pairs"]
    return {
        "variant": variant,
        **(dimensions or {}),
        "input_pairs": input_pairs,
        "gemma_single_pairs": gemma_single,
        "retained_pairs": retained,
        "retained_pct_of_all": percent(retained, input_pairs),
        "retained_pct_of_gemma_single": percent(retained, gemma_single),
    }


def markdown_table(
    headers: list[str], aligns: list[str], rows: Iterable[list[str]]
) -> list[str]:
    return [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join(aligns) + "|",
        *["| " + " | ".join(row) + " |" for row in rows],
    ]


def update_markdown(
    path: Path,
    overall_rows: list[dict[str, Any]],
    language_rows: list[dict[str, Any]],
    source_rows: list[dict[str, Any]],
    strategy_rows: list[dict[str, Any]],
    model_rows: list[dict[str, Any]],
    count_rows: list[dict[str, Any]],
) -> None:
    overall = {str(row["variant"]): row for row in overall_rows}
    language_lookup = {
        (str(row["variant"]), str(row["language"])): row
        for row in language_rows
    }
    languages = sorted({str(row["language"]) for row in language_rows})
    strategy_lookup = {
        (str(row["variant"]), str(row["strategy_code"])): row
        for row in strategy_rows
    }
    source_lookup = {
        (str(row["variant"]), str(row["language"]), str(row["source"])): row
        for row in source_rows
    }
    source_groups = sorted(
        {(str(row["language"]), str(row["source"])) for row in source_rows}
    )

    lines = [
        START_MARKER,
        "## Gemma-anchored single-strategy consensus",
        "",
        "These are analysis counts only; no candidate dataset has been extracted.",
        "Both variants require Gemma to predict exactly one strategy. The strict",
        "variant requires another model to predict exactly the same singleton set;",
        "the inclusive variant only requires another model to include Gemma's",
        "strategy, even if that model predicts additional strategies.",
        "",
        "### Overall",
        "",
        *markdown_table(
            [
                "Variant",
                "All pairs",
                "Gemma singleton",
                "Retained",
                "% all pairs",
                "% Gemma singleton",
            ],
            ["---", "---:", "---:", "---:", "---:", "---:"],
            [
                [
                    variant,
                    f"{int(overall[variant]['input_pairs']):,}",
                    f"{int(overall[variant]['gemma_single_pairs']):,}",
                    f"{int(overall[variant]['retained_pairs']):,}",
                    f"{float(overall[variant]['retained_pct_of_all']):.2f}%",
                    f"{float(overall[variant]['retained_pct_of_gemma_single']):.2f}%",
                ]
                for variant in VARIANTS
            ],
        ),
        "",
        "### Retained pairs by language",
        "",
        *markdown_table(
            ["Language", "Gemma singleton", "Strict", "Inclusive"],
            ["---", "---:", "---:", "---:"],
            [
                [
                    language,
                    f"{int(language_lookup[('strict', language)]['gemma_single_pairs']):,}",
                    f"{int(language_lookup[('strict', language)]['retained_pairs']):,}",
                    f"{int(language_lookup[('inclusive', language)]['retained_pairs']):,}",
                ]
                for language in languages
            ],
        ),
        "",
        "### Retained pairs by source within language",
        "",
        *markdown_table(
            ["Language", "Source", "Gemma singleton", "Strict", "Inclusive"],
            ["---", "---", "---:", "---:", "---:"],
            [
                [
                    language,
                    source,
                    f"{int(source_lookup[('strict', language, source)]['gemma_single_pairs']):,}",
                    f"{int(source_lookup[('strict', language, source)]['retained_pairs']):,}",
                    f"{int(source_lookup[('inclusive', language, source)]['retained_pairs']):,}",
                ]
                for language, source in source_groups
            ],
        ),
        "",
        "### Retained pairs by Gemma strategy",
        "",
        *markdown_table(
            ["Strategy", "Gemma singleton", "Strict", "Inclusive"],
            ["---", "---:", "---:", "---:"],
            [
                [
                    f"{code} ({CODE_LABELS[code]})",
                    f"{int(strategy_lookup[('strict', code)]['gemma_single_pairs']):,}",
                    f"{int(strategy_lookup[('strict', code)]['retained_pairs']):,}",
                    f"{int(strategy_lookup[('inclusive', code)]['retained_pairs']):,}",
                ]
                for code in CODES
            ],
        ),
        "",
        "### Confirming models",
        "",
        "Counts are non-exclusive: a retained pair may be confirmed by multiple models.",
        "",
        *markdown_table(
            ["Variant", "Confirming model", "Confirmed pairs", "% retained"],
            ["---", "---", "---:", "---:"],
            [
                [
                    str(row["variant"]),
                    str(row["confirming_model"]),
                    f"{int(row['confirmed_pairs']):,}",
                    f"{float(row['confirmed_pct_of_retained']):.2f}%",
                ]
                for row in model_rows
            ],
        ),
        "",
        "### Number of confirming models",
        "",
        *markdown_table(
            ["Variant", "Confirmers", "Retained pairs", "% retained"],
            ["---", "---:", "---:", "---:"],
            [
                [
                    str(row["variant"]),
                    str(row["confirming_model_count"]),
                    f"{int(row['retained_pairs']):,}",
                    f"{float(row['retained_pct']):.2f}%",
                ]
                for row in count_rows
            ],
        ),
        END_MARKER,
    ]
    section = "\n".join(lines)
    text = path.read_text(encoding="utf-8")
    if START_MARKER in text or END_MARKER in text:
        if text.count(START_MARKER) != 1 or text.count(END_MARKER) != 1:
            raise ValueError("Malformed Gemma consensus markers in full_analysis.md")
        prefix, remainder = text.split(START_MARKER, 1)
        _, suffix = remainder.split(END_MARKER, 1)
        text = prefix.rstrip() + "\n\n" + section + suffix
    else:
        text = text.rstrip() + "\n\n" + section + "\n"
    path.write_text(text, encoding="utf-8")


def analyze(config_path: Path) -> dict[str, Any]:
    config = load_json(config_path.resolve())
    model_aliases = sorted(str(alias) for alias in config["models"])
    if GEMMA_ALIAS not in model_aliases or len(model_aliases) != 4:
        raise ValueError("Gemma consensus analysis requires the four-model run")
    other_aliases = [alias for alias in model_aliases if alias != GEMMA_ALIAS]
    experiment_root = (
        project_path(config["runs_root"]) / str(config["experiment_id"])
    )
    input_root = project_path(config["input_root"])
    reports_root = experiment_root / "reports"

    for alias in model_aliases:
        validation = load_json(
            experiment_root / "models" / alias / "reports" / "validation.json"
        )
        if validation.get("valid") is not True:
            raise ValueError(f"Model {alias} must pass validation before analysis")

    overall = {variant: Counter() for variant in VARIANTS}
    by_language: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    by_source: dict[tuple[str, str, str], Counter[str]] = defaultdict(Counter)
    by_strategy: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    by_model: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    by_count: dict[tuple[str, int], Counter[str]] = defaultdict(Counter)
    total_pairs = 0
    missing = object()

    for relative_value in config["selection"]["files"]:
        relative = Path(str(relative_value))
        streams = [read_jsonl(input_root / relative)] + [
            read_jsonl(
                experiment_root / "models" / alias / "predictions" / relative
            )
            for alias in model_aliases
        ]
        for records in zip_longest(*streams, fillvalue=missing):
            if any(record is missing for record in records):
                raise ValueError(f"Input/prediction lengths differ for {relative}")
            metadata = records[0]
            pair_id = canonical_id(metadata)
            language = str(metadata.get("language", ""))
            sources, _ = provenance_groups(metadata)
            predictions = {
                alias: normalize_prediction(record, alias, pair_id)
                for alias, record in zip(model_aliases, records[1:])
            }
            gemma = predictions[GEMMA_ALIAS]
            total_pairs += 1
            for variant in VARIANTS:
                overall[variant]["input_pairs"] += 1
                by_language[(variant, language)]["input_pairs"] += 1
                for source in sources:
                    by_source[(variant, language, source)]["input_pairs"] += 1
            if gemma.strategy_count != 1:
                continue
            code = next(iter(gemma.codes))
            for variant in VARIANTS:
                overall[variant]["gemma_single_pairs"] += 1
                by_language[(variant, language)]["gemma_single_pairs"] += 1
                by_strategy[(variant, code)]["gemma_single_pairs"] += 1
                for source in sources:
                    by_source[(variant, language, source)][
                        "gemma_single_pairs"
                    ] += 1
                confirmers = confirming_models(
                    {alias: predictions[alias] for alias in other_aliases},
                    code,
                    variant,
                )
                if not confirmers:
                    continue
                overall[variant]["retained_pairs"] += 1
                by_language[(variant, language)]["retained_pairs"] += 1
                by_strategy[(variant, code)]["retained_pairs"] += 1
                for source in sources:
                    by_source[(variant, language, source)]["retained_pairs"] += 1
                for alias in confirmers:
                    by_model[(variant, alias)]["confirmed_pairs"] += 1
                by_count[(variant, len(confirmers))]["retained_pairs"] += 1

    expected_pairs = int(config.get("expected_pairs", total_pairs))
    if total_pairs != expected_pairs:
        raise ValueError(f"Observed {total_pairs}, expected {expected_pairs}")

    overall_rows = [
        summary_row(variant, overall[variant]) for variant in VARIANTS
    ]
    language_rows = [
        summary_row(
            variant,
            values,
            {"language": language},
        )
        for (variant, language), values in sorted(by_language.items())
    ]
    source_rows = [
        summary_row(
            variant,
            values,
            {"language": language, "source": source},
        )
        for (variant, language, source), values in sorted(by_source.items())
    ]
    strategy_rows = [
        summary_row(
            variant,
            by_strategy[(variant, code)],
            {"strategy_code": code, "strategy_label": CODE_LABELS[code]},
        )
        for variant in VARIANTS
        for code in CODES
    ]
    model_rows = [
        {
            "variant": variant,
            "confirming_model": alias,
            "confirmed_pairs": by_model[(variant, alias)]["confirmed_pairs"],
            "confirmed_pct_of_retained": percent(
                by_model[(variant, alias)]["confirmed_pairs"],
                overall[variant]["retained_pairs"],
            ),
        }
        for variant in VARIANTS
        for alias in other_aliases
    ]
    count_rows = [
        {
            "variant": variant,
            "confirming_model_count": count,
            "retained_pairs": by_count[(variant, count)]["retained_pairs"],
            "retained_pct": percent(
                by_count[(variant, count)]["retained_pairs"],
                overall[variant]["retained_pairs"],
            ),
        }
        for variant in VARIANTS
        for count in range(1, len(other_aliases) + 1)
    ]

    tables = {
        "gemma_anchored_consensus_overall.csv": overall_rows,
        "gemma_anchored_consensus_by_language.csv": language_rows,
        "gemma_anchored_consensus_by_language_source.csv": source_rows,
        "gemma_anchored_consensus_by_strategy.csv": strategy_rows,
        "gemma_anchored_consensus_by_confirming_model.csv": model_rows,
        "gemma_anchored_consensus_by_confirmation_count.csv": count_rows,
    }
    for name, rows in tables.items():
        write_csv(reports_root / name, rows)
    update_markdown(
        reports_root / "full_analysis.md",
        overall_rows,
        language_rows,
        source_rows,
        strategy_rows,
        model_rows,
        count_rows,
    )
    result = {
        "schema": "feats-gemma-anchored-consensus-analysis-v1",
        "experiment_id": str(config["experiment_id"]),
        "canonical_pairs": total_pairs,
        "gemma_single_pairs": overall["strict"]["gemma_single_pairs"],
        "variants": {
            variant: {
                "retained_pairs": overall[variant]["retained_pairs"],
                "retained_pct_of_all": percent(
                    overall[variant]["retained_pairs"], total_pairs
                ),
                "retained_pct_of_gemma_single": percent(
                    overall[variant]["retained_pairs"],
                    overall[variant]["gemma_single_pairs"],
                ),
            }
            for variant in VARIANTS
        },
        "tables": sorted(tables),
        "dataset_extracted": False,
    }
    (reports_root / "gemma_anchored_consensus.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args()
    print(json.dumps(analyze(args.config), indent=2))


if __name__ == "__main__":
    main()

