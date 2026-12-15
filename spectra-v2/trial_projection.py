"""Keep all traffic groups for explicitly named aerial UE cases."""
import re

import packing
import trial_windows
from retrieval import parse_table


def compact(doc, question):
    cases = set(re.findall(r"\bcase\s+(\d+)\b", question.casefold()))
    if not cases or re.search(r"\b(?:cases|highest|lowest|best|worst|compared|which case)\b|\b(?:and|or|to|through)\s+\d+\b", question, re.I):
        return trial_windows.compact(doc, question)
    rows = parse_table(doc["table"])
    if not rows or not rows[0][0].casefold().startswith("offered traffic per cell"):
        return trial_windows.compact(doc, question)
    if len("\n".join(map(packing._line, rows)).encode()) <= packing.BYTE_LIMIT:
        return trial_windows.compact(doc, question)
    count = packing._header_count(rows)
    width = len(rows[0])
    labels = next((row for row in rows[:count]
                   if row[0].casefold() == "aerial ue ratio case"), None)
    if not labels or width < 5 or any(len(row) != width for row in rows):
        return trial_windows.compact(doc, question)
    columns = [0]
    available = set()
    for index, cell in enumerate(labels[1:], 1):
        match = re.fullmatch(r"case\s+(\d+)", cell, re.I)
        if not match:
            return trial_windows.compact(doc, question)
        available.add(match[1])
        if match[1] in cases:
            columns.append(index)
    if not cases <= available or len(columns) == width:
        return trial_windows.compact(doc, question)
    table = "\n".join("| " + packing._line([row[i] for i in columns]) + " |"
                      for row in rows)
    return trial_windows.compact(dict(doc, table=table), question)
