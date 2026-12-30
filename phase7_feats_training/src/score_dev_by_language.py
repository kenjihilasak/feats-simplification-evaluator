"""Score the best checkpoint on a per-(language, axis) dev sample and report grouped Kendall tau."""
import argparse, json, random, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from contracts import read_jsonl, atomic_json
from train_pipeline_model import load_checkpoint, score_rows, validation_metrics

ap = argparse.ArgumentParser()
ap.add_argument("--checkpoint", type=Path, required=True); ap.add_argument("--dev", type=Path, required=True)
ap.add_argument("--cache-dir", type=Path, required=True); ap.add_argument("--output", type=Path, required=True)
ap.add_argument("--groups", type=int, default=150); ap.add_argument("--seed", type=int, default=17)
a = ap.parse_args()
groups = defaultdict(list)
for r in read_jsonl(a.dev):
    groups[r["group_id"]].append(r)
by = defaultdict(list)
for gid, rows in groups.items():
    by[(rows[0]["language"], rows[0]["axis"])].append(gid)
rng = random.Random(a.seed)
parts = load_checkpoint(a.checkpoint, a.cache_dir)
out = {}
for lang in sorted({l for l, _ in by}):
    rows = []
    for (l, axis), ids in sorted(by.items()):
        if l == lang:
            ids = sorted(ids); rng.shuffle(ids)
            rows += [r for g in ids[:a.groups] for r in groups[g]]
    m = validation_metrics(rows, score_rows(parts, rows))
    out[lang] = {"kendall_tau": m["kendall_tau"], "groups": m["groups"],
                 "per_axis": {k: {"kendall_tau": v["kendall_tau"], "groups": v["groups"]} for k, v in m["per_axis"].items()}}
    print(lang, round(m["kendall_tau"], 3), flush=True)
atomic_json(a.output, out)
