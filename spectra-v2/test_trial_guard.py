import trial_guard


def table(number, row=""):
    return dict(text=f"Table 1-{number}: Speed", title="TR 38.901", table=row or "grid")


def test_source_identity(monkeypatch):
    monkeypatch.setattr(trial_guard.trial_windows, "compact", lambda d, q: d["table"])
    docs = [table(1), table(2)]
    assert trial_guard.accept("Speed in Table 1-2?", docs, 1)
    assert not trial_guard.accept("Speed in Table 1-2?", docs, 0)
    assert not trial_guard.accept("Speed in TR 38.811?", docs, 0)
    assert not trial_guard.accept("Speed?", docs, -1)
    assert not trial_guard.accept("Speed?", docs * 2, 3)


def test_visible_conditions(monkeypatch):
    monkeypatch.setattr(trial_guard.trial_windows, "compact", lambda d, q: d["table"])
    docs = [table(1, "30 GHz"), table(2, "20 GHz")]
    assert not trial_guard.accept("Speed at 20 GHz?", docs, 1)
    assert not trial_guard.accept("Speed at 20 GHz?", docs, 0)
    assert trial_guard.accept("Speed?", docs, 0)
    assert not trial_guard.accept("Speed?", docs, 1)
