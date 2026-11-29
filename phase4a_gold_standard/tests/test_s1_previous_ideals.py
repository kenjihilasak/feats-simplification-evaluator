import tempfile
import unittest
from pathlib import Path

from phase4a_gold_standard.backend.s1_database import S1Database


class PreviousIdealTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = S1Database(Path(self.tmp.name) / "s1.sqlite3")
        self.db.initialise()
        item = {"format": "pair", "original": "The cat  sat.", "versions": {"X": "a", "Y": "b"}}
        self.db.import_items([item | {"case_id": "A", "axis": "SYN"}, item | {"case_id": "B", "axis": "EXPL"},
                              item | {"case_id": "C", "axis": "MOD", "original": "Another sentence."}], "rev")
        self.db.import_items([item | {"case_id": "D", "axis": "SYN"}], "other")

    def tearDown(self):
        self.tmp.cleanup()

    def test_same_original_shows_the_reviewers_ideal_from_another_item(self):
        self.db.save("A", "rev", {"ideal_simplification": "The cat sat down."}, 0, False)
        self.db.save("D", "other", {"ideal_simplification": "Not mine."}, 0, False)
        found = self.db.get("B", "rev")["previous_ideals"]
        self.assertEqual(found, [{"case_id": "A", "axis": "SYN", "state": "draft", "ideal_simplification": "The cat sat down."}])

    def test_no_suggestion_for_the_item_itself_or_other_sentences(self):
        self.db.save("A", "rev", {"ideal_simplification": "The cat sat down."}, 0, False)
        self.assertEqual(self.db.get("A", "rev")["previous_ideals"], [])
        self.assertEqual(self.db.get("C", "rev")["previous_ideals"], [])


if __name__ == "__main__":
    unittest.main()
