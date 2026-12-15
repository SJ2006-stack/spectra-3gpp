"""Verify ns-3 NTN Urban/Suburban NLOS tables against the ORIGINAL 3GPP TR 38.811 v15.4.0 .doc.

Spec cells are parsed directly from 38811-f40.doc inside the official 3GPP zip
(no OpenNTN JSON, no prior audit CSVs). Both inputs are SHA-256 pinned.

Usage:
  python -I verify.py --spec-zip PATH/38811-f40.zip --ns3 PATH/three-gpp-channel-model.cc [--out DIR]
If a path is missing the file is downloaded from its official URL and hash-checked.
Requires: olefile, numpy.
"""
import argparse, csv, hashlib, io, itertools, json, re, struct, sys, unicodedata, urllib.request, zipfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import numpy as np
import olefile

PINS = {
    "spec_zip": ("https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f40.zip",
                 "fff99141ab5f93fcfbca8321de8c4eb48b98347d01c5be53baf5c782308f37b3"),
    "spec_doc": ("38811-f40.doc", "88fa9b28cc982a93affc40ec207bf17cfc25a83113c64ac2e3681532880620d6"),
    "ns3": ("https://raw.githubusercontent.com/nsnam/ns-3-dev-git/49012d33cb62eb546bcd5eecbf0746dbd3ef187c/"
            "src/spectrum/model/three-gpp-channel-model.cc",
            "68e235f90c87feb62dca9b96a944f0fd18c35b6fa1a27514d8671a07112d4de6"),
}
ORDER = ["SF", "K", "DS", "ASD", "ASA", "ZSD", "ZSA"]  # ns-3 comment order of sqrtC rows/cols
ELEV = list(range(10, 91, 10))
TABLES = {"6.7.2-4a": ("Urban NLOS", "S"), "6.7.2-4b": ("Urban NLOS", "Ka"),
          "6.7.2-6a": ("Suburban NLOS", "S"), "6.7.2-6b": ("Suburban NLOS", "Ka")}
# ns-3 Table3gppParams index -> spec row key
LSP_KEYS = ["mu lgDS", "sigma lgDS", "mu lgASD", "sigma lgASD", "mu lgASA", "sigma lgASA",
            "mu lgZSA", "sigma lgZSA", "mu lgZSD", "sigma lgZSD", "mu K", "sigma K", "r_tau",
            "mu XPR", "sigma XPR", "N", "M", "c_DS", "c_ASD", "c_ASA", "c_ZSA", "zeta"]


def sha(b): return hashlib.sha256(b).hexdigest()


def load(path, key):
    url, digest = PINS[key]
    data = Path(path).read_bytes() if path and Path(path).exists() else urllib.request.urlopen(url, timeout=60).read()
    if sha(data) != digest:
        sys.exit(f"SHA-256 mismatch for {key}: {sha(data)}")
    return data


def word_text(doc_bytes):
    """MS-DOC main story via FIB + CLX piece table ([MS-DOC] 2.4.1)."""
    with olefile.OleFileIO(io.BytesIO(doc_bytes)) as ole:
        wd = ole.openstream("WordDocument").read()
        tbl = ole.openstream("1Table" if wd[11] & 2 else "0Table").read()
    fc, lcb = struct.unpack_from("<II", wd, 0x1A2)
    clx = tbl[fc:fc + lcb]
    while clx[0] == 1:
        clx = clx[3 + struct.unpack_from("<H", clx, 1)[0]:]
    assert clx[0] == 2
    plc = clx[5:5 + struct.unpack_from("<I", clx, 1)[0]]
    n = (len(plc) - 4) // 12
    ccp = struct.unpack_from("<I", wd, 0x4C)[0]
    out = []
    for i in range(n):
        a, b = struct.unpack_from("<II", plc, 4 * i)
        if a >= ccp:
            break
        w = min(b, ccp) - a
        off = struct.unpack_from("<I", plc, 4 * (n + 1) + 8 * i + 2)[0]
        if off & 0x40000000:
            off = (off & 0x3FFFFFFF) // 2
            out.append(wd[off:off + w].decode("cp1252", "replace"))
        else:
            out.append(wd[off:off + 2 * w].decode("utf-16-le"))
    return "".join(out)


