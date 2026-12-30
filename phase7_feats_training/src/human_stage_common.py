"""Shared data and model helpers for the SimpEval-ASSET human stage."""

from __future__ import annotations

import csv
import json
import random
from collections import defaultdict
from pathlib import Path

import numpy as np

from contracts import AXES
from train_pipeline_model import load_backbone, prompt


OVERALL = "OVERALL"


def load_asset(path: Path, seed: int = 17) -> tuple[list[dict], list[dict]]:
    """Load ASSET ratings, using the mean of five per-rater z-scores."""
    with path.open(newline="", encoding="utf-8") as handle:
        source = list(csv.DictReader(handle))
    original_ids = sorted({row["original_id"] for row in source})
    random.Random(seed).shuffle(original_ids)
    train_ids = set(original_ids[:80])
    rows = [{
        "evaluation_id": f"simpeval_asset:{row['original_id']}:{row['system']}",
        "original_id": f"simpeval_asset:{row['original_id']}",
        "original": row["original"],
        "candidate": row["generation"],
        "system": row["system"],
        "axis": OVERALL,
        "target_score": float(np.mean([float(row[f"rating_{i}_z_score"]) for i in range(1, 6)])),
        "target_scale": "mean_rating_z_score",
    } for row in source]
    return ([row for row in rows if row["original_id"].split(":", 1)[1] in train_ids],
            [row for row in rows if row["original_id"].split(":", 1)[1] not in train_ids])


def grouped_batches(rows: list[dict], originals_per_batch: int, seed: int) -> list[list[dict]]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        groups[row["original_id"]].append(row)
    ids = sorted(groups)
    random.Random(seed).shuffle(ids)
    return [[row for oid in ids[start:start + originals_per_batch] for row in groups[oid]]
            for start in range(0, len(ids), originals_per_batch)]


def kendall(rows: list[dict], scores: list[float]) -> float:
    from scipy.stats import kendalltau
    value = kendalltau([float(row["target_score"]) for row in rows], scores).statistic
    return float(value) if np.isfinite(value) else -1.0


def load_human_model(source: str, model_config: Path, cache_dir: Path, trainable: bool):
    """Load a synthetic checkpoint or base model and attach an OVERALL output."""
    import torch
    from transformers import AutoModel, AutoTokenizer

    cfg = json.loads(model_config.read_text(encoding="utf-8"))
    checkpoint = None if source == "base" else Path(source)
    if checkpoint is not None:
        meta = json.loads((checkpoint / "model.json").read_text(encoding="utf-8"))
        cfg = meta["model_config"]
        max_length = int(meta["max_length"])
        tokenizer = AutoTokenizer.from_pretrained(checkpoint / "tokenizer", local_files_only=True)
        if cfg["mode"] == "full":
            backbone = AutoModel.from_pretrained(checkpoint / "backbone", dtype=torch.float32)
        else:
            from peft import PeftModel
            backbone = PeftModel.from_pretrained(load_backbone(cfg, cache_dir, attach_adapter=False),
                                                 checkpoint / "adapter", is_trainable=trainable,
                                                 device_map={"": 0})
    else:
        from transformers import AutoTokenizer
        max_length = 256
        tokenizer = AutoTokenizer.from_pretrained(cfg["model_id"], revision=cfg["revision"], cache_dir=cache_dir)
        backbone = load_backbone(cfg, cache_dir, attach_adapter=cfg["mode"] == "qlora")
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    hidden = int(backbone.config.hidden_size)
    outputs = 10 if cfg["variant"] == "B" else 1
    head = torch.nn.Linear(hidden, outputs, dtype=torch.float32)
    if checkpoint is not None:
        old = torch.load(checkpoint / "head.pt", map_location="cpu")
        if meta.get("human_stage"):
            head.load_state_dict(old)
        elif outputs == 10:
            with torch.no_grad():
                head.weight[:9].copy_(old["weight"])
                head.bias[:9].copy_(old["bias"])
        else:
            head.load_state_dict(old)
    return cfg, max_length, tokenizer, backbone, head


def forward_scores(parts, rows: list[dict]):
    """Score axis/OVERALL rows; OVERALL is raw because its target is a z-score."""
    import torch
    cfg, max_length, tokenizer, backbone, head = parts
    device = next(head.parameters()).device
    encoded = tokenizer([prompt(row, cfg["variant"]) for row in rows], padding=True, truncation=True,
                        max_length=max_length, return_tensors="pt").to(device)
    states = backbone(**encoded).last_hidden_state
    if cfg["pooling"] == "mean":
        mask = encoded["attention_mask"].unsqueeze(-1)
        pooled = (states * mask).sum(1) / mask.sum(1).clamp_min(1)
    else:
        index = encoded["attention_mask"].sum(1) - 1
        pooled = states[torch.arange(states.shape[0], device=device), index]
    raw = head(pooled).float()
    if cfg["variant"] == "B":
        indices = torch.tensor([9 if row["axis"] == OVERALL else AXES.index(row["axis"]) for row in rows], device=device)
        raw = raw[torch.arange(len(rows), device=device), indices]
    elif raw.dim() == 2:
        raw = raw[:, 0]
    return torch.where(torch.tensor([row["axis"] == OVERALL for row in rows], device=device), raw, raw.sigmoid())


def predict(parts, rows: list[dict], batch_size: int = 8) -> list[float]:
    import torch
    parts[3].eval(); parts[4].eval()
    result: list[float] = []
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        for start in range(0, len(rows), batch_size):
            result.extend(forward_scores(parts, rows[start:start + batch_size]).cpu().tolist())
    return result
