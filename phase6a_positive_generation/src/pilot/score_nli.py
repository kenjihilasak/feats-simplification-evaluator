"""Bidirectional multilingual NLI (mDeBERTa-XNLI) between original and simplification.

fwd = P(entail | premise=original, hypothesis=simplification): nothing false/added.
bwd = P(entail | premise=simplification, hypothesis=original): information kept.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

MODEL = "/scratch/pjbd103/feats-simplification-evaluator/cache/huggingface/hub/models--MoritzLaurer--mDeBERTa-v3-base-xnli-multilingual-nli-2mil7/snapshots/b5113eb38ab63efdd7f280f8c144ea8b13f978ce"  # MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--batch-size", type=int, default=32)
    a = ap.parse_args()
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL).to(dev).eval()
    lab = {v.lower(): k for k, v in model.config.id2label.items()}
    rows = [json.loads(l) for l in a.input.open()]
    todo = [r for r in rows if r["simplification"]]

    def entail(prem, hyp):
        out = []
        for i in range(0, len(prem), a.batch_size):
            enc = tok(prem[i:i + a.batch_size], hyp[i:i + a.batch_size], truncation=True, max_length=512,
                      padding=True, return_tensors="pt").to(dev)
            with torch.no_grad():
                p = model(**enc).logits.softmax(-1)
            out += [{"entailment": float(x[lab["entailment"]]), "contradiction": float(x[lab["contradiction"]])} for x in p]
        return out

    o = [r["original"] for r in todo]; s = [r["simplification"] for r in todo]
    fwd, bwd = entail(o, s), entail(s, o)
    for r, f, b in zip(todo, fwd, bwd):
        r["nli"] = {"fwd_entail": round(f["entailment"], 4), "fwd_contra": round(f["contradiction"], 4),
                    "bwd_entail": round(b["entailment"], 4), "bwd_contra": round(b["contradiction"], 4)}
    with a.output.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("scored", len(todo), "on", dev)


if __name__ == "__main__":
    main()
