"""Replay a fixed question-only routing policy on paired SPECTRA V1 answers."""

import argparse
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import json
import math
from pathlib import Path
import re
from statistics import mean
import unicodedata


V1 = Path(__file__).resolve().parent.parent / "spectra"
ARMS = ("graph", "graph_off")
STRUCTURE = re.compile(r"\b(?:table|annex|clause|section|figure)\b", re.IGNORECASE)


def route(question):
    return "graph" if STRUCTURE.search(question) else "graph_off"


def normalize(answer):
    return " ".join(unicodedata.normalize("NFKC", answer).casefold().strip().rstrip(".").split())


def score(row, gold, target):
    correct = row["status"] == "ok" and normalize(row["answer"]) == normalize(gold)
    ids = row.get("ids", [])
    cited = target in ids and ids.index(target) in row.get("citations", [])
    return int(correct), int(correct and cited)


def measurements(rows):
    result = {}
    for field in ("latency_ms", "retrieval_ms", "usd"):
        values = sorted(row[field] for row in rows)
        if any(not math.isfinite(value) or value < 0 for value in values):
            raise ValueError(f"Invalid {field} measurement")
        result[f"mean_{field}"] = mean(values)
        if field != "usd":
            result[f"p95_{field}"] = values[math.ceil(0.95 * len(values)) - 1]
    result["total_usd"] = sum(row["usd"] for row in rows)
    return result


def study(population, records):
    pairs = {}
    for row in records:
        if row["arm"] not in ARMS:
            continue
        key = row["id"], row["arm"]
        if key in pairs:
            raise ValueError(f"Duplicate answer record {key}")
        pairs[key] = row
    expected = {(identifier, arm) for identifier, *_ in population for arm in ARMS}
    if not population or pairs.keys() != expected or len(expected) != 2 * len(population):
        raise ValueError("Expected one complete answer pair per test ID")
    if len({(row["fingerprint"], row["model"]) for row in pairs.values()}) != 1:
        raise ValueError("Answer pairs must share a recorded configuration")

    choices = {identifier: route(question) for identifier, question, *_ in population}
    route_counts = Counter(choices.values())
    policy_arms = {"always_graph": "graph", "always_graph_off": "graph_off"}
    selected = {name: [] for name in (*policy_arms, "routed")}
    scores = {name: [] for name in selected}
    for identifier, question, gold, target in population:
        for name in selected:
            row = pairs[identifier, policy_arms.get(name, choices[identifier])]
            if row["question"] != question:
                raise ValueError(f"Question differs from frozen test data for {identifier}")
            selected[name].append(row)
            if gold.strip():
                scores[name].append(score(row, gold, target))

    output = {}
    for name, rows in selected.items():
        accuracy, verified = map(sum, zip(*scores[name])) if scores[name] else (0, 0)
        output[name] = {
            "correct": accuracy,
            "verified_correct": verified,
            "accuracy": accuracy / len(scores[name]) if scores[name] else None,
            "verified_accuracy": verified / len(scores[name]) if scores[name] else None,
            **measurements(rows),
        }
    comparisons = {}
    for baseline in policy_arms:
        comparisons[baseline] = {}
        for index, metric in enumerate(("accuracy", "verified_accuracy")):
            differences = Counter(
                routed[index] - control[index]
                for routed, control in zip(scores["routed"], scores[baseline], strict=True)
            )
            comparisons[baseline][metric] = {
                "wins": differences[1], "losses": differences[-1], "ties": differences[0]
            }
    return {
        "mode": "offline_replay",
        "questions": len(population),
        "scorable": len(scores["routed"]),
        "routing": {arm: route_counts[arm] for arm in ARMS},
        "policies": output,
        "routed_vs_baselines": comparisons,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--answers", type=Path, default=V1 / "results" / "answers.jsonl")
    args = parser.parse_args()
    spec = spec_from_file_location("spectra_v1_corpus", V1 / "corpus.py")
    corpus = module_from_spec(spec)
    spec.loader.exec_module(corpus)
    population = corpus.questions("test")
    if len(population) != 523 or sum(bool(gold.strip()) for _, _, gold, _ in population) != 519:
        raise ValueError("Expected the complete frozen V1 test population")
    with args.answers.open(encoding="utf-8") as handle:
        report = study(population, (json.loads(line) for line in handle))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
