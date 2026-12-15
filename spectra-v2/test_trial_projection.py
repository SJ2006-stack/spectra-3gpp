import unittest

import trial_projection
import trial_windows


class ProjectionTest(unittest.TestCase):
    doc = dict(title="TR 1 - example", release="R17", text="Traffic", table="""
| Offered Traffic Per Cell | 2 | 2 | 4 | 4 |
| Aerial UE Ratio Case | Case 1 | Case 2 | Case 1 | Case 2 |
| Mean | 11 | 12 | 21 | 22 |
| Gain | 9 | | 8 | 7 |
""" + "| µ | α | β | γ | δ |\n" * 200)

    def test_repeated_cases(self):
        text = trial_projection.compact(self.doc, "Mean for Case 2?")
        for part in ("TR 1 · R17", "Cell | 2 | 4", "Case | Case 2 | Case 2",
                     "Mean | 12 | 22", "Gain |  | 7"):
            self.assertIn(part, text)
        self.assertNotIn("Case 1", text)

    def test_fallback(self):
        for query in ("Mean", "Case 3", "Case 1 and 2"):
            self.assertEqual(trial_projection.compact(self.doc, query),
                             trial_windows.compact(self.doc, query))

    def test_budget(self):
        doc = dict(self.doc, table=self.doc["table"] + "| µ | α | β | γ | δ |\n" * 200)
        self.assertLessEqual(len(trial_projection.compact(doc, "Case 2").encode()), 1100)
