import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from score import mcnemar_exact, metrics, prediction, read_rows, score, wilson


class ScoreTests(unittest.TestCase):
    def setUp(self):
        old, new = ("1.0.0", "10"), ("1.1.0", "20")
        same = ("1.1.0", "10")
        self.gold = {
            "a": ("pinned_old", ("a", "table"), (old, new)),
            "b": ("pinned_new", ("a", "table"), (old, new)),
            "c": ("release_only", ("a", "table"), (old, new)),
            "d": ("pinned_new", ("b", "table"), (old, same)),
            "e": ("release_only", ("b", "table"), (old, same)),
        }
        self.predictions = {
            key: prediction({"id": key, "status": status, "candidates": [
                {"version": version, "value": value} for version, value in candidates
            ]})
            for key, status, candidates in (
                ("a", "single", [(None, " １０ ")]),
                ("b", "single", [old]),
                ("c", "ambiguous", [(None, "10"), (None, "20")]),
                ("d", "single", [same]),
                ("e", "ambiguous", [old, new]),
            )
        }

    def test_value_and_version_metrics(self):
        result = metrics(self.gold, self.predictions)
        self.assertEqual(result["pinned_accuracy_changed"], {"a": True, "b": False})
        self.assertEqual(result["pinned_version_and_value_accuracy_changed"], {"a": False, "b": False})
        self.assertEqual(result["pinned_accuracy_controls"], {"d": True})
        self.assertEqual(result["release_only_ambiguity_recall"], {"c": True})
        self.assertEqual(result["release_only_version_and_value_recall"], {"c": False})
        self.assertEqual(result["release_only_false_flags"], {"e": True})
        self.assertEqual(result["wrong_version_errors"], {"a": False, "b": True, "d": False})

    def test_statistics(self):
        self.assertEqual(mcnemar_exact(4, 0), 0.125)
        self.assertEqual(wilson(0, 0), None)
        self.assertAlmostEqual(wilson(5, 10)[0], 0.236593, places=6)
        report = score(self.gold, {"graph": self.predictions, "blind": self.predictions})
        comparison = report["comparisons"][0]["metrics"]["wrong_version_errors"]
        self.assertEqual(comparison["clusters"], 2)
        self.assertEqual(comparison["cluster_bootstrap95"], [0, 0])
        self.assertEqual(comparison["mcnemar_exact_p"], 1)

    def test_cli_joins_all_templates_and_rejects_missing_ids(self):
        old, new = ("1.0.0", "10"), ("1.1.0", "20")
        with tempfile.TemporaryDirectory() as directory:
            gold_path = Path(directory) / "gold.jsonl"
            prediction_path = Path(directory) / "predictions.jsonl"
            gold, predictions = [], []
            for kind, pairs in (
                ("pinned_old", [old]), ("pinned_new", [new]), ("release_only", [old, new])
            ):
                status = "single" if len(pairs) == 1 else "ambiguous"
                candidates = [{"version": version, "value": value} for version, value in pairs]
                gold.append({
                    "id": kind, "type": kind, "spec": "42.000", "table": "1",
                    "row_path": ["A"], "col_path": ["B"], "versions": [old[0], new[0]],
                    "gold_status": status, "gold_values": candidates, "source_row_ref": "fixture",
                })
                predictions.append({"id": kind, "status": status, "candidates": candidates})
            gold_path.write_text("".join(json.dumps(row) + "\n" for row in gold))
            prediction_path.write_text("".join(json.dumps(row) + "\n" for row in predictions))
            command = [
                sys.executable, str(Path(__file__).with_name("score.py")),
                str(gold_path), *([str(prediction_path)] * 3),
            ]
            result = subprocess.run(command, capture_output=True, text=True, check=True)
            report = json.loads(result.stdout)
            self.assertEqual(report["arms"]["graph"]["pinned_accuracy_changed"]["hits"], 2)
            self.assertEqual(len(report["comparisons"]), 3)
            prediction_path.write_text(json.dumps(predictions[0]) + "\n")
            invalid = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(invalid.returncode, 2)
            self.assertIn("2 missing ids", invalid.stderr)
            self.assertEqual(invalid.stdout, "")

    def test_validates_prediction_rows(self):
        raw = {"id": "x", "status": "single", "candidates": [{"value": "42", "version": None}]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "predictions.jsonl"
            row = json.dumps(raw) + "\n"
            for data, error in (
                (row * 2, "duplicate id"),
                ('{"id":"x","id":"y"}\n', "duplicate JSON key"),
                ('[]\n', "expected an object"),
                (row.replace('"single"', '"ambiguous"'), "distinct values"),
            ):
                with self.subTest(error=error):
                    path.write_text(data)
                    with self.assertRaisesRegex(ValueError, error):
                        read_rows(path, prediction)


if __name__ == "__main__":
    unittest.main()
