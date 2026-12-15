#!/usr/bin/env python3
"""Score Step 3 ambiguity-detection predictions (protocol: STEP3.md). Standard library only.

Usage: python3 ambiguity/score_step3.py graph.jsonl flat.jsonl [--labels PATH] [--packs-dir DIR]
Prints JSON to stdout. Exits 2 if any prediction file fails validation.
"""
import argparse, csv, glob, hashlib, json, math, os, random, re, sys, unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
STATUSES = ("ambiguous", "single", "unresolved", "unsupported")
SEED, RESAMPLES = 20261215, 5000
NUM = re.compile(r"[-+]?\d+(?:\.\d+)?")


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def norm(v):
    return " ".join(unicodedata.normalize("NFKC", str(v)).casefold().split())


def numbers(text):
    out = set()
    for m in NUM.findall(unicodedata.normalize("NFKC", str(text)).replace("−", "-").replace("–", "-")):
        try:
            out.add(float(m))
        except ValueError:
            pass
    return out


def load_items(packs_dir):
    items, packs = {}, sorted(glob.glob(os.path.join(packs_dir, "pack-*.jsonl")))
    if not packs:
        raise SystemExit(f"no packs in {packs_dir}")
    for p in packs:
        with open(p, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                items[r["id"]] = dict(item=r["item"], cluster=f"{r['source']}||{r['caption'][:200]}")
    return items, packs


def load_competing(packs_dir, items):
    by_item = {v["item"]: k for k, v in items.items()}
    comp = defaultdict(str)
    for path in glob.glob(os.path.join(packs_dir, "[AC]-*.csv")):
        with open(path, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                try:
                    qid = by_item.get(int(r.get("item", "")))
                except ValueError:
                    continue
                if qid:
                    comp[qid] += " || " + (r.get("competing_values") or "")
    return comp


def validate(path, ids):
    errors, preds = [], {}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError as e:
                errors.append(f"line {n}: bad JSON ({e})"); continue
            qid, st, cands = r.get("id"), r.get("status"), r.get("candidates", [])
            if qid not in ids:
                errors.append(f"line {n}: unknown id {qid!r}"); continue
            if qid in preds:
                errors.append(f"line {n}: duplicate id {qid}"); continue
            if st not in STATUSES:
                errors.append(f"line {n}: bad status {st!r}"); continue
            if not isinstance(cands, list):
                errors.append(f"line {n}: candidates not a list"); continue
            ok = True
            for c in cands:
                if not (isinstance(c, dict) and isinstance(c.get("row"), int) and isinstance(c.get("col"), int)
                        and not isinstance(c.get("row"), bool) and not isinstance(c.get("col"), bool)
                        and c["row"] >= 0 and c["col"] >= 0 and "value" in c):
                    errors.append(f"line {n}: malformed candidate {c!r}"); ok = False; break
            if not ok:
                continue
            distinct = {norm(c["value"]) for c in cands}
            if st == "ambiguous" and (len(cands) < 2 or len(distinct) < 2):
                errors.append(f"line {n}: 'ambiguous' needs >=2 candidates with >=2 distinct values"); continue
            if st == "single" and len(cands) != 1:
                errors.append(f"line {n}: 'single' needs exactly 1 candidate"); continue
            preds[qid] = dict(status=st, values=[c["value"] for c in cands])
    missing = sorted(set(ids) - set(preds))
    if missing:
        errors.append(f"{len(missing)} ids missing, e.g. {missing[:3]}")
    return preds, errors


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return None
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def rate(preds, ids):
    k = sum(preds[i]["status"] == "ambiguous" for i in ids)
    return dict(n=len(ids), flagged=k, rate=round(k / len(ids), 4) if ids else None, wilson95=wilson(k, len(ids)))


def overlap(preds, ids, comp):
    checkable = hit = flagged = 0
    for i in ids:
        if preds[i]["status"] != "ambiguous":
            continue
        flagged += 1
        ann = numbers(comp.get(i, ""))
        pv = [numbers(v) for v in preds[i]["values"]]
        if not ann or not all(pv):
            continue
        checkable += 1
        matched = {min(s) for s in pv if s & ann}
        hit += len(matched) >= 2
    return dict(flagged=flagged, checkable_numeric=checkable, two_or_more_values_in_annotations=hit,
                share_of_checkable=round(hit / checkable, 4) if checkable else None,
                note="Exploratory. Annotator competing values are free text; numeric matching only.")


def paired(a, b, ids, clusters):
    fa = {i: a[i]["status"] == "ambiguous" for i in ids}
    fb = {i: b[i]["status"] == "ambiguous" for i in ids}
    only_a = sum(fa[i] and not fb[i] for i in ids)
    only_b = sum(fb[i] and not fa[i] for i in ids)
    out = dict(n=len(ids), first_only=only_a, second_only=only_b, both=sum(fa[i] and fb[i] for i in ids),
               neither=sum(not fa[i] and not fb[i] for i in ids), mcnemar_exact_p=round(mcnemar_exact(only_a, only_b), 6))
    groups = defaultdict(list)
    for i in ids:
        groups[clusters[i]].append(i)
    keys = sorted(groups); rng = random.Random(SEED); diffs = []
    for _ in range(RESAMPLES):
        sample = [i for _ in keys for i in groups[keys[rng.randrange(len(keys))]]]
        if sample:
            diffs.append((sum(fa[i] for i in sample) - sum(fb[i] for i in sample)) / len(sample))
    diffs.sort()
    if ids:
        out["rate_difference"] = round((sum(fa.values()) - sum(fb.values())) / len(ids), 4)
        out["cluster_bootstrap95"] = [round(diffs[int(0.025 * len(diffs))], 4), round(diffs[int(0.975 * len(diffs)) - 1], 4)]
        out["clusters"] = len(keys)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("predictions", nargs="+")
    ap.add_argument("--labels", default=os.path.join(HERE, "test", "labels-AC.json"))
    ap.add_argument("--packs-dir", default=os.path.join(HERE, "test"))
    args = ap.parse_args()

    items, packs = load_items(args.packs_dir)
    with open(args.labels, encoding="utf-8") as f:
        consensus = json.load(f)["consensus"]
    unknown = set(consensus) - set(items)
    if unknown:
        raise SystemExit(f"labels contain {len(unknown)} ids not in packs")
    pops = defaultdict(list)
    for i in items:
        pops[consensus.get(i, "DISPUTED")].append(i)
    clusters = {i: v["cluster"] for i, v in items.items()}
    comp = load_competing(args.packs_dir, items)

    report = dict(protocol="STEP3.md", labels=dict(path=os.path.relpath(args.labels), sha256=sha256(args.labels)),
                  packs=[dict(path=os.path.relpath(p), sha256=sha256(p)) for p in packs],
                  populations={k: len(v) for k, v in sorted(pops.items())}, arms={}, valid=True)
    loaded = []
    for path in args.predictions:
        arm = os.path.splitext(os.path.basename(path))[0]
        preds, errors = validate(path, set(items))
        entry = dict(file=os.path.relpath(path), sha256=sha256(path))
        if errors:
            entry.update(valid=False, errors=errors[:50], error_count=len(errors)); report["valid"] = False
        else:
            entry.update(valid=True,
                         primary_flag_recall=rate(preds, pops["AMBIGUOUS"]),
                         false_flag_on_single=rate(preds, pops["SINGLE"]),
                         status_by_population={k: dict(Counter(preds[i]["status"] for i in v)) for k, v in sorted(pops.items())},
                         exploratory_value_overlap=overlap(preds, pops["AMBIGUOUS"], comp))
            loaded.append((arm, preds))
        report["arms"][arm] = entry
    if len(args.predictions) == 2 and len(loaded) == 2:
        (na, a), (nb, b) = loaded
        primary = paired(a, b, pops["AMBIGUOUS"], clusters)
        single = paired(a, b, pops["SINGLE"], clusters)
        ra, rb = report["arms"][na], report["arms"][nb]
        ff_gap = ra["false_flag_on_single"]["rate"] - rb["false_flag_on_single"]["rate"]
        report["comparison"] = dict(first=na, second=nb, primary_ambiguous=primary, false_flags_single=single,
                                    decision=dict(rule="first better iff recall higher with McNemar p<0.05 on primary AND false-flag rate <= second + 0.05",
                                                  first_better=bool(primary["first_only"] > primary["second_only"]
                                                                    and primary["mcnemar_exact_p"] < 0.05 and ff_gap <= 0.05),
                                                  false_flag_gap=round(ff_gap, 4)))
    json.dump(report, sys.stdout, indent=1)
    print()
    sys.exit(0 if report["valid"] else 2)


if __name__ == "__main__":
    main()
