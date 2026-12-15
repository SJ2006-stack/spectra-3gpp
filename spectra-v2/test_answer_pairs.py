import unittest

from answer_pairs import exact_mcnemar, summarize


class AnswerPairsTests(unittest.TestCase):
    def test_exact_probability(self):
        self.assertEqual(exact_mcnemar(0, 0), 1.0)
        self.assertEqual(exact_mcnemar(2, 2), 1.0)
        self.assertEqual(exact_mcnemar(4, 0), 0.125)
        self.assertEqual(exact_mcnemar(1, 4), 0.375)
        self.assertEqual(exact_mcnemar(4, 1), 0.375)

    def test_pairs_map_citations_and_skip_unlabeled_questions(self):
        references = [("a", "prompt a", "yes", "target"), ("b", "prompt b", "", "target")]
        rows = []
        for qid, question, _, _ in references:
            for arm, answer, citations in [
                ("graph", "YES", [1]),
                ("graph_off", "yes", [0]),
                ("vector", "no", [1]),
            ]:
                rows.append(dict(id=qid, question=question, arm=arm, answer=answer,
                                 citations=citations, ids=["other", "target"], status="ok",
                                 fingerprint="run"))
        scores = summarize(rows, references, str.casefold)
        self.assertEqual((scores["questions"], scores["labeled"]), (2, 1))
        structure = scores["comparisons"]["structure"]
        self.assertEqual(structure["accuracy"]["ties"], 1)
        self.assertEqual(structure["verified_accuracy"]["wins"], 1)
        self.assertEqual(scores["comparisons"]["vector"]["accuracy"]["wins"], 1)
        with self.assertRaisesRegex(ValueError, "complete answer pairs"):
            summarize(rows[:-1], references, str.casefold)
