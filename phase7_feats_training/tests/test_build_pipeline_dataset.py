import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from build_pipeline_dataset import choose_groups, leakage_audit, normalized_similarity


class PipelineDatasetTests(unittest.TestCase):
    def test_group_sampling_never_splits_groups(self):
        rows = ([{"group_id": "a", "x": i} for i in range(3)] +
                [{"group_id": "b", "x": i} for i in range(2)])
        selected = choose_groups(rows, 3, 7)
        counts = {gid: sum(r["group_id"] == gid for r in selected) for gid in {r["group_id"] for r in selected}}
        self.assertIn(counts, ({"a": 3}, {"b": 2}))

    def test_leakage_exact_and_near(self):
        rows = [{"canonical_original_id": "a", "original": "One two three"},
                {"canonical_original_id": "b", "original": "red blue green yellow"}]
        result = leakage_audit(rows, ["ONE, two three!", "red blue green yellow black"], 0.8)
        self.assertFalse(result["passed"])
        self.assertEqual(len(result["exact_hits"]), 1)
        self.assertEqual(len(result["near_duplicate_hits"]), 1)

    def test_near_copy_similarity(self):
        self.assertGreaterEqual(normalized_similarity("Hello   world.", "hello world."), 0.9)


if __name__ == "__main__":
    unittest.main()
