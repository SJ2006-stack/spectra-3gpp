"""Extract the targeted Section 6.7.2 comparison from the primary Word archives."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import unicodedata
from urllib.request import urlopen
from zipfile import ZipFile

import olefile


HERE = Path(__file__).resolve().parent
CELL = "\x07"
TABLE = re.compile(r"Table\s+(6\.7\.2-(?:1aa|1ab|[1-8][ab]))\s*:[^\r\x07]+\r")
CORRELATIONS = (
    "ZSD vs SF", "ZSA vs SF", "ZSD vs K", "ZSA vs K",
    "ZSD vs DS", "ZSA vs DS", "ZSD vs ASD", "ZSA vs ASD",
    "ZSD vs ASA", "ZSA vs ASA", "ZSD vs ZSA",
)
CSV_FIELDS = (
    "spec", "from_version", "to_version", "category", "table", "row_path",
    "col_path", "old", "new", "source_urls", "pages", "verified", "cr", "cr_status",
)


def verified_bytes(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch for expected digest {expected}")
    return data


def archive_member(source, cache):
    archive_path = cache / source["url"].rsplit("/", 1)[-1]
    if not archive_path.exists():
        with urlopen(source["url"], timeout=60) as response:
            archive_path.write_bytes(verified_bytes(response.read(), source["sha256"]))
    archive = verified_bytes(archive_path.read_bytes(), source["sha256"])
    with ZipFile(io.BytesIO(archive)) as zipped:
        return verified_bytes(zipped.read(source["member"]), source["member_sha256"])


def read_word_body(data):
    """Read the MS-DOC main story using the FIB and CLX piece descriptors."""
    with olefile.OleFileIO(io.BytesIO(data)) as ole:
        doc = ole.openstream("WordDocument").read()
        table = ole.openstream("1Table" if doc[11] & 2 else "0Table").read()
    offset, size = struct.unpack_from("<II", doc, 0x1A2)
    clx = table[offset:offset + size]
    while clx[0] == 1:
        clx = clx[3 + struct.unpack_from("<H", clx, 1)[0]:]
    if clx[0] != 2 or struct.unpack_from("<I", clx, 1)[0] != len(clx) - 5:
        raise ValueError("Unexpected Word CLX layout")
    pieces = clx[5:]
    count = (len(pieces) - 4) // 12
    story_length = struct.unpack_from("<I", doc, 0x4C)[0]
    chunks = []
    for index in range(count):
        start, end = struct.unpack_from("<II", pieces, 4 * index)
        if start >= story_length:
            break
        width = min(end, story_length) - start
        file_offset = struct.unpack_from("<I", pieces, 4 * (count + 1) + 8 * index + 2)[0]
        if file_offset & 0x40000000:
            file_offset = (file_offset & 0x3FFFFFFF) // 2
            chunks.append(doc[file_offset:file_offset + width].decode("cp1252", errors="replace"))
        else:
            chunks.append(doc[file_offset:file_offset + 2 * width].decode("utf-16-le"))
    return "".join(chunks)


def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).replace("−", "-").split())


def table_blocks(text):
    matches = list(TABLE.finditer(text))
    return {
        match[1]: text[match.end():matches[index + 1].start() if index + 1 < len(matches) else len(text)]
        for index, match in enumerate(matches)
    }


def map_row(headers, values):
    if len(headers) != len(set(headers)) or len(values) != len(headers):
        raise ValueError(f"Ambiguous header/value alignment: {headers!r}, {values!r}")
    return dict(zip(headers, map(normalize, values), strict=True))


def scaling_cells(block):
    headers, row, _ = block.split(CELL * 2, 2)
    label, *counts = headers.split(CELL)
    equation, *values = row.split(CELL)
    if label != "# clusters" or "EMBED Equation.3" not in equation:
        raise ValueError("Unexpected scaling table structure")
    return map_row(counts, values)


def correlation_cells(block):
    header = block.split("\r", 1)[0].split("Delay spread (DS)", 1)[0]
    scenario, *elevations = [cell for cell in header.split(CELL) if cell][1:]
    if scenario != "Urban NLOS" or elevations != [f"{angle}°" for angle in range(10, 91, 10)]:
        raise ValueError(f"Unexpected correlation table headers: {header!r}")
    return {
        label: map_row(elevations, re.search(rf"{re.escape(CELL + label + CELL)}(.*?){CELL * 2}", block)[1].split(CELL))
        for label in CORRELATIONS
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True, help="Directory outside the repository for archives")
    parser.add_argument("--output", type=Path, default=HERE)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((HERE / "source_manifest.json").read_text())
    old, new = manifest["releases"]
    old_tables, new_tables = [
        table_blocks(read_word_body(archive_member(source, args.cache))) for source in (old, new)
    ]
    for number in ("6.7.2-1aa", "6.7.2-1ab"):
        old_cells = scaling_cells(old_tables[number])
        new_cells = scaling_cells(new_tables[number])
        if old_cells != new_cells:
            raise ValueError(f"Unexpected changed scaling factors in Table {number}")
        print(f"Table {number}: {len(old_cells)} matched scaling factors, zero changes")

    number = "6.7.2-4a"
    table = f"Table {number}"
    before = correlation_cells(old_tables[number])
    after = correlation_cells(new_tables[number])
    cr_source = next(source for source in manifest["change_requests"] if source["cr"] == "0008")
    cr_draft = correlation_cells(table_blocks(read_word_body(archive_member(cr_source, args.cache)))[number])
    records = []
    rows = []
    for label, old_values in before.items():
        for elevation, old_value in old_values.items():
            new_value = after[label][elevation]
            if old_value == new_value:
                continue
            if cr_draft[label][elevation] != new_value + old_value:
                raise ValueError(f"Final CR cells do not contain both values for {label}, {elevation}")
            row_path = f"Cross-Correlations > {label}"
            col_path = f"Urban NLOS > {elevation}"
            # Printed page numbers from the verified LibreOffice renders.
            old_page, new_page = "71", "72"
            records.append(dict(
                spec=manifest["spec"], table=table, parameter=f"{row_path} / {col_path}",
                before=old_value, after=new_value, old_version=old["version"], new_version=new["version"],
                old_url=old["url"], new_url=new["url"], old_page=old_page, new_page=new_page,
            ))
            rows.append(dict(
                spec=manifest["spec"], from_version=old["version"], to_version=new["version"],
                category="value_changed", table=table, row_path=row_path, col_path=col_path,
                old=old_value, new=new_value, source_urls=f'{old["url"]} | {new["url"]}',
                pages=f"{old_page} | {new_page}", verified="true",
                cr=f'{cr_source["cr"]} {cr_source["tdoc"]} {cr_source["url"]}', cr_status="linked",
            ))
    (args.output / "changes.json").write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n")
    with (args.output / "changes.csv").open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{table}: {len(records)} value changes across {len(CORRELATIONS)} rows")


if __name__ == "__main__":
    main()
