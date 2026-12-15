import asyncio

import execute_cells
import graph_engine as graph
from test_cells import _doc, _OfflineGraph


def _resolve(monkeypatch, question, docs, ids=None):
    by_id = {d["id"]: d for d in docs}
    monkeypatch.setattr(graph, "_graph", _OfflineGraph(docs))
    return asyncio.run(execute_cells.resolve(question, ids or list(by_id), by_id))


def test_stack_key_and_coordinates(monkeypatch):
    docs = [_doc("scs", "7.3.5-1", """
| | Coherence bandwidth (kHz) | Coherence bandwidth (kHz) |
| SCS (kHz) | Configuration type 1 | Configuration type 2 |
| 30 | 60 | 150 |
| 60 | 120 | 300 |
    """)]
    cell = _resolve(
        monkeypatch, "For a subcarrier spacing of 60 kHz, what is the coherence "
        "bandwidth for Configuration type 2?", docs,
    )
    assert (cell["id"], cell["row"], cell["col"], cell["value"]) == ("scs", 3, 2, "300")
    assert cell["path"][1::2] == ["HAS_ROW", "HAS_CELL", "IN_COLUMN", "scs"]


def test_requires_an_unambiguous_intersection(monkeypatch):
    docs = [_doc("tdl", "7.7.2-1", """
| Tap | Power (dB) | Delay |
| 1 | 0 | 0 |
| 2 | -5.6 | 25 ns |
    """)]
    assert _resolve(monkeypatch, "What is the power?", docs) is None
    cell = _resolve(monkeypatch, "What is the power for Tap #2?", docs)
    assert (cell["row"], cell["col"], cell["value"]) == (2, 1, "-5.6")


def test_reverse_lookup_uses_another_cell_in_same_row(monkeypatch):
    docs = [_doc("pdcp", "7.2.3.3-1", """
| PDCP SDU size | PDCP data rate |
| 500 Byte | 350 Mbps |
| 1500 Byte | 1049 Mbps |
    """)]
    cell = _resolve(monkeypatch, "What is the PDCP SDU size for 1049 Mbps?", docs)
    assert (cell["row"], cell["col"], cell["value"]) == (2, 0, "1500 Byte")


def test_candidate_and_table_reference_scope(monkeypatch):
    first = _doc("first", "4.2-1", "| Parameter | Values |\n| Carrier frequency | 30 GHz |")
    second = _doc("second", "4.2-2", "| Parameter | Values |\n| Carrier frequency | 60 GHz |")
    query = "What is the carrier frequency?"
    assert _resolve(monkeypatch, query, [first, second]) is None
    assert _resolve(monkeypatch, query, [first, second], ["second"])["value"] == "60 GHz"
    assert _resolve(monkeypatch, query + " In Table 4.2-1", [first, second])["value"] == "30 GHz"
