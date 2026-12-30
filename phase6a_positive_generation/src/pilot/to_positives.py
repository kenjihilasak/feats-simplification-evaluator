"""Turn post-processed, NLI-scored generations into the positives file the Phase 6 degradation jobs read.

Filter (agreed 7 Dec): format_ok, and lax NLI = drop only clear contradictions
(fwd_contra >= --contra or bwd_contra >= --contra). Low entailment is NOT a reason to drop
(Explanation, Illocution, Modulation and Omission lower it by design).

positive_source = "<generator>_<audience>" (e.g. gemma4_31b_b1). Split: 10 % of originals go to dev,
by a stable hash of canonical_original_id, so both audiences of one original share the split.
If --difficulty is given (pool_v3/<lang>.marked.jsonl), each row also carries the original's difficulty.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


def pid(lang: str, oid: str, source: str, simple: str) -> str:
    return f"positive:{lang}:" + hashlib.sha256(f"{oid}\t{source}\t{simple}".encode()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", type=Path, required=True, help="score_nli output")
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--difficulty", type=Path)
    ap.add_argument("--contra", type=float, default=0.5)
    ap.add_argument("--dev-share", type=float, default=0.10)
    a = ap.parse_args()
    diff = {}
    if a.difficulty and a.difficulty.exists():
        for line in a.difficulty.open():
            r = json.loads(line)
            diff[r["canonical_original_id"]] = r.get("difficulty")
    kept, dropped, why = [], 0, Counter()
    for line in a.input.open():
        r = json.loads(line)
        oid = r.get("canonical_original_id") or r["item_id"]
        nli = r.get("nli") or {}
        reason = None
        if not r.get("format_ok"):
            reason = "format"
        elif max(nli.get("fwd_contra", 1), nli.get("bwd_contra", 1)) >= a.contra:
            reason = "contradiction"
        if reason:
            dropped += 1; why[reason] += 1
            continue
        source = f'{r["generator"]}_{r["audience"]}'
        h = int(hashlib.sha256(oid.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
        kept.append({"canonical_original_id": oid, "positive_id": pid(r["language"], oid, source, r["simplification"]),
                     "positive_source": source, "model": r["model"], "audience": r["audience"],
                     "language": r["language"], "original": r["original"], "simple": r["simplification"],
                     "split": "dev" if h < a.dev_share else "train", "nli": nli,
                     "original_difficulty": diff.get(oid)})
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("w", encoding="utf-8") as f:
        for r in kept:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    report = {"kept": len(kept), "dropped": dropped, "dropped_by": dict(why),
              "by_source": dict(Counter(r["positive_source"] for r in kept)),
              "by_split": dict(Counter(r["split"] for r in kept)),
              "difficulty": dict(Counter(r["original_difficulty"] for r in kept))}
    a.output.with_suffix(".report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
