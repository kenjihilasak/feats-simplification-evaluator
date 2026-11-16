import json
from pathlib import Path

from phase6_degraded_corpus.src.sources.build_source_pool import (
    EvaluationExclusions,
    phase2b_row,
    sentence_is_usable,
    strong_key,
)


def test_exclusion_exact_and_near_duplicate():
    original = "The quick brown fox jumps over the very lazy dog"
    exclusions = EvaluationExclusions([{"strong_key": strong_key(original), "original": original}])
    assert exclusions.classify(original.upper()) == "exact"
    assert exclusions.classify("The quick brown fox jumps over the lazy dog") == "near_duplicate"
    assert exclusions.classify("A completely unrelated sentence about the sea") is None


def test_wikipedia_vikidia_is_downgraded(tmp_path: Path):
    raw = {
        "canonical_original_id": "original:en:1",
        "canonical_pair_id": "pair:en:1",
        "original": "An encyclopedic original.",
        "simple": "A simple version.",
        "corpora": [{"corpus": "Wikipedia-Vikidia"}],
        "provenance": [],
    }
    row = phase2b_row(raw, "strict", tmp_path / "strict.jsonl")
    assert row["level"] == "original_only"
    assert row["human_simple"] is None
    assert row["domain"] == "wikipedia"


def test_web_sentence_length_and_quality_filter():
    assert sentence_is_usable("This plain sentence contains exactly seven useful English words.", 6, 60)
    assert not sentence_is_usable("Only five words are here.", 6, 60)
    assert not sentence_is_usable("Read this useful sentence at https://example.org today please.", 6, 60)
    assert not sentence_is_usable("const result = function(value) { return value; }", 6, 60)
    assert not sentence_is_usable("1234 !!! 5678 ??? letters only", 6, 60)


def test_dedup_keeps_strict_row_first(tmp_path: Path, monkeypatch):
    from phase6_degraded_corpus.src.sources import build_source_pool as module

    strict = tmp_path / "strict.jsonl"
    wider = tmp_path / "wider.jsonl"
    exclusions = tmp_path / "excluded.jsonl"
    output = tmp_path / "output"
    common = {
        "canonical_original_id": "original:en:strict",
        "canonical_pair_id": "pair:en:strict",
        "original": "This original appears in both input source tiers.",
        "simple": "This original occurs in both tiers.",
        "corpora": [{"corpus": "ASSET"}],
        "provenance": [],
    }
    strict.write_text(json.dumps(common) + "\n", encoding="utf-8")
    wider_row = {**common, "canonical_original_id": "original:en:wider"}
    wider.write_text(json.dumps(wider_row) + "\n", encoding="utf-8")
    exclusions.write_text("", encoding="utf-8")
    monkeypatch.setattr(module, "stream_web_rows", lambda *args, **kwargs: iter(()))
    config = {
        "paths": {
            "phase2b_strict": str(strict), "phase2b_wider": str(wider),
            "evaluation_exclusions": str(exclusions), "output_dir": str(output),
        },
        "web": {"sample_documents": 0}, "seed": 17,
        "length_tokens": {"minimum": 6, "maximum": 60},
        "near_duplicate_jaccard": 0.8, "per_source_caps": {},
    }
    manifest = module.build_pool(config, tmp_path / "config.json")
    rows = [json.loads(line) for line in (output / "source_pool.jsonl").read_text().splitlines()]
    assert len(rows) == 1
    assert rows[0]["canonical_original_id"] == "original:en:strict"
    assert rows[0]["level"] == "human_pair"
    assert manifest["counts"]["excluded_deduplicated"] == 1
