import json

from audit_gold import TABLE_ID, find_disputes, sensitivity
from corpus import ROOT, load_docs, questions


def test_direct_reliability_dispute():
    population = questions()
    source = next(doc for doc in load_docs() if doc["id"] == TABLE_ID)
    disputed, = find_disputes(population, source)
    assert disputed["id"] == "6749e7eb-478b-411c-ba62-872ffe99f223"
    assert (disputed["prbs"], disputed["height_m"]) == ("50", "30")
    assert (disputed["gold"], disputed["source_percent"]) == ("99.62", "99.95")


def test_paired_sensitivity_with_official_normalization():
    population = questions()
    rows = [json.loads(line) for line in (ROOT / "frozen/answers.jsonl").read_text().splitlines()]
    flagged = [{"id": "6749e7eb-478b-411c-ba62-872ffe99f223"}]
    result = sensitivity(rows, population, flagged)
    official = json.loads((ROOT / "frozen/metrics.json").read_text())
    for arm, with_flag in result["with_flags"].items():
        without_flag = result["without_flags"][arm]
        assert with_flag["correct"] / with_flag["labeled_items"] == official["arms"][arm]["accuracy"]
        assert without_flag == {"correct": with_flag["correct"], "labeled_items": 240}
    partial = sensitivity(rows[1:], population, flagged)
    assert (partial["complete_items"], partial["incomplete_items"]) == (244, 1)
