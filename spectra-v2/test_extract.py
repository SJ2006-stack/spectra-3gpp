from extract import extract


def test_extracts_numeric_cell_with_explicit_throughput_unit():
    table = """| Case | Mean throughput [Mbps] |
| Case 1 | 12.40 |
| Case 2 | 8.7 |"""
    question = "What is the mean throughput for Case 1?"
    assert extract(question, {"table": table}, table, "12.4") == ("12.40 Mbps", 1, 1)


def test_keeps_cell_unit_and_normalizes_minus_sign():
    table = """| Parameter | Value |
| Receiver sensitivity | −90 dBm |"""
    question = "What is the receiver sensitivity?"
    assert extract(question, {"table": table}, table, "-90") == ("-90 dBm", 1, 1)


def test_requires_complete_row_and_header_in_visible_evidence():
    table = """| Parameter | Value |
| Receiver sensitivity | -90 dBm |"""
    question = "What is the receiver sensitivity?"
    assert extract(question, {"table": table}, table.splitlines()[1], "-90") is None
    assert extract(question, {"table": table}, table[:-4], "-90") is None


def test_abstains_for_ambiguous_columns_even_if_some_rows_are_hidden():
    table = """| Case | Mean throughput [Mbps] |
| Case 1 | 12 |
| Case 1 | 8 |"""
    question = "What is the mean throughput for Case 1?"
    assert extract(question, {"table": table}, table.rsplit("\n", 1)[0], "12") is None


def test_abstains_for_non_scalar_answers():
    table = "| Parameter | Value |\n| Receiver sensitivity | -90 dBm |"
    assert extract("What is the receiver sensitivity?", {"table": table}, table, "It depends") is None


def test_checks_grouped_conditions_and_preserves_reported_precision():
    table = """| Offered Traffic Per Cell [Mbps] | 2.4 | 4.2 | 4.2 |
| Aerial UE Ratio Case | Case 5 | Case 1 | Case 5 |
| Mean throughput [Mbps] | 8.30 | 8.20 | 6.40 |
| Mean throughput gain [%] | 10 | 20 | 30 |"""
    question = "For Case 5 with 4.2 Mbps offered traffic, what is the mean throughput?"
    assert extract(question, {"table": table}, table, "6.4") == ("6.40 Mbps", 2, 3)
    assert extract(question, {"table": table}, table, "8.3") is None
    assert extract(question, {"table": table}, table, "") is None


def test_abstains_when_requested_unit_or_reader_unit_disagrees():
    table = """| Case | Channel bandwidth (MHz) |
| Case 1 | 20.00 |"""
    assert extract("What is the channel bandwidth in kHz for Case 1?", {"table": table}, table, "20") is None
    assert extract("What is the channel bandwidth for Case 1?", {"table": table}, table, "20 kHz") is None
    assert extract("What is the channel bandwidth for Case 1?", {"table": table}, table, "20 MHz") == ("20.00 MHz", 1, 1)


def test_abstains_when_value_conflicts_with_column_unit():
    table = """| Case | Channel bandwidth [MHz] |
| Case 1 | 20 kHz |"""
    assert extract("What is the channel bandwidth for Case 1?", {"table": table}, table, "20 kHz") is None


def test_direct_lookup_requires_a_scalar_and_visible_conditions():
    table = """| Case | Carrier frequency |
| Case SC3 | 2.00 GHz |
| Case SC4 | 20.00 GHz |"""
    question = "What is the carrier frequency for Case SC4?"
    assert extract(question, {"table": table}, table, "") == ("20.00 GHz", 2, 1)
    assert extract(question, {"table": table}, table.rsplit("\n", 1)[0], "") is None


def test_does_not_ignore_unmatched_explicit_conditions():
    table = """| Offered Traffic Per Cell [Mbps] | 2.4 | 4.2 |
| Aerial UE Ratio Case | Case 5 | Case 5 |
| Mean throughput [Mbps] | 8.30 | 6.40 |"""
    assert extract("What is the mean throughput for Case 5 with offered traffic of 8 Mbps?", {"table": table}, table, "6.4") is None
    assert extract("What is the mean throughput for Case 7 with offered traffic of 4.2 Mbps?", {"table": table}, table, "6.4") is None
