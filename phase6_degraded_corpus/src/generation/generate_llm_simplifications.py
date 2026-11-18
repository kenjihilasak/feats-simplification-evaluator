"""Generate resumable Easy-to-Read simplifications with Gemini or OpenAI."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable, Iterable


DEFAULT_MODELS = {
    "gemini": "gemini-3.8-flash",
    "openai": "gpt-5.4-mini-2026-03-17",
}
DEFAULT_INPUT = Path(
    "/scratch/pjbd103/feats-simplification-evaluator/phase6_degraded_corpus/"
    "runs/training_corpus_v1/pools/en/milestone_30k.jsonl"
)
DEFAULT_OUTPUT_DIR = Path(
    "/scratch/pjbd103/feats-simplification-evaluator/phase6_degraded_corpus/"
    "runs/training_corpus_v1/simplifications/en"
)
DEFAULT_PROMPT = Path(__file__).resolve().parents[2] / "prompts" / "simplify_etr_v1.txt"
KEY_FILES = {
    "gemini": Path("/scratch/pjbd103/.secrets/gemini_api_key"),
    "openai": Path("/scratch/pjbd103/.secrets/openai_api_key"),
}
RETRYABLE_HTTP = {429, 500, 502, 503, 504}


def read_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def read_key(provider: str) -> str:
    """Read the fixed secret file without displaying its contents."""
    try:
        key = KEY_FILES[provider].read_text(encoding="utf-8").strip()
    except OSError as error:
        raise RuntimeError(f"Could not read the {provider} API key file") from error
    if not key:
        raise RuntimeError(f"The {provider} API key file is empty")
    return key


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def render_examples(rows: Iterable[dict[str, Any]]) -> str:
    return "\n\n".join(
        f"Sentence: {row['original']}\nRewritten: {row['simple']}" for row in rows
    )


def render_prompt(template: str, original: str, examples: str = "") -> str:
    return template.replace("{examples}", examples).replace("{original}", original)


def _retry_delay(attempt: int, error: urllib.error.HTTPError | None = None) -> float:
    retry_after = 0.0
    if error is not None:
        try:
            retry_after = float(error.headers.get("Retry-After", "0") or 0)
        except (TypeError, ValueError):
            pass
    return max(retry_after, min(60.0, 2.0**attempt))


THINKING_BUDGET = 256
REASONING_EFFORT = "low"


def call_gemini(
    prompt: str, key: str, model: str, retries: int, temperature: float,
) -> tuple[str, dict[str, Any], bool]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = json.dumps(
        {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": 512,
                **({"thinkingConfig": {"thinkingBudget": THINKING_BUDGET}} if THINKING_BUDGET >= 0 else {}),
            },
        }
    ).encode()
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
        method="POST",
    )
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = json.load(response)
            if not payload.get("candidates"):
                return "", payload.get("usageMetadata", {}), True
            text = "".join(
                part.get("text", "")
                for part in payload["candidates"][0]["content"]["parts"]
            ).strip()
            return text, payload.get("usageMetadata", {}), True
        except urllib.error.HTTPError as error:
            if attempt + 1 == retries or error.code not in RETRYABLE_HTTP:
                raise RuntimeError(f"Gemini request failed with HTTP {error.code}") from error
            time.sleep(_retry_delay(attempt, error))
        except (urllib.error.URLError, KeyError, TypeError, json.JSONDecodeError) as error:
            if attempt + 1 == retries:
                raise RuntimeError(f"Gemini request failed: {type(error).__name__}") from error
            time.sleep(_retry_delay(attempt))
    raise AssertionError("unreachable")


def _openai_request(prompt: str, key: str, model: str, temperature: float | None) -> urllib.request.Request:
    parameters: dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "reasoning_effort": REASONING_EFFORT,
        "max_completion_tokens": 1000,
    }
    if temperature is not None:
        parameters["temperature"] = temperature
    return urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(parameters).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        method="POST",
    )


def call_openai(
    prompt: str, key: str, model: str, retries: int, temperature: float,
) -> tuple[str, dict[str, Any], bool]:
    request = _openai_request(prompt, key, model, temperature)
    temperature_applied = True
    attempt = 0
    while attempt < retries:
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = json.load(response)
            return (
                payload["choices"][0]["message"]["content"].strip(),
                payload.get("usage", {}),
                temperature_applied,
            )
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            if error.code == 400 and temperature_applied and "temperature" in detail.casefold():
                request = _openai_request(prompt, key, model, None)
                temperature_applied = False
                continue
            attempt += 1
            if attempt == retries or error.code not in RETRYABLE_HTTP:
                raise RuntimeError(f"OpenAI request failed with HTTP {error.code}") from error
            time.sleep(_retry_delay(attempt, error))
        except (urllib.error.URLError, KeyError, TypeError, json.JSONDecodeError) as error:
            attempt += 1
            if attempt == retries:
                raise RuntimeError(f"OpenAI request failed: {type(error).__name__}") from error
            time.sleep(_retry_delay(attempt))
    raise AssertionError("unreachable")


_WORD_RE = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?", re.UNICODE)
_ENGLISH_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "for", "from",
    "had", "has", "have", "he", "her", "his", "in", "is", "it", "its", "not", "of",
    "on", "or", "she", "that", "the", "their", "they", "this", "to", "was", "were",
    "which", "who", "will", "with", "you",
}
_NON_ENGLISH_WORDS = {
    "de", "del", "el", "ella", "en", "es", "esta", "las", "los", "para", "por", "que",
    "una", "uno", "y",  # Spanish/Catalan
    "al", "che", "con", "della", "il", "la", "le", "nel", "per", "sono", "un",  # Italian
    "au", "avec", "dans", "des", "du", "est", "et", "les", "pour", "une",  # French
}


def word_count(text: str) -> int:
    return len(_WORD_RE.findall(text))


def different_language(text: str) -> bool:
    """Conservative English check intended to flag, rather than discard, outputs."""
    words = [word.casefold() for word in _WORD_RE.findall(text)]
    if not words:
        return False
    latin = sum(character.isascii() for character in text if character.isalpha())
    letters = sum(character.isalpha() for character in text)
    if letters and latin / letters < 0.65:
        return True
    english = sum(word in _ENGLISH_WORDS for word in words)
    other = sum(word in _NON_ENGLISH_WORDS and word not in _ENGLISH_WORDS for word in words)
    return len(words) >= 4 and other >= 2 and other > english


def post_checks(original: str, simplification: str) -> list[str]:
    flags: list[str] = []
    cleaned = simplification.strip()
    if not cleaned:
        flags.append("empty")
        return flags
    if cleaned.casefold() == original.strip().casefold():
        flags.append("identical")
    original_words = word_count(original)
    if original_words and word_count(cleaned) > 1.5 * original_words:
        flags.append("too_long")
    if re.match(r"^(?:here(?:'s| is)(?: the| a| your)?\b|simplified sentence\s*:)", cleaned, re.I):
        flags.append("preamble")
    if (
        len(cleaned) >= 2
        and cleaned[0] in {'"', "'", "“", "‘"}
        and cleaned[-1] in {'"', "'", "”", "’"}
    ):
        flags.append("quotes")
    if different_language(cleaned):
        flags.append("different_language")
    return flags


def status_for(flags: list[str]) -> str:
    return "ok" if not flags else "flagged:" + ",".join(flags)


ApiCall = Callable[
    [str, str, str, int, float], tuple[str, dict[str, Any], bool]
]


def generate_row(
    item: dict[str, Any], provider: str, model: str, prompt_template: str,
    prompt_sha256: str, examples: str, variant: str, temperature: float,
    key: str, retries: int, api_call: ApiCall,
) -> dict[str, Any]:
    simplification, usage, temperature_applied = api_call(
        render_prompt(prompt_template, item["original"], examples),
        key, model, retries, temperature,
    )
    flags = post_checks(item["original"], simplification)
    return {
        "canonical_original_id": item["canonical_original_id"],
        "generator": provider,
        "model": model,
        "variant": variant,
        "prompt_sha256": prompt_sha256,
        "temperature": temperature,
        "temperature_applied": temperature_applied,
        "simplification": simplification,
        "usage": usage,
        "status": status_for(flags),
    }


def select_rows(rows: list[dict[str, Any]], limit: int | None, seed: int) -> list[dict[str, Any]]:
    if limit is None or limit >= len(rows):
        return rows
    # Sampling makes the smoke set independent of incidental JSONL ordering.
    return random.Random(seed).sample(rows, limit)


def run(
    *, input_path: Path, output_path: Path, prompt_path: Path, provider: str,
    model: str, variant: str, temperature: float, examples_path: Path | None,
    limit: int | None, seed: int, concurrency: int, retries: int,
    api_call: ApiCall | None = None, key: str | None = None,
) -> dict[str, Any]:
    prompt_template = prompt_path.read_text(encoding="utf-8")
    prompt_digest = sha256_text(prompt_template)
    examples = ""
    examples_digest = None
    if examples_path is not None:
        examples_text = examples_path.read_text(encoding="utf-8")
        examples_digest = sha256_text(examples_text)
        examples = render_examples(json.loads(line) for line in examples_text.splitlines() if line.strip())
    if "{examples}" in prompt_template and not examples:
        raise ValueError("The prompt requires --examples")
    selected = select_rows(list(read_jsonl(input_path)), limit, seed)
    existing_ids = set()
    if output_path.exists():
        existing_ids = {row["canonical_original_id"] for row in read_jsonl(output_path)}
    pending = [row for row in selected if row["canonical_original_id"] not in existing_ids]
    api_call = api_call or (call_gemini if provider == "gemini" else call_openai)
    key = key if key is not None else read_key(provider)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    completed = 0
    with output_path.open("a", encoding="utf-8") as handle:
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = {
                executor.submit(
                    generate_row, item, provider, model, prompt_template, prompt_digest,
                    examples, variant, temperature, key, retries, api_call,
                ): item["canonical_original_id"]
                for item in pending
            }
            for future in as_completed(futures):
                row = future.result()
                handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
                handle.flush()
                completed += 1
                print(f"{completed}/{len(pending)} {row['canonical_original_id']}", flush=True)
    summary = {
        "generated": completed,
        "already_present": len(selected) - len(pending),
        "selected": len(selected),
        "prompt_sha256": prompt_digest,
        "examples_sha256": examples_digest,
        "variant": variant,
        "temperature": temperature,
        "output": str(output_path),
    }
    manifest_path = output_path.parent / "manifest.json"
    manifest: dict[str, Any] = {}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest.update(
        {
            "variant": variant,
            "prompt": str(prompt_path),
            "prompt_sha256": prompt_digest,
            "examples": str(examples_path) if examples_path else None,
            "examples_sha256": examples_digest,
            "temperature": temperature,
            "seed": seed,
            "limit": limit,
        }
    )
    manifest.setdefault("generators", {})[provider] = {
        "model": model,
        "output": str(output_path),
        "rows": len(existing_ids) + completed,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--prompt", type=Path, default=DEFAULT_PROMPT)
    parser.add_argument("--variant", default="v1")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--examples", type=Path)
    parser.add_argument("--generator", choices=("gemini", "openai"), required=True)
    parser.add_argument("--model")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--seed", type=int, default=20261116)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--retries", type=int, default=10)
    parser.add_argument("--thinking-budget", type=int, default=256, help="Gemini thinking budget (0 = off, -1 = omit the field, for models without thinking)")
    parser.add_argument("--reasoning-effort", default="low", help="OpenAI reasoning effort (none allows temperature)")
    args = parser.parse_args(argv)
    global THINKING_BUDGET, REASONING_EFFORT
    THINKING_BUDGET, REASONING_EFFORT = args.thinking_budget, args.reasoning_effort
    if args.limit is not None and args.limit < 0:
        parser.error("--limit must be non-negative")
    if args.concurrency < 1 or args.retries < 1:
        parser.error("--concurrency and --retries must be positive")
    model = args.model or DEFAULT_MODELS[args.generator]
    output_dir = DEFAULT_OUTPUT_DIR if args.variant == "v1" else DEFAULT_OUTPUT_DIR / args.variant
    output = args.output or output_dir / f"{args.generator}.jsonl"
    summary = run(
        input_path=args.input, output_path=output, prompt_path=args.prompt,
        provider=args.generator, model=model, variant=args.variant,
        temperature=args.temperature, examples_path=args.examples,
        limit=args.limit, seed=args.seed,
        concurrency=args.concurrency, retries=args.retries,
    )
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
