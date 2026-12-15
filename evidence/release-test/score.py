#!/usr/bin/env python3
"""Score a frozen release test against three aligned prediction files."""
import argparse
from collections import defaultdict
from itertools import combinations
import json
import math
from pathlib import Path
import random
import sys
import unicodedata

STATUSES = {"single", "ambiguous", "unresolved", "unsupported"}
ITEM_TYPES = {"pinned_old", "pinned_new", "release_only"}
SEED = 20261215
RESAMPLES = 5000


def norm(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def nonempty(value):
    return isinstance(value, str) and bool(norm(value))


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_rows(path, validate):
    rows = {}
    with Path(path).open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            try:
                row = json.loads(line, object_pairs_hook=unique_object)
                if not isinstance(row, dict) or not nonempty(row.get("id")):
                    raise ValueError("expected an object with a nonempty string id")
                item_id = row["id"]
                if item_id in rows:
                    raise ValueError(f"duplicate id {item_id!r}")
                rows[item_id] = validate(row)
            except ValueError as error:
                raise ValueError(f"{path}:{number}: {error}") from error
    if not rows:
        raise ValueError(f"{path}: no records")
    return rows


def prediction(row):
    if set(row) != {"id", "status", "candidates"}:
        raise ValueError("expected id, status and candidates")
    status, candidates = row["status"], row["candidates"]
    if not isinstance(status, str) or status not in STATUSES:
        raise ValueError(f"invalid status {status!r}")
    if not isinstance(candidates, list):
        raise ValueError("candidates must be an array")
    normalized = set()
    for candidate in candidates:
        if (
            not isinstance(candidate, dict)
            or set(candidate) != {"value", "version"}
            or not nonempty(candidate["value"])
            or (candidate["version"] is not None and not nonempty(candidate["version"]))
        ):
            raise ValueError("expected candidate with a nonempty string value and a version string or null")
        pair = (candidate["version"], norm(candidate["value"]))
        if pair in normalized:
            raise ValueError("duplicate candidate")
        normalized.add(pair)
    if status == "single" and len(normalized) != 1:
        raise ValueError("single requires exactly one candidate")
    if status == "ambiguous" and len({value for _, value in normalized}) < 2:
        raise ValueError("ambiguous requires at least two distinct values")
    if status in {"unresolved", "unsupported"} and normalized:
        raise ValueError(f"{status} requires an empty candidates array")
    return status, normalized


def wilson(hits, total):
    if not total:
        return None
    z = 1.959963984540054
    rate = hits / total
    divisor = 1 + z * z / total
    center = (rate + z * z / (2 * total)) / divisor
    radius = z * math.sqrt(rate * (1 - rate) / total + z * z / (4 * total**2)) / divisor
    return [max(0.0, center - radius), min(1.0, center + radius)]


def mcnemar_exact(first_only, second_only):
    discordant = first_only + second_only
    tail = sum(math.comb(discordant, i) for i in range(min(first_only, second_only) + 1))
    return min(1.0, 2 * tail / (2**discordant))


def bootstrap(table_totals):
    """Resample whole (spec, table) clusters and retain item weighting."""
    if not table_totals:
        return None
    rng = random.Random(SEED)
    estimates = []
    for _ in range(RESAMPLES):
        total = hits = 0
        for _ in table_totals:
            sampled_total, sampled_hits = rng.choice(table_totals)
            total += sampled_total
            hits += sampled_hits
        estimates.append(hits / total)
    estimates.sort()
    return [estimates[math.floor(0.025 * RESAMPLES)], estimates[math.ceil(0.975 * RESAMPLES) - 1]]


def clustered(values, clusters):
    groups = defaultdict(list)
    for item_id, value in values.items():
        groups[clusters[item_id]].append(value)
    totals = [(len(groups[key]), sum(groups[key])) for key in sorted(groups)]
    return {"clusters": len(totals), "cluster_bootstrap95": bootstrap(totals)}


def rate(values, clusters):
    hits, total = sum(values.values()), len(values)
    return {
        "hits": hits,
        "n": total,
        "rate": hits / total if total else None,
        "wilson95": wilson(hits, total),
        **clustered(values, clusters),
    }


def paired(first, second, clusters):
    differences = {key: first[key] - second[key] for key in first}
    first_only = sum(value == 1 for value in differences.values())
    second_only = sum(value == -1 for value in differences.values())
    return {
        "n": len(first),
        "first_only": first_only,
        "second_only": second_only,
        "both": sum(first[key] and second[key] for key in first),
        "neither": sum(not first[key] and not second[key] for key in first),
        "mcnemar_exact_p": mcnemar_exact(first_only, second_only) if first else None,
        "rate_difference": sum(differences.values()) / len(first) if first else None,
        **clustered(differences, clusters),
    }


def metrics(gold, predictions):
    outcomes = {
        "pinned_accuracy_changed": {},
        "pinned_accuracy_controls": {},
        "pinned_version_and_value_accuracy_changed": {},
        "pinned_version_and_value_accuracy_controls": {},
        "release_only_ambiguity_recall": {},
        "release_only_version_and_value_recall": {},
        "release_only_false_flags": {},
        "wrong_version_errors": {},
        "wrong_version_errors_changed": {},
    }
    for item_id, (item_type, _, pairs) in gold.items():
        status, candidates = predictions[item_id]
        old, new = pairs
        changed = old[1] != new[1]
        values = {value for _, value in candidates}
        if item_type == "release_only":
            if changed:
                outcomes["release_only_ambiguity_recall"][item_id] = (
                    status == "ambiguous" and {old[1], new[1]} <= values
                )
                outcomes["release_only_version_and_value_recall"][item_id] = (
                    status == "ambiguous" and {old, new} <= candidates
                )
            else:
                outcomes["release_only_false_flags"][item_id] = status == "ambiguous"
            continue
        expected, other = (old, new) if item_type == "pinned_old" else (new, old)
        group = "changed" if changed else "controls"
        outcomes[f"pinned_accuracy_{group}"][item_id] = status == "single" and expected[1] in values
        outcomes[f"pinned_version_and_value_accuracy_{group}"][item_id] = (
            status == "single" and expected in candidates
        )
        wrong = changed and status == "single" and other[1] in values
        outcomes["wrong_version_errors"][item_id] = wrong
        if changed:
            outcomes["wrong_version_errors_changed"][item_id] = wrong
    return outcomes


def score(gold, predictions):
    clusters = {key: cluster for key, (_, cluster, _) in gold.items()}
    outcomes = {name: metrics(gold, rows) for name, rows in predictions.items()}
    return {
        "items": len(gold),
        "metric_definitions": {
            "pinned_accuracy": "Single candidate with an exact normalized value.",
            "release_only_ambiguity_recall": "Ambiguous status and both normalized values present.",
            "version_and_value": "Requires matching version tags on the corresponding values.",
            "wrong_version_errors": "Single candidate matching the other version's distinct value.",
            "normalization": "Unicode NFKC, casefold, and whitespace collapse for values.",
        },
        "bootstrap": {"unit": ["spec", "table"], "seed": SEED, "resamples": RESAMPLES},
        "arms": {
            name: {metric: rate(values, clusters) for metric, values in arm.items()}
            for name, arm in outcomes.items()
        },
        "comparisons": [
            {
                "first": first,
                "second": second,
                "metrics": {
                    metric: paired(values, outcomes[second][metric], clusters)
                    for metric, values in outcomes[first].items()
                },
            }
            for first, second in combinations(outcomes, 2)
        ],
    }


GOLD_FIELDS = {
    "id", "type", "spec", "table", "row_path", "col_path",
    "versions", "gold_status", "gold_values", "source_row_ref",
}


def gold_row(row):
    if set(row) not in (GOLD_FIELDS, GOLD_FIELDS | {"cell_kind","release","cr"}):
        raise ValueError("incorrect gold fields")
    item_type = row["type"]
    if not isinstance(item_type, str) or item_type not in ITEM_TYPES:
        raise ValueError("invalid gold type")
    if not all(nonempty(row[key]) for key in ("spec", "table")):
        raise ValueError("invalid spec or table")
    for key in ("row_path", "col_path"):
        path = row[key]
        if not nonempty(path) and not (
            isinstance(path, list) and path and all(nonempty(part) for part in path)
        ):
            raise ValueError(f"invalid {key}")
    if not row["source_row_ref"]:
        raise ValueError("missing source row reference")
    versions = row["versions"]
    if isinstance(versions, dict) and set(versions) == {"old", "new"}:
        versions = [versions["old"], versions["new"]]
    if (
        not isinstance(versions, list)
        or len(versions) != 2
        or not all(nonempty(version) for version in versions)
        or versions[0] == versions[1]
    ):
        raise ValueError("expected two distinct gold versions")
    if row["gold_status"] not in ("single", "ambiguous"):
        raise ValueError("invalid gold status")
    return row, tuple(versions)


def gold_values(raw, versions, status, item_type):
    if isinstance(raw, dict) and set(raw) == {"old", "new"}:
        raw = [raw["old"], raw["new"]]
    if isinstance(raw, dict):
        raw = [{"version": version, "value": value} for version, value in raw.items()]
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list) or not raw or len(raw) > 2:
        raise ValueError("invalid gold_values")
    if all(nonempty(value) for value in raw):
        ordered_versions = versions
        if len(raw) == 1 and item_type == "pinned_new":
            ordered_versions = versions[1:]
        raw = [{"version": version, "value": value} for version, value in zip(ordered_versions, raw)]
    result = {}
    for candidate in raw:
        if (
            not isinstance(candidate, dict)
            or set(candidate) != {"value", "version"}
            or not nonempty(candidate["value"])
            or not nonempty(candidate["version"])
            or candidate["version"] not in versions
            or candidate["version"] in result
        ):
            raise ValueError("invalid gold value and version")
        result[candidate["version"]] = norm(candidate["value"])
    if item_type == "release_only" and status == "single" and len(result) == 1:
        value = next(iter(result.values()))
        result = dict.fromkeys(versions, value)
    return result


