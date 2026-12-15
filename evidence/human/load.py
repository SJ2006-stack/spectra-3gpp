"""Export the pinned human-authored Table QA ambiguity corpus."""

import argparse
import csv
import hashlib
import io
import json
import random
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

UPSTREAM = "https://github.com/jorses/tabular-qa-amb"
COMMIT = "c3fac5286094af74f0b561242922f99c0407adfe"
SEED = 20261215
HERE = Path(__file__).resolve().parent


def git(source, *args):
    return subprocess.check_output(["git", "-C", str(source), *args])


def order_key(namespace, value):
    return hashlib.sha256(f"spectra-human-v1/{namespace}/{value}".encode()).digest()


def json_line(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"


def export(source, output):
    inputs = {}

    def read(path):
        data = git(source, "show", f"{COMMIT}:{path}")
        inputs[path] = hashlib.sha256(data).hexdigest()
        return data

    def csv_text(path):
        return io.StringIO(read(path).decode("utf-8"), newline="")

    qa = []
    for filename, ambiguous, count in [
        ("qa/amb_expanded.csv", True, 300),
        ("qa/nonamb_expanded.csv", False, 474),
    ]:
        with csv_text(filename) as handle:
            reader = csv.DictReader(handle)
            fields = ["question", "dataset", "answers_lite", "semantics", "amb_type"]
            if ambiguous:
                fields.append("explanation")
            if reader.fieldnames != fields:
                raise ValueError(f"Unexpected upstream QA columns in {filename}")
            records = list(reader)
        if len(records) != count:
            raise ValueError(f"Expected {count} rows in {filename}, got {len(records)}")
        for index, row in enumerate(records):
            if None in row or any(row[field] is None for field in fields[:5]) or not row["question"]:
                raise ValueError(f"Malformed QA record {index} in {filename}")
            if ambiguous != bool(row["amb_type"]) or ambiguous != (row["answers_lite"] == "AMB"):
                raise ValueError(f"Inconsistent ambiguity annotation at index {index} in {filename}")
            qa.append((filename, index, row))

    source_tables = sorted({row["dataset"] for _, _, row in qa}, key=lambda s: order_key("tables", s))
    table_keys = {name: f"t{i:03d}" for i, name in enumerate(source_tables, 1)}
    tables = {}
    for name, key in table_keys.items():
        with csv_text(f"src/data/{name}/sample_amb.csv") as handle:
            headers, *rows = csv.reader(handle)
        if len(rows) != 20 or any(len(row) != len(headers) for row in rows):
            raise ValueError(f"Unexpected table shape for {name}")
        tables[key] = {"headers": headers, "rows": rows}

    expected_counts = {
        "": 474, "row choice": 50, "col choice": 50, "id": 50,
        "unit": 50, "operational": 50, "rank": 40, "ranking": 10,
    }
    if len(tables) != 20 or Counter(row["amb_type"] for _, _, row in qa) != expected_counts:
        raise ValueError("Unexpected upstream label or table counts")

    random.Random(SEED).shuffle(qa)
    questions = []
    labels = {}
    source_rows = {}
    for i, (filename, index, row) in enumerate(qa, 1):
        question_id = f"q{i:04d}"
        label = row["amb_type"]
        questions.append({"id": question_id, "question": row["question"], "table": table_keys[row["dataset"]]})
        labels[question_id] = {"ambiguous": bool(label), "type": {"ranking": "rank", "": "unambiguous"}.get(label, label)}
        source_rows[question_id] = {"file": filename, "row_index": index, "dataset": row["dataset"]}

    files = {
        "questions.jsonl": "".join(map(json_line, questions)).encode("utf-8"),
        "tables.json": json_line(tables).encode("utf-8"),
        "labels.json": json_line(labels).encode("utf-8"),
        "source_rows.json": json_line(source_rows).encode("utf-8"),
        "LICENSE.upstream": read("LICENSE"),
    }
    manifest = {
        "upstream": UPSTREAM,
        "commit": COMMIT,
        "shuffle_seed": SEED,
        "inputs": {
            path: {"url": f"{UPSTREAM}/blob/{COMMIT}/{path}", "sha256": digest}
            for path, digest in sorted(inputs.items())
        },
        "outputs_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in files.items()},
    }
    files["hashes.json"] = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    output.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (output / name).write_bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Use an existing Git clone with the pinned commit")
    parser.add_argument("--output", type=Path, default=HERE, help="Directory for the exported files")
    args = parser.parse_args()
    if args.source is not None:
        export(args.source, args.output)
        return

    with tempfile.TemporaryDirectory(prefix="spectra-human-") as temp:
        source = Path(temp)
        git(source, "init", "--quiet")
        git(source, "fetch", "--quiet", "--depth", "1", UPSTREAM, COMMIT)
        export(source, args.output)


if __name__ == "__main__":
    main()
