"""Embed the frozen SPECTRA V1 test run in web/public/explorer.html."""
import json
from pathlib import Path
import re
import unicodedata

import duckdb

HERE = Path(__file__).resolve().parent
V1 = HERE.parent / "spectra"
OUTPUT = HERE / "web/public/explorer.html"
ARMS = ("vector", "hybrid", "graph_off", "graph")


def normalize(text):
    # Match the V1 exact-match evaluator.
    return " ".join(unicodedata.normalize("NFKC", text).casefold().strip().rstrip(".").split())


def build():
    results = V1 / "results"
    report = json.loads((results / "metrics.json").read_text())
    metadata = ("id", "Document_title", "Section_name", "Document_release", "Document_file_name")
    with duckdb.connect() as db:
        rows = db.read_parquet(str(V1 / "data/corpus.parquet")).project(", ".join(metadata))
        docs = {key: list(fields) for key, *fields in rows.fetchall()}
        refs = dict(db.read_parquet(str(V1 / "data/test.parquet")).project("query_id, corpus_id").fetchall())
    traces = {}
    with (results / "answers.jsonl").open() as source:
        for line in source:
            row = json.loads(line)
            key = (row["id"], row["arm"])
            if key in traces:
                raise ValueError(f"Duplicate trace {key}")
            traces[key] = row

    cases = []
    used_docs = set()
    for entry in report["cases"]:
        key = entry["id"]
        gold = entry["gold"]
        reference = refs[key]
        used_docs.add(reference)
        arms = {}
        for arm in ARMS:
            row = traces.pop((key, arm))
            if row["question"] != entry["question"] or row["answer"] != entry["answers"][arm]:
                raise ValueError(f"Trace conflicts with published metrics for {key} / {arm}")
            ids = row.get("ids", [])
            citations = row.get("citations", [])
            used_docs.update(ids)
            arms[arm] = {
                "answer": row["answer"], "status": row["status"], "ms": row["latency_ms"],
                "retrievalMs": row["retrieval_ms"], "usd": row["usd"], "path": row.get("path", []),
                "ids": ids, "citations": citations, "highlight": row.get("highlight"),
                "correct": None if gold == "No label" else (
                    row["status"] == "ok" and normalize(row["answer"]) == normalize(gold)
                ),
            }
        cases.append({"id": key, "q": entry["question"], "gold": gold, "reference": reference, "arms": arms})
    if traces or len(cases) != 523 or len({case["id"] for case in cases}) != 523:
        raise ValueError("Expected four matched arms for each of the 523 V1 cases")
    for arm in ARMS:
        scores = [case["arms"][arm]["correct"] for case in cases if case["gold"] != "No label"]
        if len(scores) != report["valid_gold"] or sum(scores) / len(scores) != report["arms"][arm]["accuracy"]:
            raise ValueError(f"Correctness differs from frozen metrics for {arm}")
    for arm, pair in report["paired"].items():
        for label, graph_score, baseline_score in (("wins", True, False), ("losses", False, True)):
            ids = {
                case["id"] for case in cases
                if case["arms"]["graph"]["correct"] is graph_score
                and case["arms"][arm]["correct"] is baseline_score
            }
            if ids != set(pair[label]):
                raise ValueError(f"Paired {label} differ for {arm}")

    payload = {"model": report["model"], "metrics": report["arms"], "paired": report["paired"],
               "cases": cases, "sources": {key: docs[key] for key in sorted(used_docs)}}
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = OUTPUT.read_text()
    html, count = re.subn(r'(<script id="v1-data" type="application/json">).*?(</script>)',
                          lambda match: match[1] + encoded + match[2], template, flags=re.S)
    if count != 1:
        raise ValueError("Expected one embedded V1 data slot")
    OUTPUT.write_text(html)
    print(f"Embedded {len(cases)} questions and {len(used_docs)} passage references in {OUTPUT.name}")


if __name__ == "__main__":
    build()
