import json
from pathlib import Path

from phase6_degraded_corpus.src.sources.sample_milestone import (
    assign_terciles,
    sample_milestone,
    split_for,
)


def row(identifier: str, source: str, level: str, length: int) -> dict:
    return {
        "canonical_original_id": identifier,
        "source_corpus": source,
        "domain": "web" if source == "openwebtext" else "wikipedia",
        "language": "en",
        "level": level,
        "original": " ".join(["word"] * length) + ".",
        "human_simple": "Simple." if level == "human_pair" else None,
        "provenance": {},
    }


def test_assign_terciles_is_balanced_and_stable():
    rows = [row(f"id:{index}", "WikiAutoEN", "human_pair", index + 1) for index in range(10)]
    first = assign_terciles(rows)
    second = assign_terciles(list(reversed(rows)))
    assert first == second
    assert [list(first.values()).count(bucket) for bucket in range(3)] == [4, 3, 3]


def test_split_is_stable_and_has_only_training_splits():
    assert split_for("original:en:fixed") == split_for("original:en:fixed")
    assert {split_for(f"original:en:{index}") for index in range(100)} == {"train", "dev"}


def test_milestone_composition_determinism_and_manifest(tmp_path: Path, monkeypatch):
    import phase6_degraded_corpus.src.sources.sample_milestone as module

    monkeypatch.setattr(module, "HALF_SIZE", 12)
    monkeypatch.setattr(module, "HUMAN_PAIR_TARGET", 8)
    rows = []
    rows.extend(row(f"asset:{i}", "ASSET", "human_pair", 5 + i) for i in range(2))
    rows.extend(row(f"vikidia:{i}", "Wikipedia-Vikidia", "original_only", 8 + i) for i in range(2))
    rows.extend(row(f"wiki-human:{i}", "WikiAutoEN", "human_pair", 4 + i) for i in range(20))
    rows.extend(row(f"wiki-original:{i}", "WikiAutoEN", "original_only", 4 + i) for i in range(20))
    rows.extend(row(f"web:{i}", "openwebtext", "original_only", 4 + i) for i in range(30))
    input_path = tmp_path / "pool.jsonl"
    input_path.write_text("".join(json.dumps(item) + "\n" for item in rows), encoding="utf-8")

    output_a = tmp_path / "a.jsonl"
    output_b = tmp_path / "b.jsonl"
    manifest = sample_milestone(input_path, output_a, 17)
    sample_milestone(input_path, output_b, 17)
    selected = [json.loads(line) for line in output_a.read_text(encoding="utf-8").splitlines()]

    assert output_a.read_text(encoding="utf-8") == output_b.read_text(encoding="utf-8")
    assert len(selected) == 24
    assert {item["canonical_original_id"] for item in selected} >= {
        "asset:0", "asset:1", "vikidia:0", "vikidia:1"
    }
    assert sum(item["level"] == "human_pair" for item in selected if item["source_corpus"] != "openwebtext") == 8
    assert manifest["counts"]["by_half"] == {"wikipedia": 12, "web": 12}
    assert manifest["counts"]["by_source_level_split"]["ASSET"]["human_pair"]
    assert manifest["input"]["sha256"]
    assert (tmp_path / "a.manifest.json").is_file()
