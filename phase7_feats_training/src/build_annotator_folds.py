"""Add the tuning half of the annotators' rankings to the 6 human-CV folds, as dataset "annotators".

Same fold files as Experiment B plus one row per version (target = higher is better, only its order matters).
Cases are assigned to folds by partition group, so near-duplicate originals stay together.
"""
import argparse
import random
from collections import Counter, defaultdict
from pathlib import Path

from contracts import atomic_json, read_jsonl, write_jsonl
from evaluate_pipeline import load_s1

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--folds", type=Path, required=True)
p.add_argument("--eval-format", type=Path, required=True)
p.add_argument("--partition", type=Path, required=True)
p.add_argument("--output-dir", type=Path, required=True)
p.add_argument("--seed", type=int, default=17)
a = p.parse_args()
part = {r["case_id"]: r for r in read_jsonl(a.partition)}
cases = load_s1([(a.eval_format / "items.jsonl", a.eval_format / "keys.json")], a.eval_format / "export.jsonl")
usable = [c for c in cases if part[c["case_id"]]["usable"]]
tune = [c for c in usable if part[c["case_id"]]["half"] == "tune"]
test = [c for c in usable if part[c["case_id"]]["half"] == "test"]
assert not {part[c["case_id"]]["group"] for c in tune} & {part[c["case_id"]]["group"] for c in test}
groups = defaultdict(list)
for c in tune:
    groups[part[c["case_id"]]["group"]].append(c)
order = sorted(groups); random.Random(a.seed).shuffle(order)
order.sort(key=lambda g: (groups[g][0]["case_id"][:2], groups[g][0]["axis"]))  # spread language x axis over folds
fold = {g: i % 6 for i, g in enumerate(order)}


def rows(cs):
    return [{"dataset": "annotators", "aspect": "ranking", "axis": c["axis"], "original_id": f"annotators:{c['case_id']}",
             "original": c["original"], "candidate": t, "system": v, "evaluation_id": f"{c['case_id']}|{v}",
             "target_score": float(c["human_scores"][v])} for c in cs for v, t in sorted(c["versions"].items())]


counts = {}
for k in range(6):
    split = defaultdict(list)
    for g, cs in groups.items():
        split["test" if fold[g] == k else "dev" if fold[g] == (k + 1) % 6 else "train"].extend(cs)
    for name in ("train", "dev", "test"):
        write_jsonl(a.output_dir / f"fold_{k}/{name}.jsonl", list(read_jsonl(a.folds / f"fold_{k}/{name}.jsonl")) + rows(split[name]))
        counts[f"{k}/{name}"] = len(split[name])
allrows = [r for n in ("train", "dev", "test") for r in read_jsonl(a.folds / f"fold_0/{n}.jsonl")]
assert len(allrows) == 5031
write_jsonl(a.output_dir / "final/train.jsonl", allrows + rows(tune))
(a.output_dir / "test_cases.txt").write_text("\n".join(sorted(c["case_id"] for c in test)) + "\n")
atomic_json(a.output_dir / "manifest.json", {"tune": len(tune), "test": len(test), "cases": counts,
            "tune_axes": Counter(c["axis"] for c in tune), "test_axes": Counter(c["axis"] for c in test)})
print(len(tune), len(test), counts)
