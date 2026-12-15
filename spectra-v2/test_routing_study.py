import unittest

from routing_study import route, study


def record(identifier, question, arm, answer, *, citations=(0,), latency=100):
    return {
        "id": identifier, "question": question, "arm": arm, "answer": answer,
        "citations": citations, "status": "ok", "ids": ["target", "other"],
        "latency_ms": latency, "retrieval_ms": 10, "usd": 0.001,
        "model": "test-model", "fingerprint": "test-config",
    }


class RoutingStudyTest(unittest.TestCase):
    def test_question_only_rule(self):
        for word in ("TABLE", "Annex", "clause", "section", "figure"):
            self.assertEqual(route(f"What does {word} 1 require?"), "graph")
        self.assertEqual(route("What is the tablecloth intersection?"), "graph_off")

    def test_paired_metrics_and_blank_labels(self):
        population = [
            ("a", "Table 1?", "Yes.", "target"),
            ("b", "How far?", "5 km", "target"),
            ("c", "Section 2?", "", "target"),
        ]
        records = [
            record("a", "Table 1?", "graph", "YES", citations=(1,), latency=200),
            record("a", "Table 1?", "graph_off", "No"),
            record("b", "How far?", "graph", "6 km"),
            record("b", "How far?", "graph_off", "5 km"),
            record("c", "Section 2?", "graph", "Yes", latency=300),
            record("c", "Section 2?", "graph_off", "No"),
        ]
        result = study(population, records)
        routed = result["policies"]["routed"]
        self.assertEqual(result["scorable"], 2)
        self.assertEqual(result["routing"], {"graph": 2, "graph_off": 1})
        self.assertEqual(routed["accuracy"], 1)
        self.assertEqual(routed["verified_accuracy"], 0.5)
        self.assertEqual(routed["mean_latency_ms"], 200)
        self.assertEqual(routed["p95_latency_ms"], 300)
        self.assertEqual(routed["total_usd"], 0.003)
        self.assertEqual(result["routed_vs_baselines"]["always_graph_off"]["accuracy"],
                         {"wins": 1, "losses": 0, "ties": 1})
        with self.assertRaisesRegex(ValueError, "complete answer pair"):
            study(population, records[:-1])


if __name__ == "__main__":
    unittest.main()
