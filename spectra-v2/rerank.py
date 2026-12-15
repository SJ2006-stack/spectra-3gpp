"""Rerank retrieved candidates using explicit table lookup constraints."""
from functools import lru_cache
import re

from retrieval import _table_ids, parse_table

_CONSTRAINT = re.compile(
    r"(?<![\w.])(?:"
    r"(?:case|cluster|tap|(?:alpha|p0)\s+combination)\s*[-#]?\s*[a-z]*\d+"
    r"|(?:deployment|tdl|cdl)\s*-\s*[a-z]\d*"
    r"|\d+(?:\.\d+)?\s*(?:[kmg]bps|[gmk]?hz|km|m|ms|dbm?|%|°)"
    r")(?![\w.])",
    re.IGNORECASE,
)


def _constraints(text):
    text = text.lower().translate(str.maketrans("–—−", "---"))
    text = re.sub(r"(\d+)\s+(?:percentile|percent)\b", r"\1%", text)
    text = re.sub(r"(\d+)\s+degrees?\b", r"\1°", text)
    text = re.sub(r"(\d+)\[(\w+)\]", r"\1 \2", text)
    return {re.sub(r"[\s#-]", "", match.group()) for match in _CONSTRAINT.finditer(text)}


@lru_cache(maxsize=512)
def _table_constraints(table):
    rows = [
        [_constraints(cell) for cell in row]
        for row in parse_table(table)
    ]
    columns = [
        set().union(*(row[index] for row in rows if index < len(row)))
        for index in range(max(map(len, rows), default=0))
    ]
    return set().union(*columns), [set().union(*row) for row in rows] + columns


def rerank(question, ids, by_id):
    """Return every candidate ID, retaining the original order on score ties."""
    wanted = _constraints(question)
    table_refs = _table_ids(question)
    if not wanted and not table_refs:
        return list(ids)

    def score(item):
        rank, passage_id = item
        doc = by_id.get(passage_id, {})
        table = doc.get("table") or ""
        if not table:
            return -rank
        available, axes = _table_constraints(table)
        caption = (doc.get("text") or "").lstrip().partition("\n")[0]
        heading = f"{doc.get('section', '')} {caption}"
        heading_matches = wanted & _constraints(heading)
        matches = wanted & (available | heading_matches)
        # Tables with several matching values on one axis offer a tighter lookup.
        aligned = max((len(wanted & axis) for axis in axes), default=0)
        bonus = 0.9 * len(matches) + 0.4 * len(heading_matches)
        bonus += 1.1 * max(0, aligned - 1)
        bonus += 3 * bool(table_refs & _table_ids(caption))
        return bonus - rank

    return [passage_id for _, passage_id in sorted(enumerate(ids), key=score, reverse=True)]
