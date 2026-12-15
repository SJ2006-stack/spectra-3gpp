import json

import pytest

from checkpoint_profile import profile
from corpus import ARMS, ROOT


def test_saved_checkpoint_matches_published_profile():
    checkpoint = ROOT / "frozen/answers.jsonl"
    published = json.loads((ROOT / "docs/checkpoint-profile.json").read_text())

    actual = profile(checkpoint)

    assert actual == published
    assert (actual["complete"], actual["labeled"]) == (245, 241)
    assert set(actual["methods"]) == set(ARMS)


def test_timing_uses_only_questions_present_in_all_arms(tmp_path):
    path = tmp_path / "answers.jsonl"
    rows = [
        dict(
            id=question_id, arm=arm, status="abstain", fingerprint="run",
            retrieval_ms=retrieval, latency_ms=total, usd=0,
        )
        for arm in ARMS
        for question_id, retrieval, total in [
            ("fixture-a", 10, 60),
            ("fixture-b", 30, 100),
        ]
    ]
    rows.append(dict(rows[0], id="fixture-incomplete", retrieval_ms=2000, latency_ms=4000))
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))

    result = profile(path)

    assert (result["complete"], result["labeled"]) == (2, 0)
    for metrics in result["methods"].values():
        assert metrics["retrieval_ms"] == 20
        assert metrics["remaining_ms"] == 60


@pytest.mark.parametrize(
    ("extra_fields", "message"),
    [
        ({"fingerprint": "other"}, "Mixed runs"),
        ({}, "Failed or duplicated row"),
        ({"id": "failed", "status": "error"}, "Failed or duplicated row"),
    ],
)
def test_profile_rejects_invalid_runs(tmp_path, extra_fields, message):
    path = tmp_path / "answers.jsonl"
    row = dict(id="fixture-a", arm="vector", status="abstain", fingerprint="run")
    path.write_text(json.dumps(row) + "\n" + json.dumps(dict(row, **extra_fields)) + "\n")

    with pytest.raises(ValueError, match=message):
        profile(path)
