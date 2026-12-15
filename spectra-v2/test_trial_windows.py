import packing
import trial_windows


def test_window(monkeypatch):
    note = "NOTE 1: " + "α" * 140 + " NOTE 2: satellite beam"
    rows = [("Scenarios", "Metric"), ("Scenarios", "β"),
            ("case 3", "10"), (note, note)] + [(str(i), "δ" * 90) for i in range(12)]
    monkeypatch.setattr(trial_windows, "parse_table", lambda _: rows)
    doc = dict(table="", text="caption")
    text = trial_windows.compact(doc, "What is Note 2 about the satellite beam in case 3?")
    assert len(text.encode()) <= packing.BYTE_LIMIT
    lines = text.splitlines()
    assert lines[1:3] == list(map(packing._line, rows[:2]))
    assert "NOTE 2: satellite beam" in lines
    assert "case 3 | 10" in lines
    assert set(lines[3:]) <= set(map(packing._line, rows)) | set(trial_windows._lines(rows[3]))


def test_reserve_complete_row(monkeypatch):
    rows = [("Name", "Details"), ("service", "α" * 520)]
    monkeypatch.setattr(trial_windows, "parse_table", lambda _: rows)
    text = trial_windows.compact(dict(table="", text="c" * 210), "service")
    assert text.splitlines() == list(map(packing._line, rows))
