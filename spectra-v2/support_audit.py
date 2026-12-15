"""Audit saved graph answer evidence against local source passages."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import packing
from retrieval import parse_table


def clean(text):
    return " ".join(text.split())


def snapshot(path):
    """Read committed JSONL records from one file snapshot."""
    data = path.read_bytes()
    committed, _, pending = data.rpartition(b"\n")
    return [json.loads(line) for line in committed.splitlines() if line.strip()], len(pending)


def context(ids, docs, question):
    packed = [packing.compact(docs[doc_id], question) for doc_id in ids[:3]]
    prompt = "\n\n".join(f"[{n}] {source}" for n, source in enumerate(packed, 1))
    return packed, sha256(prompt.encode()).hexdigest()


def assess(trace, docs):
    answer = trace.get("answer")
    ids = trace.get("ids", [])[:3]
    citations = trace.get("citations", [])
    mark = trace.get("highlight")
    result = dict(id=trace["id"], question=trace["question"], answer=answer,
                  locator=mark, cell_verified=trace.get("cell_verified") is True,
                  executed_candidate=bool(trace.get("executed_cell")))

    def finish(outcome):
        return dict(result, outcome=outcome)

    if trace.get("status") != "ok":
        return finish("abstain" if trace.get("status") == "abstain" else "error")
    if (not isinstance(citations, list) or not citations or
            any(type(i) is not int or not 0 <= i < len(ids) for i in citations)):
        return finish("invalid_citation")
    if len(set(ids)) != len(ids) or any(doc_id not in docs for doc_id in ids):
        return finish("invalid_context_ids")
    result["cited_ids"] = [ids[i] for i in citations]
    if not isinstance(mark, dict):
        return finish("no_locator")
    doc_id, row, col = (mark.get(key) for key in ("doc_id", "row", "col"))
    if doc_id not in result["cited_ids"]:
        return finish("locator_not_cited")
    rows = parse_table(docs[doc_id]["table"])
    if (type(row) is not int or type(col) is not int or
            not 0 <= row < len(rows) or not 0 <= col < len(rows[row])):
        return finish("invalid_coordinates")
    value = rows[row][col]
    result["cell_text"] = value
    result["source_row"] = rows[row]
    header_count = packing._header_count(rows)
    result["source_headers"] = rows[:header_count]
    result["repeated_value"] = sum(clean(cell) == clean(value)
                                   for cells in rows for cell in cells) > 1
    if not value or not isinstance(answer, str) or clean(answer) != clean(value):
        return finish("answer_text_mismatch")
    packed, digest = context(ids, docs, trace["question"])
    if digest != trace.get("context_sha256"):
        return finish("context_hash_mismatch")

    # Locate the contiguous header block and restrict row matches to its body.
    lines = packed[ids.index(doc_id)].split("\n")
    headers = [packing._line(cells) for cells in rows[:header_count]]
    offsets = [i for i in range(min(3, len(lines))) if lines[i:i + header_count] == headers]
    if not offsets:
        return finish("headers_not_visible")
    if len(offsets) != 1:
        return finish("ambiguous_header_block")
    if row >= header_count:
        line = packing._line(rows[row])
        body = lines[offsets[0] + header_count:]
        if line not in body:
            return finish("row_not_visible")
        if sum(packing._line(cells) == line for cells in rows[header_count:]) > 1:
            return finish("ambiguous_row")
    result["visible_cell_text"] = clean(value)
    return finish("exact_visible_cell")


def audit(rows, docs, labels=None):
    results = []
    ids = set()
    fingerprints = set()
    for trace in rows:
        if trace["arm"] != "graph":
            continue
        if trace["id"] in ids:
            raise ValueError(f"Duplicate graph answer for {trace['id']}")
        ids.add(trace["id"])
        fingerprints.add(trace.get("fingerprint"))
        result = assess(trace, docs)
        if labels is not None and result["outcome"] == "exact_visible_cell":
            label = labels.get(trace["id"])
            if label is None or label[0] != trace["question"] or not label[1].strip():
                result["benchmark_match"] = "unavailable"
            else:
                _, expected, reference = label
                answer_matches = clean(trace["answer"]) == clean(expected)
                reference_matches = result["locator"]["doc_id"] == reference
                result["benchmark_match"] = {
                    (True, True): "answer_and_reference",
                    (True, False): "answer_only",
                    (False, True): "reference_only",
                    (False, False): "neither",
                }[answer_matches, reference_matches]
        results.append(result)
    if len(fingerprints) > 1:
        raise ValueError("Mixed graph run fingerprints")
    return dict(graph_answers=len(results),
                outcomes=Counter(row["outcome"] for row in results),
                locators=sum(isinstance(row["locator"], dict) for row in results),
                source_coordinates=sum("cell_text" in row for row in results),
                exact_visible_repeated_values=sum(row.get("repeated_value", False)
                    for row in results if row["outcome"] == "exact_visible_cell"),
                exact_visible_benchmark=Counter(row["benchmark_match"]
                    for row in results if "benchmark_match" in row),
                exact_visible_marked_verified=sum(row["cell_verified"]
                    for row in results if row["outcome"] == "exact_visible_cell")), results


def main():
    from corpus import load_docs, questions

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("answers", type=Path)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    rows, trailing = snapshot(args.answers)
    docs = {doc["id"]: doc for doc in load_docs()}
    labels = {key: (question, answer, target) for key, question, answer, target in questions()}
    summary, details = audit(rows, docs, labels)
    print(json.dumps(dict(snapshot=str(args.answers), trailing_bytes=trailing, **summary,
                          **({"details": details} if args.details else {})),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
