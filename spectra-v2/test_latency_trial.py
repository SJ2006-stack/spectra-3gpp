import asyncio
from types import SimpleNamespace

import pytest

from corpus import ROOT, questions
from latency_trial import CachedAdjacency, compare, load_frozen, percentiles


def test_frozen_replay_covers_the_corpus():
    cases = [(key, question) for key, question, _, _ in questions()]
    groups, fingerprint = load_frozen(ROOT / "frozen/retrieval.jsonl", cases)

    assert len(fingerprint) == 64
    assert len(groups["graph"]) == len(groups["graph_off"]) == 523
    assert percentiles([row["latency_ms"] for row in groups["graph"].values()]) == {
        "p50_ms": 573.86, "p95_ms": 7121.11,
    }


def test_cache_preserves_row_order_and_multiplicity_and_bounds_reuse():
    class Store:
        async def run_cypher(self, query, params):
            key = params["keys"][0]
            return SimpleNamespace(rows=[{"id": key}, {"id": key}, {"id": -key}])

    async def run():
        cache = CachedAdjacency(Store(), max_entries=2, max_rows=5)
        first = await cache._read("read", {"ns": "test", "keys": [1]})
        first.rows[0]["id"] = 99
        repeated = await cache._read("read", {"keys": [1], "ns": "test"})
        assert repeated.rows == [{"id": 1}, {"id": 1}, {"id": -1}]
        await cache._read("read", {"keys": [2], "ns": "test"})
        await cache._read("read", {"keys": [1], "ns": "test"})
        assert (cache.hits, cache.misses, cache.rows) == (1, 3, 3)

    asyncio.run(run())


def test_failed_reads_are_never_reused():
    class Store:
        async def run_cypher(self, query, params):
            raise ValueError("failed read")

    async def run():
        cache = CachedAdjacency(Store())
        for _ in range(2):
            with pytest.raises(ValueError, match="failed read"):
                await cache._read("read", {"keys": [1]})
        assert (cache.hits, cache.misses) == (0, 2)

    asyncio.run(run())


def test_compare_reports_order_changes_and_restores_binding():
    module = SimpleNamespace(_graph=None)
    baseline = object()
    candidate = SimpleNamespace(hits=1, misses=1)
    original = ["a", "b", "c", "d", "e"]
    swapped = ["b", "a", "c", "d", "e"]
    cases = [("id", "question")]
    frozen = {"graph": {"id": {"ids": original}}}

    async def rank(question, arm):
        assert (question, arm) in {("question", "graph"), ("question", "graph_off")}
        return (swapped if module._graph is candidate else original), {}

    result = asyncio.run(compare(cases, frozen, rank, baseline, candidate, module))

    assert result["differences"] == {
        "cached_vs_fresh": [dict(id="id", expected=original, actual=swapped)],
        "fresh_vs_frozen": [],
        "cached_vs_frozen": [dict(id="id", expected=original, actual=swapped)],
    }
    assert module._graph is None
