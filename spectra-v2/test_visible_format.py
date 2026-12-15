from visible_format import restore


def test_visible_precision():
    table = "| Case | Rate |\n| A | −1.200 Mbps |\n| B | -1.20 Mbps |"
    doc = {"table": table}
    line = "A | −1.200 Mbps"
    assert restore("Rate?", doc, line, "−1.2 Mbps") == "-1.200 Mbps"
    for answer in ("1.2 Mbps", "-1.2", "-1.2 mbps", "-1.2 Gbps", "-1.21 Mbps"):
        assert restore("Rate?", doc, line, answer) == answer
    for excerpt in (table, line[:-1], "−1.200 Mbps"):
        assert restore("Rate?", doc, excerpt, "-1.2 Mbps") == "-1.2 Mbps"
    assert restore("Round to one decimal", doc, line, "-1.2 Mbps") == "-1.2 Mbps"


def test_integer():
    doc = {"table": "| A | 10.00 |"}
    assert restore("Value?", doc, doc["table"], "10") == "10.00"
