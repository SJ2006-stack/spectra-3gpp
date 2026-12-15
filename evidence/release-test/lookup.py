"""Deterministic cell lookup over records from the official documents."""

import re
import unicodedata


_QUESTION = re.compile(
    r"^In\s+(?:3GPP\s+)?(?:(?:TR|TS)\s+)?(?P<spec>\d{2}\.\d{3})\s+"
    r"(?:version\s+v?(?P<version>\d+\.\d+\.\d+)|Release\s+(?P<release>\d+))"
    r",\s*what\s+is\s+the\s+value\s+in\s+(?:Table\s+)?"
    r"(?P<table>[\w.-]+)\s+for\s+(?P<path>.+)\?$",
    re.IGNORECASE,
)
_PATH_SEPARATOR = re.compile(r"\s*(?:>|,|/)\s*")
_DASHES = str.maketrans("‐‑‒–—−", "------")


def _normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).translate(_DASHES).casefold().split())


def _address(spec, table, path):
    spec = re.sub(r"^(?:3gpp\s+)?(?:(?:tr|ts)\s+)?", "", _normalize(spec))
    table = re.sub(r"^table\s+", "", _normalize(table))
    path = _PATH_SEPARATOR.sub(" > ", _normalize(path))
    return f"{spec}:{table}:{path}"


def key(record):
    """Return the version-independent address of a corpus cell."""
    return _address(
        record["spec"], record["table"], f'{record["row_path"]} > {record["col_path"]}'
    )


def parse(question):
    """Return (cell address, pinned version, release), or raise ValueError."""
    match = _QUESTION.fullmatch(unicodedata.normalize("NFKC", question).translate(_DASHES).strip())
    if match is None:
        raise ValueError("Unsupported cell lookup question")
    spec, version, release, table, path = match.groups()
    return _address(spec, table, path), version, release


def decide(records, version, release, blind=False):
    """Select matching evidence and classify the distinct values."""
    candidates = []
    seen = set()
    for record in records:
        candidate_version = None if blind else record["version"]
        if not blind:
            if version is not None and candidate_version != version:
                continue
            if release is not None and candidate_version.split(".", 1)[0] != release:
                continue
        value = record["value"]
        candidate = (value, candidate_version)
        if candidate not in seen:
            seen.add(candidate)
            candidates.append({"value": value, "version": candidate_version})

    distinct_values = {candidate["value"] for candidate in candidates}
    if not distinct_values:
        return {"status": "unresolved", "candidates": []}
    if len(distinct_values) == 1:
        return {"status": "single", "candidates": candidates[:1]}
    return {"status": "ambiguous", "candidates": candidates}


def lookup(question, records, blind=False):
    """Answer a question by scanning the flat corpus."""
    try:
        address, version, release = parse(question)
    except ValueError:
        return {"status": "unsupported", "candidates": []}
    matching = (record for record in records if key(record) == address)
    return decide(matching, version, release, blind=blind)
