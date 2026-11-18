from phase6_degraded_corpus.src.generation.build_degradation_smoke import sample


def test_sample_requires_all_sources_and_is_deterministic():
    rows = []
    for oid in ("a", "b"):
        for source in ("human", "gemini", "openai"):
            rows.append({"canonical_original_id": oid, "positive_source": source, "split": "train"})
    rows.append({"canonical_original_id": "missing", "positive_source": "human", "split": "train"})
    got = sample(rows, 7, 1)
    assert len(got) == 3
    assert {r["positive_source"] for r in got} == {"human", "gemini", "openai"}
    assert sample(rows, 7, 1) == got
