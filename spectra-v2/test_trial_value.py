from trial_value import refine


def test_direct_metric():
    doc = {"table": "| Case | Throughput [Mbps] | Throughput gain [%] |\n| A | 1.20 | −4 |"}
    assert refine("Mean throughput for A?", doc, 1, 1, "1.20") == "1.20 Mbps"
    assert refine("Throughput gain for A?", doc, 1, 2, "−4") == "-4%"
    assert refine("Throughput for A in Mbps?", doc, 1, 1, "1.20") == "1.20"
    assert refine("Throughput for A?", doc, 1, 1, "2") == "2"


def test_qualifiers():
    doc = {"table": "| Case | Delay |\n| A | 3 ms (Note 2) |\n| B | <4 ms |"}
    assert refine("Delay?", doc, 1, 1, "3 ms (Note 2)") == "3 ms"
    assert refine("Delay, number only?", doc, 1, 1, "3 ms (Note 2)") == "3"
    assert refine("Delay?", doc, 2, 1, "<4 ms") == "<4 ms"
