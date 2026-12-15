"""Shadow-fading lookups over the frozen Telco-DPR corpus."""

import re


TABLE_CAPTION = re.compile(r"^Table (6\.[67]\.2-\d+[a-z]*):\s*(.*)", re.I)
CHANNEL_CAPTION = re.compile(
    r"Channel model parameters for (.+?) Scenario \((N?LOS)\) (?:at|in) (S|Ka) band",
    re.I,
)
LOSS_CAPTION = re.compile(r"Shadow fading and clutter loss for (.+?) scenarios?$", re.I)
REFERENCE = re.compile(r"(?:See )?Table (6\.6\.2-\d+)", re.I)
NUMBER = re.compile(r"[+-]?\d+(?:\.\d+)?")


def _caption(doc):
    return TABLE_CAPTION.match(doc["text"].strip())


def table_number(doc):
    """Return the table's own caption ID, if present."""
    match = _caption(doc)
    return match[1].lower() if match else None


def _rows(doc):
    return [
        [cell.strip() for cell in line.split("|")[1:-1]]
        for line in doc["table"].splitlines()
        if line.startswith("|") and line.rstrip().endswith("|")
    ]


def _source_cell(doc, item):
    caption = _caption(doc)
    match = CHANNEL_CAPTION.fullmatch(caption[2].rstrip(". ")) if caption else None
    if not match:
        return None
    scenario, los, band = (part.casefold() for part in match.groups())
    if (scenario, los, band) != tuple(item[k].casefold() for k in ("scenario", "los", "band")):
        return None

    angle = f"{item['angle']}°"
    rows = _rows(doc)
    header = next((row for row in rows if row[0] == "Scenarios" and angle in row[2:]), [])
    shadow = next((row for row in rows if row[0] == "Shadow fading (SF) [dB]"), [])
    if header and len(shadow) == len(header):
        return shadow[header.index(angle, 2)]
    return None


def read_reference(doc, item):
    """Read the explicit target table ID from one matching channel-model cell."""
    cell = _source_cell(doc, item)
    match = REFERENCE.fullmatch(cell) if cell else None
    return match[1] if match else None


def read_value(doc, item):
    """Read the numeric shadow fading value from a single matching loss table."""
    caption = _caption(doc)
    match = LOSS_CAPTION.fullmatch(caption[2].rstrip(". ")) if caption else None
    if not match or item["scenario"].casefold() not in match[1].casefold().split(" and "):
        return None

    rows = _rows(doc)
    if len(rows) < 4:
        return None
    band_label = f"{item['band']}-band".casefold()
    los_label = item["los"].casefold()
    # The NLOS columns are ordered as shadow fading and then clutter loss.
    column = next(
        (
            i
            for i, (band, los) in enumerate(zip(rows[0], rows[1]))
            if band.casefold() == band_label and los.casefold() == los_label
        ),
        None,
    )
    if column is None:
        return None
    angle = f"{item['angle']}°"
    row = next((row for row in rows[3:] if row[0] == angle), [])
    if len(row) > column and NUMBER.fullmatch(row[column]):
        return float(row[column])
    return None


def build(docs):
    """Index each relevant document by the table ID on its caption."""
    index = {}
    for doc in docs:
        number = table_number(doc)
        if number is None:
            continue
        if number in index:
            raise ValueError(f"Duplicate corpus table caption {number}")
        index[number] = doc
    return index


def resolve(index, item, follow=True):
    """Look up the named table and optionally follow its shadow-fading reference."""
    named = item["table"].removeprefix("Table ").lower()
    source = index.get(named)
    result = {"value": None, "target": None, "path": []}
    if source is None:
        return result

    result["path"].append(source["id"])
    value = read_value(source, item)
    if value is None:
        cell = _source_cell(source, item)
        if cell and NUMBER.fullmatch(cell):
            value = float(cell)
    if value is not None:
        return {**result, "value": value, "target": named}
    if not follow:
        return result

    target = read_reference(source, item)
    result["target"] = target
    destination = index.get(target)
    if destination is not None:
        result["path"].append(destination["id"])
        result["value"] = read_value(destination, item)
    return result
