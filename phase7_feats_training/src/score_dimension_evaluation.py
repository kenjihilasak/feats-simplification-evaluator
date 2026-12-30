"""Score the per-axis human evaluation file with one checkpoint (all 9 axes)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from contracts import read_jsonl, write_jsonl
from evaluate_human_stage import axis_scores
from human_stage_common import OVERALL, load_human_model, predict

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("input", "checkpoint", "model-config", "cache-dir", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--batch-size", type=int, default=8)
    a = p.parse_args()
    parts = list(load_human_model(str(a.checkpoint), a.model_config, a.cache_dir, trainable=False))
    parts[3] = parts[3].to("cuda"); parts[4] = parts[4].to("cuda")
    rows = list(read_jsonl(a.input))
    unique = {}
    for r in rows:
        unique.setdefault((r["original"], r["candidate"]), {"original": r["original"], "candidate": r["candidate"]})
    items = list(unique.values())
    scored = axis_scores(parts, items, a.batch_size)
    if json.loads((a.checkpoint / "model.json").read_text()).get("human_stage"):
        for r, v in zip(scored, predict(parts, [{**r, "axis": OVERALL} for r in items], a.batch_size)):
            r["overall"] = v
    write_jsonl(a.output, scored)
    print(len(scored))
