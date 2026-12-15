"""Exploratory source check for direct Telco-DPR reliability lookups."""

import argparse
import json
import re
from decimal import Decimal
from pathlib import Path

from corpus import ARMS, ROOT, load_docs, questions
from evaluate import norm
from retrieval import parse_table

TABLE_ID = "1c3bb8d6-6b2b-412c-8e4d-5055cd8f73c7"
NUMBER = r"[0-9]+(?:\.[0-9]+)?"
HEIGHT = re.compile(rf"\bheight of ({NUMBER})\s*m\b", re.IGNORECASE)
PRBS = re.compile(r"\bwith ([0-9]+)\s+PRBs\b", re.IGNORECASE)


def find_disputes(population, source):
    """Require one explicit height and PRB count and one numeric reliability cell."""
    if (source["id"] != TABLE_ID or "36.777" not in source["title"]
            or not source["text"].startswith("Table G-1:")):
        raise ValueError("Expected the recorded Table G-1 source")
    header, *rows = parse_table(source["table"])
    if header[1] != "Height (m)":
        raise ValueError("Expected height columns in meters")
    disputes = []
    for identifier, question, gold, target in population:
        if target != TABLE_ID or "reliability percentage" not in question.casefold():
            continue
        heights, counts = HEIGHT.findall(question), PRBS.findall(question)
        if len(heights) != 1 or len(counts) != 1 or not re.fullmatch(rf"{NUMBER}\s*%?", gold.strip()):
            continue
        height, prbs = heights[0], counts[0]
        columns = [
            col for col, value in enumerate(header[2:], start=2)
            if re.fullmatch(NUMBER, value) and Decimal(value) == Decimal(height)
        ]
        reliability = [
            row for row in rows
            if len(row) == len(header) and row[:2] == (prbs, "Reliability (%)")
        ]
        if len(columns) != 1 or len(reliability) != 1:
            continue
        observed = reliability[0][columns[0]]
        if re.fullmatch(NUMBER, observed) and Decimal(gold.strip().rstrip("%").strip()) != Decimal(observed):
            disputes.append({
                "id": identifier, "source_id": target, "question": question, "gold": gold,
                "height_m": height, "prbs": prbs, "source_percent": observed,
            })
    return disputes


def sensitivity(rows, population, disputes):
    gold = {identifier: (question, answer) for identifier, question, answer, _ in population}
    by_id = {}
    for row in rows:
        identifier, arm = row["id"], row["arm"]
        if identifier not in gold or arm not in ARMS or row["question"] != gold[identifier][0]:
            raise ValueError("Unexpected checkpoint item")
        arms = by_id.setdefault(identifier, {})
        if arm in arms:
            raise ValueError("Duplicate checkpoint item")
        arms[arm] = row
    flagged = {entry["id"] for entry in disputes}
    complete = {identifier for identifier, arms in by_id.items() if len(arms) == len(ARMS)}
    scored = {identifier for identifier in complete if gold[identifier][1].strip()}

    def score(ids):
        return {
            arm: {
                "correct": sum(
                    by_id[identifier][arm]["status"] == "ok"
                    and norm(by_id[identifier][arm].get("answer", "")) == norm(gold[identifier][1])
                    for identifier in ids
                ),
                "labeled_items": len(ids),
            }
            for arm in ARMS
        }

    return {
        "complete_items": len(complete),
        "incomplete_items": len(by_id) - len(complete),
        "included_flags": sorted(scored & flagged),
        "with_flags": score(scored),
        "without_flags": score(scored - flagged),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", nargs="?", type=Path, default=ROOT / "frozen" / "answers.jsonl")
    args = parser.parse_args()
    population = questions()
    source = next(doc for doc in load_docs() if doc["id"] == TABLE_ID)
    disputes = find_disputes(population, source)
    rows = [json.loads(line) for line in args.checkpoint.read_text().splitlines() if line.strip()]
    print(json.dumps({"disputes": disputes, **sensitivity(rows, population, disputes)}, indent=2))


if __name__ == "__main__":
    main()
