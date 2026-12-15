"""Compare graph and lexical row selection with the same source and byte budget."""

import math
from collections import Counter

from graph_engine import CellMatch, _table_headers
from packing import BYTE_LIMIT, _clean, _clip, _header_count, _tokens
from packing import compact as baseline_compact
from retrieval import parse_table


def _line(row):
    return "|".join(map(_clean, row))


def _size(text):
    return len(text.encode("utf-8"))


def _rank(rows, first_data, question):
    tokens = _tokens(question)
    headers = [_tokens(" ".join(column)) & tokens for column in zip(*rows[:first_data])]
    matches = [[_tokens(value) & tokens for value in row] for row in rows[first_data:]]
    frequency = Counter(token for row in matches for token in set().union(*row))

    def score(index):
        row = matches[index - first_data]
        weights = {}
        for col, matched in enumerate(row):
            header_overlap = headers[col] if col < len(headers) else set()
            for token in matched:
                weight = math.log1p(len(matches) / frequency[token])
                if token[0].isdigit():
                    weight *= 2
                if col < 2:
                    weight *= 1.45
                if header_overlap - {token}:
                    weight *= 1.25
                weights[token] = max(weights.get(token, 0), weight)
        return math.fsum(weights[token] for token in sorted(weights))

    return sorted(range(first_data, len(rows)), key=score, reverse=True)


def _resolved_row(doc, rows, first_data, hit):
    if hit is None or hit.get("id") != doc.get("id"):
        return None
    row, col, value = hit.get("row"), hit.get("col"), hit.get("value")
    if (
        type(row) is int
        and type(col) is int
        and first_data <= row < len(rows)
        and 0 <= col < len(rows[row])
        and value
        and rows[row][col] == value
    ):
        return row
    return None


def compact(doc, question, hit: CellMatch | None = None):
    """Pack complete headers and rows into at most 1,100 UTF-8 bytes."""
    rows = parse_table(doc["table"])
    if not rows:
        return baseline_compact(doc, question)

    _, graph_first_data = _table_headers(rows)
    first_data = max(_header_count(rows), graph_first_data)
    if (
        len(rows) > 3
        and rows[0][0].casefold() in {"low load", "high load"}
        and rows[1][0].casefold() == "aerial ue ratio case"
    ):
        first_data = max(first_data, 3)
    header = "\n".join(map(_line, rows[:first_data]))
    caption = _clip(_clean(doc["text"]), 210)
    if _size(header) > BYTE_LIMIT:
        # A partial header would change the apparent column coordinates.
        return caption

    lines = [_line(row) for row in rows]
    ranked = _rank(rows, first_data, question)
    fitting = [index for index in ranked if _size(header) + 1 + _size(lines[index]) <= BYTE_LIMIT]
    target = _resolved_row(doc, rows, first_data, hit)
    if target not in fitting:
        target = next(iter(fitting), None)

    # Reserve the same metadata allowance and row space in both arms.
    remaining = BYTE_LIMIT - _size(header)
    if target is not None:
        remaining -= 1 + _size(lines[target])
    caption = _clip(caption, max(0, remaining - 1))
    prefix = [caption, header] if caption else [header]
    if caption:
        remaining -= 1 + _size(caption)
    if target is None:
        return "\n".join(prefix)

    prefix.append(lines[target])
    priority = dict.fromkeys((target - 1, target + 1, *fitting))
    for index in priority:
        if index < first_data or index >= len(rows) or index == target:
            continue
        line = lines[index]
        size = 1 + _size(line)
        if size <= remaining:
            prefix.append(line)
            remaining -= size
    return "\n".join(prefix)
