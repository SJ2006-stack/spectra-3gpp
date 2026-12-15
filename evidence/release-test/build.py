#!/usr/bin/env python3
"""Deterministic builder for the 'which release applies' frozen test set (stdlib only, seed 20261215).

Reads (read-only): evidence/38811/changes.csv, evidence/38901/changes.csv.
Controls: evidence/38811 outputs record only changed rows, so the compared-and-unchanged
cells were recovered by rerunning evidence/38811/extract.py's own functions (olefile 0.47,
archives checked against source_manifest.json SHA-256) and are embedded below (CONTROLS).
Writes items.jsonl and gold.jsonl next to this script.
"""
import csv, json, random
from pathlib import Path

SEED = 20261215
HERE = Path(__file__).resolve().parent
EVID = HERE.parent

# [table, row_path, col_path, old_value, new_value]; spec 38.811, 15.3.0 -> 15.4.0, all old==new
CONTROLS = json.loads(r'''
[
[
"Table 6.7.2-1aa",
"# clusters",
"2",
"0.501",
"0.501"
],
[
"Table 6.7.2-1aa",
"# clusters",
"3",
"0.680",
"0.680"
],
[
"Table 6.7.2-1aa",
"# clusters",
"4",
"0.779",
"0.779"
],
[
"Table 6.7.2-1aa",
"# clusters",
"5",
"0.860",
"0.860"
],
[
"Table 6.7.2-1aa",
"# clusters",
"8",
"1.018",
"1.018"
],
[
"Table 6.7.2-1aa",
"# clusters",
"10",
"1.090",
"1.090"
],
[
"Table 6.7.2-1aa",
"# clusters",
"11",
"1.123",
"1.123"
],
[
"Table 6.7.2-1aa",
"# clusters",
"12",
"1.146",
"1.146"
],
[
"Table 6.7.2-1aa",
"# clusters",
"14",
"1.190",
"1.190"
],
[
"Table 6.7.2-1aa",
"# clusters",
"15",
"1.211",
"1.211"
],
[
"Table 6.7.2-1aa",
"# clusters",
"16",
"1.226",
"1.226"
],
[
"Table 6.7.2-1aa",
"# clusters",
"19",
"1.273",
"1.273"
],
[
"Table 6.7.2-1aa",
"# clusters",
"20",
"1.289",
"1.289"
],
[
"Table 6.7.2-1ab",
"# clusters",
"2",
"0.430",
"0.430"
],
[
"Table 6.7.2-1ab",
"# clusters",
"3",
"0.594",
"0.594"
],
[
"Table 6.7.2-1ab",
"# clusters",
"4",
"0.697",
"0.697"
],
[
"Table 6.7.2-1ab",
"# clusters",
"8",
"0.889",
"0.889"
],
[
"Table 6.7.2-1ab",
"# clusters",
"10",
"0.957",
"0.957"
],
[
"Table 6.7.2-1ab",
"# clusters",
"11",
"1.031",
"1.031"
],
[
"Table 6.7.2-1ab",
"# clusters",
"12",
"1.104",
"1.104"
],
[
"Table 6.7.2-1ab",
"# clusters",
"15",
"1.1088",
"1.1088"
],
[
"Table 6.7.2-1ab",
"# clusters",
"19",
"1.184",
"1.184"
],
[
"Table 6.7.2-1ab",
"# clusters",
"20",
"1.178",
"1.178"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSD vs SF",
"Urban NLOS > 20°",
"0",
"0"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSD vs SF",
"Urban NLOS > 40°",
"0",
"0"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSD vs K",
"Urban NLOS > 10°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSD vs K",
"Urban NLOS > 20°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSD vs K",
"Urban NLOS > 30°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSD vs K",
"Urban NLOS > 40°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSD vs K",
"Urban NLOS > 50°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSD vs K",
"Urban NLOS > 60°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSD vs K",
"Urban NLOS > 70°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSD vs K",
"Urban NLOS > 80°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSD vs K",
"Urban NLOS > 90°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSA vs K",
"Urban NLOS > 10°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSA vs K",
"Urban NLOS > 20°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSA vs K",
"Urban NLOS > 30°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSA vs K",
"Urban NLOS > 40°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSA vs K",
"Urban NLOS > 50°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSA vs K",
"Urban NLOS > 60°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSA vs K",
"Urban NLOS > 70°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSA vs K",
"Urban NLOS > 80°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSA vs K",
"Urban NLOS > 90°",
"N/A",
"N/A"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSA vs ASA",
"Urban NLOS > 10°",
"0.04",
"0.04"
],
[
"Table 6.7.2-4a",
"Cross-Correlations > ZSD vs ZSA",
"Urban NLOS > 90°",
"-0.36",
"-0.36"
]
]
''')
CONTROL_VERSIONS = ("15.3.0", "15.4.0")


