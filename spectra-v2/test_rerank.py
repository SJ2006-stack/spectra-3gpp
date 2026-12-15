from rerank import rerank


def test_constraints_promote_matching_axis():
    docs = {
        "partial": {"table": "| Case | Case 3 | Case 5 |\n| Traffic | 2.02 Mbps | 3.6 Mbps |"},
        "aligned": {"table": "| Case | Case 5 | Case 3 |\n| Traffic | 2.02 Mbps | 3.6 Mbps |"},
    }
    assert rerank("What is the gain for Case 5 at 2.02 Mbps?", docs, docs) == [
        "aligned", "partial",
    ]


def test_table_reference_promotes_caption_match():
    docs = {
        "reference": {"text": "See Table A.1-1 for details."},
        "definition": {"text": "Table A.1-1: Configuration", "table": "| Field | Value |"},
    }
    assert rerank("What is in Table A.1-1?", docs, docs) == ["definition", "reference"]


def test_preserves_ids_and_stable_order_without_constraints():
    assert rerank("What is the antenna type?", ("b", "a", "b"), {}) == ["b", "a", "b"]
    assert rerank("What is the value for Case 1?", ["x", "y"], {}) == ["x", "y"]
    assert rerank("What is the value for Case 1?", [], {}) == []
