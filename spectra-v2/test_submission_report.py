from submission_report import ROOT, report


def test_complete_headline_and_diagnostics():
    summary = report(ROOT / "results")
    methods = summary["methods"]
    assert [methods[k]["top3"] for k in ("vector", "hybrid", "graph_off", "graph")] == [234,313,395,414]
    assert [methods[k]["exact"] for k in ("vector", "hybrid", "graph_off", "graph")] == [103,141,184,185]
    assert round(methods["graph"]["mean_seconds"], 2) == 4.65
    assert round(methods["graph"]["p95_seconds"], 2) == 9.81
    assert methods["graph"]["mean_usd"] == 0.00040395
    assert summary["archived_ablation"]["direct"]["control"] == 410
    groups = summary["descriptive_groups"]
    assert sum(g["n"] for g in groups.values()) == 519
    assert groups["recovered"]["graph_verified"] == 9
    assert groups["other_change"]["control_verified"] == 73
    audit = summary["recorded_ns3_source_audit"]
    assert (audit["compared"], audit["baseline_mismatches"], audit["proposed_mismatches"]) == (1260,330,0)
    assert audit["classifications"]["Matches neither"] == 52
