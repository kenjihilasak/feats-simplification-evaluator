"""Experiment B: human tuning on one 4-1-1 fold of SimpEval-ASSET + Simplicity-DA + Human-Likert.

OVERALL learns the SimpEval-ASSET z-score; MEANING learns meaning/adequacy and FLUENCY learns fluency
(Simplicity-DA, Human-Likert, rating/100). The simplicity rating is a SIMPLICITY pseudo-axis: with
--simplicity-weight 0 it is only evaluated (option 1); with w > 0 the mean of the 7 strategy axes is
trained with a pairwise ranking loss against it, weight w (option 3). The epoch is chosen on the fold's
dev; the chosen epoch's test predictions and metrics are written. In fixed-epoch mode, all rows
in train.jsonl are used and the final checkpoint is saved.

Rows of the optional dataset "annotators" (build_annotator_folds.py) hold the annotators' rankings: one batch
per case, ranking loss only (no MSE), on the case's axis; --annotators-overall ranks OVERALL with them too.
"""

from __future__ import annotations

import argparse
import json
import random
import time
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from contracts import AXES, atomic_json, read_jsonl, write_jsonl
from human_stage_common import forward_scores, grouped_batches, load_human_model

STRATEGIES = AXES[:7]
SIMP = "SIMPLICITY"
EVAL_AXES = ("OVERALL",) + AXES
ANN = "annotators"


def scores_for(parts, rows):
    """Scores for a chunk; SIMPLICITY rows get the mean of the 7 strategy axes."""
    import torch
    plain = [r for r in rows if r["axis"] != SIMP]
    simp = [r for r in rows if r["axis"] == SIMP]
    expanded = plain + [{**r, "axis": a} for r in simp for a in STRATEGIES]
    raw = forward_scores(parts, expanded)
    out, k = [], len(plain)
    it_plain = iter(raw[:k])
    simp_means = raw[k:].view(len(simp), len(STRATEGIES)).mean(1) if simp else raw[:0]
    it_simp = iter(simp_means)
    for r in rows:
        out.append(next(it_simp) if r["axis"] == SIMP else next(it_plain))
    return torch.stack(out)


def predict_all(parts, rows, batch_size):
    import torch
    parts[3].eval(); parts[4].eval()
    res = []
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        for s in range(0, len(rows), batch_size):
            res.extend(forward_scores(parts, rows[s:s + batch_size]).float().cpu().tolist())
    return res


def candidates(rows):
    """One record per (dataset, evaluation_id) with every aspect target."""
    c: dict[tuple, dict] = {}
    for r in rows:
        key = (r["dataset"], r["evaluation_id"])
        rec = c.setdefault(key, {k: r[k] for k in ("dataset", "evaluation_id", "original_id", "original",
                                                     "candidate", "system")} | {"targets": {}})
        rec["targets"][r["aspect"]] = r["target_score"]
    return list(c.values())


def score_candidates(parts, cands, axes, batch_size):
    rows = [{**c, "axis": a} for c in cands for a in axes]
    preds = predict_all(parts, rows, batch_size)
    for i, c in enumerate(cands):
        c["pred"] = dict(zip(axes, preds[i * len(axes):(i + 1) * len(axes)]))
        if all(a in c["pred"] for a in STRATEGIES):
            c["pred"]["STRATEGY_MEAN"] = float(np.mean([c["pred"][a] for a in STRATEGIES]))
    return cands


def corr(fn, xs, ys):
    v = fn(xs, ys).statistic
    return float(v) if np.isfinite(v) else float("nan")


def metrics(cands):
    from scipy.stats import kendalltau, pearsonr
    m = {}
    a = [c for c in cands if c["dataset"] == "simpeval_asset"]
    if a:
        m["simpeval_asset:OVERALL~overall:kendall"] = corr(kendalltau, [c["targets"]["overall"] for c in a],
                                                           [c["pred"]["OVERALL"] for c in a])
    pairs = [("MEANING", "meaning"), ("FLUENCY", "fluency"), ("OVERALL", "meaning"), ("OVERALL", "fluency"),
             ("OVERALL", "simplicity"), ("STRATEGY_MEAN", "simplicity")]
    for ds in ("simplicity_da", "human_likert"):
        d = [c for c in cands if c["dataset"] == ds]
        for axis, aspect in pairs:
            dd = [c for c in d if axis in c["pred"] and aspect in c["targets"]]
            if len(dd) > 2:
                m[f"{ds}:{axis}~{aspect}:pearson"] = corr(pearsonr, [c["targets"][aspect] for c in dd],
                                                          [c["pred"][axis] for c in dd])
    return m


