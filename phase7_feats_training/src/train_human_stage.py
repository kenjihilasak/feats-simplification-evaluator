"""Fine-tune an OVERALL scorer on SimpEval-ASSET human ratings."""

from __future__ import annotations

import argparse
import json
import random
import shutil
import subprocess
import time
from itertools import combinations
from pathlib import Path

import numpy as np

from contracts import atomic_json, read_jsonl, sha256
from human_stage_common import forward_scores, grouped_batches, kendall, load_human_model, predict


def train(args) -> None:
    import torch
    import torch.nn.functional as F

    random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)
    train_rows = list(read_jsonl(args.data_dir / "train.jsonl"))
    dev_rows = list(read_jsonl(args.data_dir / "dev.jsonl"))
    if args.smoke_originals:
        train_ids = sorted({row["original_id"] for row in train_rows})[:args.smoke_originals]
        train_rows = [row for row in train_rows if row["original_id"] in set(train_ids)]
    parts = list(load_human_model(args.source, args.model_config, args.cache_dir, trainable=True))
    cfg, max_length, tokenizer, backbone, head = parts
    device = torch.device("cuda")
    if cfg["mode"] == "full":
        backbone = backbone.to(device)
    head = head.to(device=device, dtype=torch.float32)
    parts[3], parts[4] = backbone, head
    parameters = [p for p in list(backbone.parameters()) + list(head.parameters()) if p.requires_grad]
    optimizer = torch.optim.AdamW(parameters, lr=args.learning_rate, weight_decay=0.01)
    checkpoint = args.output_dir / "checkpoint"
    args.output_dir.mkdir(parents=True, exist_ok=True)
    best, stale, history, seen, steps = -2.0, 0, [], 0, 0
    started = time.perf_counter(); torch.cuda.reset_peak_memory_stats()

    def save() -> None:
        if checkpoint.exists():
            shutil.rmtree(checkpoint)
        checkpoint.mkdir(parents=True)
        if cfg["mode"] == "qlora":
            backbone.save_pretrained(checkpoint / "adapter")
        else:
            backbone.save_pretrained(checkpoint / "backbone")
        torch.save(head.state_dict(), checkpoint / "head.pt")
        tokenizer.save_pretrained(checkpoint / "tokenizer")
        atomic_json(checkpoint / "model.json", {"model_config": cfg, "max_length": max_length,
                                                 "human_stage": True, "target_scale": "mean_rating_z_score"})

    optimizer.zero_grad(set_to_none=True)
    stop = False
    for epoch in range(1, args.max_epochs + 1):
        backbone.train(); head.train()
        epoch_loss = []
        for batch in grouped_batches(train_rows, 1, args.seed + epoch):
            # Shuffle systems so microbatch pairs vary by epoch. Keeping all 24
            # candidates' graphs alive exceeds 40 GiB for some decoder models.
            original_seed = sum(map(ord, batch[0]["original_id"]))
            random.Random(args.seed + epoch + original_seed).shuffle(batch)
            for start in range(0, len(batch), args.candidate_batch_size):
                chunk = batch[start:start + args.candidate_batch_size]
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    scores = forward_scores(parts, chunk)
                    targets = torch.tensor([float(row["target_score"]) for row in chunk], device=device)
                    mse = F.mse_loss(scores, targets)
                    ranks = []
                    for a, b in combinations(range(len(chunk)), 2):
                        if targets[a] != targets[b]:
                            hi, lo = (a, b) if targets[a] > targets[b] else (b, a)
                            ranks.append(F.relu(args.margin - (scores[hi] - scores[lo])))
                    ranking = torch.stack(ranks).mean() if ranks else scores.sum() * 0
                    loss = (mse + args.ranking_weight * ranking) / args.gradient_accumulation_steps
                loss.backward(); epoch_loss.append(float(loss.detach()) * args.gradient_accumulation_steps)
                seen += len(chunk); steps += 1
                if steps % args.gradient_accumulation_steps == 0:
                    torch.nn.utils.clip_grad_norm_(parameters, 1.0)
                    optimizer.step(); optimizer.zero_grad(set_to_none=True)
        if steps % args.gradient_accumulation_steps:
            torch.nn.utils.clip_grad_norm_(parameters, 1.0)
            optimizer.step(); optimizer.zero_grad(set_to_none=True)
        tau = kendall(dev_rows, predict(parts, dev_rows, args.candidate_batch_size))
        history.append({"epoch": epoch, "dev_kendall_tau": tau, "train_loss": float(np.mean(epoch_loss))})
        if tau > best:
            best, stale = tau, 0
            save()
        else:
            stale += 1
            if stale >= args.patience:
                stop = True
        if stop:
            break
    elapsed = time.perf_counter() - started
    git_commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parents[2],
                                check=True, text=True, stdout=subprocess.PIPE).stdout.strip()
    payload = {"schema": "feats-human-stage-training-v1", "status": "complete", "model": cfg["key"],
               "source": args.source, "seed": args.seed, "learning_rate": args.learning_rate,
               "target_scale": "mean_rating_z_score", "train_rows": len(train_rows), "dev_rows": len(dev_rows),
               "best_dev_kendall_tau": best, "history": history, "elapsed_seconds": elapsed,
               "seconds_per_1000_rows": elapsed / max(seen, 1) * 1000,
               "projected_20_epoch_gpu_hours": elapsed / max(len(history), 1) * 20 / 3600,
               "peak_gpu_memory_gb": torch.cuda.max_memory_allocated() / 1024 ** 3,
               "data_sha256": {name: sha256(args.data_dir / name) for name in ("train.jsonl", "dev.jsonl")},
               "git_commit": git_commit, "config": cfg}
    atomic_json(args.output_dir / "run.json", payload)
    print(json.dumps(payload, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="synthetic checkpoint directory, or 'base'")
    parser.add_argument("--model-config", required=True, type=Path)
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--cache-dir", required=True, type=Path)
    parser.add_argument("--learning-rate", required=True, type=float)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--max-epochs", type=int, default=20)
    parser.add_argument("--patience", type=int, default=3)
    parser.add_argument("--candidate-batch-size", type=int, default=8)
    parser.add_argument("--gradient-accumulation-steps", type=int, default=4)
    parser.add_argument("--margin", type=float, default=0.1)
    parser.add_argument("--ranking-weight", type=float, default=1.0)
    parser.add_argument("--smoke-originals", type=int, default=0)
    train(parser.parse_args())


if __name__ == "__main__":
    main()
