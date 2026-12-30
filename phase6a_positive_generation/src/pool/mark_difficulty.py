"""Mark originals that are already easy, without dropping them (they feed the neutral pairs).

Same rule as training corpus v1: easy = the Phase 2a complexity classifier says "simple" with low
MC-dropout uncertainty (SMP < --smp-threshold) AND, for English, FKGL < --fkgl-threshold.
Other languages have no valid FKGL formula here, so only the classifier decides.

Adds to each row: `difficulty` ("easy" | "difficult") and `complexity` (classifier diagnostics).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path("/scratch/pjbd103/feats-simplification-evaluator")
CONFIG = ROOT / "phase2a_cleaning/configs/complexity_smp01_labse062_095_full_flat_v2.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_pool import fkgl  # noqa: E402


def classifier_rows(texts: list[str], cache: Path, device_name: str, seed: int):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    sys.path.insert(0, str(ROOT / "phase2a_cleaning/src"))
    from complexity import score_texts  # type: ignore
    settings = json.loads(CONFIG.read_text())["complexity"]
    device = torch.device(device_name)
    tok = AutoTokenizer.from_pretrained(settings["model_id"], revision=settings["revision"], cache_dir=cache)
    model = AutoModelForSequenceClassification.from_pretrained(
        settings["model_id"], revision=settings["revision"], cache_dir=cache).to(device)
    simple = int(settings["simple_label_id"])
    chunk = int(settings.get("chunk_size", 4096))
    for start in range(0, len(texts), chunk):
        s = score_texts(texts[start:start + chunk], tok, model, device, settings, seed + start * 100)
        for i in range(len(s["mc_label"])):
            yield {"label": "simple" if int(s["mc_label"][i]) == simple else "complex",
                   "prob_simple": round(float(s["mc_mean"][i, simple]), 4),
                   "smp": round(float(s["smp"][i]), 4)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", type=Path, required=True, help="pool_v*/<lang>.jsonl")
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--cache-dir", type=Path, default=ROOT / "cache/huggingface")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--smp-threshold", type=float, default=0.1)
    ap.add_argument("--fkgl-threshold", type=float, default=10.0)
    ap.add_argument("--seed", type=int, default=20261207)
    a = ap.parse_args()
    rows = [json.loads(line) for line in a.input.open()]
    counts = {"easy": 0, "difficult": 0}
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("w", encoding="utf-8") as out:
        for row, c in zip(rows, classifier_rows([r["original"] for r in rows], a.cache_dir, a.device, a.seed)):
            easy = c["label"] == "simple" and c["smp"] < a.smp_threshold
            if row.get("language") == "en":
                grade = row.get("fkgl", fkgl(row["original"]))
                row["fkgl"] = grade
                easy = easy and grade < a.fkgl_threshold
            row["complexity"] = c
            row["difficulty"] = "easy" if easy else "difficult"
            counts[row["difficulty"]] += 1
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    report = {"input": str(a.input), "rows": len(rows), "counts": counts,
              "rule": {"smp_threshold": a.smp_threshold, "fkgl_threshold": a.fkgl_threshold}}
    a.output.with_suffix(".difficulty.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
