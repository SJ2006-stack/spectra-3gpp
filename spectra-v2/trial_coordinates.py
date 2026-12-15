"""Experimental standalone scalar lookup on full table documents."""
import re

from extract import (QUESTION, REQUEST_END, SCALAR, UNSUPPORTED, _column_conditions,
                     _has, _label, _metric, _normalize, _selector, _table_headers)
from retrieval import parse_table


SPREADS = {
    "ds": ("delay spread",),
    "asd": ("aod spread", "azimuth spread of departure"),
    "asa": ("aoa spread", "azimuth spread of arrival"),
    "zsa": ("zoa spread", "zenith spread of arrival"),
    "zsd": ("zod spread", "zenith spread of departure"),
    "sf": ("shadow fading",),
    "xpr": ("cross polarization discrimination",),
    "k": ("k factor",),
}


def _scenario(q, rows):
    q = q.replace(" scenario ", " ").replace(" degree ", " degrees ")
    if len(set(rows[1][2:])) != len(rows[1][2:]) or re.search(r"with a mean of", q):
        return
    metrics = {key for key, aliases in SPREADS.items()
               if any(_has(q, phrase) for phrase in (key, *aliases))}
    if len(metrics) != 1:
        return
    metric = metrics.pop()
    distance = _has(q, "correlation distance")
    mean = _has(q, "mean")
    std = _has(q, "standard deviation")
    if sum((distance, mean, std)) != 1:
        return
    # Some PDFs use Symbol font codepoints for mu, sigma and K.
    symbol = "" if distance else ("μ" if mean else "σ")
    for i, row in enumerate(rows[2:], 2):
        if len(row) < 3 or distance != _has(_normalize(row[0]), "correlation distance"):
            continue
        label = row[1].replace("\uf06d", "μ").replace("\uf073", "σ").replace("\uf04b", "K")
        if _normalize(label) not in {symbol + metric, symbol + "lg" + metric}:
            continue
        for j, (scenario, angle) in enumerate(zip(*rows[:2])):
            name = _normalize(scenario)
            if name.startswith("urban ") and _has(q, "dense urban"):
                continue
            if (j < len(row) and _has(q, name) and _has(q, _normalize(angle))
                    and re.fullmatch(r"\d+°", angle)):
                yield i, j


def _coordinates(question, rows):
    if rows[0][0] == "Scenarios":
        yield from _scenario(_normalize(question), rows)
        return
    match = QUESTION.search(question)
    if not match:
        return
    tail = question[match.end():]
    pieces = REQUEST_END.split(tail, 1)
    request = _normalize(pieces[0])
    context = _normalize(question[:match.start()] + " " + " ".join(pieces[1:]))
    count = _table_headers(rows)
    headers = rows[:count]
    for i, row in enumerate(rows[count:], count):
        if _metric(row[0], request) or (request == "ru percent" and _label(row[0])[0] == "ru"):
            for j in range(1, len(row)):
                if _column_conditions(headers, j, context):
                    yield i, j
        if count == 1 and _selector(row[0], headers[0][0], context):
            if len(row) > 1 and "pas" in _normalize(headers[0][1]) and not _has(context, _normalize(row[1])):
                continue
            for j, label in enumerate(headers[0][1:], 1):
                if j < len(row) and _metric(label, request):
                    yield i, j


def extract(q, doc):
    """Return (displayed scalar, row, column) only for a unique coordinate."""
    if UNSUPPORTED.search(q):
        return None
    rows = parse_table(doc.get("table", ""))
    if len(rows) < 2:
        return None
    candidates = set(_coordinates(q, rows))
    if len(candidates) != 1:
        return None
    i, j = candidates.pop()
    value = rows[i][j].replace("−", "-")
    if SCALAR.fullmatch(value):
        return value, i, j
    return None
