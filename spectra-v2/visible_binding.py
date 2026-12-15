"""Bind explicit load and traffic conditions to visible throughput cells."""
import re
from decimal import Decimal

from extract import QUESTION, REQUEST_END, SCALAR, _label, _normalize, _metric
from packing import _clean, _line
from retrieval import parse_table

NUM = r"([+-]?\d+(?:\.\d+)?)"


def _load(q, rows):
    if len(rows) < 4 or any(len(r) < 3 for r in rows[:3]):
        return
    if _normalize(rows[1][1]) != "combination":
        return
    for load in re.findall(r"\b(?:high|low) load\b", q):
        if load != _normalize(rows[0][0]):
            return
    axes = [re.findall(rf"\b{key} {NUM}(?![\d.])", q) for key in ("case", "alpha", "p 0")]
    if any(len(axis) != 1 for axis in axes):
        return
    case, alpha, power = (Decimal(axis[0]) for axis in axes)
    stats = re.findall(r"\b(?:mean|\d+ percent)\b", q)
    metrics = re.findall(r"\b(?:(?:aerial|terrestrial) ue throughput|ru)\b", q)
    if len(metrics) != 1:
        return
    metric = metrics[0]
    if metric == "ru":
        if stats:
            return
        stat = "ru"
    elif len(stats) == 1:
        stat = stats[0]
    else:
        return
    for i, row in enumerate(rows[3:], 3):
        if len(row) < 3 or _normalize(row[0]) != f"case {case}":
            continue
        pair = re.fullmatch(rf"alpha {NUM} p 0 {NUM}", _normalize(row[1]))
        if not pair or tuple(map(Decimal, pair.groups())) != (alpha, power):
            continue
        # A repeated combination may report relative changes in a second row.
        if row[3:] and all(cell.endswith("%") for cell in row[3:]):
            continue
        for j, (label, sub) in enumerate(zip(rows[1], rows[2])):
            if _label(label)[0] == metric and _normalize(sub) == stat:
                yield i, j, {0, 1, 2, i}


def _traffic(question, rows):
    match = QUESTION.search(question)
    if not match:
        return
    parts = REQUEST_END.split(question[match.end():], 1)
    request = _normalize(parts[0])
    context = _normalize(question[:match.start()] + " " + " ".join(parts[1:]))
    cases = re.findall(r"\bcase (\d+)\b", context)
    traffic = re.findall(rf"{NUM} mbps\b", context)
    ru = re.findall(rf"\bru (?:of )?{NUM} percent\b", context)
    if len(cases) != 1 or len(traffic) + len(ru) < 1 or max(len(traffic), len(ru)) > 1:
        return
    if "gain" in request or "throughput" not in request or re.search(r"\b(?:antenna|combination|steering|baseline|beamforming)\b", context):
        return
    labels = [_label(r[0])[0] for r in rows]
    constraints = {"aerial ue ratio case": "case " + cases[0]}
    if traffic:
        constraints["offered traffic per cell"] = Decimal(traffic[0])
    if ru:
        constraints["ru"] = Decimal(ru[0])
    if any(labels.count(key) != 1 for key in constraints):
        return
    axes = {labels.index(k): v for k, v in constraints.items()}
    for i, row in enumerate(rows):
        if not _metric(row[0], request):
            continue
        for j in range(1, len(row)):
            for k, expected in axes.items():
                if j >= len(rows[k]):
                    break
                cell = rows[k][j]
                scalar = SCALAR.fullmatch(cell.replace("−", "-"))
                actual = Decimal(scalar[1]) if scalar else _normalize(cell)
                if actual != expected:
                    break
            else:
                yield i, j, {*axes, i}


def select(question, doc, excerpt):
    """Resolve across the full table so omitted duplicates cannot make a match unique."""
    rows = parse_table(doc.get("table", ""))
    q = _normalize(question)
    if "gbps" in q or "kbps" in q or len(rows) < 2 or re.search(r"\b(?:change|difference|between|compare|highest|lowest|sum|average|increase|decrease)\b", q):
        return None
    if _normalize(rows[0][0]) in {"high load", "low load"}:
        if "gain" in q:
            return None
        hits = list(_load(q, rows))
    else:
        hits = list(_traffic(question, rows))
    if len(hits) != 1:
        return None
    i, j, required = hits[0]
    visible = {_clean(line) for line in excerpt.splitlines()}
    visible.update(_clean(_line(row)) for row in parse_table(excerpt))
    if j >= len(rows[i]) or any(_clean(_line(rows[k])) not in visible for k in required):
        return None
    value = rows[i][j].replace("−", "-")
    if SCALAR.fullmatch(value):
        return value, i, j
    return None
