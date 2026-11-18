from phase6_degraded_corpus.src.generation.build_training_positives import normalize, prepare, select
from phase6_degraded_corpus.src.common.contracts import write_jsonl


def test_prepare_normalizes_and_rejects_status(tmp_path):
    pool = tmp_path / "pool.jsonl"
    gemini, openai = tmp_path / "gemini.jsonl", tmp_path / "openai.jsonl"
    write_jsonl(pool, [{"canonical_original_id": "o1", "original": "Original.", "human_simple": "Human\n text.", "split": "train"}])
    write_jsonl(gemini, [{"canonical_original_id": "o1", "simplification": "Gemini\n text.", "status": "ok", "model": "g"}])
    write_jsonl(openai, [{"canonical_original_id": "o1", "simplification": "bad", "status": "error", "model": "o"}])
    rows, report = prepare(pool, {"gemini": gemini, "openai": openai})
    assert [r["simple"] for r in rows] == ["Human text.", "Gemini text."]
    assert report["pre_nli_dropped"][0]["reason"] == "status_not_ok"


def test_humans_are_flagged_but_machine_rows_are_dropped():
    base = {"positive_id": "p", "canonical_original_id": "o", "model": "m", "original": "O",
            "simple": "S", "split": "train", "nli_original_to_simple": {"entailment": .4},
            "nli_simple_to_original": {"entailment": .2}}
    kept, dropped, report = select([{**base, "positive_source": "human"},
                                    {**base, "positive_id": "p2", "positive_source": "gemini"}], .5)
    assert len(kept) == len(dropped) == 1
    assert kept[0]["filter"]["decision"] == "keep_human_flagged"
    assert report["human_flag_rate"] == 1.0


def test_whitespace_normalization():
    assert normalize(" a\n\tb  ") == "a b"
