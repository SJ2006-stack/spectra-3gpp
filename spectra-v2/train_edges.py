"""Evaluate section-guided table-reference traversal on Telco-DPR train."""
import asyncio
import json
from time import perf_counter

import engine
import graph_engine as graph
import projection
from corpus import ROOT, questions
from fusion import fuse
from rerank import rerank
from retrieval import STOP_WORDS, tokenize


async def bridge_seeds(question, base):
    edges = await graph._seed_edges(base)
    clauses = {edge["anchor_key"] for edge in edges if edge["relation"] == "IN_CLAUSE"}
    if not clauses:
        return []
    adjacent = await graph._connection().run_cypher(
        graph._INCOMING_QUERY, {"anchors": sorted(clauses), "types": ["IN_CLAUSE"]}
    )
    siblings = sorted({row["passage"] for row in adjacent.rows} - set(base[:5]))
    references = await graph._seed_edges(siblings)
    references = {edge["seed"] for edge in references if edge["relation"] == "REFERENCES_TABLE"}
    query = set(tokenize(question)) - STOP_WORDS
    matches = {}
    for passage in sorted(references):
        doc = engine.BY_ID[passage]
        heading = doc["section"] + " " + doc["text"].lstrip().partition("\n")[0]
        shared = len(query.intersection(tokenize(heading)))
        if shared >= 2:
            matches[passage] = shared
    return sorted(matches, key=lambda passage: (-matches[passage], passage))[:5]


async def graph_ranking(question, base, seeds):
    hits = await graph.expand(question, seeds, limit=24)
    return fuse(base, {hit["id"]: hit["path"] for hit in hits if hit["id"] in engine.BY_ID})


async def run():
    start = perf_counter()
    cases = questions("train")
    assert len(cases) == 1218
    previous_graph, previous_lookup = graph._graph, graph._lookup_cells
    local, _ = projection.load(projection.FILE)
    local.original_lookup = previous_lookup
    graph._graph, graph._lookup_cells = local, local.lookup
    rows = []
    try:
        retriever = engine.retriever()
        retriever.warm([question for _, question, _, _ in cases])
        prepared = perf_counter()
        for key, question, _, target in cases:
            base = rerank(question, retriever.rank(question, "graph_off", 10), engine.BY_ID)
            current = await graph_ranking(question, base, base[:5])
            extra = await bridge_seeds(question, base)
            candidate = await graph_ranking(question, base, base[:5] + extra) if extra else current
            rows.append({
                "id": key,
                "target": target,
                "bridge_seeds": extra,
                "graph_off": base[:3],
                "current": current[:3],
                "candidate": candidate[:3],
            })
    finally:
        graph._graph, graph._lookup_cells = previous_graph, previous_lookup

    summary = {"questions": len(rows), "bridged_questions": sum(bool(row["bridge_seeds"]) for row in rows)}
    for arm in ("graph_off", "current", "candidate"):
        hits = sum(row["target"] in row[arm] for row in rows)
        summary[arm] = {"hits_at_3": hits, "recall_at_3": hits / len(rows)}
    for other in ("graph_off", "current"):
        pairs = [(row["target"] in row["candidate"], row["target"] in row[other]) for row in rows]
        wins = sum(candidate and not baseline for candidate, baseline in pairs)
        losses = sum(baseline and not candidate for candidate, baseline in pairs)
        summary[f"candidate_vs_{other}"] = {
            "wins": wins, "losses": losses, "delta_pp": 100 * (wins - losses) / len(rows)
        }
    summary["passed_train_gate"] = summary["candidate_vs_graph_off"]["delta_pp"] >= 5
    summary["elapsed_seconds"] = round(perf_counter() - start, 3)
    summary["preparation_seconds"] = round(prepared - start, 3)
    (ROOT / "docs/train-edge-results.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=1) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    asyncio.run(run())