def annotator_metrics(parts, rows, batch_size):
    """tau = 2 * pairwise agreement - 1 with the annotators' rankings, by the case's axis score and by OVERALL."""
    cases = defaultdict(list)
    for mode in ("axis", "overall"):
        for r, s in zip(rows, predict_all(parts, [{**r, "axis": r["axis"] if mode == "axis" else "OVERALL"} for r in rows],
                                          batch_size)):
            cases[(mode, r["original_id"], r["axis"])].append((r["target_score"], s))
    wins, n = defaultdict(float), defaultdict(int)
    for (mode, _, axis), vs in cases.items():
        for (ta, sa), (tb, sb) in combinations(vs, 2):
            if ta == tb:
                continue
            w = 0.5 if sa == sb else float((sa > sb) == (ta > tb))
            for key in (f"{ANN}:{mode}:tau", f"{ANN}:{mode}:{axis}:tau"):
                wins[key] += w; n[key] += 1
    return {k: 2 * wins[k] / n[k] - 1 for k in sorted(n)}


SELECT = ("simpeval_asset:OVERALL~overall:kendall", "simplicity_da:MEANING~meaning:pearson",
          "simplicity_da:FLUENCY~fluency:pearson", "human_likert:MEANING~meaning:pearson",
          "human_likert:FLUENCY~fluency:pearson")