def load_changed():
    out = []
    for spec_dir in ("38811", "38901"):
        rel = f"evidence/{spec_dir}/changes.csv"
        with (EVID / spec_dir / "changes.csv").open(newline="", encoding="utf-8") as f:
            for n, r in enumerate(csv.DictReader(f), start=2):  # n = file line number
                if r["verified"] == "true" and r["category"] == "value_changed" and r["cr_status"] == "linked":
                    if r["spec"] == "3GPP TR 38.901" and r["row_path"] == "NOTE":
                        continue  # non-numeric note reference, excluded by protocol
                    spec = r["spec"].replace("3GPP TR ", "")
                    table = r["table"] if r["table"].startswith("Table ") else "Table " + r["table"]
                    out.append(dict(kind="changed", spec=spec, table=table, row=r["row_path"], col=r["col_path"],
                                    old=r["old"], new=r["new"], vo=r["from_version"], vn=r["to_version"],
                                    ref=f"{rel}#line{n}", cr=" ".join(r["cr"].split()[:2])))
    return out


def load_controls():
    return [dict(kind="control", spec="38.811", table=t, row=r, col=c, old=o, new=n,
                 vo=CONTROL_VERSIONS[0], vn=CONTROL_VERSIONS[1],
                 ref=f"evidence/38811/extract.py#rerun:{t}|{r}|{c}", cr="")
            for t, r, c, o, n in CONTROLS if o == n]


def words(p):
    return p.replace(" > ", ", ")


def main():
    cells = load_changed() + load_controls()
    recs = []
    for x in cells:
        release = x["vo"].split(".")[0]
        assert release == x["vn"].split(".")[0]
        loc = f"in {x['table']} for {words(x['row'])}, {words(x['col'])}"
        pre = f"In 3GPP TR {x['spec']}"
        changed = x["kind"] == "changed"
        base = dict(cell_kind=x["kind"], spec=x["spec"], table=x["table"], row_path=x["row"], col_path=x["col"],
                    versions={"old": x["vo"], "new": x["vn"]}, release=release)
        tail = dict(source_row_ref=x["ref"], cr=x["cr"])
        ov, nv = {"value": x["old"], "version": x["vo"]}, {"value": x["new"], "version": x["vn"]}
        recs.append((f"{pre} version {x['vo']}, what is the value {loc}?", "pinned_old", "single", [ov], base, tail))
        recs.append((f"{pre} version {x['vn']}, what is the value {loc}?", "pinned_new", "single", [nv], base, tail))
        recs.append((f"{pre} Release {release}, what is the value {loc}?", "release_only",
                     "ambiguous" if changed else "single", [ov, nv] if changed else [nv], base, tail))
    random.Random(SEED).shuffle(recs)
    with (HERE / "items.jsonl").open("w", encoding="utf-8", newline="\n") as fi, \
         (HERE / "gold.jsonl").open("w", encoding="utf-8", newline="\n") as fg:
        for i, (q, typ, st, vals, base, tail) in enumerate(recs, 1):
            rid = f"r{i:04d}"
            fi.write(json.dumps({"id": rid, "question": q}, ensure_ascii=False) + "\n")
            g = {"id": rid, "type": typ, "cell_kind": base["cell_kind"], "spec": base["spec"], "table": base["table"],
                 "row_path": base["row_path"], "col_path": base["col_path"], "versions": base["versions"],
                 "release": base["release"], "gold_status": st, "gold_values": vals,
                 "source_row_ref": tail["source_row_ref"], "cr": tail["cr"]}
            fg.write(json.dumps(g, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
