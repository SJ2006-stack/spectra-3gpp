"""Compare saved answers against the frozen test labels with exact McNemar tests."""

import argparse
import json
from math import comb
from pathlib import Path

BASELINES = {"structure": "graph_off", "vector": "vector"}


def exact_mcnemar(wins, losses):
    """Return the two-sided binomial probability on discordant pairs."""
    discordant = wins + losses
    tail = sum(comb(discordant, k) for k in range(min(wins, losses) + 1))
    return min(1.0, 2 * tail / (1 << discordant))


def summarize(rows, questions, normalize):
    gold = {qid: (prompt, answer, target) for qid, prompt, answer, target in questions}
    scores = {}
    fingerprints = set()
    arms = {"graph", *BASELINES.values()}
    for row in rows:
        qid, arm = row["id"], row["arm"]
        if arm not in arms:
            continue
        if qid not in gold or row["question"] != gold[qid][0]:
            raise ValueError(f"Unexpected question {qid}")
        key = qid, arm
        if key in scores or row["status"] == "error":
            raise ValueError(f"Duplicate or failed answer for {key}")
        fingerprints.add(row["fingerprint"])
        _, answer, target = gold[qid]
        exact = row["status"] == "ok" and normalize(row["answer"]) == normalize(answer)
        cited = any(
            row["ids"][index] == target
            for index in row["citations"]
            if 0 <= index < min(3, len(row["ids"]))
        )
        scores[key] = (exact, exact and cited)

    question_ids = {qid for qid, _ in scores}
    if len(fingerprints) != 1 or len(scores) != len(question_ids) * len(arms):
        raise ValueError("Expected one run with complete answer pairs")
    labeled = sorted(qid for qid in question_ids if gold[qid][1].strip())
    comparisons = {}
    for name, arm in BASELINES.items():
        comparisons[name] = {}
        for index, metric in enumerate(("accuracy", "verified_accuracy")):
            pairs = [(scores[qid, "graph"][index], scores[qid, arm][index]) for qid in labeled]
            wins = pairs.count((True, False))
            losses = pairs.count((False, True))
            comparisons[name][metric] = {
                "graph_correct": sum(graph for graph, _ in pairs),
                "baseline_correct": sum(baseline for _, baseline in pairs),
                "wins": wins,
                "losses": losses,
                "ties": len(pairs) - wins - losses,
                "p_value": exact_mcnemar(wins, losses),
            }
    return {"questions": len(question_ids), "labeled": len(labeled), "comparisons": comparisons}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default = Path(__file__).resolve().parent / "results" / "answers.jsonl"
    parser.add_argument("answers", nargs="?", type=Path, default=default)
    args = parser.parse_args()

    from corpus import questions
    from evaluate import norm

    with args.answers.open(encoding="utf-8") as trace:
        result = summarize((json.loads(line) for line in trace), questions(), norm)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
