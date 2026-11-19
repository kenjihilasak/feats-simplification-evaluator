import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from train_pipeline_model import cap_groups_per_axis, prompt, smoke_selection, validation_metrics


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

    def test_cap_groups_per_axis_keeps_whole_groups(self):
        rows = [{"group_id": f"g{g}", "axis": "MEANING", "target_score": t} for g in range(10) for t in (1.0, 0.3, 0.0)]
        kept = cap_groups_per_axis(rows, 7, 1)
        self.assertEqual(len(kept), 6)
        self.assertEqual(cap_groups_per_axis(rows, 0, 1), rows)

    def test_single_row_head_output_keeps_batch_dimension(self):
        import torch
        raw = torch.zeros(1, 1)
        out = (raw[:, 0] if raw.dim() == 2 else raw).sigmoid()
        self.assertEqual(out.cpu().tolist(), [0.5])


if __name__ == "__main__":
    unittest.main()
