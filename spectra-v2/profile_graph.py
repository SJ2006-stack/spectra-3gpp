"""Time local HydraDB graph retrieval using previously cached embeddings."""

import asyncio
from collections import defaultdict
from contextlib import closing
from hashlib import sha256
import json
import os
import sqlite3
from time import perf_counter
from unittest.mock import patch
from urllib.parse import urlsplit

import numpy as np

from adjacency import Adjacency
import cell_batches
from corpus import ROOT, questions
import engine
import graph_engine
from latency_trial import percentiles
import retrieval
import rerank


# Fixed train examples covering general, numerical, and explicit table requests.
TRAIN_INDICES = (0, 2, 4, 6, 10, 19, 22, 23)


def cohort():
    train = questions("train")
    cases = [(train[i][0], train[i][1], "train", None) for i in TRAIN_INDICES]
    with (ROOT / "frozen/retrieval.jsonl").open() as source:
        recorded = [json.loads(line) for line in source]
    slow = sorted(
        (row for row in recorded if row["arm"] == "graph" and row["status"] == "ok"),
        key=lambda row: (-row["latency_ms"], row["id"]),
    )[:2]
    return cases + [
        (row["id"], row["question"], "recorded_slow", row["latency_ms"]) for row in slow
    ]


def prime(retriever, cases):
    retriever._load_index()
    uri = (retrieval.CACHE / "queries.sqlite3").resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        for _, question, _, _ in cases:
            key = sha256(f"{retrieval.DENSE_VERSION}\0{question}".encode()).digest()
            row = db.execute("SELECT vector FROM vectors WHERE key = ?", (key,)).fetchone()
            if row is None:
                raise RuntimeError("A selected question has no cached embedding")
            retriever._query_cache[question] = np.frombuffer(row[0], dtype=np.float32)


def query_kind(query):
    if query == graph_engine._OUTGOING_QUERY:
        return "seed_edges"
    if query == graph_engine._INCOMING_QUERY:
        return "incoming_edges"
    if query == graph_engine._SPECIFICATION_QUERY:
        return "specification"
    if query == cell_batches._TABLE_ROWS:
        return "fallback_row_keys"
    if query == cell_batches._ROW_CELLS:
        return "fallback_cell_keys"
    if "AS cell_id" in query and "AS row_doc" in query and "AS column_doc" in query:
        return "joined_cells"
    if "a.name IN $names" in query:
        return "named_anchor_typed" if "a.type = $type" in query else "named_anchor"
    for edge in ("CONTAINS_TABLE", "HAS_ROW", "HAS_CELL", "IN_COLUMN"):
        if f"e.etype <> '{edge}'" in query:
            return edge.lower()
    return "other"


def milliseconds(seconds):
    return round(seconds * 1000, 3)


def db_wall_time(intervals):
    """Count overlapping calls only once when calculating time spent awaiting Bolt reads."""
    total = 0.0
    right = 0.0
    for start, end in sorted(intervals):
        total += max(0.0, end - max(right, start))
        right = max(right, end)
    return milliseconds(total)


async def measure(cases):
    graph = graph_engine._connection()
    run_cypher = graph.store.run_cypher
    stages, calls, intervals = {}, [], []

    async def timed_query(query, params):
        started = perf_counter()
        rows = None
        try:
            result = await run_cypher(query, params)
            rows = len(result.rows)
            return result
        finally:
            finished = perf_counter()
            intervals.append((started, finished))
            calls.append(dict(
                kind=query_kind(query),
                ms=milliseconds(finished - started),
                rows=rows,
                input_count=sum(len(value) for name, value in params.items()
                                if name != "types" and isinstance(value, list)),
            ))

    def timed(function, stage):
        def run(*args, **kwargs):
            started = perf_counter()
            try:
                return function(*args, **kwargs)
            finally:
                stages[stage] = milliseconds(perf_counter() - started)

        return run

    def timed_async(function, stage):
        async def run(*args, **kwargs):
            started = perf_counter()
            try:
                return await function(*args, **kwargs)
            finally:
                stages[stage] = milliseconds(perf_counter() - started)

        return run

    out = []
    retriever = engine.retriever()
    try:
        if not await graph_engine.ready():
            raise RuntimeError("Local HydraDB corpus marker is missing")
        with (
            patch.object(graph_engine, "_graph", Adjacency(graph)),
            patch.object(graph.store, "run_cypher", timed_query),
            patch.object(retriever, "rank", timed(retriever.rank, "seed_rank")),
            patch.object(rerank, "rerank", timed(rerank.rerank, "rerank")),
            patch.object(engine, "fuse", timed(engine.fuse, "fusion")),
            patch.object(graph_engine, "expand", timed_async(graph_engine.expand, "expand")),
            patch.object(graph_engine, "_lookup_cells", timed_async(graph_engine._lookup_cells, "lookup_cells")),
        ):
            for key, question, split, recorded_ms in cases:
                stages.clear()
                calls.clear()
                intervals.clear()
                started = perf_counter()
                await engine.rank(question, "graph")
                out.append(dict(
                    id=key,
                    sample=split,
                    recorded_ms=recorded_ms,
                    total_ms=milliseconds(perf_counter() - started),
                    stages_ms=dict(stages),
                    db_wall_ms=db_wall_time(intervals),
                    roundtrips=len(calls),
                    queries=list(calls),
                ))
    finally:
        await graph_engine.close()
    return out


def summarize(rows):
    by_kind = defaultdict(list)
    for row in rows:
        for call in row["queries"]:
            by_kind[call["kind"]].append(call)
    return {
        kind: dict(
            calls=len(calls),
            errors=sum(call["rows"] is None for call in calls),
            rows=sum(call["rows"] or 0 for call in calls),
            **percentiles([call["ms"] for call in calls]),
            sum_ms=round(sum(call["ms"] for call in calls), 2),
        )
        for kind, calls in sorted(by_kind.items())
    }


def main():
    uri = urlsplit(os.getenv("SELFGRAPH_URI", "bolt://127.0.0.1:7687"))
    if uri.scheme != "bolt" or uri.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("This profile requires a local Bolt endpoint")
    cases = cohort()
    retriever = engine.retriever()
    with patch.object(retriever, "_get_encoder", side_effect=RuntimeError("An encoder would be required")):
        prime(retriever, cases)
        rows = asyncio.run(measure(cases))
    print(json.dumps(dict(cases=rows, query_kinds=summarize(rows)), indent=2))


if __name__ == "__main__":
    main()
