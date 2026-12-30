"""Uniform random sample of N documents from a whole web dump (url<TAB>text per line, .ol.xz), one pass.

Reservoir sampling (Algorithm R) so the sample is spread over the entire file, not just its head.
"""
from __future__ import annotations

import argparse
import json
import lzma
import random
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--n", type=int, default=100_000)
    ap.add_argument("--seed", type=int, default=20261127)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    res: list[str] = []
    total = 0
    truncated = False
    with lzma.open(a.input, "rt", encoding="utf-8", errors="replace") as f:
        try:
            for i, line in enumerate(f):
                total += 1
                if i < a.n:
                    res.append(line)
                else:
                    j = rng.randrange(i + 1)
                    if j < a.n:
                        res[j] = line
        except EOFError:  # truncated .xz (e.g. an incomplete copy): keep what was readable
            truncated = True
            if res:
                res.pop() if len(res) < a.n else None  # last line may be cut
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("w", encoding="utf-8") as out:
        for k, line in enumerate(res):
            url, _, text = line.rstrip("\n").partition("\t")
            out.write(json.dumps({"doc_id": k, "url": url, "text": text}, ensure_ascii=False) + "\n")
    print(json.dumps({"input": str(a.input), "documents_in_file": total, "sampled": len(res), "truncated_input": truncated}))


if __name__ == "__main__":
    main()
