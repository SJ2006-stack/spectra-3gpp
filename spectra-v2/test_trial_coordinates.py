from trial_coordinates import extract


def test_stacked_conditions():
    doc = {"table": """| Offered Traffic Per Cell [Mbps] | 2 | 4 |
| Aerial UE Ratio Case | Case 3 | Case 3 |
| Mean throughput [Mbps] | 1.50 | 3.70 |"""}
    question = "What is the mean throughput for Case 3"
    assert extract(question + "?", doc) is None
    assert extract(question + " with 4 Mbps offered traffic per cell?", doc) == ("3.70", 2, 2)
    assert extract(question + " with 6 Mbps offered traffic per cell?", doc) is None


def test_scenario_statistic_and_angle():
    doc = {"table": """| Scenarios | Scenarios | Rural LOS | Rural LOS |
| Scenarios | Scenarios | 10° | 20° |
| Delay spread | μlgDS | −7.50 | -6.1 |
| Delay spread | σlgDS | 0.2 | 0.4 |"""}
    q = "What is the mean delay spread for Rural LOS at 10 degrees?"
    assert extract(q, doc) == ("-7.50", 2, 2)
    assert extract(q.replace("mean", "standard deviation"), doc) == ("0.2", 3, 2)
    assert extract(q.replace("LOS", "NLOS"), doc) is None
    assert extract(q.replace("mean", ""), doc) is None
    assert extract(q, {"table": doc["table"].replace("20°", "10°")}) is None
