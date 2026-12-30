"""Off-axis experiment: train_pipeline_model.py plus an optional off-axis invariance loss.

With --off-axis-weight 0 the training is that of train_pipeline_model.py. With a positive weight, each group
also asks that a candidate degraded on axis X keep the score its clean version has on one other axis Y.
Pairs of axes that overlap by definition are never used.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import subprocess
import time
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from contracts import AXES, atomic_json, read_jsonl, sha256

OVERLAPPING = {frozenset(p) for p in (("OMIT", "MEANING"), ("OMIT", "COMP"), ("OMIT", "EXPL"), ("EXPL", "MEANING"),
                                      ("MOD", "SYNT"), ("COMP", "SYNT"), ("ILLOC", "SYNT"), ("SYN", "COMP"))}


def off_axis_choices(axis: str) -> list[str]:
    return [other for other in AXES if other != axis and frozenset((axis, other)) not in OVERLAPPING]


def off_axis_pairs(batch: list[dict], rng: random.Random) -> list[dict]:
    """[clean, degraded] rows per group, re-labelled with one random other axis."""
    rows = []
    for members in group_rows(batch).values():
        top, low = max(m["target_score"] for m in members), min(m["target_score"] for m in members)
        if top == low:
            continue
        clean = next(m for m in members if m["target_score"] == top)
        worse = rng.choice([m for m in members if m["target_score"] < top])
        axis = rng.choice(off_axis_choices(clean["axis"]))
        rows += [{**clean, "axis": axis}, {**worse, "axis": axis}]
    return rows


def group_rows(rows: list[dict]) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        groups[row["group_id"]].append(row)
    return groups


def smoke_selection(rows: list[dict], limit: int, seed: int) -> tuple[list[dict], list[dict]]:
    """Reserve validation groups per axis, then choose up to limit complete training groups."""
    groups = group_rows(rows)
    by_axis: dict[str, list[str]] = defaultdict(list)
    for gid, members in groups.items():
        by_axis[members[0]["axis"]].append(gid)
    rng = random.Random(seed)
    reserved: set[str] = set()
    for axis, ids in sorted(by_axis.items()):
        ids.sort(); rng.shuffle(ids)
        reserve = min(max(1, round(len(ids) * 0.1)), 50)
        reserved.update(ids[:reserve])
    available = sorted(set(groups) - reserved)
    rng.shuffle(available)
    chosen, count = [], 0
    for gid in available:
        members = groups[gid]
        if count + len(members) <= limit:
            chosen.extend(members); count += len(members)
    dev = [row for gid in sorted(reserved) for row in groups[gid]]
    return chosen, dev


def cap_groups_per_axis(rows: list[dict], limit: int, seed: int) -> list[dict]:
    """Keep whole groups, at most ``limit`` rows per axis (seeded); limit <= 0 keeps all."""
    if limit <= 0:
        return rows
    groups = group_rows(rows)
    by_axis: dict[str, list[str]] = defaultdict(list)
    for gid, members in groups.items():
        by_axis[members[0]["axis"]].append(gid)
    rng, kept = random.Random(seed), []
    for axis in sorted(by_axis):
        ids = sorted(by_axis[axis]); rng.shuffle(ids); count = 0
        for gid in ids:
            if count + len(groups[gid]) > limit:
                continue
            kept.extend(groups[gid]); count += len(groups[gid])
    return kept


def batches(rows: list[dict], groups_per_batch: int, seed: int) -> list[list[dict]]:
    groups = group_rows(rows)
    ids = sorted(groups)
    random.Random(seed).shuffle(ids)
    return [[row for gid in ids[i:i + groups_per_batch] for row in groups[gid]]
            for i in range(0, len(ids), groups_per_batch)]


def prompt(row: dict, variant: str) -> str:
    if variant == "A":
        return f"Axis: {row['axis']}\nOriginal: {row['original']}\nCandidate: {row['candidate']}"
    return f"query: {row['original']} passage: {row['candidate']}"


def git_commit(root: Path) -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, check=True, text=True,
                          stdout=subprocess.PIPE).stdout.strip()


def validation_metrics(rows: list[dict], scores: list[float]) -> dict:
    from scipy.stats import kendalltau
    grouped: dict[str, list[tuple[dict, float]]] = defaultdict(list)
    for row, score in zip(rows, scores):
        grouped[row["group_id"]].append((row, score))
    axis_values: dict[str, list[float]] = defaultdict(list)
    agreements: dict[str, list[float]] = defaultdict(list)
    for members in grouped.values():
        if len(members) < 2 or len({m[0]["target_score"] for m in members}) < 2:
            continue
        targets = [float(m[0]["target_score"]) for m in members]
        preds = [m[1] for m in members]
        tau = kendalltau(targets, preds).statistic
        axis = members[0][0]["axis"]
        if np.isfinite(tau):
            axis_values[axis].append(float(tau))
        for a, b in combinations(range(len(members)), 2):
            td = targets[a] - targets[b]
            if td:
                agreements[axis].append(float((preds[a] > preds[b]) == (td > 0)))
    per_axis = {axis: {"kendall_tau": float(np.mean(values)),
                       "pairwise_agreement": float(np.mean(agreements[axis])), "groups": len(values)}
                for axis, values in sorted(axis_values.items())}
    all_values = [value for values in axis_values.values() for value in values]
    return {"kendall_tau": float(np.mean(all_values)) if all_values else -1.0, "per_axis": per_axis,
            "groups": len(all_values)}


def load_backbone(cfg: dict, cache_dir: Path, attach_adapter: bool = True):
    import gc
    import torch
    import transformers
    # Full fine-tuning keeps fp32 weights (bf16 compute comes from autocast): with
    # lr ~1e-5, bf16 weight updates would mostly round to zero.
    kwargs = {"revision": cfg["revision"], "cache_dir": cache_dir,
              "dtype": torch.float32 if cfg["mode"] == "full" else torch.bfloat16, "low_cpu_mem_usage": True}
    model_config = transformers.AutoConfig.from_pretrained(cfg["model_id"], revision=cfg["revision"], cache_dir=cache_dir)
    cls = getattr(transformers, cfg["model_class"]) if cfg.get("model_class") else transformers.AutoModel
    if cfg.get("text_model_class"):
        cls = getattr(transformers, cfg["text_model_class"])
        model_config = model_config.text_config
    if cfg["mode"] == "qlora":
        kwargs["quantization_config"] = transformers.BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16)
        kwargs["device_map"] = {"": 0}
    model = cls.from_pretrained(cfg["model_id"], config=model_config, **kwargs)
    if cfg.get("extract_submodule"):
        wrapper = model
        model = getattr(wrapper, cfg["extract_submodule"])
        del wrapper
        gc.collect()
        torch.cuda.empty_cache()
    if cfg["mode"] == "qlora" and attach_adapter:
        from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
        model = get_peft_model(model, LoraConfig(r=int(cfg["lora_r"]), lora_alpha=int(cfg["lora_alpha"]),
                                                  lora_dropout=0.05, bias="none", target_modules="all-linear"))
    elif cfg["mode"] == "full":
        model.gradient_checkpointing_enable()
    model.config.use_cache = False
    return model


def load_checkpoint(checkpoint: Path, cache_dir: Path):
    """Load a saved full/adapter checkpoint and return a scoring callable's parts."""
    import torch
    from transformers import AutoModel, AutoTokenizer
    meta = json.loads((checkpoint / "model.json").read_text(encoding="utf-8"))
    cfg = meta["model_config"]
    tokenizer = AutoTokenizer.from_pretrained(checkpoint / "tokenizer", local_files_only=True)
    tokenizer.padding_side = "right"  # last-token pooling indexes attention_mask.sum() - 1
    if cfg["mode"] == "full":
        backbone = AutoModel.from_pretrained(checkpoint / "backbone", dtype=torch.bfloat16).to("cuda")
    else:
        from peft import PeftModel
        backbone = PeftModel.from_pretrained(load_backbone(cfg, cache_dir, attach_adapter=False), checkpoint / "adapter",
                                             device_map={"": 0}).to("cuda")
    head = torch.nn.Linear(int(backbone.config.hidden_size), 9 if cfg["variant"] == "B" else 1,
                           dtype=torch.float32, device="cuda")
    head.load_state_dict(torch.load(checkpoint / "head.pt", map_location="cuda"))
    backbone.eval(); head.eval()
    return cfg, int(meta["max_length"]), tokenizer, backbone, head


