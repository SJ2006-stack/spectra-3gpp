"""Extract selected provenance-backed changes from pinned ETSI reports."""

import argparse
import csv
from io import BytesIO
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import sys
import unicodedata
from xml.etree import ElementTree
from zipfile import ZipFile
from urllib.request import urlopen


HERE = Path(__file__).resolve().parent
OLD_VERSION = "18.0.0"
NEW_VERSION = "19.1.0"


def verified_file(path, source):
    data = path.read_bytes() if path.exists() else None
    if data is None:
        with urlopen(source["url"], timeout=60) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != source["sha256"]:
        raise ValueError(f"Unexpected SHA-256 for {path.name}")
    if not path.exists():
        path.write_bytes(data)
    return data


def extract_pages(version, source, cache):
    pdf = cache / f"{version}.pdf"
    verified_file(pdf, source)
    layout = subprocess.check_output(
        ["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"],
        encoding="utf-8",
    )
    return layout.split("\f")


def find_page(pages, pattern):
    matches = [
        (str(number), page)
        for number, page in enumerate(pages, start=1)
        if re.search(pattern, page, flags=re.MULTILINE)
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected one page for {pattern!r}, found {len(matches)}")
    return matches[0]


def match_text(pattern, text):
    match = re.search(pattern, text, flags=re.MULTILINE)
    if match is None:
        raise ValueError(f"Missing text for {pattern!r}")
    return match


def extract_changes(sources, old, new):
    scale_heading = r"^ +Table 7\.7\.5\.1-1: Scale factor values"
    calibration_heading = r"^ +Table 7\.8-2A: Simulation assumptions"
    for heading in (scale_heading, calibration_heading):
        if any(re.search(heading, page, flags=re.MULTILINE) for page in old):
            raise ValueError(f"Unexpected table in older source: {heading}")

    old_angle, _ = find_page(old, r"^7\.7\.5\.1 +CDL extension: Scaling of angles *$")
    old_calibration, legacy = find_page(old, r"^ +Table 7\.8-2: Simulation assumptions")
    new_scale, scale = find_page(new, scale_heading)
    new_calibration, calibration = find_page(new, calibration_heading)
    factor = match_text(r"^ +CDL-A +5 +(\d+\.\d+)", scale)[1]
    annex = match_text(
        r"NOTE: +Values of Table 7\.7\.5\.1-1 .*?described in\s+(Annex A\.\d+)\.",
        scale,
    )[1]
    old_scenarios = match_text(r"^ Scenarios +(.*\S)", legacy)[1]
    new_scenarios = match_text(r"^ Scenarios +(.*\S)", calibration)[1]
    old_frequency = match_text(r"^ Carrier Frequency +(.*\S)", legacy)[1]
    frequency = match_text(
        r"^ Carrier Frequency +(\d+ GHz),\s+(\(optional\) \d+ GHz)",
        calibration,
    )
    sm_power = match_text(r"^ BS Tx power +(\d+ dBm for SMa)", calibration)[1]

    def change(table, parameter, before, after, old_page, new_page):
        return {
            "spec": "3GPP TR 38.901",
            "table": table,
            "parameter": parameter,
            "before": before,
            "after": after,
            "old_version": OLD_VERSION,
            "new_version": NEW_VERSION,
            "old_url": sources[OLD_VERSION]["url"],
            "new_url": sources[NEW_VERSION]["url"],
            "old_page": old_page,
            "new_page": new_page,
        }

    return [
        change("7.7.5.1-1", "CDL-A AOD scale factor at 5° desired spread",
               "No tabulated value", factor, old_angle, new_scale),
        change("7.7.5.1-1", "Scale-factor method reference",
               "No table note", annex, old_angle, new_scale),
        change("7.8-2A", "Scenarios for additional full calibration",
               f"No additional table. Table 7.8-2 lists {old_scenarios}.",
               new_scenarios, old_calibration, new_calibration),
        change("7.8-2A", "Carrier frequency for additional full calibration",
               f"No additional table. Table 7.8-2 lists {old_frequency}.",
               f"{frequency[1]}, {frequency[2]}", old_calibration, new_calibration),
        change("7.8-2A", "SMa base-station transmit power",
               "No SMa full-calibration row", sm_power, old_calibration, new_calibration),
    ]


WORD = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
TABLE_NUMBERS = ("7.7.5.1-1", "7.8-2A")


def word_text(element):
    text = " ".join(
        "".join(node.text or "" for node in paragraph.findall(".//w:t", WORD))
        for paragraph in element.findall(".//w:p", WORD)
    )
    return " ".join(unicodedata.normalize("NFKC", text).replace("−", "-").split())


def native_tables(version, source, cache):
    archive = ZipFile(BytesIO(verified_file(cache / f"{version}.zip", source)))
    [name] = [filename for filename in archive.namelist() if filename.endswith(".docx")]
    with archive, ZipFile(BytesIO(archive.read(name))) as document:
        root = ElementTree.fromstring(document.read("word/document.xml"))
    body = list(root.find("w:body", WORD))
    tables = {}
    for index, paragraph in enumerate(body):
        if paragraph.tag != f"{{{WORD['w']}}}p":
            continue
        caption = "".join(node.text or "" for node in paragraph.findall(".//w:t", WORD))
        match = re.fullmatch(r"Table (7\.7\.5\.1-1|7\.8-2A): (.+)", caption)
        if match is None:
            continue
        table = body[index + 1]
        if table.tag != f"{{{WORD['w']}}}tbl":
            raise ValueError(f"No native table follows {caption}")
        tables[match[1]] = (
            match[2],
            [[word_text(cell) for cell in row.findall("w:tc", WORD)]
             for row in table.findall("w:tr", WORD)],
        )
    return tables


def scale_values(rows):
    headers, *body = rows
    cdl_col = headers.index("CDL Type")
    spread_col = headers.index("Desired ZOA Spread(°)")
    scale_col = headers.index("Scale Factor (ZOA)")
    values = {}
    for row in body:
        if len(row) == 1:
            values[("NOTE", "Scale-factor method reference")] = match_text(
                r"Annex A\.\d+", row[0]
            )[0]
            continue
        # The CDL Type label starts a vertically merged group.
        if row[cdl_col]:
            cdl = row[cdl_col]
        if cdl == "CDL-A" and row[spread_col]:
            values[(f"{cdl} / Desired ZOA Spread = {row[spread_col]}°",
                    "Scale Factor (ZOA)")] = row[scale_col]
    return values


def consecutive_changes(sources, tables, pdf_changes):
    middle_version = "19.0.0"
    old, middle, new = (tables[v] for v in (OLD_VERSION, middle_version, NEW_VERSION))
    old_context = {change["table"]: change["old_page"] for change in pdf_changes}
    new_context = {change["table"]: change["new_page"] for change in pdf_changes}

    def row(from_version, to_version, category, table, row_path, col_path, before,
            after, pages, extra_sources):
        source_urls = [sources[v]["archive"]["url"] for v in (from_version, to_version)]
        return {
            "spec": "3GPP TR 38.901",
            "from_version": from_version,
            "to_version": to_version,
            "category": category,
            "table": table,
            "row_path": row_path,
            "col_path": col_path,
            "old": before,
            "new": after,
            "source_urls": " | ".join(source_urls + extra_sources),
            "pages": pages,
            "verified": "true",
            "cr": "0028 RP-252622 https://www.3gpp.org/ftp/TSG_RAN/TSG_RAN/TSGR_109/Docs/RP-252622.zip" if category=="value_changed" else "",
            "cr_status": "linked" if category=="value_changed" else "unlinked",
        }

    rows = []
    for table in TABLE_NUMBERS:
        if table in old or table not in middle:
            raise ValueError(f"Expected table addition in {middle_version}: {table}")
        rows.append(row(
            OLD_VERSION, middle_version, "table_added", table, "", "", "",
            middle[table][0], f"ETSI V18.0.0 PDF p. {old_context[table]}; "
            f"3GPP V19.0.0 Table {table}", [sources[OLD_VERSION]["url"]],
        ))
    old_values = scale_values(middle[TABLE_NUMBERS[0]][1])
    new_values = scale_values(new[TABLE_NUMBERS[0]][1])
    if old_values.keys() != new_values.keys():
        raise ValueError("Unexpected change to the selected scale-factor identities")
    for (row_path, col_path), before in old_values.items():
        after = new_values[row_path, col_path]
        if before != after:
            rows.append(row(
                middle_version, NEW_VERSION, "value_changed", TABLE_NUMBERS[0],
                row_path, col_path, before, after,
                f"3GPP V19.0.0 Table {TABLE_NUMBERS[0]}; ETSI V19.1.0 PDF p. "
                f"{new_context[TABLE_NUMBERS[0]]}", [sources[NEW_VERSION]["url"]],
            ))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default_cache = Path(tempfile.gettempdir()) / "spectra-38901"
    parser.add_argument("--cache", type=Path, default=default_cache)
    parser.add_argument("--format", choices=("json", "csv"), default="json")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    sources = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
    old = extract_pages(OLD_VERSION, sources[OLD_VERSION], args.cache)
    new = extract_pages(NEW_VERSION, sources[NEW_VERSION], args.cache)
    pdf_changes = extract_changes(sources, old, new)
    tables = {
        version: native_tables(version, source["archive"], args.cache)
        for version, source in sources.items()
    }
    rows = consecutive_changes(sources, tables, pdf_changes)
    if args.format == "csv":
        writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    else:
        for row in rows:
            if row["category"] != "value_changed":
                continue
            pdf_changes.append({
                "spec": row["spec"],
                "table": row["table"],
                "parameter": f'{row["row_path"]} / {row["col_path"]}',
                "before": row["old"],
                "after": row["new"],
                "old_version": row["from_version"],
                "new_version": row["to_version"],
                "old_url": sources[row["from_version"]]["archive"]["url"],
                "new_url": sources[row["to_version"]]["url"],
                "old_page": f'Table {row["table"]} (DOCX)',
                "new_page": row["pages"].rsplit(" ", 1)[1],
            })
        print(json.dumps(pdf_changes, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