def load_gold(path):
    rows = read_rows(path, gold_row)
    cells = defaultdict(dict)
    for item_id, (row, versions) in rows.items():
        cell = tuple(tuple(row[key]) if isinstance(row[key], list) else row[key]
                     for key in ("spec", "table", "row_path", "col_path"))
        item_type = row["type"]
        if item_type in cells[cell]:
            raise ValueError(f"{path}: duplicate cell template for {item_id!r}")
        try:
            values = gold_values(row["gold_values"], versions, row["gold_status"], item_type)
        except ValueError as error:
            raise ValueError(f"{path}: id {item_id!r}: {error}") from error
        cells[cell][item_type] = (item_id, versions, row["gold_status"], values)

    gold = {}
    for (spec, table, _, _), templates in cells.items():
        if templates.keys() != ITEM_TYPES:
            raise ValueError(f"{path}: incomplete templates for {next(iter(templates.values()))[0]!r}")
        release_id, versions, status, values = templates["release_only"]
        if values.keys() != set(versions):
            raise ValueError(f"{path}: incomplete release values for {release_id!r}")
        pairs = tuple((version, values[version]) for version in versions)
        expected_status = "single" if pairs[0][1] == pairs[1][1] else "ambiguous"
        if status != expected_status:
            raise ValueError(f"{path}: incorrect release gold status for {release_id!r}")
        gold[release_id] = ("release_only", (spec, table), pairs)
        for item_type, (version, expected) in zip(("pinned_old", "pinned_new"), pairs):
            item_id, pinned_versions, status, pinned_values = templates[item_type]
            if (
                pinned_versions != versions or status != "single"
                or pinned_values.get(version) != expected
                or any(values[tag] != value for tag, value in pinned_values.items())
            ):
                raise ValueError(f"{path}: inconsistent pinned gold for {item_id!r}")
            gold[item_id] = (item_type, (spec, table), pairs)
    return gold


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gold")
    for name in ("graph", "flat", "blind"):
        parser.add_argument(name)
    args = parser.parse_args()
    try:
        gold = load_gold(args.gold)
        predictions = {}
        for name in ("graph", "flat", "blind"):
            path = getattr(args, name)
            rows = read_rows(path, prediction)
            missing = sorted(gold.keys() - rows.keys())
            unknown = sorted(rows.keys() - gold.keys())
            if missing or unknown:
                raise ValueError(
                    f"{path}: {len(missing)} missing ids {missing[:3]}, "
                    f"{len(unknown)} unknown ids {unknown[:3]}"
                )
            predictions[name] = rows
        print(json.dumps(score(gold, predictions), indent=2, allow_nan=False))
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
