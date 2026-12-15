import json

import pytest

from corpus import ARMS, ROOT, load_docs, questions
from full_stats import paired_statistics, summarize


def test_archived_v1_full_statistics():
    table_ids = {doc["id"] for doc in load_docs() if doc["table"]}
    with (ROOT.parent / "spectra" / "results" / "answers.jsonl").open() as source:
        result = summarize((json.loads(line) for line in source), questions(), table_ids)
    assert result["questions"] == 523
    assert result["accuracy"] == {
        "labeled": 519,
        "arms": {
            "vector": {"exact": 108, "verified": 93},
            "hybrid": {"exact": 141, "verified": 129},
            "graph_off": {"exact": 181, "verified": 170},
            "graph": {"exact": 185, "verified": 173},
        },
    }
    assert result["reference_types"]["table"] == result["accuracy"]
    assert result["reference_types"]["prose"]["labeled"] == 0
    assert result["paired"]["groups"] == 249
    assert result["paired"]["resamples"] == 5000
    control = result["paired"]["comparisons"]["graph_off"]
    assert (control["exact"]["wins"], control["exact"]["losses"]) == (6, 2)
    assert control["exact"]["ci95"] == pytest.approx([-0.002012, 0.018832], abs=1e-6)
    assert result["timing_and_cost"]["graph"]["retrieval_ms"] == {"p50": 168.03, "p95": 829.67}


def test_bootstrap_resamples_whole_reference_groups():
    wins = dict.fromkeys(ARMS, (0, 0)) | {"graph": (1, 1)}
    losses = dict.fromkeys(ARMS, (1, 1)) | {"graph": (0, 0)}
    scored = [("ref-with-four-questions", wins)] * 4 + [("ref-with-one-question", losses)]
    comparison = paired_statistics(scored)["comparisons"]["graph_off"]["exact"]
    assert comparison == {"delta": 0.6, "ci95": [-1.0, 1.0], "wins": 4, "losses": 1, "ties": 0}


def test_incomplete_run_is_rejected():
    with pytest.raises(ValueError, match="Incomplete answer run"):
        summarize([], [("id", "Question?", "Gold", "reference")], set())


def test_wrong_config_and_hidden_citation():
    directory = ROOT / "frozen"
    cfg = json.loads((directory / "answers-config.json").read_text())
    first = next(row for row in map(json.loads,(directory / "answers.jsonl").read_text().splitlines())
                 if row["status"] == "ok")
    for citations in ([],[3],[4]):
        with pytest.raises(ValueError,match='citation'):
            summarize([dict(first,citations=citations)],questions(),set(),cfg)
    with pytest.raises(ValueError,match='config'):
        summarize([dict(first,fingerprint="altered")],questions(),set(),cfg)


def test_split_disclosure():
    from split_audit import audit
    values=audit()
    assert values['shared_ids']==0
    assert values['test_questions_with_shared_target']==523
    assert len(values['conflicting_prompts'])==3
