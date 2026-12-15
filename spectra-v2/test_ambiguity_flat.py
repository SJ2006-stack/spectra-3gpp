from ambiguity_flat import cells


def test_stacked_headers_and_data_coordinates():
    doc = {
        "id": "source",
        "text": "  Table A.1–2b: Gains",
        "table": (
            "| Frequency [MHz] | Gain | Gain |\n"
            "| | Case 1 | Case 2 |\n"
            "| 12 | 5 | |\n"
            "| | 7 | 8 | 9 |"
        ),
    }
    assert cells(doc) == [
        dict(row=2, col=1, value="5", row_label="12 mhz", column_label="Gain / Case 1"),
        dict(row=3, col=1, value="7", row_label="Row 4", column_label="Gain / Case 1"),
        dict(row=3, col=2, value="8", row_label="Row 4", column_label="Gain / Case 2"),
        dict(row=3, col=3, value="9", row_label="Row 4", column_label="Column 4"),
    ]


def test_only_numbered_captions_qualify():
    table = "| Name | Value |\n| A | 1 |"
    assert cells({"text": "See Table 1-1", "table": table}) == []
    assert cells({"text": "Table of gains", "table": table}) == []
    assert cells({"text": "Table 1-1", "table": "No pipe rows"}) == []
