from changed_context import frozen_summary


def test_frozen_changed_and_unchanged_context_counts():
    assert frozen_summary() == {
        "changed": {
            "questions": 105,
            "labeled": 103,
            "exact": {"graph": 42, "graph_off": 41, "wins": 5, "losses": 4, "ties": 94},
            "verified": {"graph": 38, "graph_off": 38, "wins": 4, "losses": 4, "ties": 95},
        },
        "unchanged": {
            "questions": 140,
            "labeled": 138,
            "exact": {"graph": 46, "graph_off": 46, "wins": 1, "losses": 1, "ties": 136},
            "verified": {"graph": 41, "graph_off": 41, "wins": 1, "losses": 1, "ties": 136},
        },
    }
