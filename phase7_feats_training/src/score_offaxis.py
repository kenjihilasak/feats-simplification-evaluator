"""Score (1) a fixed sample of synthetic dev groups and (2) the per-axis human file, on all 9 axes."""
import argparse, json, random
from collections import defaultdict
from pathlib import Path
from contracts import AXES, read_jsonl, write_jsonl
from evaluate_human_stage import axis_scores
from human_stage_common import load_human_model

p = argparse.ArgumentParser()
for n in ("dev", "input", "checkpoint", "model-config", "cache-dir", "output-dir"):
    p.add_argument("--" + n, type=Path, required=True)
p.add_argument("--batch-size", type=int, default=8)
a = p.parse_args()
g = defaultdict(list)
for r in read_jsonl(a.dev):
    g[r["group_id"]].append(r)
by = defaultdict(list)
for gid, m in sorted(g.items()):
    if len({x["target_score"] for x in m}) > 1:
        by[m[0]["axis"]].append(gid)
rows = []
for axis in AXES:
    ids = by[axis][:]; random.Random(17).shuffle(ids)
    for gid in ids[:100]:
        m = g[gid]; top = max(x["target_score"] for x in m); low = min(x["target_score"] for x in m)
        for kind, t in (("clean", top), ("worst", low)):
            x = next(y for y in m if y["target_score"] == t)
            rows.append({"group_id": gid, "degraded_axis": axis, "kind": kind, "original": x["original"], "candidate": x["candidate"]})
parts = list(load_human_model(str(a.checkpoint), a.model_config, a.cache_dir, trainable=False))
parts[3] = parts[3].to("cuda"); parts[4] = parts[4].to("cuda")
write_jsonl(a.output_dir / "dev_scored.jsonl", axis_scores(parts, rows, a.batch_size))
u = {}
for r in read_jsonl(a.input):
    u.setdefault((r["original"], r["candidate"]), {"original": r["original"], "candidate": r["candidate"]})
write_jsonl(a.output_dir / "human_scored.jsonl", axis_scores(parts, list(u.values()), a.batch_size))
