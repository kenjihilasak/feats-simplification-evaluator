"""Generate pilot simplifications with a local model through vLLM (greedy). Records tokens and wall-clock throughput."""
from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

from .prompts import requests as build_requests

MAX_TOKENS = 1024


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="HF repo id (resolved from HF_HOME, offline)")
    ap.add_argument("--name", required=True, help="short generator name for the output rows")
    ap.add_argument("--originals", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--tensor-parallel", type=int, default=1)
    ap.add_argument("--quantization", default=None)
    ap.add_argument("--max-model-len", type=int, default=4096)
    ap.add_argument("--prompt-variant", choices=["minimal", "strict"], default="minimal")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--audiences", default=None, help="comma list, e.g. b1,iq70 (default: all)")
    ap.add_argument("--max-num-seqs", type=int, default=None, help="lower for hybrid (Mamba) models, e.g. Qwen3.5")
    a = ap.parse_args()

    import torch
    import vllm
    from vllm import LLM, SamplingParams

    originals = [json.loads(l) for l in a.originals.open()]
    for o in originals:  # pool rows carry canonical_original_id instead of item_id
        o.setdefault("item_id", o.get("canonical_original_id"))
    reqs = build_requests(originals, a.prompt_variant)
    if a.audiences:
        keep = set(a.audiences.split(","))
        reqs = [r for r in reqs if r["audience"] in keep]
    reqs = reqs[: a.limit]
    t_load = time.time()
    llm = LLM(model=a.model, tensor_parallel_size=a.tensor_parallel, quantization=a.quantization,
              max_model_len=a.max_model_len, gpu_memory_utilization=0.90, seed=0,
              **({"max_num_seqs": a.max_num_seqs} if a.max_num_seqs else {}),
              limit_mm_per_prompt={"image": 0, "video": 0, "audio": 0} if "gemma-4" in a.model or "Qwen3.5" in a.model else None)
    load_s = time.time() - t_load
    sp = SamplingParams(temperature=0.0, max_tokens=MAX_TOKENS)
    messages = [[{"role": "user", "content": r["prompt"]}] for r in reqs]
    t0 = time.time()
    outs = llm.chat(messages, sp, use_tqdm=True, chat_template_kwargs={"enable_thinking": False})
    gen_s = time.time() - t0

    a.output.parent.mkdir(parents=True, exist_ok=True)
    n_in = n_out = 0
    with a.output.open("w", encoding="utf-8") as f:
        for r, o in zip(reqs, outs):
            i, c = len(o.prompt_token_ids), len(o.outputs[0].token_ids)
            n_in += i; n_out += c
            f.write(json.dumps({**r, "generator": a.name, "model": a.model, "temperature": 0.0,
                                "raw_output": o.outputs[0].text.strip(),
                                "finish_reason": o.outputs[0].finish_reason,
                                "usage": {"input_tokens": i, "output_tokens": c, "reasoning_tokens": 0},
                                "error": None}, ensure_ascii=False) + "\n")
    meta = {"generator": a.name, "model": a.model, "requests": len(reqs), "input_tokens": n_in, "output_tokens": n_out,
            "load_seconds": round(load_s, 1), "generation_seconds": round(gen_s, 1),
            "output_tokens_per_second": round(n_out / gen_s, 1), "requests_per_second": round(len(reqs) / gen_s, 2),
            "gpus": a.tensor_parallel, "gpu_name": torch.cuda.get_device_name(0), "quantization": a.quantization,
            "vllm": vllm.__version__, "python": platform.python_version(), "max_tokens": MAX_TOKENS}
    a.output.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
