"""Conservative extraction of scalar values from visible table cells."""
import re
import unicodedata
from decimal import Decimal, InvalidOperation

from packing import _header_count, _line
from retrieval import parse_table

UNIT = r"[%°]|[A-Za-zµμ]+(?:[²³23])?(?:/[A-Za-zµμ]+(?:[²³23])?)*"
SCALAR = re.compile(rf"([+−-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+−-]?\d+)?)(?:\s*({UNIT}))?")
UNITS = re.compile(rf"\[\s*({UNIT})\s*\]|\(\s*({UNIT})\s*\)")
KNOWN_UNITS = set(
    "% ° deg degree degrees db dbi dbm dbw db/k db/t hz khz mhz ghz bps kbps mbps gbps "
    "kbit/s mbit/s gbit/s s ms us µs ns km m cm mm km/s m/s km2 m2 w mw kw k ppm byte bytes".split()
)
QUESTION = re.compile(r"\b(?:what (?:is|was|are|were)|how much (?:is|was))\s+(?:the\s+)?", re.I)
REQUEST_END = re.compile(r"\b(?:for|with|at|when|under|using|compared to|in|of(?=\s+(?:tap|cluster|case)\b))\b", re.I)
INDEXED = re.compile(r"\b(?:tap|cluster)\s+\d+\b")
UNSUPPORTED = re.compile(r"\b(?:difference between|differ between|ratio of|sum of|change from|total of)\b", re.I)


