import asyncio
from types import SimpleNamespace

import pytest

from cell_batches import CellBatches
from graph_engine import _CELL_TRAVERSAL


class FakeGraph:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    async def run_cypher(self, query, params):
        self.calls.append((query, params))
        response = next(self.responses)
        if isinstance(response, Exception):
            raise response
        return SimpleNamespace(rows=response)


def test_table_batches_keep_every_row_and_split_a_timed_out_table():
    graph = FakeGraph([
        [{"passage": "first"}],
        RuntimeError("query stream deadline elapsed"),
        [{"anchor_key": 31}, {"anchor_key": 32}],
        [{"passage": "second"}],
        RuntimeError("query stream deadline elapsed"),
        [{"anchor_key": 41}, {"anchor_key": 41}],
        [{"passage": "third"}, {"passage": "third"}],
    ])
    query = _CELL_TRAVERSAL.format(seek="t.id IN $keys")
    result = asyncio.run(CellBatches(graph).run_cypher(query, {"ns": "test", "keys": [1, 2]}))
    assert [row["passage"] for row in result.rows] == ["first", "second", "third", "third"]
    assert graph.calls[2][1]["keys"] == [2]
    assert "MATCH (t:Entity)-[at_row:RELATES]->(r:Entity)" in graph.calls[2][0]
    assert "t.id IN $keys" in graph.calls[-1][0]
    assert "r.id IN $row_keys" in graph.calls[-1][0]
    assert "c.id IN $cell_keys" in graph.calls[-1][0]
    assert graph.calls[-1][1] == {"ns": "test", "keys": [2], "row_keys": [32], "cell_keys": [41]}


def test_row_anchor_deadline_splits_by_cell():
    graph = FakeGraph([
        RuntimeError("query timeout"),
        [{"anchor_key": 41}],
        [{"passage": "first"}, {"passage": "second"}],
    ])
    query = _CELL_TRAVERSAL.format(seek="r.id IN $keys")
    result = asyncio.run(CellBatches(graph).run_cypher(query, {"ns": "test", "keys": [1]}))
    assert result.rows == [{"passage": "first"}, {"passage": "second"}]
    assert "MATCH (r:Entity)-[at_cell:RELATES]->(c:Entity)" in graph.calls[1][0]
    assert "r.id IN $keys" in graph.calls[-1][0]
    assert graph.calls[-1][1] == {"ns": "test", "keys": [1], "row_keys": [1], "cell_keys": [41]}


def test_unrelated_error_propagates():
    graph = FakeGraph([RuntimeError("unrelated error")])
    query = _CELL_TRAVERSAL.format(seek="t.id IN $keys")
    with pytest.raises(RuntimeError, match="unrelated error"):
        asyncio.run(CellBatches(graph).run_cypher(query, {"ns": "test", "keys": [1]}))
    assert len(graph.calls) == 1
