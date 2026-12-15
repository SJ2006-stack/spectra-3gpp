import json
import unittest

from scoring import judge_messages, judge_score, normalized_score, strict_score


class ScoringTests(unittest.TestCase):
    def test_strict_status_and_normalization(self):
        self.assertTrue(strict_score(" Ａ  B. ", "a b"))
        self.assertFalse(strict_score("a", "a", status="abstain"))
        self.assertIsNone(strict_score("a", " "))

    def test_numeric_formatting_and_rounding(self):
        self.assertTrue(normalized_score("2.346 (dB)", "2.35 dB"))
        self.assertTrue(normalized_score("2.25 dB", "2.3 dB"))
        self.assertTrue(normalized_score("2.5", "2.5 ns", question="What is the delay in ns?"))
        self.assertTrue(normalized_score("3", "Tap 3", question="Which Tap is active?"))
        self.assertFalse(normalized_score("3.4", "Tap 3", question="Which Tap is active?"))

    def test_conflicts_and_conditions(self):
        for candidate, gold in [
            ("8 dB", "8 Mbps"),
            ("8 (ns)", "8 (ms)"),
            ("8 (uplink)", "8 (downlink)"),
            ("8", "8 (uplink)"),
            ("Source 8", "Tap 8"),
            ("1,000", "1"),
            ("2.24 dB", "2.3 dB"),
            ("2 dB at 4 GHz", "2 dB at 3 GHz"),
        ]:
            with self.subTest(candidate=candidate, gold=gold):
                self.assertFalse(normalized_score(candidate, gold))
        self.assertFalse(normalized_score("8", "8 ns"))
        self.assertFalse(normalized_score("8", "8", status="error"))

    def test_unordered_lists_preserve_multiplicity(self):
        self.assertTrue(normalized_score("B; A; A", "A, A and B"))
        self.assertTrue(normalized_score("3.02 ns; 1.97 ns", "2.0 ns and 3.0 ns"))
        self.assertFalse(normalized_score("B and A", "A, A and B"))
        self.assertFalse(normalized_score("3 ns and 2 dB", "2 ns and 3 dB"))

    def test_judge_interface(self):
        messages = judge_messages("question", "gold", "candidate")
        self.assertEqual(json.loads(messages[1]["content"]),
                         {"question": "question", "gold": "gold", "candidate": "candidate"})
        self.assertTrue(judge_score("CORRECT\n"))
        self.assertFalse(judge_score("INCORRECT"))
        with self.assertRaises(ValueError):
            judge_score("CORRECT because...")
        with self.assertRaises(ValueError):
            judge_messages("question", " ", "candidate")
