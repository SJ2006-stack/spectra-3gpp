"""Summarize archived V1 inference estimates and model pilot labor break-even."""

import argparse
from collections import defaultdict
from decimal import Decimal
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median


ARMS = ("vector", "hybrid", "graph_off", "graph")
DEFAULT_TRACE = Path(__file__).resolve().parent.parent / "spectra/results/answers.jsonl"


def timing(values):
    ordered = sorted(values)
    return {
        "p50": round(median(ordered), 2),
        "p95": round(ordered[ceil(0.95 * len(ordered)) - 1], 2),
    }


def analyze(path):
    archive = path.read_bytes()
    traces = defaultdict(dict)
    for line in archive.splitlines():
        row = json.loads(line, parse_float=Decimal)
        arm, question_id = row["arm"], row["id"]
        if (arm not in ARMS or question_id in traces[arm]
                or row["model"] != "gemini-3.1-flash-lite"
                or row["mode"] != "live" or row["status"] not in ("ok", "abstain")):
            raise ValueError(f"Unexpected V1 record for {arm}, {question_id}")
        if not 0 <= row["retrieval_ms"] <= row["latency_ms"] or row["usd"] < 0:
            raise ValueError(f"Invalid timing or cost for {arm}, {question_id}")
        traces[arm][question_id] = row

    ids = set(traces["graph"])
    if len(ids) != 523 or any(set(traces[arm]) != ids for arm in ARMS):
        raise ValueError("Expected the same 523 question IDs for each of the four V1 arms")

    arms = {}
    for arm in ARMS:
        rows = traces[arm].values()
        total = sum(row["usd"] for row in rows)
        arms[arm] = {
            "questions": len(rows),
            "input_tokens": sum(row["input_tokens"] for row in rows),
            "output_tokens": sum(row["output_tokens"] for row in rows),
            "total_estimated_usd": str(total),
            "mean_estimated_usd": str(round(total / len(rows), 10)),
            "retrieval_ms": timing([row["retrieval_ms"] for row in rows]),
            "remainder_ms": timing([row["latency_ms"] - row["retrieval_ms"] for row in rows]),
            "total_ms": timing([row["latency_ms"] for row in rows]),
        }

    graph, control = traces["graph"], traces["graph_off"]
    incremental_cost = sum(graph[q]["usd"] - control[q]["usd"] for q in ids)
    return {
        "trace_sha256": sha256(archive).hexdigest(),
        "model": "gemini-3.1-flash-lite",
        "arms": arms,
        "paired_graph_minus_graph_off": {
            "total_estimated_usd": str(incremental_cost),
            "mean_estimated_usd": str(round(incremental_cost / len(ids), 10)),
            "retrieval_ms": timing([graph[q]["retrieval_ms"] - control[q]["retrieval_ms"] for q in ids]),
            "total_ms": timing([graph[q]["latency_ms"] - control[q]["latency_ms"] for q in ids]),
        },
    }


def pilot_scenarios():
    fee, checks, target = 1500, 30, Decimal("0.25")
    scenarios = []
    for hourly_rate, manual_minutes in ((100, 30), (150, 60), (200, 60)):
        manual_hours = Decimal(checks * manual_minutes) / 60
        savings = manual_hours * target * hourly_rate
        break_even_hours = Decimal(fee) / hourly_rate
        scenarios.append({
            "loaded_usd_per_hour": hourly_rate,
            "manual_minutes_per_check": manual_minutes,
            "labor_savings_at_target_usd": str(round(savings, 2)),
            "net_after_fee_at_target_usd": str(round(savings - fee, 2)),
            "break_even_hours_saved": str(round(break_even_hours, 2)),
            "break_even_minutes_saved_per_check": str(round(break_even_hours * 60 / checks, 2)),
            "break_even_reduction_percent": str(round(100 * break_even_hours / manual_hours, 2)),
        })
    return {
        "fee_usd": fee,
        "checks": checks,
        "target_time_reduction_percent": int(target * 100),
        "assumed_extra_buyer_cost_usd": 0,
        "scenarios": scenarios,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("answers", nargs="?", type=Path, default=DEFAULT_TRACE)
    args = parser.parse_args()
    result = {"v1": analyze(args.answers), "pilot": pilot_scenarios()}
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
