from ambiguity_selector import select


def cell(row, col, value, row_label, column_label):
    return {"row": row, "col": col, "value": value, "row_label": row_label, "column_label": column_label}


def test_omitted_column_selector_preserves_all_values_in_table_order():
    cells = [
        cell(2, 2, "15", "Delay [ms]", "Case 2"),
        cell(2, 1, "10", "Delay [ms]", "Case 1"),
        cell(3, 1, "4", "Jitter [ms]", "Case 1"),
        cell(2, 3, "18", "Delay [ms]", "Case 3"),
    ]
    assert select("What is the delay?", cells) == {
        "status": "ambiguous",
        "candidates": [
            {"row": 2, "col": 1, "value": "10"},
            {"row": 2, "col": 2, "value": "15"},
            {"row": 2, "col": 3, "value": "18"},
        ],
    }


def test_explicit_and_missing_nested_selectors():
    cells = [
        cell(3, 1, "35", "Power", "Case 1 / DL"),
        cell(3, 2, "37", "Power", "Case 1 / UL"),
        cell(3, 3, "31", "Power", "Case 2 / DL"),
        cell(3, 4, "19", "Power", "Case 2 / UL"),
    ]
    assert select("What is the power for Case 1?", cells)["status"] == "ambiguous"
    assert select("What is the power for Case 2 with UL?", cells) == {
        "status": "single",
        "candidates": [{"row": 3, "col": 4, "value": "19"}],
    }
    assert select("What is the power for Case 7?", cells)["status"] == "unresolved"


def test_metric_column_and_omitted_row_selector_with_repeated_value():
    cells = [
        cell(3, 1, "12.0 dB", "Profile A", "Gain"),
        cell(4, 1, "12 dB", "Profile B", "Gain"),
        cell(5, 1, "—", "Profile C", "Gain"),
    ]
    assert select("What is the gain?", cells) == {
        "status": "single",
        "candidates": [
            {"row": 3, "col": 1, "value": "12.0 dB"},
        ],
    }


def test_unrelated_metrics_and_non_lookup_requests():
    cells = [cell(1, 1, "23", "Delay", "Case 1"), cell(1, 2, "45", "Delay", "Case 2")]
    assert select("What is the power for Case 1?", cells)["status"] == "unresolved"
    assert select("What is the delay?", []) == {"status": "unsupported", "candidates": []}
    assert select("What is the difference between the two delay values?", cells)["status"] == "unsupported"


def test_reported_gain_resolves_target_case_independently_of_baseline():
    cells = [
        cell(2, 1, "0", "5% user throughput gain [%]", "20% / Case 3"),
        cell(2, 2, "-67.97", "5% user throughput gain [%]", "20% / Case 5"),
        cell(2, 3, "0", "5% user throughput gain [%]", "50% / Case 3"),
        cell(2, 4, "-81.15", "5% user throughput gain [%]", "50% / Case 5"),
    ]
    question = "What is the percentage gain in 5% user throughput in Case 5 compared to Case 3?"
    assert select(question, cells) == {
        "status": "ambiguous",
        "candidates": [
            {"row": 2, "col": 2, "value": "-67.97"},
            {"row": 2, "col": 4, "value": "-81.15"},
        ],
    }
