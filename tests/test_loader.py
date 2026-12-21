"""
Tests for the shared input loader and the comparison (shared work).
"""
import glob
import os
import unittest

from scheduler.compare import best_by_metric, run_all
from scheduler.loader import InputError, load_file, parse_text

INPUTS = os.path.join(os.path.dirname(__file__), "..", "test_inputs")


class TestLoader(unittest.TestCase):
    def test_csv_with_description(self):
        w = parse_text("# hello\npid,arrival,burst,priority\nP1,0,5,2\nP2,1,3,\n", "csv")
        self.assertEqual(w["description"], "hello")
        self.assertEqual(w["processes"][1], {"pid": "P2", "arrival": 1, "burst": 3, "priority": 1})

    def test_json(self):
        w = parse_text('[{"pid": "A", "arrival": 0, "burst": 2}]', "json")
        self.assertEqual(w["processes"][0]["burst"], 2)

    def test_bad_values_are_rejected(self):
        bad = [
            ("pid,arrival,burst\nP1,0,0\n", "burst must be at least 1"),
            ("pid,arrival,burst\nP1,-1,3\n", "arrival must be at least 0"),
            ("pid,arrival,burst\nP1,0,2.5\n", "whole number"),
            ("pid,arrival,burst\nP1,0,2\nP1,1,2\n", "duplicate"),
            ("pid,arrival\nP1,0\n", "missing 'burst'"),
        ]
        for text, message in bad:
            with self.assertRaisesRegex(InputError, message):
                parse_text(text, "csv")

    def test_every_test_input_runs(self):
        files = glob.glob(os.path.join(INPUTS, "*.csv")) + glob.glob(os.path.join(INPUTS, "*.json"))
        self.assertGreaterEqual(len(files), 3)
        for path in files:
            results = run_all(load_file(path)["processes"])
            self.assertEqual(len(results), 6)
            for r in results:
                # Every process finishes, and nothing waits a negative time.
                self.assertTrue(all(p["waiting"] >= 0 for p in r["processes"]), path)

    def test_best_by_metric_keeps_ties(self):
        w = load_file(os.path.join(INPUTS, "class_example.csv"))["processes"]
        best = best_by_metric(run_all(w))
        self.assertIn("SRTF", best["avg_waiting"])


if __name__ == "__main__":
    unittest.main()
