from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import retrieval
from retrieval import Retriever, parse_table, tokenize


class RetrievalTests(unittest.TestCase):
    def test_parse_multiline_grid_table(self):
        source = (
            "+-------+-------+\n"
            "| Type  | Value |\n"
            "| C&C   | first line\nsecond line |\n"
            "|       | 50 ms |\n"
            "+-------+-------+"
        )
        self.assertEqual(
            parse_table(source),
            (("Type", "Value"), ("C&C", "first line second line"), ("", "50 ms")),
        )

    def test_tokenize_compound_technical_terms(self):
        terms = tokenize("TR 38.811 permits Deployment-D4 below 2 GHz.")
        self.assertIn("38.811", terms)
        self.assertIn("deployment-d4", terms)
        self.assertIn("2ghz", terms)

    def test_rank_uses_cached_model_outputs(self):
        docs = [
            {
                "id": "uav",
                "title": "3GPP TR 36.777",
                "section": "Flight speeds",
                "text": "Table A.1-1: Maximum UAV airspeed",
                "table": "| Vehicle | Maximum airspeed |\n| UAV | 200 kph |",
                "release": "Release 15",
            },
            {
                "id": "harbor",
                "title": "Maritime communications",
                "section": "Network performance",
                "text": "Reliability standards for communications in harbors.",
                "table": "",
                "release": "",
            },
        ]
        question = "What is the maximum UAV airspeed in Table A.1-1?"
        original_model = retrieval.model_files().resolve()
        with tempfile.TemporaryDirectory() as directory:
            cache = Path(directory)
            (cache / "model").symlink_to(original_model, target_is_directory=True)
            with patch.object(retrieval, "CACHE", cache):
                first = Retriever(docs)
                first.warm([question, question])
                for arm in ("vector", "hybrid", "graph_off"):
                    self.assertEqual(first.rank(question, arm, 1), ["uav"])
                with patch.object(retrieval, "_Encoder", side_effect=AssertionError("cache miss")):
                    second = Retriever(reversed(docs))
                    self.assertEqual(second.rank(question, "graph_off"), ["uav", "harbor"])
                    self.assertEqual(second.rank(question, "hybrid", 0), [])

    def test_empty_corpus_and_invalid_arm(self):
        retriever = Retriever([])
        self.assertEqual(retriever.rank("question", "vector"), [])
        with self.assertRaises(ValueError):
            retriever.rank("question", "unknown")


if __name__ == "__main__":
    unittest.main()
