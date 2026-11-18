#!/usr/bin/env python3
"""Build and NLI-filter the canonical training positives.

Stages are deliberately separate so only ``score`` needs a GPU. Human positives are
always retained; machine positives must have status=ok and pass Original->Simple NLI.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from phase6_degraded_corpus.src.common.contracts import read_jsonl, write_jsonl


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def positive_id(original_id: str, source: str, simple: str) -> str:
    digest = hashlib.sha256(f"{original_id}\0{source}\0{simple}".encode()).hexdigest()
    return f"positive:en:{digest}"


def prepare(pool: Path, llm_paths: dict[str, Path]) -> tuple[list[dict], dict]:
    originals = {r["canonical_original_id"]: r for r in read_jsonl(pool)}
    wanted = set.intersection(*({r["canonical_original_id"] for r in read_jsonl(p)} for p in llm_paths.values()))
    rows, rejected = [], []
    for oid in sorted(wanted):
        base = originals[oid]
        simple = normalize(base.get("human_simple"))
        if simple:
            rows.append(_row(base, "human", "human", simple, "ok"))
    for source, path in llm_paths.items():
        for generated in read_jsonl(path):
            oid = generated["canonical_original_id"]
            if oid not in wanted:
                continue
            status = generated.get("status", "missing")
            simple = normalize(generated.get("simplification"))
            if status != "ok" or not simple:
                rejected.append({"canonical_original_id": oid, "positive_source": source,
                                 "model": generated.get("model"), "status": status,
                                 "reason": "status_not_ok" if status != "ok" else "empty_output"})
                continue
            rows.append(_row(originals[oid], source, generated.get("model"), simple, status))
    return rows, {"input_originals": len(wanted), "prepared": dict(Counter(r["positive_source"] for r in rows)),
                  "pre_nli_dropped": rejected}


def _row(base: dict, source: str, model: str, simple: str, status: str) -> dict:
    oid = base["canonical_original_id"]
    return {"positive_id": positive_id(oid, source, simple), "canonical_original_id": oid,
            "positive_source": source, "model": model, "original": normalize(base["original"]),
            "simple": simple, "split": base["split"], "generation_status": status}


def score(rows: list[dict], checker_config: dict, device: str) -> list[dict]:
    from phase6_degraded_corpus.src.evaluation.score_mmi_candidates import Checkers
    cfg = {"language": "en", "cache_dir": checker_config["cache_dir"],
           "nli_model": checker_config["nli_model"], "nli_revision": checker_config["nli_revision"],
           "acceptability_kind": "classifier", "acceptability_model": checker_config["acceptability_model"],
           "acceptability_revision": checker_config["acceptability_revision"],
           "checker_batch_size": checker_config.get("checker_batch_size", 64)}
    ck = Checkers(cfg, device)
    forward = ck.nli_probs([r["original"] for r in rows], [r["simple"] for r in rows])
    backward = ck.nli_probs([r["simple"] for r in rows], [r["original"] for r in rows])
    for row, fwd, back in zip(rows, forward, backward):
        row["nli_original_to_simple"] = fwd
        row["nli_simple_to_original"] = back
    return rows


def select(rows: list[dict], threshold: float) -> tuple[list[dict], list[dict], dict]:
    kept, dropped = [], []
    for row in rows:
        fwd = row["nli_original_to_simple"]["entailment"]
        passed = fwd >= threshold
        decision = "keep_human_flagged" if row["positive_source"] == "human" and not passed else ("keep" if passed else "drop")
        filt = {"threshold_forward": threshold, "passed_forward": passed, "decision": decision,
                "entailment_original_to_simple": fwd,
                "entailment_simple_to_original": row["nli_simple_to_original"]["entailment"]}
        out = {k: row[k] for k in ("positive_id", "canonical_original_id", "positive_source", "model",
                                    "original", "simple", "split")} | {"filter": filt}
        (kept if row["positive_source"] == "human" or passed else dropped).append(out)
    counts = Counter(f'{r["positive_source"]}:kept' for r in kept)
    counts.update(f'{r["positive_source"]}:dropped_nli' for r in dropped)
    humans = [r for r in kept if r["positive_source"] == "human"]
    flagged = sum(not r["filter"]["passed_forward"] for r in humans)
    report = {"counts": dict(sorted(counts.items())), "human_flagged": flagged,
              "human_flag_rate": flagged / len(humans) if humans else 0.0}
    return kept, dropped, report


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("prepare", "score", "select"))
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--run-root", type=Path, required=True)
    p.add_argument("--device", default="cuda")
    args = p.parse_args()
    cfg = json.loads(args.config.read_text())
    root = args.run_root
    out = root / "positives/en"
    out.mkdir(parents=True, exist_ok=True)
    if args.stage == "prepare":
        simp = root / "simplifications/en/v2_zs_t0"
        rows, manifest = prepare(root / "pools/en/milestone_30k.jsonl",
                                 {s: simp / f"{s}.jsonl" for s in ("gemini", "openai")})
        write_jsonl(out / "prepared.jsonl", rows)
        (out / "prepare_report.json").write_text(json.dumps(manifest, indent=2) + "\n")
        print(json.dumps({k: v for k, v in manifest.items() if k != "pre_nli_dropped"}, indent=2))
    elif args.stage == "score":
        checker = json.loads(Path("phase6_degraded_corpus/configs/experiments/mmi_en_v2_pools.json").read_text())
        checker.update(cfg["positive_filter"])
        checker["cache_dir"] = "/scratch/pjbd103/feats-simplification-evaluator/cache/huggingface"
        write_jsonl(out / "scored.jsonl", score(read_jsonl(out / "prepared.jsonl"), checker, args.device))
    else:
        kept, dropped, report = select(read_jsonl(out / "scored.jsonl"),
                                       cfg["positive_filter"]["forward_entailment_threshold"])
        write_jsonl(out / "positives.jsonl", kept)
        write_jsonl(out / "dropped.jsonl", dropped)
        (out / "filter_report.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
