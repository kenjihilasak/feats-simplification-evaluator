import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from train_pipeline_model import prompt, smoke_selection, validation_metrics


class PipelineTrainingTests(unittest.TestCase):
    def test_prompt_variants(self):
        row = {"axis": "OMIT", "original": "Original", "candidate": "Candidate"}
        self.assertTrue(prompt(row, "A").startswith("Axis: OMIT"))
        self.assertNotIn("OMIT", prompt(row, "B"))

    def test_smoke_selection_preserves_groups(self):
        rows = []
        for axis in ("OMIT", "MEANING"):
            for group in range(4):
                for score in (1.0, 0.3):
                    rows.append({"group_id": f"{axis}-{group}", "axis": axis, "target_score": score})
        train, dev = smoke_selection(rows, 10, 1)
        for selected in (train, dev):
            counts = {gid: sum(r["group_id"] == gid for r in selected) for gid in {r["group_id"] for r in selected}}
            self.assertTrue(all(value == 2 for value in counts.values()))

    def test_validation_metrics(self):
        rows = [{"group_id": "g", "axis": "OMIT", "target_score": x} for x in (1.0, 0.6, 0.3)]
        result = validation_metrics(rows, [0.9, 0.5, 0.1])
        self.assertAlmostEqual(result["kendall_tau"], 1.0)
        self.assertAlmostEqual(result["per_axis"]["OMIT"]["pairwise_agreement"], 1.0)


if __name__ == "__main__":
    unittest.main()
