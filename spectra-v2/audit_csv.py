"""Score a CSV of proposed 3GPP inputs against recorded, source-checked cells."""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

from batch_source import verified

INPUT_FIELDS = ("id", "release", "scs_khz", "configuration", "bandwidth_khz")
DEFAULT_CSV = Path(__file__).resolve().parent / "docs" / "synthetic-input.csv"
RELEASE_RE = re.compile(r"^(?:release\s+)?15$", re.I)
CONFIG_RE = re.compile(r"^(?:configuration\s+)?(?:type\s+)?([12])$", re.I)
DECIMAL_RE = re.compile(r"^\d+(?:\.\d+)?$")


def decimal_khz(value):
    trimmed = value.strip()
    if not DECIMAL_RE.fullmatch(trimmed):
        return None
    whole, _, fraction = trimmed.partition(".")
    integer = re.sub(r"^0+(?=\d)", "", whole)
    decimal = fraction.rstrip("0")
    if decimal:
        return f"{integer}.{decimal}"
    return None if integer == "0" else integer


def score_row(row, cells):
    if not RELEASE_RE.fullmatch(row["release"].strip()):
        return dict(status="unresolved", reason="Only TR 38.811 Release 15 is covered.")
    configuration = CONFIG_RE.fullmatch(row["configuration"].strip())
    scs = decimal_khz(row["scs_khz"])
    if configuration is None:
        candidates = [cell for cell in cells if str(cell["scs"]) == scs]
        if not row["configuration"].strip() and len(candidates) > 1:
            choices = " · ".join(f"Type {cell['kind']} → {cell['value']} kHz" for cell in candidates)
            return dict(status="unresolved", reason=f"Specify the configuration. {choices}",
                        candidates=candidates)
        return dict(status="unresolved", reason="Enter configuration type 1 or 2.")
    bandwidth = decimal_khz(row["bandwidth_khz"])
    if scs is None or bandwidth is None:
        return dict(status="unresolved", reason="Enter positive numbers for SCS and bandwidth in kHz.")
    kind = int(configuration.group(1))
    matches = [cell for cell in cells if str(cell["scs"]) == scs and cell["kind"] == kind]
    if len(matches) != 1:
        reason = ("Multiple verified cells match this configuration."
                  if matches else "No verified cell matches this configuration.")
        return dict(status="unresolved", reason=reason)
    cell = matches[0]
    if bandwidth == str(cell["value"]):
        return dict(status="supported", reason="Bandwidth matches the verified cell.", cell=cell)
    return dict(status="contradicted", reason=f"The verified cell gives {cell['value']} kHz.", cell=cell)


def read_rows(path):
    with path.open(newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or tuple(reader.fieldnames[:5]) != INPUT_FIELDS:
            raise ValueError("Expected CSV header " + ",".join(INPUT_FIELDS) + ".")
        rows = []
        for record in reader:
            rows.append({field: record.get(field, "") or "" for field in INPUT_FIELDS})
        return rows


def audit(path, cells=None):
    source = verified() if cells is None else dict(cells=cells, source="")
    rows = read_rows(path)
    decisions = []
    counts = dict(supported=0, contradicted=0, unresolved=0)
    for row in rows:
        result = score_row(row, source["cells"])
        counts[result["status"]] += 1
        item = dict(row, status=result["status"], reason=result["reason"])
        cell = result.get("cell")
        if cell:
            item.update(reference_khz=cell["value"], source_row=cell["row"], source_column=cell["col"])
        decisions.append(item)
    return dict(source=source.get("source", ""), rows=len(rows), counts=counts, decisions=decisions)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    report = audit(args.csv)
    if args.json:
        json.dump(report, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return
    print(report["source"] or "Recorded TR 38.811 cells")
    print(f"{report['rows']} rows: {report['counts']['supported']} supported, "
          f"{report['counts']['contradicted']} contradicted, "
          f"{report['counts']['unresolved']} unresolved")
    for item in report["decisions"]:
        print(f"{item['id']}: {item['status']}. {item['reason']}")


if __name__ == "__main__":
    main()