def train(args) -> None:
    import torch
    import torch.nn.functional as F

    random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)
    train_rows = list(read_jsonl(args.fold_dir / "train.jsonl"))
    if args.simplicity_weight == 0:
        train_rows = [r for r in train_rows if r["axis"] != SIMP]
    if args.annotators_overall:
        train_rows += [{**r, "axis": "OVERALL"} for r in train_rows if r["dataset"] == ANN]
    if not args.fixed_epochs:
        dev_rows, test_rows = (list(read_jsonl(args.fold_dir / f"{n}.jsonl")) for n in ("dev", "test"))
        dev_c, test_c = (candidates([r for r in rs if r["dataset"] != ANN]) for rs in (dev_rows, test_rows))
        dev_a, test_a = ([r for r in rs if r["dataset"] == ANN] for rs in (dev_rows, test_rows))
    if args.smoke_originals:
        keep = {o for ds in {r["dataset"] for r in train_rows}
                for o in sorted({r["original_id"] for r in train_rows if r["dataset"] == ds})[:args.smoke_originals]}
        train_rows = [r for r in train_rows if r["original_id"] in keep]
        dev_c, test_c = dev_c[:60], test_c[:60]
    parts = list(load_human_model(args.source, args.model_config, args.cache_dir, trainable=True))
    cfg, _, _, backbone, head = parts
    device = torch.device("cuda")
    if cfg["mode"] == "full":
        backbone = backbone.to(device)
    head = head.to(device=device, dtype=torch.float32)
    parts[3], parts[4] = backbone, head
    params = [p for p in list(backbone.parameters()) + list(head.parameters()) if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=args.learning_rate, weight_decay=0.01)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    best, history, steps, best_test = -9.0, [], 0, None
    started = time.perf_counter()
    dev_axes = ("OVERALL", "MEANING", "FLUENCY")
    opt.zero_grad(set_to_none=True)
    for epoch in range(1, args.max_epochs + 1):
        backbone.train(); head.train()
        losses = []
        for batch in grouped_batches(train_rows, 1, args.seed + epoch):
            random.Random(args.seed + epoch + sum(map(ord, batch[0]["original_id"]))).shuffle(batch)
            batch.sort(key=lambda r: r["axis"])
            chunks, s = [], 0
            while s < len(batch):
                # A SIMPLICITY row expands to 7 forward rows, so those chunks are smaller.
                size = args.simplicity_chunk if batch[s]["axis"] == SIMP else args.candidate_batch_size
                group = [r for r in batch[s:s + size] if (r["axis"] == SIMP) == (batch[s]["axis"] == SIMP)]
                chunks.append(group); s += len(group)
            for chunk in chunks:
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    sc = scores_for(parts, chunk)
                    tg = torch.tensor([float(r["target_score"]) for r in chunk], device=device)
                    plain = torch.tensor([r["axis"] != SIMP and r["dataset"] != ANN for r in chunk], device=device)
                    mse = F.mse_loss(sc[plain].float(), tg[plain]) if plain.any() else sc.sum() * 0
                    rk = {False: [], True: []}
                    for i, j in combinations(range(len(chunk)), 2):
                        if chunk[i]["axis"] != chunk[j]["axis"] or tg[i] == tg[j]:
                            continue
                        hi, lo = (i, j) if tg[i] > tg[j] else (j, i)
                        rk[chunk[i]["axis"] == SIMP].append(F.relu(args.margin - (sc[hi] - sc[lo])))
                    rank = torch.stack(rk[False]).mean() if rk[False] else sc.sum() * 0
                    srank = torch.stack(rk[True]).mean() if rk[True] else sc.sum() * 0
                    loss = (mse + args.ranking_weight * rank + args.simplicity_weight * srank) / args.gradient_accumulation_steps
                loss.backward(); losses.append(float(loss.detach()) * args.gradient_accumulation_steps)
                steps += 1
                if steps % args.gradient_accumulation_steps == 0:
                    torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); opt.zero_grad(set_to_none=True)
        if steps % args.gradient_accumulation_steps:
            torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); opt.zero_grad(set_to_none=True)
        if args.fixed_epochs:
            history.append({"epoch": epoch, "train_loss": float(np.mean(losses))})
            print(json.dumps(history[-1]), flush=True)
            continue
        dm = metrics(score_candidates(parts, dev_c, dev_axes, args.candidate_batch_size))
        if dev_a:
            dm.update(annotator_metrics(parts, dev_a, args.candidate_batch_size))
        select = SELECT + ((f"{ANN}:axis:tau", f"{ANN}:overall:tau") if dev_a else ())
        sel = float(np.nanmean([dm.get(k, np.nan) for k in select]))
        history.append({"epoch": epoch, "train_loss": float(np.mean(losses)), "dev_select": sel, "dev": dm})
        print(json.dumps(history[-1]), flush=True)
        if sel > best:
            best = sel
            tc = score_candidates(parts, test_c, EVAL_AXES, args.candidate_batch_size)
            tm = metrics(tc) | (annotator_metrics(parts, test_a, args.candidate_batch_size) if test_a else {})
            best_test = {"epoch": epoch, "metrics": tm,
                         "predictions": [{k: c[k] for k in ("dataset", "evaluation_id", "original_id", "system",
                                                             "targets", "pred")} for c in tc]}
    if args.fixed_epochs:
        checkpoint = args.output_dir / "checkpoint"
        checkpoint.mkdir(exist_ok=True)
        backbone.save_pretrained(checkpoint / ("adapter" if cfg["mode"] == "qlora" else "backbone"))
        head_state = {name: tensor.detach().cpu() for name, tensor in head.state_dict().items()}
        torch.save(head_state, checkpoint / "head.pt")
        parts[2].save_pretrained(checkpoint / "tokenizer")
        atomic_json(checkpoint / "model.json", {
            "model_config": cfg, "max_length": parts[1], "human_stage": True,
            "target_scale": "mean_rating_z_score",
        })
        atomic_json(args.output_dir / "run.json", {
            "status": "complete", "source": args.source, "epochs": args.max_epochs,
            "learning_rate": args.learning_rate, "simplicity_weight": args.simplicity_weight,
            "train_rows": len(train_rows), "annotators_overall": args.annotators_overall, "history": history,
        })
        return
    write_jsonl(args.output_dir / "test_predictions.jsonl", best_test["predictions"])
    payload = {"schema": "feats-human-cv-v1", "status": "complete", "model": cfg["key"], "variant": cfg["variant"],
               "source": args.source, "fold_dir": str(args.fold_dir), "seed": args.seed,
               "learning_rate": args.learning_rate, "simplicity_weight": args.simplicity_weight,
               "ranking_weight": args.ranking_weight, "max_epochs": args.max_epochs, "train_rows": len(train_rows),
               "annotators_overall": args.annotators_overall, "best_epoch": best_test["epoch"], "best_dev_select": best, "test_metrics": best_test["metrics"],
               "history": history, "elapsed_seconds": time.perf_counter() - started,
               "peak_gpu_memory_gb": torch.cuda.max_memory_allocated() / 1024 ** 3}
    atomic_json(args.output_dir / "run.json", payload)
    print(json.dumps({k: payload[k] for k in ("best_epoch", "best_dev_select", "test_metrics")}, indent=2))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", required=True)
    p.add_argument("--model-config", required=True, type=Path)
    p.add_argument("--fold-dir", required=True, type=Path)
    p.add_argument("--output-dir", required=True, type=Path)
    p.add_argument("--cache-dir", required=True, type=Path)
    p.add_argument("--learning-rate", required=True, type=float)
    p.add_argument("--simplicity-weight", type=float, default=0.0)
    p.add_argument("--seed", type=int, default=17)
    p.add_argument("--max-epochs", type=int, default=8)
    p.add_argument("--candidate-batch-size", type=int, default=8)
    p.add_argument("--gradient-accumulation-steps", type=int, default=4)
    p.add_argument("--simplicity-chunk", type=int, default=3)
    p.add_argument("--margin", type=float, default=0.1)
    p.add_argument("--ranking-weight", type=float, default=1.0)
    p.add_argument("--smoke-originals", type=int, default=0)
    p.add_argument("--fixed-epochs", action="store_true")
    p.add_argument("--annotators-overall", action="store_true")
    args = p.parse_args()
    if args.fixed_epochs and (args.smoke_originals or args.max_epochs < 1):
        p.error("--fixed-epochs requires at least one epoch and cannot be combined with --smoke-originals")
    train(args)


if __name__ == "__main__":
    main()