def score_rows(parts, rows: list[dict], batch_size: int = 8) -> list[float]:
    import torch
    cfg, max_length, tokenizer, backbone, head = parts
    axis_index = {axis: i for i, axis in enumerate(AXES)}
    result = []
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        for start in range(0, len(rows), batch_size):
            batch = rows[start:start + batch_size]
            encoded = tokenizer([prompt(row, cfg["variant"]) for row in batch], padding=True, truncation=True,
                                max_length=max_length, return_tensors="pt").to("cuda")
            states = backbone(**encoded).last_hidden_state
            if cfg["pooling"] == "mean":
                mask = encoded["attention_mask"].unsqueeze(-1)
                pooled = (states * mask).sum(1) / mask.sum(1).clamp_min(1)
            else:
                index = encoded["attention_mask"].sum(1) - 1
                pooled = states[torch.arange(states.shape[0], device="cuda"), index]
            scores = head(pooled).float()
            if cfg["variant"] == "B":
                scores = scores[torch.arange(len(batch), device="cuda"),
                                torch.tensor([axis_index[row["axis"]] for row in batch], device="cuda")]
            scores = scores[:, 0] if scores.dim() == 2 else scores  # one-row batches stay 1-D
            result.extend(scores.sigmoid().cpu().tolist())
    return result


