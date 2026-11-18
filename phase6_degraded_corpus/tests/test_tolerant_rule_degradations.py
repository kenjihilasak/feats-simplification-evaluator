import spacy

from phase6_degraded_corpus.src.generation.build_tolerant_rule_degradations import (
    choose_sites, legacy_rejection, local_ops, tolerant_sites,
)
from phase6_degraded_corpus.src.selection.select_fose_pools import structural_features


def nlp():
    return spacy.load("en_core_web_sm", disable=["ner"])


def test_tolerant_alignment_recovers_sites_across_sentence_split():
    original = "Volans is an ancient constellation in the southern sky with a formal catalogue name."
    simple = "Volans is an old group of stars. It is in the southern sky."
    model = nlp()
    ops = local_ops(original, simple, model)
    sites = tolerant_sites("SYN", original, simple, model, ops=ops)
    left, right = structural_features(original, simple)["left"], structural_features(original, simple)["right"]
    assert any(left[i1:i2] == ["ancient"] and right[j1:j2] == ["old"] for i1, i2, j1, j2 in sites)


def test_legacy_rejection_explains_every_ineligible_axis():
    model = nlp()
    reason = legacy_rejection("OMIT", "Cats have soft fur and long whiskers.", "Cats are small pets.", model)
    assert reason in {"overlap_below_0.4", "too_many_edit_blocks", "omit_has_positive_insertion", "no_axis_specific_site"}


def test_choose_sites_rejects_overlapping_candidates():
    sites = [(1, 2, 3, 4), (2, 3, 3, 4), (4, 5, 6, 7)]
    chosen = choose_sites(sites, "SYN", 9, "pair")
    assert len(chosen) == 2
    assert chosen[0][2:4] != chosen[1][2:4]