def _normalize(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    text = text.replace("%", " percent ").replace("°", " degrees ")
    text = re.sub(r"(?<=\d)(?:st|nd|rd|th)?\s+percentile\b", " percent", text)
    text = re.sub(r"\bminimum\b", "min", text)
    text = re.sub(r"\bmaximum\b", "max", text)
    text = re.sub(r"\bpercentage\b", "percent", text)
    return " ".join(re.findall(r"[+−-]?\d+(?:\.\d+)?|[^\W\d_]+", text)).replace("−", "-")


def _has(text, phrase):
    return bool(phrase) and f" {phrase} " in f" {text} "


def _unit_key(unit):
    unit = unicodedata.normalize("NFKC", unit).casefold().strip()
    return {
        "deg": "°", "degree": "°", "degrees": "°", "μs": "us",
        "kbit/s": "kbps", "mbit/s": "mbps", "gbit/s": "gbps", "bytes": "byte",
    }.get(unit, unit)


def _label(label):
    label = re.sub(r"\s*\(NOTE\b[^)]*\)", "", label, flags=re.I)
    units = []

    def remove_unit(match):
        unit = match[1] or match[2]
        if _unit_key(unit) in KNOWN_UNITS:
            units.append(unit)
            return ""
        return match[0]

    label = UNITS.sub(remove_unit, label)
    label = re.sub(r"\bin\s*$", "", label, flags=re.I)
    return _normalize(label), tuple(units)


def _matches(label, question):
    return _has(question, _normalize(re.sub(r"\s*\(NOTE\b[^)]*\)", "", label, flags=re.I)))


def _selector(value, heading, question):
    scalar = SCALAR.fullmatch(value)
    if not scalar or scalar[2]:
        return _matches(value, question)
    heading_name, units = _label(heading)
    number = scalar[1]
    if units and _has(question, _normalize(f"{number} {units[0]}")):
        return True
    if heading_name and _has(question, _normalize(f"{heading_name} {number}")):
        return True
    return _has(question, _normalize(f"{number} {heading_name}")) if heading_name else False


def _metric(label, request):
    name, _ = _label(label)
    if len(name) < 3 or name in {"min", "max", "value", "values"}:
        return False
    return request == name or request in {f"{name} value", f"value of {name}"}


def _table_headers(rows):
    count = _header_count(rows)
    if count == 1 and len(rows) > 2:
        first, second = (_normalize(row[0]) for row in rows[:2])
        if first in {"ue type", "aerial ue ratio case"} and second in {"aerial ue ratio case", "ru percent"}:
            count = 2
    return count


def _stated_condition(heading, values, context):
    name, _ = _label(heading)
    if _has(context, name):
        return True
    if any(re.match(r"case \d+\b", _normalize(value)) for value in values):
        return bool(re.search(r"\bcase \d+\b", context))
    if name == "offered traffic per cell":
        return _has(context, "offered traffic")
    if any(value.endswith("°") for value in values):
        return bool(re.search(r"\b\d+ degrees\b", context))
    return False


def _column_conditions(headers, column, request_context):
    matched = False
    for header in headers:
        value = header[column] if column < len(header) else ""
        if not value:
            continue
        if _selector(value, header[0], request_context):
            matched = True
        elif _stated_condition(header[0], header[1:], request_context) or any(
            _selector(item, header[0], request_context) for item in header[1:]
        ):
            return False
    return matched


def extract(question, doc, visible, answer):
    """Return an unambiguous scalar with the displayed precision and cell coordinates."""
    question = question.replace("−", "-")
    match = QUESTION.search(question)
    if not match or UNSUPPORTED.search(question):
        return None
    request_text = question[match.end():]
    split = REQUEST_END.search(request_text)
    request = _normalize(request_text[:split.start()] if split else request_text)
    context = _normalize(question[:match.start()] + " " + (request_text[split.start():] if split else ""))
    rows = parse_table(doc.get("table", ""))
    if len(rows) < 2:
        return None
    proposed = SCALAR.fullmatch(answer.strip().rstrip("."))
    if answer.strip() and not proposed:
        return None

    header_count = _table_headers(rows)
    headers = rows[:header_count]
    candidates = set()
    for index, row in enumerate(rows[header_count:], header_count):
        for column in range(1, len(row)):
            column_labels = [header[column] for header in headers if column < len(header)]
            if _metric(row[0], request):
                parameter = len(row) == len(rows[0]) == 2 and _normalize(rows[0][1]) in {"value", "values"}
                if (parameter and proposed) or _column_conditions(headers, column, context):
                    candidates.add((index, column, row[0]))
            labels = [label for label in column_labels if _metric(label, request)]
            if not labels or not _selector(row[0], headers[-1][0], context):
                continue
            if len(headers) == 1 and len(row) > 1 and "pas" in _normalize(headers[0][1]):
                if not _matches(row[1], context):
                    continue
            if len(headers) > 1 and not _column_conditions(
                [header for header in headers if column < len(header) and header[column] not in labels],
                column, context,
            ):
                continue
            candidates.update((index, column, label) for label in labels)
    if len(candidates) != 1:
        return None

    index, column, label = candidates.pop()
    visible_lines = {" ".join(line.split()) for line in visible.splitlines()}
    visible_lines.update(" ".join(_line(row).split()) for row in parse_table(visible))
    if any(" ".join(_line(row).split()) not in visible_lines for row in (*headers, rows[index])):
        return None
    cell = rows[index][column]
    value = SCALAR.fullmatch(cell)
    if not value:
        return None
    if proposed:
        try:
            if Decimal(value[1].replace("−", "-")) != Decimal(proposed[1].replace("−", "-")):
                return None
        except InvalidOperation:
            return None
    declared_units = _label(label)[1]
    units = {_unit_key(unit) for unit in (*declared_units, value[2]) if unit}
    requested = None
    if split:
        requested = re.match(
            rf"in\s+\[?({UNIT})(?=[\s\]?,.]|$)", request_text[split.start():], re.I,
        )
    requested_unit = _unit_key(requested[1]) if requested else ""
    if requested_unit in KNOWN_UNITS and requested_unit not in units:
        return None
    if len(units) > 1 or (proposed and proposed[2] and _unit_key(proposed[2]) not in units):
        return None
    # New layouts can verify a reader's value. Without that corroboration,
    # require an indexed tap/cluster or a unit attached directly to the cell.
    if not proposed and not value[2] and not INDEXED.search(context):
        return None
    if proposed and not value[2] and declared_units:
        unit = declared_units[0]
        cell += unit if unit in {"%", "°"} else " " + unit
    return cell.replace("−", "-"), index, column
