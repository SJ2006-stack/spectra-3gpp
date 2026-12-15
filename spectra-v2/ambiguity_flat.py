"""Extract labeled cells from the source passage and pipe-delimited table."""

import re
from typing import TypedDict

from retrieval import parse_table


# These source conventions mirror table ingestion in graph_engine.
_ADDRESS = r"(?:[A-Z]\.\d+(?:\.\d+)*|\d+(?:\.\d+)*|[A-Z])"
_CAPTION = re.compile(rf"^\s*table\s+({_ADDRESS}[-–]\d+[a-z]*)\b", re.IGNORECASE)
_CASE = re.compile(r"^(?:case|combination)\s*[a-z]*\d+\b", re.IGNORECASE)
_NUMERIC = re.compile(r"[+-]?\d+(?:\.\d+)?")
_UNIT = re.compile(r"[\[(]([kmg]?hz|[kcm]?m|ms|dbm?)[\])]", re.IGNORECASE)


class Cell(TypedDict):
    row: int
    col: int
    value: str
    row_label: str
    column_label: str


def _headers(rows: tuple[tuple[str, ...], ...]) -> tuple[tuple[str, ...], int]:
    header = rows[0]
    first_data = 1
    for index, candidate in enumerate(rows[1:3], 1):
        if len(candidate) != len(header):
            continue
        repeated_group = not header[0] and len(set(header[1:])) == 1 and all(candidate)
        if repeated_group or sum(bool(_CASE.match(value)) for value in candidate[1:]) >= 2:
            header = tuple(
                " / ".join(dict.fromkeys(filter(None, (above, below))))
                for above, below in zip(header, candidate)
            )
            first_data = index + 1
    return header + ("",) * (max(map(len, rows)) - len(header)), first_data


def _name(value: str, key: str) -> str:
    return "".join(ch if ch.isprintable() else " " for ch in value).strip() or key


def cells(doc: dict[str, str]) -> list[Cell]:
    """Return nonblank data cells at their zero-based source coordinates."""
    table = doc.get("table", "")
    if not table or not _CAPTION.match(doc.get("text", "")):
        return []
    rows = parse_table(table)
    if not rows:
        return []

    headers, first_data = _headers(rows)
    unit = _UNIT.search(headers[0])
    doc_id = doc.get("id", "")
    column_labels = [
        _name(header or f"Column {col + 1}", f"{doc_id}/{col}")
        for col, header in enumerate(headers)
    ]
    result: list[Cell] = []
    for row, values in enumerate(rows[first_data:], first_data):
        row_label = values[0]
        if unit and _NUMERIC.fullmatch(row_label):
            row_label = f"{row_label} {unit[1].casefold()}"
        row_label = _name(row_label or f"Row {row + 1}", f"{doc_id}/{row}")
        for col, value in enumerate(values[1:], 1):
            if value:
                result.append(Cell(
                    row=row,
                    col=col,
                    value=_name(value, f"{doc_id}/{row}/{col}"),
                    row_label=row_label,
                    column_label=column_labels[col],
                ))
    return result
