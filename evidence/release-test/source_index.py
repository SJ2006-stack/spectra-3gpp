"""Build the release-test cell index from the manifest-pinned official archives."""

import argparse
import json
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parent


def records_38811(cache):
    directory = EVIDENCE / "38811"
    extractor = runpy.run_path(str(directory / "extract.py"))
    manifest = json.loads((directory / "source_manifest.json").read_text())
    for source in manifest["releases"]:
        document = extractor["archive_member"](source, cache)
        tables = extractor["table_blocks"](extractor["read_word_body"](document))
        context = dict(spec=manifest["spec"], version=source["version"], url=source["url"])
        table = "6.7.2-4a"
        for label, elevations in extractor["correlation_cells"](tables[table]).items():
            for elevation, value in elevations.items():
                yield dict(
                    context, table=table, row_path=f"Cross-Correlations > {label}",
                    col_path=f"Urban NLOS > {elevation}", value=value,
                )
        for table in ("6.7.2-1aa", "6.7.2-1ab"):
            for count, value in extractor["scaling_cells"](tables[table]).items():
                yield dict(
                    context, table=table, row_path="# clusters",
                    col_path=str(count), value=value,
                )


def scale_factors(rows):
    headers, *body = rows
    cdl_col = headers.index("CDL Type")
    columns = [
        (axis, headers.index(f"Desired {axis} Spread(°)"), headers.index(f"Scale Factor ({axis})"))
        for axis in ("AOD", "AOA", "ZOA", "ZOD")
    ]
    cdl = ""
    for row in body:
        if len(row) == 1:
            continue
        cdl = row[cdl_col] or cdl
        for axis, spread_col, scale_col in columns:
            if row[spread_col]:
                yield (
                    f"{cdl} / Desired {axis} Spread = {row[spread_col]}°",
                    f"Scale Factor ({axis})",
                    row[scale_col],
                )


def records_38901(cache):
    directory = EVIDENCE / "38901"
    extractor = runpy.run_path(str(directory / "extract.py"))
    sources = json.loads((directory / "sources.json").read_text())
    table = "7.7.5.1-1"
    for version, source in sorted(sources.items()):
        archive = source["archive"]
        tables = extractor["native_tables"](version, archive, cache)
        if table not in tables:
            if version != "18.0.0":
                raise ValueError(f"Table {table} absent in {version}")
            continue
        _, rows = tables[table]
        cells = list(scale_factors(rows))
        cells.extend(
            (row_path, col_path, value)
            for (row_path, col_path), value in extractor["scale_values"](rows).items()
            if row_path == "NOTE"
        )
        for row_path, col_path, value in cells:
            yield dict(
                spec="38.901", table=table, row_path=row_path, col_path=col_path,
                version=version, value=value, url=archive["url"],
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-38811", type=Path, required=True)
    parser.add_argument("--cache-38901", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=HERE / "records.jsonl")
    args = parser.parse_args()
    args.cache_38811.mkdir(parents=True, exist_ok=True)
    args.cache_38901.mkdir(parents=True, exist_ok=True)
    records = [*records_38811(args.cache_38811), *records_38901(args.cache_38901)]
    identities = {
        tuple(record[key] for key in ("spec", "table", "row_path", "col_path", "version"))
        for record in records
    }
    if len(identities) != len(records):
        raise ValueError("Duplicate versioned cell identities")
    args.output.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
