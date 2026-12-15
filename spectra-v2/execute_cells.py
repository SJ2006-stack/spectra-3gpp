"""Resolve direct table questions against indexed HydraDB cells."""

import re
import unicodedata
from collections import defaultdict
from collections.abc import Mapping, Sequence

import graph_engine as graph

_DIRECT = re.compile(r"^\s*(?:what|which|how much|for|in|according to|define)\b", re.I)
_COMPARISON = re.compile(
    r"\b(?:differ(?:s|ence)? between|change from|how many|compare[sd]? (?:with|to)|both)\b", re.I
)
_GENERIC = {"", "value", "values", "parameter", "parameters", "description", "scenario"}
_NUMBER = re.compile(r"[+-]?\d+(?:\.\d+)?")
_NOTES = re.compile(r"\s*\(\s*note\b[^)]*\)", re.I)
_TOKEN = re.compile(r"[+-]?\d+(?:\.\d+)?|[^\W\d_]+")
_START_KEY = re.compile(r"\b(?:tap|cluster|case|combination|type|source|deployment|scenario)\b")


def _words(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold().replace("−", "-")
    text = re.sub(r"(?<=[a-z])-(?=\d)", " ", text)
    text = graph._SCS.sub("scs", text)
    text = re.sub(r"(\d)(?:st|nd|rd|th)\s+percentile", r"\1 percent", text)
    text = re.sub(r"%|\bpercent(?:age|ile)?\b", " percent ", text)
    text = re.sub(r"°|\bdegrees?\b", " degrees ", text)
    text = re.sub(r"\bpolarization\b", "polarisation", text)
    text = re.sub(r"\bmaximum\b", "max", text)
    text = re.sub(r"\bminimum\b", "min", text)
    text = re.sub(r"\b([a-z]+)\s+(?:and|or)\s+(?=[a-z]+\b)", r"\1 ", text)
    return " ".join(_TOKEN.findall(text))


def _contains(question: str, label: str) -> bool:
    return bool(label) and f" {label} " in f" {question} "


def _match(label: str, question: str, key: str = "") -> int:
    """Score exact selector phrases with optional parenthetical annotations."""
    label = _NOTES.sub("", label)
    variants = [label, re.sub(r"\[[^]]*\]|\([^)]*\)", "", label)]
    scores = []
    for variant in variants:
        phrase = _words(variant)
        if phrase in _GENERIC or re.fullmatch(r"(?:row|column) \d+", phrase):
            continue
        if _NUMBER.fullmatch(phrase):
            key_name = _START_KEY.search(_words(key))
            if key_name and _contains(question, f"{key_name[0]} {phrase}"):
                scores.append(4)
            elif _contains(question, phrase) and "." in phrase:
                scores.append(2)
        elif _contains(question, phrase):
            scores.append(3 + min(8, len(phrase.split())))
    return max(scores, default=0)


def _column_score(label: str, question: str) -> int:
    return sum(_match(part, question) for part in dict.fromkeys(label.split(" / ")))


async def resolve(
    question: str, ids: Sequence[str], docs_by_id: Mapping[str, Mapping[str, str]], evidence=None
) -> graph.CellMatch | None:
    """Return a uniquely matched graph cell and its zero-based source coordinates."""
    if not _DIRECT.search(question) or _COMPARISON.search(question):
        return None
    addresses = {graph._address(value) for value in graph._TABLE.findall(question)}
    specs = set(graph._SPEC.findall(question))
    text = _words(graph._RELEASE.sub("", graph._SPEC.sub("", graph._TABLE.sub("", question))))
    if not text:
        return None

    eligible = set()
    table_keys = set()
    for passage in dict.fromkeys(ids):
        doc = docs_by_id.get(passage)
        if not doc or not doc.get("table"):
            continue
        caption = graph._CAPTION.match(doc.get("text", ""))
        if not caption or (addresses and graph._address(caption[1]) not in addresses):
            continue
        spec = graph._spec(doc.get("title", ""))
        if specs and spec not in specs:
            continue
        eligible.add(passage)
        table_keys.add(graph._storage_key(f'table:{spec}/{graph._address(caption[1]).lower()}'))
    if not eligible:
        return None

    if evidence is None:
        records = await graph._connection().run_cypher(
            graph._CELL_TRAVERSAL.format(seek="t.id IN $keys"),
            {
                "ns": graph._NAMESPACE,
                "keys": sorted(table_keys),
            },
        )
        evidence=records.rows
    properties = {}
    by_row = defaultdict(dict)
    columns = defaultdict(set)
    for cell in evidence:
        passage = cell["passage"]
        owner = cell["cell_id"].split(":", 1)[1].split("/", 1)[0]
        if passage not in eligible or owner != passage.lower():
            continue
        for doc in (cell["row_doc"], cell["column_doc"]):
            if doc not in properties:
                properties[doc] = graph._entity_properties(doc)
        row = properties[cell["row_doc"]]
        col = properties[cell["column_doc"]]["index"]
        columns[passage].add(col)
        if row["is_data"]:
            by_row[passage, row["index"]][col] = cell

    matches = []
    for (passage, row), cells in by_row.items():
        for col, cell in cells.items():
            row_label, column_label = cell["row_label"], cell["column_label"]
            row_key = properties[cell["row_doc"]]["key_label"]
            row_score = _match(row_label, text, row_key) if col else 0
            col_score = _column_score(column_label, text)
            sibling_scores = [
                _match(other["value"], text, other["column_label"])
                for other_col, other in cells.items()
                if other_col not in {0, col}
            ]
            selector = row_score + sum(sorted(sibling_scores, reverse=True)[:2])
            if col_score and selector:
                score = col_score + selector
            elif row_score and col == 1 and columns[passage] == {0, 1}:
                if _words(column_label) not in {"value", "values", "description"}:
                    continue
                score = row_score
            else:
                continue
            spec, address = graph._scope(cell["table_id"]), cell["table_address"]
            value = cell["value"]
            matches.append(
                (score, {
                    "id": passage,
                    "row": row,
                    "col": col,
                    "value": value,
                    "path": [
                        f"3GPP {spec} Table {address}", "HAS_ROW", row_label,
                        "HAS_CELL", value, "IN_COLUMN", column_label, passage,
                    ],
                })
            )
    matches.sort(key=lambda item: -item[0])
    if not matches or (len(matches) > 1 and matches[0][0] == matches[1][0]):
        return None
    return matches[0][1]
