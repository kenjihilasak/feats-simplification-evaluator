"""Compare scorers on the annotators' rankings (per axis): FEATS 07 models vs SIMPLE, REFeREE, LENS-SALSA.

Subcommands:
  inputs   write one phase-5 input row per (case, version) text
  feats    score every version with a FEATS human-stage checkpoint, both with the case's axis and OVERALL
  report   pairwise agreement per axis and Kendall tau = 2*agreement - 1, bootstrap CI by case
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from contracts import atomic_json, read_jsonl, write_jsonl
from evaluate_pipeline import load_s1


def cases(args):
    return load_s1([(args.items, args.keys)], args.export)


def cmd_inputs(args):
    rows = [{"evaluation_id": f"{c['case_id']}|{v}", "language": "xx", "original": c["original"], "simple": t}
            for c in cases(args) for v, t in sorted(c["versions"].items())]
    write_jsonl(args.output, rows)
    print(len(rows))


def cmd_feats(args):
    from human_stage_common import load_human_model, predict
    import torch
    parts = list(load_human_model(str(args.checkpoint), args.model_config, args.cache_dir, trainable=False))
    if parts[0]["mode"] == "full":
        parts[3] = parts[3].to("cuda")
    parts[4] = parts[4].to(device="cuda", dtype=torch.float32)
    out = []
    cs = cases(args)
    for axis_mode in ("axis", "overall"):
        rows = [{"evaluation_id": f"{c['case_id']}|{v}", "original": c["original"], "candidate": t,
                 "axis": c["axis"] if axis_mode == "axis" else "OVERALL"}
                for c in cs for v, t in sorted(c["versions"].items())]
        preds = predict(parts, rows, args.batch_size)
        out.extend({"evaluation_id": r["evaluation_id"], "mode": axis_mode, "score": p} for r, p in zip(rows, preds))
    write_jsonl(args.output, out)


def agreement(cs, scores):
    """Per case: (wins, comparisons) over version pairs the annotator did not tie."""
    res = []
    for c in cs:
        vs = sorted(c["versions"])
        w = n = 0
        for a, b in combinations(vs, 2):
            hd = c["human_scores"][a] - c["human_scores"][b]
            if not hd:
                continue
            md = scores[f"{c['case_id']}|{a}"] - scores[f"{c['case_id']}|{b}"]
            w += 0.5 if md == 0 else float((md > 0) == (hd > 0)); n += 1
        if n:
            res.append((c["axis"], w, n))
    return res


def summarize(res, reps, seed):
    rng = np.random.default_rng(seed)
    w = np.array([r[1] for r in res]); n = np.array([r[2] for r in res])
    acc = w.sum() / n.sum()
    boots = []
    for _ in range(reps):
        i = rng.integers(0, len(res), len(res))
        boots.append(w[i].sum() / n[i].sum())
    lo, hi = np.quantile(boots, [0.025, 0.975])
    return {"cases": len(res), "pairs": int(n.sum()), "agreement": float(acc),
            "tau": float(2 * acc - 1), "tau_ci95": [float(2 * lo - 1), float(2 * hi - 1)]}


def cmd_report(args):
    cs = cases(args)
    if args.language:
        cs = [c for c in cs if c["case_id"].split("-")[0] == args.language.upper()]
    if args.case_list:
        keep = set(args.case_list.read_text().split())
        cs = [c for c in cs if c["case_id"] in keep]
    scorers = {}
    for spec in args.scorer:
        name, path, field = spec.split("=", 2) if spec.count("=") == 2 else (*spec.split("=", 1), None)
        rows = list(read_jsonl(Path(path)))
        if field and field.startswith("mode:"):
            scorers[name] = {r["evaluation_id"]: float(r["score"]) for r in rows if r["mode"] == field[5:]}
        else:
            scorers[name] = {r["evaluation_id"]: float(r[field]) for r in rows if field in r}
    report = {"cases": len(cs), "scorers": {}}
    for name, sc in scorers.items():
        res = agreement(cs, sc)
        by = defaultdict(list)
        for r in res:
            by[r[0]].append(r)
        report["scorers"][name] = {"ALL": summarize(res, args.reps, args.seed),
                                   **{ax: summarize(v, args.reps, args.seed) for ax, v in sorted(by.items())}}
    atomic_json(args.output, report)
    axes = ["ALL"] + sorted({a for s in report["scorers"].values() for a in s if a != "ALL"})
    print("scorer".ljust(22) + "".join(a.rjust(9) for a in axes))
    for name, s in report["scorers"].items():
        print(name.ljust(22) + "".join(f"{s[a]['tau']:9.2f}" if a in s else " " * 9 for a in axes))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("inputs", "feats", "report"):
        s = sub.add_parser(name)
        s.add_argument("--items", type=Path, required=True)
        s.add_argument("--keys", type=Path, required=True)
        s.add_argument("--export", type=Path, required=True)
        s.add_argument("--output", type=Path, required=True)
        if name == "feats":
            s.add_argument("--checkpoint", type=Path, required=True)
            s.add_argument("--model-config", type=Path, required=True)
            s.add_argument("--cache-dir", type=Path, required=True)
            s.add_argument("--batch-size", type=int, default=8)
        if name == "report":
            s.add_argument("--scorer", action="append", required=True, help="name=path=field or name=path=mode:axis")
            s.add_argument("--reps", type=int, default=2000)
            s.add_argument("--language", default="", help="keep only cases of this language (case_id prefix, e.g. EN)")
            s.add_argument("--case-list", type=Path, default=None, help="file with case_ids to keep")
            s.add_argument("--seed", type=int, default=17)
    a = p.parse_args()
    {"inputs": cmd_inputs, "feats": cmd_feats, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
