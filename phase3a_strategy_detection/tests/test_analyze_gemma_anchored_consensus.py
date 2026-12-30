from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
import sys

import pytest


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from analyze_gemma_anchored_consensus import confirming_models


def test_strict_and_inclusive_confirmation_differ() -> None:
    predictions = {
        "exact": SimpleNamespace(codes=frozenset({"SYN"})),
        "inclusive": SimpleNamespace(codes=frozenset({"SYN", "OMIT"})),
        "unrelated": SimpleNamespace(codes=frozenset({"OMIT"})),
    }
    assert confirming_models(predictions, "SYN", "strict") == ["exact"]
    assert confirming_models(predictions, "SYN", "inclusive") == [
        "exact",
        "inclusive",
    ]


def test_unknown_confirmation_variant_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown consensus variant"):
        confirming_models({}, "SYN", "unknown")
