"""Generate paired shadow-fading questions from 3GPP TR 38.811 V15.4.0."""

import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
EXTRACTOR = HERE.parent / "38811"
sys.path.insert(0, str(EXTRACTOR))
from extract import CELL, TABLE, archive_member, normalize, read_word_body, table_blocks

ELEVATIONS = tuple(range(10, 91, 10))
SOURCE = re.compile(
    r"Table (6\.7\.2-[1-8][ab]): Channel model parameters for "
    r"(.+?) Scenario \((LOS|NLOS)\) (?:in|at) (S|Ka) band\.?\s*"
)
REFERENCE = re.compile(
    rf"(?:^|{CELL * 2})Shadow fading \(SF\) \[dB\]{CELL}\uf073SF{CELL}"
    rf"See Table (6\.6\.2-\d+){CELL * 2}"
)
TARGET = re.compile(
    r"Table (6\.6\.2-\d+): Shadow fading and clutter loss for (.+?) scenarios?\r"
)
# Each NLOS group contains sigma_SF followed by clutter loss.
SF_COLUMNS = {("S", "LOS"): 0, ("S", "NLOS"): 1, ("Ka", "LOS"): 3, ("Ka", "NLOS"): 4}
NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def parse_targets(body):
    targets = {}
    for match in TARGET.finditer(body):
        table, scenario = match.groups()
        header, propagation, units, *rows = body[match.end():].split(CELL * 2, 12)
        if (
            header != CELL.join(("Elevation", "S-band", "Ka-band"))
            or propagation != CELL + CELL.join(("LOS", "NLOS", "LOS", "NLOS"))
            or len(units.split(CELL)) != 7
            or len(rows) != 10
        ):
            raise ValueError(f"Unexpected shadow-fading table structure in {table}")
        values = {}
        for angle, row in zip(ELEVATIONS, rows[:9], strict=True):
            label, *columns = row.split(CELL)
            if label != f"{angle}°" or len(columns) != 6:
                raise ValueError(f"Unexpected elevation row in {table}: {row!r}")
            for coordinate, column in SF_COLUMNS.items():
                value = normalize(columns[column])
                if NUMBER.fullmatch(value):
                    values[(*coordinate, angle)] = json.loads(value)
        if table in targets:
            raise ValueError(f"Duplicate target table {table}")
        targets[table] = (scenario, values)
    return targets


def build(body):
    targets = parse_targets(body)
    blocks = table_blocks(body)
    items, gold = [], []
    for caption in TABLE.finditer(body):
        match = SOURCE.fullmatch(caption[0])
        if match is None:
            continue
        table, scenario, los, band = match.groups()
        block = blocks[table]
        references = REFERENCE.findall(block)
        if not references:
            continue
        if len(references) != 1:
            raise ValueError(f"Expected one shadow-fading reference in {table}")
        target, = references
        target_scenario, values = targets[target]
        if scenario.lower() not in target_scenario.split(" and "):
            raise ValueError(f"Scenario mismatch in {table} and {target}")
        scenario_row, angle_row, _ = block.split(CELL * 2, 2)
        if scenario_row != CELL.join(("Scenarios", f"{scenario} {los}")):
            raise ValueError(f"Scenario header mismatch in {table}")
        if angle_row.split(CELL) != ["", *(f"{angle}°" for angle in ELEVATIONS)]:
            raise ValueError(f"Unexpected elevation header in {table}")
        for angle in ELEVATIONS:
            value = values.get((band, los, angle))
            if value is None:
                continue
            for kind, entry_table in (("reference", table), ("direct", target)):
                item_id = f"sf-{table}-{angle}-{kind}"
                question = (
                    f"In 3GPP TR 38.811 V15.4.0, starting from Table {entry_table}, "
                    f"what is the shadow-fading standard deviation (σ_SF), in dB, "
                    f"for {scenario} {los} in the {band}-band at {angle}° elevation?"
                )
                items.append(dict(
                    id=item_id, question=question, table=entry_table,
                    scenario=scenario, band=band, los=los, angle=angle,
                ))
                gold.append(dict(id=item_id, target=target, value=value, kind=kind))
    if not items or len({item["id"] for item in items}) != len(items):
        raise ValueError("Missing questions or duplicate item IDs")
    return items, gold


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True, help="Directory for verified archives")
    parser.add_argument("--output", type=Path, default=HERE)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((EXTRACTOR / "source_manifest.json").read_text())
    source = next(release for release in manifest["releases"] if release["version"] == "15.4.0")
    items, gold = build(read_word_body(archive_member(source, args.cache)))
    for name, records in (("items", items), ("gold", gold)):
        path = args.output / f"{name}.jsonl"
        path.write_text("".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
                        encoding="utf-8")
    print(f"Generated {len(items) // 2} pairs ({len(items)} questions).")


if __name__ == "__main__":
    main()
