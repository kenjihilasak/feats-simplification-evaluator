#!/usr/bin/env python3
"""Build the English source-original pool for ``training_corpus_v1``.

The builder reads Phase 2b data without copying or modifying it, streams web
documents, and rejects exact or near-duplicate evaluation originals.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable, Iterator, Mapping, MutableMapping

from phase6_degraded_corpus.src.selection.freeze_evaluation_originals import strong_key


WORD_RE = re.compile(r"[^\W_]+", re.UNICODE)
URL_RE = re.compile(r"(?:https?://|www\.|\b\w+\.(?:com|org|net|io)\b)", re.IGNORECASE)
CODE_RE = re.compile(
    r"(?:```|</?[a-z][^>]*>|\b(?:def|class|function|const|var|let)\s+\w+|"
    r"[{};]\s*$|==|=>)",
    re.IGNORECASE,
)
WORD_WITH_CASE_RE = re.compile(r"[^\W\d_]+", re.UNICODE)
FINITE_END_RE = re.compile(r'[.!?"”’)]$')
WIKIPEDIA_CORPORA = {"WikiAutoEN", "Wikipedia-Vikidia"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_jsonl(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if line.strip():
                try:
                    yield json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid JSON at {path}:{line_number}") from exc


def word_set(text: str) -> frozenset[str]:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return frozenset(WORD_RE.findall(normalized))


class EvaluationExclusions:
    """Exact strong-key and indexed word-Jaccard evaluation exclusions.

    Prefix filtering uses a global token order and guarantees that any pair at
    or above the threshold shares an indexed prefix token. This avoids an
    all-pairs comparison while preserving exact Jaccard results.
    """

    def __init__(self, rows: Iterable[Mapping[str, object]], threshold: float = 0.8):
        if not 0.0 < threshold <= 1.0:
            raise ValueError("Jaccard threshold must be in (0, 1]")
        self.threshold = threshold
        self.exact_keys: set[str] = set()
        token_sets: list[frozenset[str]] = []
        frequencies: Counter[str] = Counter()
        for row in rows:
            key = str(row.get("strong_key") or strong_key(str(row.get("original", ""))))
            original = str(row.get("original", ""))
            if key:
                self.exact_keys.add(key)
            tokens = word_set(original)
            if tokens:
                token_sets.append(tokens)
                frequencies.update(tokens)

        self.token_sets = token_sets
        self._rank = {token: rank for rank, (token, _) in enumerate(
            sorted(frequencies.items(), key=lambda item: (item[1], item[0]))
        )}
        self._unknown_rank = len(self._rank)
        self._postings: dict[str, list[int]] = defaultdict(list)
        for index, tokens in enumerate(token_sets):
            ordered = self._ordered(tokens)
            prefix_length = self._prefix_length(len(tokens))
            for token in ordered[:prefix_length]:
                self._postings[token].append(index)

    @classmethod
    def from_path(cls, path: Path, threshold: float = 0.8) -> "EvaluationExclusions":
        return cls(read_jsonl(path), threshold)

    def _ordered(self, tokens: Iterable[str]) -> list[str]:
        return sorted(tokens, key=lambda token: (self._rank.get(token, self._unknown_rank), token))

    def _prefix_length(self, size: int) -> int:
        return size - math.ceil(self.threshold * size) + 1

    def classify(self, text: str) -> str | None:
        if strong_key(text) in self.exact_keys:
            return "exact"
        tokens = word_set(text)
        if not tokens:
            return None
        candidates: set[int] = set()
        ordered = self._ordered(tokens)
        for token in ordered[: self._prefix_length(len(tokens))]:
            candidates.update(self._postings.get(token, ()))
        minimum_size = math.ceil(self.threshold * len(tokens))
        maximum_size = math.floor(len(tokens) / self.threshold)
        for index in candidates:
            reserved = self.token_sets[index]
            if not minimum_size <= len(reserved) <= maximum_size:
                continue
            score = len(tokens & reserved) / len(tokens | reserved)
            if score >= self.threshold:
                return "near_duplicate"
        return None


def sentence_is_usable(text: str, minimum_tokens: int, maximum_tokens: int) -> bool:
    tokens = text.split()
    if not minimum_tokens <= len(tokens) <= maximum_tokens:
        return False
    if URL_RE.search(text) or CODE_RE.search(text):
        return False
    non_space = [character for character in text if not character.isspace()]
    if not non_space:
        return False
    alphabetic_ratio = sum(character.isalpha() for character in non_space) / len(non_space)
    return alphabetic_ratio >= 0.7


def web_sentence_rule(text: str, boilerplate_patterns: Iterable[re.Pattern[str]]) -> str | None:
    """Return the first web-specific exclusion rule matched by ``text``."""
    if any(pattern.search(text) for pattern in boilerplate_patterns):
        return "boilerplate_pattern"
    parts = text.split(maxsplit=1)
    words_after_first_token = WORD_WITH_CASE_RE.findall(parts[1]) if len(parts) == 2 else []
    if not any(any(character.islower() for character in word) for word in words_after_first_token):
        return "no_lowercase_after_first_token"
    if not FINITE_END_RE.search(text):
        return "non_finite_ending"
    return None


def compile_boilerplate_patterns(patterns: Iterable[object]) -> list[re.Pattern[str]]:
    try:
        return [re.compile(str(pattern), re.IGNORECASE) for pattern in patterns]
    except re.error as exc:
        raise ValueError(f"Invalid web boilerplate regex: {exc}") from exc


def corpus_names(row: Mapping[str, object]) -> list[str]:
    corpora = row.get("corpora") or []
    return [str(item["corpus"]) for item in corpora if isinstance(item, Mapping) and item.get("corpus")]


def primary_corpus(row: Mapping[str, object]) -> str:
    names = corpus_names(row)
    for preferred in ("Wikipedia-Vikidia", "ASSET", "WikiAutoEN"):
        if preferred in names:
            return preferred
    return names[0] if names else "phase2b_unknown"


def domain_for(source_corpus: str) -> str:
    if source_corpus in WIKIPEDIA_CORPORA:
        return "wikipedia"
    if source_corpus == "ASSET":
        return "mixed_reference"
    if source_corpus == "openwebtext":
        return "web"
    raise ValueError(f"No domain mapping for source corpus {source_corpus!r}")


def phase2b_row(row: Mapping[str, object], tier: str, input_path: Path) -> dict:
    source_corpus = primary_corpus(row)
    downgraded = "Wikipedia-Vikidia" in corpus_names(row)
    human_pair = tier == "strict" and not downgraded
    return {
        "canonical_original_id": row["canonical_original_id"],
        "source_corpus": source_corpus,
        "domain": domain_for(source_corpus),
        "language": "en",
        "level": "human_pair" if human_pair else "original_only",
        "original": row["original"],
        "human_simple": row.get("simple") if human_pair else None,
        "provenance": {
            "source_type": "phase2b",
            "input_tier": tier,
            "input_path": str(input_path),
            "canonical_pair_id": row.get("canonical_pair_id"),
            "upstream": row.get("provenance", []),
        },
    }


def web_row(sentence: str, dataset_name: str, split: str, document_index: int,
            sentence_index: int) -> dict:
    identifier = hashlib.sha256(sentence.encode("utf-8")).hexdigest()
    return {
        "canonical_original_id": f"original:en:{identifier}",
        "source_corpus": "openwebtext",
        "domain": "web",
        "language": "en",
        "level": "original_only",
        "original": sentence,
        "human_simple": None,
        "provenance": {
            "source_type": "huggingface_stream",
            "dataset": dataset_name,
            "split": split,
            "document_index": document_index,
            "sentence_index": sentence_index,
        },
    }


def stream_web_rows(web_config: Mapping[str, object], web_docs: int, seed: int,
                    minimum_tokens: int, maximum_tokens: int,
                    filter_counts: MutableMapping[str, int] | None = None) -> Iterator[dict]:
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise RuntimeError("OpenWebText sampling requires the 'datasets' package") from exc
    try:
        from nltk import sent_tokenize
    except ImportError as exc:
        raise RuntimeError("OpenWebText sentence splitting requires the 'nltk' package") from exc

    dataset_name = str(web_config["dataset"])
    split = str(web_config.get("split", "train"))
    text_field = str(web_config.get("text_field", "text"))
    dataset = load_dataset(dataset_name, split=split, streaming=True)
    shuffle_buffer = int(web_config.get("shuffle_buffer", 10000))
    if shuffle_buffer > 1:
        dataset = dataset.shuffle(seed=seed, buffer_size=shuffle_buffer)
    patterns = compile_boilerplate_patterns(web_config.get("boilerplate_patterns", []))
    candidates: list[tuple[str, int, int]] = []
    sentence_documents: dict[str, set[int]] = defaultdict(set)
    for document_index, document in enumerate(dataset):
        if document_index >= web_docs:
            break
        text = document.get(text_field)
        if not isinstance(text, str):
            continue
        for sentence_index, sentence in enumerate(sent_tokenize(text)):
            sentence = " ".join(sentence.split())
            if not sentence_is_usable(sentence, minimum_tokens, maximum_tokens):
                if filter_counts is not None:
                    key = "excluded_web_basic_quality"
                    filter_counts[key] = filter_counts.get(key, 0) + 1
                continue
            candidates.append((sentence, document_index, sentence_index))
            sentence_documents[strong_key(sentence)].add(document_index)

    for sentence, document_index, sentence_index in candidates:
        rule = web_sentence_rule(sentence, patterns)
        if rule is None and len(sentence_documents[strong_key(sentence)]) >= 3:
            rule = "repeated_across_documents"
        if rule:
            if filter_counts is not None:
                key = f"excluded_web_{rule}"
                filter_counts[key] = filter_counts.get(key, 0) + 1
            continue
        yield web_row(sentence, dataset_name, split, document_index, sentence_index)


def resolve_path(value: str, config_path: Path) -> Path:
    path = Path(os.path.expandvars(value)).expanduser()
    return path if path.is_absolute() else (config_path.parent / path).resolve()


def cap_for(source: str, caps: Mapping[str, object]) -> int | None:
    value = caps.get(source)
    return None if value is None else int(value)


def build_pool(config: Mapping[str, object], config_path: Path, web_docs_override: int | None = None,
               output_dir_override: Path | None = None) -> dict:
    paths = config["paths"]
    strict_path = resolve_path(str(paths["phase2b_strict"]), config_path)
    wider_path = resolve_path(str(paths["phase2b_wider"]), config_path)
    exclusion_path = resolve_path(str(paths["evaluation_exclusions"]), config_path)
    output_dir = output_dir_override or resolve_path(str(paths["output_dir"]), config_path)
    for path in (strict_path, wider_path, exclusion_path):
        if not path.is_file():
            raise FileNotFoundError(path)
    output_dir.mkdir(parents=True, exist_ok=True)

    threshold = float(config["near_duplicate_jaccard"])
    exclusions = EvaluationExclusions.from_path(exclusion_path, threshold)
    caps = config.get("per_source_caps", {})
    web_docs = int(web_docs_override if web_docs_override is not None else config["web"]["sample_documents"])
    minimum_tokens = int(config["length_tokens"]["minimum"])
    maximum_tokens = int(config["length_tokens"]["maximum"])
    seed = int(config["seed"])

    counts: Counter[str] = Counter()
    source_level_counts: Counter[tuple[str, str]] = Counter()
    seen: set[str] = set()
    output_path = output_dir / "source_pool.jsonl"

    def consider(row: dict, output_handle) -> None:
        source = row["source_corpus"]
        counts["candidates"] += 1
        limit = cap_for(source, caps)
        if limit is not None and sum(value for (name, _), value in source_level_counts.items() if name == source) >= limit:
            counts["excluded_source_cap"] += 1
            return
        reason = exclusions.classify(row["original"])
        if reason:
            counts[f"excluded_{reason}"] += 1
            return
        key = strong_key(row["original"])
        if not key or key in seen:
            counts["excluded_deduplicated"] += 1
            return
        seen.add(key)
        output_handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        source_level_counts[(source, row["level"])] += 1
        counts["written"] += 1

    with output_path.open("w", encoding="utf-8") as output_handle:
        for tier, path in (("strict", strict_path), ("wider", wider_path)):
            for raw_row in read_jsonl(path):
                consider(phase2b_row(raw_row, tier, path), output_handle)
        for row in stream_web_rows(
            config["web"], web_docs, seed, minimum_tokens, maximum_tokens, counts
        ):
            consider(row, output_handle)

    manifest = {
        "schema": "feats-training-source-pool-v1",
        "language": "en",
        "inputs": {
            "phase2b_strict": {"path": str(strict_path), "sha256": sha256(strict_path)},
            "phase2b_wider": {"path": str(wider_path), "sha256": sha256(wider_path)},
            "evaluation_exclusions": {"path": str(exclusion_path), "sha256": sha256(exclusion_path)},
        },
        "config": dict(config),
        "effective_web_documents": web_docs,
        "counts": {
            **dict(sorted(counts.items())),
            "by_source_and_level": {
                source: {
                    level: source_level_counts[(source, level)]
                    for level in ("human_pair", "original_only")
                    if source_level_counts[(source, level)]
                }
                for source in sorted({source for source, _ in source_level_counts})
            },
        },
        "output": {"path": str(output_path), "sha256": sha256(output_path)},
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--web-docs", type=int, help="Override the configured web document sample")
    parser.add_argument("--output-dir", type=Path, help="Override the configured output directory")
    args = parser.parse_args()
    config_path = args.config.resolve()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    manifest = build_pool(config, config_path, args.web_docs, args.output_dir)
    print(json.dumps(manifest["counts"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
