"""Format one scalar without changing its magnitude or inferring conversions."""
import re

from extract import SCALAR, _label, _table_headers, _unit_key, parse_table


def refine(question, doc, row, column, value):
    rows = parse_table(doc.get("table", ""))
    if not (0 <= row < len(rows) and 0 <= column < len(rows[row])):
        return value
    raw = rows[row][column].strip()
    cleaned = re.sub(r"\s*\(note\s*\d+\)$", "", raw, flags=re.I).strip()
    scalar = SCALAR.fullmatch(cleaned)
    if not scalar or value.strip() not in (raw, cleaned, scalar[1]):
        return value
    number = scalar[1].replace("−", "-")
    if re.search(r"\b(?:without units?|number only|numeric value only)\b", question, re.I):
        return number
    if scalar[2]:
        return cleaned.replace("−", "-")
    labels = [r[column] for r in rows[:min(row, _table_headers(rows))] if column < len(r)]
    if column:
        labels.append(rows[row][0])
    units = {_unit_key(u): u for label in labels for u in _label(label)[1]}
    if len(units) != 1:
        return value
    key, unit = next(iter(units.items()))
    # Training answers favor units on direct throughput requests, but
    # usually give bare numbers when the question already names the unit.
    metric = re.search(r"\bthroughput( gain)? for\b", question, re.I)
    if not metric or key != ("%" if metric[1] else "mbps"):
        return value
    if re.search(r"\b(?:percentage|percent|Mbps)\b", question, re.I):
        return value
    return number + ("" if unit == "%" else " ") + unit
