"""Count initially disabled approvals in the recorded Review Desk sample."""

import json
from collections import Counter

from review_desk import review


def audit():
    """Summarize the recorded proposals before any local edits."""
    items = review()["items"]
    reasons = {"conflict": "conflict", "ambiguous": "missing_condition"}
    counts = Counter()
    decisions = []
    for item in items:
        status = item["status"]
        if status != "match":
            counts[reasons[status]] += 1
        decisions.append({
            "id": item["id"],
            "status": status,
            "approval_enabled": status == "match",
        })
    return {
        "sample_decisions": len(items),
        "blocked_approvals": sum(counts.values()),
        "blocked_by_reason": {reason: counts[reason] for reason in reasons.values()},
        "decisions": decisions,
    }


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
