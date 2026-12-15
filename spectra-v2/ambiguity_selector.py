"""Resolve literal table lookups against the labels of visible cells."""

import re
import unicodedata
from decimal import Decimal

_AXIS_LABELS = ("row_label", "column_label")
_PARTS = re.compile(r"\s+(?:/|—|–|-)\s+|[|;\n]")
_REQUEST = re.compile(
    r"\b(?:what (?:is|are|was|were)|how much (?:is|was)|give|report|specify|list)\s+(?:the\s+)?"
)
_CONTEXT = re.compile(r"\b(?:for|at|with|under|when|using|assuming|given|in)\b")
_UNSUPPORTED = re.compile(
    r"\b(?:calculate|compute|compare|differ|difference between|sum of|ratio between|"
    r"change from|increase from|decrease from|how many|how does|why)\b"
)
_UNITS = re.compile(
    r"\s*(?:\bin\s+)?[\[(](?:%|°|dB[a-z]*|[kmg]?Hz|[kmg]?bps|[μunm]?s|[ckm]?m|"
    r"[mk]?W|km/h|m/s|degrees?)[\])]",
    re.IGNORECASE,
)
_FAMILY = re.compile(
    r"\b(?:case|scenario|band|release|tap|cluster|set|mode|configuration|profile|type) "
    r"(?:[a-z]?\d+(?:\.\d+)?|[a-z])\b"
)
_NUMBER = re.compile(r"([+-]?(?:\d+(?:\.\d+)?|\.\d+))(?: ([a-z%°]+))?")
_GENERIC = {"", "value", "values", "result", "results", "parameter", "parameters", "metric"}


def _normalize(value):
    value = unicodedata.normalize("NFKC", value).casefold().replace("−", "-")
    value = re.sub(r"\bminimum\b", "min", value)
    value = re.sub(r"\bmaximum\b", "max", value)
    value = re.sub(r"\bpercent(?:age)?\b", "%", value)
    value = re.sub(r"\bdegrees?\b", "°", value)
    return " ".join(re.findall(r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)|[^\W_]+|[%°]", value))


def _contains(text, phrase):
    return bool(phrase) and f" {phrase} " in f" {text} "


def _components(label):
    text = _UNITS.sub("", label)
    parts = _PARTS.split(re.sub(r"\(([^)]*)\)", r" | \1 | ", text))
    components = []
    for part in parts:
        words = _normalize(part)
        context = _CONTEXT.search(words)
        if context:
            components.extend((words[:context.start()].strip(), words[context.end():].strip()))
        else:
            components.append(words)
    return tuple(dict.fromkeys(part for part in components if part not in _GENERIC))


def _metric_name(text):
    text = text.removeprefix("value of ").removesuffix(" value").removesuffix(" values")
    gain = re.fullmatch(r"(?:% )?gain in (.+)", text)
    return f"{gain[1]} gain" if gain else text


def _metric_match(request, part):
    return _metric_name(request) == _metric_name(part)


def _value_key(value):
    normalized = _normalize(value)
    number = _NUMBER.fullmatch(normalized)
    if number:
        return Decimal(number[1]), number[2]
    return unicodedata.normalize("NFKC", value).casefold().strip().replace("−", "-")


def _result(status, candidates=()):
    return {"status": status, "candidates": list(candidates)}


def select(question, cells):
    """Return all credible visible coordinates in deterministic table order."""
    if not cells:
        return _result("unsupported")
    question = _normalize(question)
    if not question:
        return _result("unresolved")
    if _UNSUPPORTED.search(question):
        return _result("unsupported")
    start = _REQUEST.search(question)
    target = question[start.end():] if start else question
    if re.match(r"(?:% )?gain in ", target):
        end = _CONTEXT.search(target, target.index(" in ") + len(" in "))
    else:
        end = _CONTEXT.search(target)
    request = target[:end.start()].strip() if end else target
    context = question[:start.start()].strip() if start else ""
    if end:
        context = f"{context} {target[end.start():]}".strip()
    baseline = re.search(r"\b(?:compared (?:to|with)|relative to)\b", context)
    if baseline:
        if not _metric_name(request).endswith(" gain"):
            return _result("unsupported")
        context = context[:baseline.start()].strip()

    labelled = [
        (cell, tuple(_components(cell[key]) for key in _AXIS_LABELS))
        for cell in cells
    ]
    metrics = {
        (axis, part)
        for _, labels in labelled
        for axis, parts in enumerate(labels)
        for part in parts
        if _metric_match(request, part)
    }
    if not metrics:
        return _result("unresolved")

    candidates = []
    for axis, metric in metrics:
        matching = [
            (cell, [set(parts) - {metric} for parts in labels])
            for cell, labels in labelled
            if metric in labels[axis]
        ]
        for selector_axis in range(len(_AXIS_LABELS)):
            available = set().union(*(labels[selector_axis] for _, labels in matching))
            explicit = {part for part in available if _contains(context, part)}
            # A longer matched condition takes precedence over its shorter alias.
            explicit = {
                part for part in explicit
                if not any(part != other and _contains(other, part) for other in explicit)
            }
            families = {match.split()[0] for part in available for match in _FAMILY.findall(part)}
            stated = {match for match in _FAMILY.findall(context) if match.split()[0] in families}
            if stated and any(not any(_contains(part, item) for part in explicit) for item in stated):
                matching = []
                break
            if explicit:
                matching = [
                    (cell, labels) for cell, labels in matching
                    if explicit <= labels[selector_axis]
                ]
        candidates.extend(cell for cell, _ in matching)

    visible = {
        (cell["row"], cell["col"], cell["value"])
        for cell in candidates
        if cell["value"].strip().casefold() not in {"", "-", "–", "—", "n/a"}
    }
    if not visible:
        return _result("unresolved")
    coordinates = sorted(visible)
    if len({_value_key(value) for _, _, value in coordinates}) == 1:
        row, col, value = coordinates[0]
        return _result("single", [{"row": row, "col": col, "value": value}])
    return _result("ambiguous", [
        {"row": row, "col": col, "value": value} for row, col, value in coordinates
    ])
