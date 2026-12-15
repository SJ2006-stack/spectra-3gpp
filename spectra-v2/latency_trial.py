"""Profile frozen retrieval timings or compare two local graph read policies."""

import argparse
import asyncio
from collections import OrderedDict
import hashlib
import json
import math
import os
from pathlib import Path
import platform
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlsplit

from adjacency import Adjacency
from corpus import ROOT, questions


class CachedAdjacency(Adjacency):
    """Reuse exact successful read batches for one immutable graph trial."""

    def __init__(self, graph, max_entries=256, max_rows=20_000):
        super().__init__(graph)
        self.cache = OrderedDict()
        self.max_entries = max_entries
        self.max_rows = max_rows
        self.rows = self.hits = self.misses = 0

    async def _read(self, query, params):
        key = query, json.dumps(params, sort_keys=True)
        if key in self.cache:
            self.hits += 1
            self.cache.move_to_end(key)
            rows = self.cache[key]
        else:
            self.misses += 1
            result = await super()._read(query, params)
            if not self.max_entries or len(result.rows) > self.max_rows:
                return result
            rows = tuple(tuple(row.items()) for row in result.rows)
            self.cache[key] = rows
            self.rows += len(rows)
            while len(self.cache) > self.max_entries or self.rows > self.max_rows:
                _, evicted = self.cache.popitem(last=False)
                self.rows -= len(evicted)
        return SimpleNamespace(rows=[dict(row) for row in rows])


def percentiles(samples):
    ordered = sorted(samples)
    return {
        f"p{p}_ms": round(ordered[math.ceil(p * len(ordered) / 100) - 1], 2)
        for p in (50, 95)
    }


def load_frozen(path, cases):
    expected = dict(cases)
    groups = {"graph": {}, "graph_off": {}}
    fingerprints = set()
    with path.open() as source:
        for line in source:
            row = json.loads(line)
            if row["arm"] not in groups:
                continue
            group = groups[row["arm"]]
            key, ids, elapsed = row["id"], row["ids"], row["latency_ms"]
            if (
                key in group or key not in expected or row["question"] != expected[key]
                or row["status"] != "ok" or len(ids) != 5 or len(set(ids)) != 5
                or not math.isfinite(elapsed) or elapsed < 0
            ):
                raise ValueError(f"Invalid frozen retrieval row for {row['arm']}/{key}")
            fingerprints.add(row["fingerprint"])
            group[key] = row
    if len(fingerprints) != 1 or any(group.keys() != expected.keys() for group in groups.values()):
        raise ValueError("Expected a single complete graph/control retrieval run")
    return groups, fingerprints.pop()


async def compare(cases, frozen, rank, baseline, candidate, graph_module):
    times = {"fresh_graph": [], "cached_graph": [], "fresh_control": []}
    differences = {"cached_vs_fresh": [], "fresh_vs_frozen": [], "cached_vs_frozen": []}
    for index, (key, question) in enumerate(cases):
        policies = [("fresh_graph", baseline, "graph"), ("cached_graph", candidate, "graph")]
        if index % 2:
            policies.reverse()
        policies.append(("fresh_control", baseline, "graph_off"))
        lists = {}
        for name, graph, arm in policies:
            with patch.object(graph_module, "_graph", graph):
                start = perf_counter()
                lists[name], _ = await rank(question, arm)
                times[name].append((perf_counter() - start) * 1000)
        fresh, cached, saved = lists["fresh_graph"], lists["cached_graph"], frozen["graph"][key]["ids"]
        for label, expected, actual in (
            ("cached_vs_fresh", fresh, cached),
            ("fresh_vs_frozen", saved, fresh),
            ("cached_vs_frozen", saved, cached),
        ):
            if expected != actual:
                differences[label].append(dict(id=key, expected=expected, actual=actual))
    return dict(
        timings={name: percentiles(samples) for name, samples in times.items()},
        differences=differences,
        cache=dict(hits=candidate.hits, misses=candidate.misses),
    )


async def local_trial(cases, frozen):
    import engine
    import graph_engine
    import retrieval

    uri = urlsplit(os.getenv("SELFGRAPH_URI", "bolt://127.0.0.1:7687"))
    if uri.scheme != "bolt" or uri.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("The experiment requires a local Bolt endpoint")
    assets = {
        "tokenizer.json": retrieval.TOKENIZER_HASH,
        retrieval.MODEL_NAME: (
            retrieval.PORTABLE_HASH if retrieval.MODEL_NAME == "model.onnx"
            else retrieval.ARM64_HASH
        ),
    }
    for name, expected in assets.items():
        path = retrieval.CACHE / "model" / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Missing or invalid pinned local retrieval asset: {path}")

    from evaluate import retry_graph

    async def rank(question, arm):
        return await retry_graph(engine.rank, question, arm)

    with patch.object(retrieval, "model_files", return_value=retrieval.CACHE / "model"):
        engine.retriever().warm([question for _, question in cases])
        try:
            if not await graph_engine.ready():
                raise RuntimeError("Local HydraDB is missing the corpus completion marker")
            graph = graph_engine._connection()
            return await compare(cases, frozen, rank, Adjacency(graph), CachedAdjacency(graph), graph_engine)
        finally:
            await graph_engine.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frozen", type=Path, default=ROOT / "frozen/retrieval.jsonl")
    parser.add_argument("--local-graph", action="store_true", help="Opt in to read-only local HydraDB queries")
    args = parser.parse_args()
    cases = [(key, question) for key, question, _, _ in questions()]
    frozen, fingerprint = load_frozen(args.frozen, cases)
    report = dict(
        questions=len(cases),
        frozen_fingerprint=fingerprint,
        frozen_timings={
            arm: percentiles([row["latency_ms"] for row in group.values()])
            for arm, group in frozen.items()
        },
    )
    if args.local_graph:
        report["measurement_host"] = dict(
            platform=platform.platform(), machine=platform.machine(), logical_cpus=os.cpu_count()
        )
        report["experiment"] = asyncio.run(local_trial(cases, frozen))
    print(json.dumps(report, indent=2))
    return int(any(report.get("experiment", {}).get("differences", {}).values()))


if __name__ == "__main__":
    raise SystemExit(main())
