"""Measure peak GPU memory and speed of one 06 training step (forward + backward) per groups_per_batch.

Same model loading, prompt, pooling and loss shape as train_pipeline_model.py; no optimizer state is kept
beyond AdamW on the trainable parameters. Stops at the first CUDA OOM. Prints one JSON line per size.
"""
import argparse, json, time
from pathlib import Path

from contracts import read_jsonl
from train_pipeline_model import batches, load_backbone, prompt


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model-config", type=Path, required=True); p.add_argument("--data-dir", type=Path, required=True)
    p.add_argument("--cache-dir", type=Path, required=True); p.add_argument("--sizes", default="1,2,4,8,16,32,64")
    p.add_argument("--steps", type=int, default=4); p.add_argument("--max-length", type=int, default=256)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    import torch, torch.nn.functional as F
    from transformers import AutoTokenizer
    cfg = json.loads(a.model_config.read_text())
    rows = [r for _, r in zip(range(20000), read_jsonl(a.data_dir / "train.jsonl"))]
    tok = AutoTokenizer.from_pretrained(cfg["model_id"], revision=cfg["revision"], cache_dir=a.cache_dir)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    tok.padding_side = "right"
    backbone = load_backbone(cfg, a.cache_dir)
    if cfg["mode"] == "full":
        backbone = backbone.cuda()
    head = torch.nn.Linear(int(backbone.config.hidden_size), 9 if cfg["variant"] == "B" else 1).cuda()
    opt = torch.optim.AdamW([q for q in list(backbone.parameters()) + list(head.parameters()) if q.requires_grad], lr=1e-6)
    backbone.train()
    out = []
    for size in map(int, a.sizes.split(",")):
        torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
        bs = batches(rows, size, 17)[: a.steps + 1]
        try:
            times, n = [], 0
            for i, batch in enumerate(bs):
                torch.cuda.synchronize(); t = time.time()
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    enc = tok([prompt(r, cfg["variant"]) for r in batch], padding=True, truncation=True,
                              max_length=a.max_length, return_tensors="pt").to("cuda")
                    st = backbone(**enc).last_hidden_state
                    idx = enc["attention_mask"].sum(1) - 1
                    pooled = st[torch.arange(st.shape[0], device="cuda"), idx]
                    sc = head(pooled).float()[:, 0].sigmoid()
                    loss = F.mse_loss(sc, torch.tensor([float(r["target_score"]) for r in batch], device="cuda"))
                loss.backward(); opt.step(); opt.zero_grad(set_to_none=True)
                torch.cuda.synchronize()
                if i:  # first step warms up
                    times.append(time.time() - t); n += len(batch)
            res = {"groups_per_batch": size, "rows_per_step": round(n / max(len(times), 1), 1),
                   "peak_gb": round(torch.cuda.max_memory_allocated() / 1024 ** 3, 2),
                   "sec_per_step": round(sum(times) / max(len(times), 1), 3),
                   "rows_per_sec": round(n / max(sum(times), 1e-9), 1)}
        except torch.OutOfMemoryError:
            res = {"groups_per_batch": size, "oom": True}
        print(json.dumps(res), flush=True); out.append(res)
        opt.zero_grad(set_to_none=True)
        if res.get("oom"):
            break
    a.output.write_text(json.dumps({"model": cfg["key"], "gpu": torch.cuda.get_device_name(0),
                                    "total_gb": round(torch.cuda.get_device_properties(0).total_memory / 1024 ** 3, 1),
                                    "results": out}, indent=1))


if __name__ == "__main__":
    main()
