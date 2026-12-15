"""Exploratory paired Graph and Graph-off scoring by frozen reader-context hash."""

import json

from corpus import ROOT, questions
from evaluate import norm

ARMS = ("graph", "graph_off")
FROZEN_ANSWERS = ROOT / "frozen" / "answers.jsonl"


def score(row, gold, target):
    exact = row["status"] == "ok" and norm(row["answer"]) == norm(gold)
    cited = any(
        passage == target and position in row["citations"]
        for position, passage in enumerate(row["ids"])
    )
    return exact, exact and cited


def summarize(rows, population):
    references = {qid: (prompt, gold, target) for qid, prompt, gold, target in population}
    traces = {}
    for row in rows:
        if row["arm"] not in ARMS:
            continue
        qid = row["id"]
        key = (qid, row["arm"])
        if key in traces or qid not in references or row["question"] != references[qid][0]:
            raise ValueError(f"Unexpected or duplicate trace {key}")
        if not row.get("context_sha256"):
            raise ValueError(f"Missing context hash for {key}")
        traces[key] = row
    if len(traces) != len(references) * len(ARMS):
        raise ValueError("Missing paired traces")

    slices = {
        name: {
            "questions": 0,
            "labeled": 0,
            **{
                metric: {"graph": 0, "graph_off": 0, "wins": 0, "losses": 0, "ties": 0}
                for metric in ("exact", "verified")
            },
        }
        for name in ("changed", "unchanged")
    }
    for qid, (_, gold, target) in references.items():
        graph, graph_off = (traces[qid, arm] for arm in ARMS)
        changed = graph["context_sha256"] != graph_off["context_sha256"]
        group = slices["changed" if changed else "unchanged"]
        group["questions"] += 1
        if not gold.strip():
            continue
        group["labeled"] += 1
        for metric, graph_ok, off_ok in zip(
            ("exact", "verified"), score(graph, gold, target), score(graph_off, gold, target)
        ):
            counts = group[metric]
            counts["graph"] += graph_ok
            counts["graph_off"] += off_ok
            outcome = "ties" if graph_ok == off_ok else ("wins" if graph_ok else "losses")
            counts[outcome] += 1
    return slices


def frozen_summary():
    with FROZEN_ANSWERS.open() as source:
        return summarize((json.loads(line) for line in source), questions(limit=245))


if __name__ == "__main__":
    print(json.dumps(frozen_summary(), indent=2))
