"""Generate pilot simplifications through paid APIs (Gemini, OpenAI, DeepSeek). Resumable; records usage and latency."""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .prompts import requests as build_requests

SECRETS = Path("/scratch/pjbd103/.secrets")
MAX_TOKENS = 1024
RETRYABLE = {429, 500, 502, 503, 504}


def _post(url: str, body: dict, headers: dict, retries: int = 6) -> dict:
    data = json.dumps(body).encode()
    for attempt in range(retries):
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:500]
            if e.code not in RETRYABLE or attempt + 1 == retries:
                raise RuntimeError(f"HTTP {e.code}: {detail}") from None
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt + 1 == retries:
                raise RuntimeError(f"{type(e).__name__}") from None
        time.sleep(min(60, 2 ** attempt * 2))
    raise AssertionError


def call_gemini(prompt: str, model: str, key: str) -> tuple[str, dict]:
    p = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
              {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
               "generationConfig": {"temperature": 0.0, "maxOutputTokens": MAX_TOKENS,
                                    "thinkingConfig": {"thinkingLevel": "minimal"}}},
              {"x-goog-api-key": key})
    parts = (p.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
    u = p.get("usageMetadata", {})
    return "".join(x.get("text", "") for x in parts).strip(), {
        "input_tokens": u.get("promptTokenCount", 0), "output_tokens": u.get("candidatesTokenCount", 0),
        "reasoning_tokens": u.get("thoughtsTokenCount", 0), "raw": u}


def _chat(url: str, prompt: str, model: str, key: str, extra: dict) -> tuple[str, dict]:
    p = _post(url, {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.0, **extra},
              {"Authorization": f"Bearer {key}"})
    u = p.get("usage", {})
    reasoning = (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0) or 0
    return (p["choices"][0]["message"].get("content") or "").strip(), {
        "input_tokens": u.get("prompt_tokens", 0), "output_tokens": u.get("completion_tokens", 0) - reasoning,
        "reasoning_tokens": reasoning, "cached_input_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
        "raw": u}


def call_openai(prompt, model, key):
    return _chat("https://api.openai.com/v1/chat/completions", prompt, model, key,
                 {"reasoning_effort": "none", "max_completion_tokens": MAX_TOKENS})


def call_deepseek(prompt, model, key):
    return _chat("https://api.deepseek.com/chat/completions", prompt, model, key,
                 {"max_tokens": MAX_TOKENS, "thinking": {"type": "disabled"}})


PROVIDERS = {"gemini": call_gemini, "openai": call_openai, "deepseek": call_deepseek}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=PROVIDERS, required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--originals", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--prompt-variant", choices=["minimal", "strict"], default="minimal")
    ap.add_argument("--limit", type=int, help="only the first N requests (smoke test)")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    key = (SECRETS / f"{a.provider}_api_key").read_text().strip()
    reqs = build_requests([json.loads(l) for l in a.originals.open()], a.prompt_variant)[: a.limit]
    done = {json.loads(l)["request_id"] for l in a.output.open()} if a.output.exists() else set()
    todo = [r for r in reqs if r["request_id"] not in done]
    print(f"{a.provider}/{a.model}: {len(todo)} to do, {len(done)} already done", flush=True)
    a.output.parent.mkdir(parents=True, exist_ok=True)

    def one(r):
        t0 = time.time()
        try:
            text, usage = PROVIDERS[a.provider](r["prompt"], a.model, key)
            err = None
        except Exception as e:  # recorded, not fatal; rerun resumes only missing/failed? -> failed rows are kept with error
            text, usage, err = "", {}, str(e)
        return {**r, "generator": a.provider, "model": a.model, "temperature": 0.0, "raw_output": text,
                "usage": usage, "latency_s": round(time.time() - t0, 3), "error": err}

    with ThreadPoolExecutor(a.workers) as pool, a.output.open("a", encoding="utf-8") as f:
        for i, row in enumerate(pool.map(one, todo), 1):
            if row["error"]:
                print("ERROR", row["request_id"], row["error"][:300], flush=True)
                continue  # not written: a rerun retries it
            f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
            if i % 100 == 0:
                print(i, flush=True)


if __name__ == "__main__":
    main()
