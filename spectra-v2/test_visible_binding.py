from visible_binding import select

LOAD = """| High Load | High Load | High Load | High Load |
| Aerial UE ratio case | Combination | RU | Aerial UE throughput [Mbps] |
| Aerial UE ratio case | Combination | RU | Mean |
| Case 5 | alpha = 1 P0 = −100 | 40% | 3.40 |
| Case 5 | alpha = 1 P0 = −100 | 40% | -2% |"""
ASK = "What is the mean aerial UE throughput for Case 5 with alpha = 1 and P0 = -100?"


def test_signed_load_and_visibility():
    doc = {"table": LOAD}
    assert select(ASK, doc, LOAD) == ("3.40", 3, 3)
    for altered in ("100", "-101", "+100"):
        assert select(ASK.replace("-100", altered), doc, LOAD) is None
    assert select(ASK, doc, LOAD.replace("3.40", "0")) is None
    assert select(ASK.replace("mean", "95%"), doc, LOAD) is None
    assert select(ASK, {"table": LOAD.replace("-2%", "4")}, LOAD) is None


def test_repeated_case_requires_disambiguation():
    table = """| Offered Traffic Per Cell [Mbps] | 5.40 | 5.40 |
| Aerial UE Ratio Case | Case 1 | Case 1 |
| RU [%] | 30 | 50 |
| Mean throughput [Mbps] | 1 | 2 |"""
    doc = {"table": table}
    q = "What is the mean throughput for Case 1 with offered traffic of 5.4 Mbps"
    assert select(q, doc, table) is None
    assert select(q + " and RU of 50%", doc, table) == ("2", 3, 2)
    assert select(q + " and RU of 40%", doc, table) is None
