"""Uniform random sample of N OpenWebText documents from the local parquet shards (raw/openwebtext)."""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import pyarrow.parquet as pq


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards", type=Path, default=Path("raw/openwebtext/plain_text"))
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--n", type=int, default=100_000)
    ap.add_argument("--seed", type=int, default=20261127)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    files = sorted(a.shards.glob("*.parquet"))
    sizes = [pq.ParquetFile(f).metadata.num_rows for f in files]
    total = sum(sizes)
    picks = sorted(rng.sample(range(total), a.n))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    k = 0; offset = 0
    with a.output.open("w", encoding="utf-8") as out:
        for f, n in zip(files, sizes):
            local = [p - offset for p in picks if offset <= p < offset + n]
            if local:
                texts = pq.read_table(f, columns=["text"]).column("text")
                for i in local:
                    out.write(json.dumps({"doc_id": k, "url": f"openwebtext:{f.stem}:{i}",
                                          "text": texts[i].as_py()}, ensure_ascii=False) + "\n")
                    k += 1
            offset += n
    print(json.dumps({"documents_in_corpus": total, "sampled": k}))


if __name__ == "__main__":
    main()
