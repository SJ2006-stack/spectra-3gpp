"""Trial reader window retaining exact header and data lines for cell checks."""
import math
import re
from collections import Counter

import packing
from packing import compact as original_compact
from retrieval import parse_table


def _lines(row):
    # Grid parsing expands a spanning note into a copy in every column.
    if len(row) > 1 and len(set(row)) == 1 and len(row[0]) > 60:
        return re.split(r"\s+(?=NOTE\s*\d+\s*:)", packing._clean(row[0]), flags=re.I)
    return [packing._line(row)]


def compact(doc, question):
    rows = parse_table(doc["table"])
    if not rows:
        return original_compact(doc, question)
    count = packing._header_count(rows)
    headers = "\n".join(map(packing._line, rows[:count]))
    limit = packing.BYTE_LIMIT
    if len(headers.encode()) >= limit:
        return packing._clip(headers, limit)
    metadata = [packing._clip(packing._clean(doc["text"]), 210)]
    identity = " · ".join(filter(None, [doc.get("title","").split(" - ")[0], doc.get("release")]))
    if identity:
        metadata.insert(0, packing._clip(identity, 90))
    query = packing._tokens(question)
    for phrase, abbreviation in (
        ("standard deviation", "sigma"), ("zenith spread of arrival", "zsa"),
        ("zenith spread of departure", "zsd"), ("azimuth spread of arrival", "asa"),
        ("azimuth spread of departure", "asd"),
    ):
        if phrase in question.casefold():
            query.add(abbreviation)
    candidates = []
    for row in rows[count:]:
        labels = packing._tokens(" ".join(row[:2]))
        for line in _lines(row):
            candidates.append((line, packing._tokens(line) & query, labels))
    frequency = Counter(t for _, tokens, _ in candidates for t in tokens)

    def score(item):
        line, tokens, labels = item
        bonus = 3 if re.match(r"NOTE\s*\d+:", line, re.I) and "note" in query else 0
        if "case" in query and "note" not in query and " | " not in line:
            bonus -= 20
        return bonus + sum(math.log1p(len(candidates) / frequency[t]) *
                           (1.45 if t in labels else 1) for t in sorted(tokens))

    ranked = sorted(candidates, key=score, reverse=True)
    remaining = limit - len(headers.encode())
    reserve = next((len(line.encode()) + 1 for line, _, _ in ranked
                    if len(line.encode()) < remaining), 0)
    lines = []
    for part in metadata:
        cost = len(part.encode()) + 1
        if part and cost + reserve <= remaining:
            lines.append(part)
            remaining -= cost
    lines.append(headers)
    for line, _, _ in ranked:
        cost = len(line.encode()) + 1
        if cost <= remaining:
            lines.append(line)
            remaining -= cost
    return "\n".join(lines)
