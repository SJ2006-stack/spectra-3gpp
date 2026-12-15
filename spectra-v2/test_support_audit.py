from pathlib import Path
import tempfile
import unittest

from support_audit import assess, audit, context, snapshot


class SupportAuditTest(unittest.TestCase):
    def setUp(self):
        self.doc = dict(title="", release="", section="", text="",
                        table="| Tap | Delay |\n| 2 | 0.85 |\n| 3 | 0.85 |")
        self.docs = {"table": self.doc}
        question = "What is the delay at tap 2?"
        _, digest = context(["table"], self.docs, question)
        self.trace = dict(id="q", arm="graph", status="ok", ids=["table"],
                          citations=[0], question=question, answer="0.85",
                          highlight=dict(doc_id="table", row=1, col=1),
                          context_sha256=digest, cell_verified=False)

    def test_exact_coordinates_with_repeated_value(self):
        result = assess(self.trace, self.docs)
        self.assertEqual(result["outcome"], "exact_visible_cell")
        self.assertEqual(result["visible_cell_text"], "0.85")
        self.assertTrue(result["repeated_value"])

    def test_citation_coordinate_and_exact_text_required(self):
        for changes, outcome in (
            (dict(citations=[False]), "invalid_citation"),
            (dict(highlight=dict(doc_id="other", row=1, col=1)), "locator_not_cited"),
            (dict(highlight=dict(doc_id="table", row=-1, col=1)), "invalid_coordinates"),
            (dict(answer="0.85 ms", cell_verified=True), "answer_text_mismatch"),
            (dict(context_sha256="wrong"), "context_hash_mismatch"),
            (dict(highlight=None, executed_cell=dict(row=1, col=1)), "no_locator"),
        ):
            with self.subTest(outcome=outcome):
                self.assertEqual(assess(self.trace | changes, self.docs)["outcome"], outcome)

    def test_clipped_and_duplicate_rows(self):
        for body, answer, outcome in (
            ("| 2 | " + "x" * 1500 + " |", "x" * 1500, "row_not_visible"),
            ("| 2 | 0.85 |\n| 2 | 0.85 |", "0.85", "ambiguous_row"),
        ):
            self.doc["table"] = "| Tap | Delay |\n" + body
            _, digest = context(["table"], self.docs, self.trace["question"])
            result = assess(self.trace | dict(answer=answer, context_sha256=digest), self.docs)
            self.assertEqual(result["outcome"], outcome)

    def test_benchmark_and_duplicate_graph_rows(self):
        labels = {"q": (self.trace["question"], "0.75", "table")}
        summary, _ = audit([self.trace], self.docs, labels)
        self.assertEqual(summary["exact_visible_benchmark"], {"reference_only": 1})
        with self.assertRaisesRegex(ValueError, "Duplicate graph answer"):
            audit([self.trace, self.trace], self.docs)

    def test_snapshot_ignores_in_progress_final_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "answers.jsonl"
            path.write_bytes(b'{"id":1}\n{"id":')
            self.assertEqual(snapshot(path), ([{"id": 1}], 6))


if __name__ == "__main__":
    unittest.main()
