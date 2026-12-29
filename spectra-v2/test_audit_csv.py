import csv
from pathlib import Path

from audit_csv import DEFAULT_CSV, audit, score_row
from batch_source import verified

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "coherence-bandwidth.csv"
RECORDED = Path(__file__).resolve().parent / "docs" / "synthetic-audit.csv"


def test_sample_rows_cover_the_three_decisions():
    report = audit(SAMPLE)
    assert [item["status"] for item in report["decisions"]] == [
        "contradicted", "supported", "unresolved"]
    assert report["counts"] == dict(supported=1, contradicted=1, unresolved=1)
    assert report["decisions"][0]["reason"] == "The verified cell gives 300 kHz."
    assert report["decisions"][1]["reason"] == "Bandwidth matches the verified cell."
    assert report["decisions"][2]["reason"].startswith("Specify the configuration.")


def test_synthetic_csv_matches_recorded_typescript_audit():
    report = audit(DEFAULT_CSV)
    with RECORDED.open(newline="") as handle:
        recorded = list(csv.DictReader(handle))
    assert len(report["decisions"]) == len(recorded) == 32
    for item, expected in zip(report["decisions"], recorded):
        assert item["id"] == expected["id"]
        assert item["status"] == expected["result"]
        assert item["reason"] == expected["reason"]


def test_unsupported_release_and_unknown_scs_stay_unresolved():
    cells = verified()["cells"]
    assert score_row(dict(id="x", release="16", scs_khz="60", configuration="2",
                          bandwidth_khz="300"), cells)["status"] == "unresolved"
    assert score_row(dict(id="x", release="15", scs_khz="25", configuration="2",
                          bandwidth_khz="300"), cells)["reason"] == (
        "No verified cell matches this configuration.")
