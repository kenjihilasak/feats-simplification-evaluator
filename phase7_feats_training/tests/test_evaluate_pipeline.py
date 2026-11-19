import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from evaluate_pipeline import grouped_s1_metrics, load_s1


class PipelineEvaluationTests(unittest.TestCase):
    def test_s1_pairwise_and_tau(self):
        case = {"axis": "OMIT", "versions": {"X": "a", "Y": "b", "Z": "c"},
                "human_scores": {"X": 0, "Y": 1, "Z": 2}, "model_scores": {"X": .1, "Y": .2, "Z": .3}}
        result = grouped_s1_metrics([case])["OMIT"]
        self.assertEqual(result["pairwise_agreement"], 1.0)
        self.assertEqual(result["kendall_tau"], 1.0)

    def test_load_s1_joins_hidden_key_and_answer(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "items.jsonl").write_text(json.dumps({"case_id": "S1", "axis": "COMP", "format": "pair",
                "original": "o", "versions": {"X": "x", "Y": "y"}}) + "\n")
            (root / "keys.json").write_text(json.dumps([{"case_id": "S1", "axis": "COMP", "canonical_original_id": "o1"}]))
            (root / "export.jsonl").write_text(json.dumps({"case_id": "S1", "state": "submitted",
                "human_final": {"choice": "Y"}}) + "\n")
            rows = load_s1([(root / "items.jsonl", root / "keys.json")], root / "export.jsonl")
            self.assertEqual(rows[0]["human_scores"], {"X": 0.0, "Y": 1.0})


if __name__ == "__main__":
    unittest.main()