def parse_table(text, number):
    hdr = re.search(rf"Table\s+{re.escape(number)}\s*:[^\r\x07]*\r", text)
    nxt = re.search(r"Table\s+6\.7\.2-\w+\s*:", text[hdr.end():])
    block = text[hdr.end():hdr.end() + nxt.start()]
    title = hdr[0].strip()
    rows = block.split("\x07\x07")
    head = [c for c in rows[0].split("\x07") if c]
    scen = TABLES[number][0]
    assert scen in head, (number, head)
    elev = [c for c in rows[0].split("\x07") if c.endswith("°")] or [c for c in rows[1].split("\x07") if c.endswith("°")]
    assert elev == [f"{e}°" for e in ELEV], (number, elev)
    corr, lsp = {}, {}
    sym = {"": "mu", "": "sigma", "": "K", "": "zeta"}
    for raw in rows:
        cells = raw.replace("\r", " ").split("\x07")
        if len(cells) < 10:
            continue
        vals, label = cells[-9:], " ".join(cells[:-9])
        for k, v in sym.items():
            label = label.replace(k, v)
        label = unicodedata.normalize("NFKC", label)
        vals = [unicodedata.normalize("NFKC", v).replace("−", "-").strip() for v in vals]
        if "Correlation distance" in label:
            break
        m = re.search(r"\b(ASD|ASA|DS|SF|ZSD|ZSA|K) vs (ASD|ASA|DS|SF|ZSD|ZSA|K)\s*$", label)
        if m:
            corr[frozenset(m.groups())] = vals
            continue
        m = re.search(r"\b(mu|sigma) ?(lgDS|lgASD|lgASA|lgZSA|lgZSD|K|XPR)\s*$", label)
        key = f"{m[1]} {m[2]}" if m else None
        for pat, k in (("Delay scaling", "r_tau"), ("Number of clusters", "N"), ("Number of rays", "M"),
                       ("Cluster DS", "c_DS"), ("Cluster ASD", "c_ASD"), ("Cluster ASA", "c_ASA"),
                       ("Cluster ZSA", "c_ZSA"), ("Per cluster shadowing", "zeta")):
            if pat in label:
                key = k
        if key:
            lsp[key] = vals
    assert len(corr) == 21, (number, len(corr))
    for k in ("mu K", "sigma K"):  # some NLOS tables omit the K-factor row entirely
        lsp.setdefault(k, ["N/A"] * 9)
    assert set(LSP_KEYS) <= set(lsp), (number, set(LSP_KEYS) - set(lsp))
    return title, corr, lsp


def floats(s): return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", s)]


def ns3_parse(src):
    def body(name):
        i = src.index(name + "{") if name + "{" in src else src.index(name + " = {")
        j, depth = src.index("{", i), 0
        for k in range(j, len(src)):
            depth += {"{": 1, "}": -1}.get(src[k], 0)
            if depth == 0:
                return src[j:k + 1]
    u = floats(body("sqrtC_NTN_Urban_NLOS"))
    assert len(u) == 9 * 50
    urban = {int(u[i]): np.array(u[i + 1:i + 50]).reshape(7, 7) for i in range(0, 450, 50)}
    s = floats(body("sqrtC_NTN_Suburban_NLOS"))
    assert len(s) == 49
    sub = np.array(s).reshape(7, 7)
    lsp = {}
    for name in ("NTNUrbanNLOS", "NTNSuburbanNLOS"):
        b = body(name)
        for band in ("S", "Ka"):
            part = b.split(f'"{band}"', 1)[1].split('"Ka"', 1)[0] if band == "S" else b.split('"Ka"', 1)[1]
            nums = floats(part)
            assert len(nums) == 9 * 23, (name, band, len(nums))
            lsp[(name, band)] = {int(nums[i]): nums[i + 1:i + 23] for i in range(0, 207, 23)}
    band_rule = re.search(r'std::string freqBand = fcGHz < (\d+) \? "S" : "Ka";', src)
    urban_band_free = "sqrtC_NTN_Urban_NLOS.at(elevAngleQuantized)" in src
    return urban, sub, lsp, band_rule[1], urban_band_free


def rnd(x, dp): return float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-dp), ROUND_HALF_UP))


def dp_of(s): return len(s.split(".")[1]) if "." in s else 0


def cmp(ns, spec):
    if spec == "N/A":
        return "na", None
    dp = max(2, dp_of(spec))
    return ("match" if rnd(ns, dp) == float(spec) else "MISMATCH"), round(float(ns) - float(spec), 6)