def train(model_config: Path, data_dir: Path, output_dir: Path, cache_dir: Path,
          seed: int, smoke_rows: int, max_length: int, eval_steps: int, dev_rows_per_axis: int = 0,
          off_axis_weight: float = 0.0) -> None:
    import torch
    import torch.nn.functional as F
    from transformers import AutoTokenizer
    cfg = json.loads(model_config.read_text(encoding="utf-8"))
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    all_train = list(read_jsonl(data_dir / "train.jsonl"))
    external_dev = list(read_jsonl(data_dir / "dev.jsonl"))
    if smoke_rows > 0:
        train_rows, reserved_dev = smoke_selection(all_train, smoke_rows, seed)
    else:  # full run: every training row; model selection on the dev split only
        train_rows, reserved_dev = all_train, []
    dev_rows = cap_groups_per_axis(external_dev + reserved_dev, dev_rows_per_axis, seed)
    if not train_rows or not dev_rows:
        raise ValueError("training and development rows are required")
    tokenizer = AutoTokenizer.from_pretrained(cfg["model_id"], revision=cfg["revision"], cache_dir=cache_dir)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    # Last-token pooling indexes attention_mask.sum() - 1, which is only the last
    # real token with right padding (Gemma's tokenizer pads on the left).
    tokenizer.padding_side = "right"
    backbone = load_backbone(cfg, cache_dir)
    device = torch.device("cuda")
    if cfg["mode"] == "full":
        backbone = backbone.to(device)
    hidden = int(backbone.config.hidden_size)
    heads = 9 if cfg["variant"] == "B" else 1
    head = torch.nn.Linear(hidden, heads).to(device=device, dtype=torch.float32)
    axis_index = {axis: i for i, axis in enumerate(AXES)}

    def forward(rows: list[dict]) -> torch.Tensor:
        encoded = tokenizer([prompt(row, cfg["variant"]) for row in rows], padding=True, truncation=True,
                            max_length=max_length, return_tensors="pt").to(device)
        outputs = backbone(**encoded)
        states = outputs.last_hidden_state
        if cfg["pooling"] == "mean":
            mask = encoded["attention_mask"].unsqueeze(-1)
            pooled = (states * mask).sum(1) / mask.sum(1).clamp_min(1)
        else:
            index = encoded["attention_mask"].sum(1) - 1
            pooled = states[torch.arange(states.shape[0], device=device), index]
        raw = head(pooled).float()
        if cfg["variant"] == "B":
            raw = raw[torch.arange(len(rows), device=device), torch.tensor([axis_index[r["axis"]] for r in rows], device=device)]
        # Keep a batch dimension even for a one-row chunk.
        return (raw[:, 0] if raw.dim() == 2 else raw).sigmoid()

    def predict(rows: list[dict], chunk: int = 8) -> list[float]:
        backbone.eval(); head.eval(); result = []
        with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
            for start in range(0, len(rows), chunk):
                result.extend(forward(rows[start:start + chunk]).cpu().tolist())
        return result

    if cfg["mode"] == "full":
        optimizer = torch.optim.AdamW([
            {"params": backbone.parameters(), "lr": float(cfg["backbone_learning_rate"])},
            {"params": head.parameters(), "lr": float(cfg["head_learning_rate"])}], weight_decay=0.01)
    else:
        optimizer = torch.optim.AdamW([p for p in list(backbone.parameters()) + list(head.parameters()) if p.requires_grad],
                                      lr=float(cfg["learning_rate"]), weight_decay=0.01)
    accumulation = int(cfg["gradient_accumulation_steps"])
    ranking_margin, ranking_weight = 0.1, 1.0
    checkpoint = output_dir / "checkpoint"
    output_dir.mkdir(parents=True, exist_ok=True)
    history, best, stale, seen, optimizer_steps = [], -2.0, 0, 0, 0
    start_time = time.perf_counter(); torch.cuda.reset_peak_memory_stats()

    def evaluate(epoch: int, step: int) -> bool:
        nonlocal best, stale
        metrics = validation_metrics(dev_rows, predict(dev_rows))
        record = {"epoch": epoch, "step": step, **metrics}
        history.append(record)
        if metrics["kendall_tau"] > best:
            best, stale = metrics["kendall_tau"], 0
            if checkpoint.exists():
                shutil.rmtree(checkpoint)
            checkpoint.mkdir(parents=True)
            if cfg["mode"] == "qlora":
                backbone.save_pretrained(checkpoint / "adapter")
            else:
                backbone.save_pretrained(checkpoint / "backbone")
            torch.save(head.state_dict(), checkpoint / "head.pt")
            tokenizer.save_pretrained(checkpoint / "tokenizer")
            atomic_json(checkpoint / "model.json", {"model_config": cfg, "max_length": max_length})
            return False
        stale += 1
        return stale >= int(cfg["patience"])

    stop = False
    off_rng = random.Random(seed + 1000)
    optimizer.zero_grad(set_to_none=True)
    for epoch in range(1, int(cfg["epochs"]) + 1):
        backbone.train(); head.train()
        for step, batch in enumerate(batches(train_rows, int(cfg["groups_per_batch"]), seed + epoch), 1):
            with torch.autocast("cuda", dtype=torch.bfloat16):
                scores = forward(batch)
                targets = torch.tensor([float(row["target_score"]) for row in batch], device=device)
                mse = F.mse_loss(scores, targets)
                rank_terms = []
                spans = group_rows(batch)
                offset = 0
                for members in spans.values():
                    for a, b in combinations(range(len(members)), 2):
                        ta, tb = float(members[a]["target_score"]), float(members[b]["target_score"])
                        if ta != tb:
                            hi, lo = (offset + a, offset + b) if ta > tb else (offset + b, offset + a)
                            rank_terms.append(F.relu(ranking_margin - (scores[hi] - scores[lo])))
                    offset += len(members)
                ranking = torch.stack(rank_terms).mean() if rank_terms else scores.sum() * 0
                loss = (mse + ranking_weight * ranking) / accumulation
            loss.backward(); seen += len(batch)
            if off_axis_weight > 0:
                off_rows = off_axis_pairs(batch, off_rng)
                if off_rows:
                    with torch.autocast("cuda", dtype=torch.bfloat16):
                        off = forward(off_rows)
                        off_loss = off_axis_weight * F.mse_loss(off[1::2], off[0::2]) / accumulation
                    off_loss.backward()
            if step % accumulation == 0:
                torch.nn.utils.clip_grad_norm_([p for p in list(backbone.parameters()) + list(head.parameters()) if p.requires_grad], 1.0)
                optimizer.step(); optimizer.zero_grad(set_to_none=True); optimizer_steps += 1
            if step % eval_steps == 0 and evaluate(epoch, step):
                stop = True; break
        if step % accumulation:
            torch.nn.utils.clip_grad_norm_([p for p in list(backbone.parameters()) + list(head.parameters()) if p.requires_grad], 1.0)
            optimizer.step(); optimizer.zero_grad(set_to_none=True); optimizer_steps += 1
        if stop:
            break
        evaluate(epoch, step)

    elapsed = time.perf_counter() - start_time
    atomic_json(output_dir / "run.json", {
        "schema": "feats-pipeline-v1-training-run-v1", "status": "complete", "model": cfg["key"],
        "model_id": cfg["model_id"], "revision": cfg["revision"], "mode": cfg["mode"], "variant": cfg["variant"],
        "seed": seed, "config": cfg, "data_sha256": {name: sha256(data_dir / name) for name in ("train.jsonl", "dev.jsonl")},
        "off_axis_weight": off_axis_weight, "git_commit": os.environ.get("FEATS_COMMIT", "unknown"), "train_rows": len(train_rows), "dev_rows": len(dev_rows),
        "optimizer_steps": optimizer_steps, "elapsed_seconds": elapsed, "seconds_per_1000_rows": elapsed / max(seen, 1) * 1000,
        "peak_gpu_memory_gb": torch.cuda.max_memory_allocated() / 1024 ** 3, "best_dev_kendall_tau": best,
        "history": history, "torch_version": torch.__version__, "transformers_version": __import__("transformers").__version__,
    })
    print(json.dumps(json.loads((output_dir / "run.json").read_text()), indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-config", required=True, type=Path)
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--cache-dir", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--smoke-rows", type=int, default=2000, help="0 = full run on every training row")
    parser.add_argument("--dev-rows-per-axis", type=int, default=0,
                        help="cap the in-training dev set per axis (whole groups); 0 = all")
    parser.add_argument("--max-length", type=int, default=256)
    parser.add_argument("--eval-steps", type=int, default=50)
    parser.add_argument("--off-axis-weight", type=float, default=0.0)
    args = parser.parse_args()
    train(args.model_config.resolve(), args.data_dir.resolve(), args.output_dir.resolve(), args.cache_dir.resolve(),
          args.seed, args.smoke_rows, args.max_length, args.eval_steps, args.dev_rows_per_axis, args.off_axis_weight)


if __name__ == "__main__":
    main()
