"""Report a complete archived answer run using the local Telco-DPR test split."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import random
from statistics import median

from corpus import sha, ARMS, load_docs, questions
from evaluate import norm

METRICS = ("exact", "verified")
BASELINES = ("graph_off", "vector")


def percentile(values, proportion):
    ordered = sorted(values)
    return ordered[math.ceil(proportion * len(ordered)) - 1]


def latency(values):
    values = list(values)
    return {"p50": round(median(values), 2), "p95": round(percentile(values, .95), 2)}


def answer_scores(trace, gold, target):
    exact = trace["status"] == "ok" and norm(trace["answer"]) == norm(gold)
    verified = exact and any(
        trace["ids"][index] == target for index in trace.get("citations", [])
    )
    return int(exact), int(verified)


def paired_statistics(scored, resamples=5000, seed=2026):
    comparisons = [(baseline, metric) for baseline in BASELINES for metric in METRICS]
    differences = {comparison: [] for comparison in comparisons}
    clusters = defaultdict(list)
    for target, scores in scored:
        deltas = tuple(
            scores["graph"][METRICS.index(metric)] - scores[baseline][METRICS.index(metric)]
            for baseline, metric in comparisons
        )
        clusters[target].append(deltas)
        for comparison, delta in zip(comparisons, deltas):
            differences[comparison].append(delta)

    cluster_totals = [
        (len(rows), tuple(map(sum, zip(*rows)))) for rows in clusters.values()
    ]
    rng = random.Random(seed)
    samples = [[] for _ in comparisons]
    for _ in range(resamples):
        draw = rng.choices(cluster_totals, k=len(cluster_totals))
        denominator = sum(size for size, _ in draw)
        for sample, total in zip(samples, map(sum, zip(*(deltas for _, deltas in draw)))):
            sample.append(total / denominator)

    output = {baseline: {} for baseline in BASELINES}
    for (baseline, metric), sample in zip(comparisons, samples):
        deltas = differences[baseline, metric]
        output[baseline][metric] = {
            "delta": sum(deltas) / len(deltas),
            "ci95": [percentile(sample, .025), percentile(sample, .975)],
            "wins": deltas.count(1),
            "losses": deltas.count(-1),
            "ties": deltas.count(0),
        }
    return {"groups": len(clusters), "resamples": resamples, "seed": seed, "comparisons": output}


def summarize(rows, population, table_ids, config=None):
    fingerprint = sha(json.dumps(config, sort_keys=True)) if config else None
    references = {qid: prompt for qid, prompt, _, _ in population}
    traces = {arm: {} for arm in ARMS}
    for trace in rows:
        qid, arm = trace["id"], trace["arm"]
        if arm not in traces or qid not in references or qid in traces[arm]:
            raise ValueError(f"Unexpected or duplicate trace {(qid, arm)}")
        if trace["question"] != references[qid]:
            raise ValueError(f"Prompt mismatch for {(qid, arm)}")
        if not all(math.isfinite(trace[key]) and trace[key] >= 0
                   for key in ("usd", "latency_ms", "retrieval_ms")):
            raise ValueError(f"Invalid measurement for {(qid, arm)}")
        if trace["latency_ms"] < trace["retrieval_ms"]:
            raise ValueError(f"Retrieval time exceeds total time for {(qid, arm)}")
        ids = trace.get("ids", [])
        if config and (trace["fingerprint"] != fingerprint or trace["model"] != config["model"]):
            raise ValueError("Trace does not match its saved config")
        if trace["status"] not in ("ok","abstain") or len(ids)!=5 or len(set(ids))!=5:
            raise ValueError("Failed or malformed trace")
        if bool(trace.get("citations")) != (trace["status"] == "ok"):
            raise ValueError("Answer and citation status disagree")
        if any(type(index) is not int or not 0 <= index < min(3,len(ids))
               for index in trace.get("citations", [])):
            raise ValueError(f"Invalid citation for {(qid, arm)}")
        traces[arm][qid] = trace
    missing = {arm: len(references) - len(records) for arm, records in traces.items()}
    if any(missing.values()):
        raise ValueError(f"Incomplete answer run, missing rows by arm {missing}")

    models = {trace["model"] for records in traces.values() for trace in records.values()}
    fingerprints = {
        trace["fingerprint"] for records in traces.values() for trace in records.values()
    }
    if len(models) != 1 or len(fingerprints) != 1:
        raise ValueError("Expected one reader model and one run fingerprint")

    by_reference_type = {"table": [], "prose": []}
    for qid, _, gold, target in population:
        if gold.strip():
            scores = {arm: answer_scores(traces[arm][qid], gold, target) for arm in ARMS}
            by_reference_type["table" if target in table_ids else "prose"].append((target, scores))

    def accuracy(scored):
        return {
            "labeled": len(scored),
            "arms": {
                arm: dict(zip(METRICS, map(sum, zip(*(scores[arm] for _, scores in scored)))))
                if scored else dict.fromkeys(METRICS, 0)
                for arm in ARMS
            },
        }

    scored = by_reference_type["table"] + by_reference_type["prose"]
    if not scored:
        raise ValueError("No labeled answers to score")
    timing = {}
    for arm, records in traces.items():
        total_usd = sum(row["usd"] for row in records.values())
        timing[arm] = {
            "retrieval_ms": latency(row["retrieval_ms"] for row in records.values()),
            "remainder_ms": latency(row["latency_ms"] - row["retrieval_ms"] for row in records.values()),
            "total_usd": round(total_usd, 8),
            "mean_usd": round(total_usd / len(records), 8),
        }
    return {
        "questions": len(population),
        "model": models.pop(),
        "fingerprint": fingerprints.pop(),
        "accuracy": accuracy(scored),
        "reference_types": {name: accuracy(items) for name, items in by_reference_type.items()},
        "paired": paired_statistics(scored),
        "timing_and_cost": timing,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("answers", type=Path, help="Complete 523-question answer JSONL")
    args = parser.parse_args()
    population = questions()
    table_ids = {doc["id"] for doc in load_docs() if doc["table"]}
    config=json.loads(args.answers.with_name('answers-config.json').read_text())
    with args.answers.open() as source:
        result = summarize((json.loads(line) for line in source), population, table_ids,config)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