def corr_of(L, perm=None, transpose=False):
    C = L.T @ L if transpose else L @ L.T
    if perm is not None:
        C = C[np.ix_(perm, perm)]
    return C


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec-zip"); ap.add_argument("--ns3")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent))
    a = ap.parse_args()
    z = load(a.spec_zip, "spec_zip")
    doc = zipfile.ZipFile(io.BytesIO(z)).read(PINS["spec_doc"][0])
    if sha(doc) != PINS["spec_doc"][1]:
        sys.exit("doc member hash mismatch")
    text = word_text(doc)
    spec = {t: parse_table(text, t) for t in TABLES}
    urban, sub, nslsp, cutoff, urban_band_free = ns3_parse(load(a.ns3, "ns3").decode())

    rows = []
    def add(kind, table, band, elev, param, nsv, sv):
        st, d = cmp(nsv, sv)
        rows.append(dict(kind=kind, table=table, ns3_band=band, elevation=elev, param=param,
                         ns3=round(float(nsv), 6), spec=sv, status=st, diff=d))

    # Correlations: ns-3 Urban NLOS has one band-independent map; Suburban NLOS one matrix.
    for t, (scen, band) in TABLES.items():
        for e in ELEV:
            L = urban[e] if scen == "Urban NLOS" else sub
            C = corr_of(L)
            for p in itertools.combinations(range(7), 2):
                key = frozenset((ORDER[p[0]], ORDER[p[1]]))
                add("corr", t, "S+Ka (shared)", e, f"{ORDER[p[0]]}-{ORDER[p[1]]}", C[p], spec[t][1][key][ELEV.index(e)])
    # LSPs: ns-3 band-keyed maps
    for t, (scen, band) in TABLES.items():
        name = "NTNUrbanNLOS" if scen == "Urban NLOS" else "NTNSuburbanNLOS"
        for nsband in ("S", "Ka"):
            for e in ELEV:
                for i, k in enumerate(LSP_KEYS):
                    sv = spec[t][2][k][ELEV.index(e)]
                    if not re.fullmatch(r"-?\d+(\.\d+)?|N/A", sv):
                        continue
                    nsv = nslsp[(name, nsband)][e][i]
                    if sv == "N/A" and nsv == 0:
                        sv = "N/A"
                    add(f"lsp(ns3 {nsband})", t, nsband, e, k, nsv, sv)

    # Ordering test: best permutation of ns-3 indices vs each Urban NLOS table (max abs err over 9 elevations)
    def score(t, perm, tr):
        worst = 0.0
        for e in ELEV:
            C = corr_of(urban[e], perm, tr)
            for x, y in itertools.combinations(range(7), 2):
                sv = spec[t][1][frozenset((ORDER[x], ORDER[y]))][ELEV.index(e)]
                if sv != "N/A":
                    worst = max(worst, abs(C[x, y] - float(sv)))
        return worst
    ident = list(range(7))
    ordering = {}
    for t in ("6.7.2-4a", "6.7.2-4b"):
        res = sorted((score(t, list(p), tr), p, tr) for tr in (False, True) for p in itertools.permutations(ident) if p[1] == 1)
        ordering[t] = dict(identity_max_abs=round(score(t, ident, False), 4),
                           best_max_abs=round(res[0][0], 4),
                           best_perm=[ORDER[i] for i in res[0][1]], best_transposed=res[0][2],
                           runner_up_max_abs=round(res[1][0], 4))
    # Spec-internal: cells where 4a != 4b (correlations)
    diff_ab = sum(spec["6.7.2-4a"][1][k][i] != spec["6.7.2-4b"][1][k][i] for k in spec["6.7.2-4a"][1] for i in range(9))
    lsp_ab = {s: sum(spec[f"6.7.2-{s}a"][2][k][i] != spec[f"6.7.2-{s}b"][2][k][i] for k in LSP_KEYS for i in range(9)) for s in ("4", "6")}
    corr_6ab = sum(spec["6.7.2-6a"][1][k][i] != spec["6.7.2-6b"][1][k][i] for k in spec["6.7.2-6a"][1] for i in range(9))
    ns_s_eq_ka = {n: nslsp[(n, "S")] == nslsp[(n, "Ka")] for n in ("NTNUrbanNLOS", "NTNSuburbanNLOS")}

    summ = {}
    for r in rows:
        k = f'{r["kind"]} vs {r["table"]}'
        s = summ.setdefault(k, {"match": 0, "MISMATCH": 0, "na": 0, "max_abs_diff": 0.0})
        s[r["status"]] += 1
        if r["status"] == "MISMATCH":
            s["max_abs_diff"] = max(s["max_abs_diff"], abs(r["diff"]))
    result = dict(
        pins={k: v[1] for k, v in PINS.items()},
        table_titles={t: spec[t][0] for t in TABLES},
        ns3_band_rule=f"fc < {cutoff} GHz -> S else Ka",
        ns3_urban_nlos_sqrtC_band_independent=urban_band_free,
        ns3_lsp_S_block_equals_Ka_block=ns_s_eq_ka,
        spec_4a_vs_4b_corr_cells_differing=int(diff_ab),
        spec_6a_vs_6b_corr_cells_differing=int(corr_6ab),
        spec_a_vs_b_lsp_cells_differing={k: int(v) for k, v in lsp_ab.items()},
        ordering_test=ordering, summary=summ)
    out = Path(a.out)
    with (out / "results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    (out / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
