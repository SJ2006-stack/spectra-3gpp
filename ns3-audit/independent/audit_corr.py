#!/usr/bin/env python3
"""Independent audit: ns-3 NTN LSP cross-correlation matrices vs official 3GPP TR 38.811 v15.4.0.

Reconstructs C = L @ L.T from each ns-3 sqrtC (Cholesky factor, order [SF,K,DS,ASD,ASA,ZSD,ZSA]),
rounds to the spec's printed precision, and compares cell-by-cell with Tables 6.7.2-1a..8b of the
official 38811-f40.doc. Static read only; ns-3 is not built or run.
Usage: audit_corr.py <three-gpp-channel-model.cc> <38811-f40.zip> [outdir]
"""
import csv, hashlib, io, json, re, struct, sys, unicodedata, zipfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import numpy as np, olefile

PIN = {"ns3_tag": "ns-3.49", "ns3_commit": "418210e8914e9f6bcb5cddbcc94a2cecb7853b68",
       "ns3_path": "src/spectrum/model/three-gpp-channel-model.cc",
       "ns3_sha256": "68e235f90c87feb62dca9b96a944f0fd18c35b6fa1a27514d8671a07112d4de6",
       "spec_url": "https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f40.zip",
       "spec_zip_sha256": "fff99141ab5f93fcfbca8321de8c4eb48b98347d01c5be53baf5c782308f37b3",
       "spec_member": "38811-f40.doc",
       "spec_member_sha256": "88fa9b28cc982a93affc40ec207bf17cfc25a83113c64ac2e3681532880620d6"}
ORDER = ["SF", "K", "DS", "ASD", "ASA", "ZSD", "ZSA"]
ELEV = list(range(10, 91, 10))
CELL = "\x07"

def sha(b): return hashlib.sha256(b).hexdigest()

def word_body(data):  # MS-DOC main story via FIB/CLX piece table
    with olefile.OleFileIO(io.BytesIO(data)) as ole:
        doc = ole.openstream("WordDocument").read()
        tbl = ole.openstream("1Table" if doc[11] & 2 else "0Table").read()
    off, size = struct.unpack_from("<II", doc, 0x1A2); clx = tbl[off:off + size]
    while clx[0] == 1: clx = clx[3 + struct.unpack_from("<H", clx, 1)[0]:]
    assert clx[0] == 2
    pcs = clx[5:]; n = (len(pcs) - 4) // 12; story = struct.unpack_from("<I", doc, 0x4C)[0]; out = []
    for i in range(n):
        s, e = struct.unpack_from("<II", pcs, 4 * i)
        if s >= story: break
        w = min(e, story) - s; fo = struct.unpack_from("<I", pcs, 4 * (n + 1) + 8 * i + 2)[0]
        if fo & 0x40000000:
            fo = (fo & 0x3FFFFFFF) // 2; out.append(doc[fo:fo + w].decode("cp1252", "replace"))
        else: out.append(doc[fo:fo + 2 * w].decode("utf-16-le"))
    return "".join(out)

def spec_tables(text):
    text = text.replace("", "K")
    hdr = list(re.finditer(r"Table\s+(6\.7\.2-[1-8][ab])\s*:[^\r\x07]+\r", text))
    tabs = {}
    for i, m in enumerate(hdr):
        blk = text[m.end(): hdr[i + 1].start() if i + 1 < len(hdr) else len(text)]
        blk = blk[:blk.find("NOTE 1")]
        head = [c for c in blk.split("Delay spread", 1)[0].split(CELL) if c.strip()]
        assert head[-9:] == [f"{e}°" for e in ELEV], (m[1], head)
        corr = {}
        for r in re.finditer(r"\x07((?:SF|K|DS|ASD|ASA|ZSD|ZSA)) vs ((?:SF|K|DS|ASD|ASA|ZSD|ZSA))\x07((?:[^\x07]*\x07){9})", blk):
            vals = [unicodedata.normalize("NFKC", v).replace("−", "-").strip() for v in r[3].split(CELL)[:9]]
            corr[(r[1], r[2])] = vals
        assert len(corr) == 21, (m[1], len(corr))
        tabs[m[1]] = {"scenario": head[1], "corr": corr}
    return tabs

NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
def brace(src, start):
    d = 0
    for j in range(start, len(src)):
        d += (src[j] == "{") - (src[j] == "}")
        if d == 0: return src[start:j + 1]
def ns3_matrices(src):
    out = {}
    for m in re.finditer(r"static (?:constexpr|const) std::(array|map)<[^\n]*?\b(sqrtC_NTN_\w+)\s*=?\s*\{", src):
        body = re.sub(r"//[^\n]*", "", brace(src, m.end() - 1))
        if m[1] == "array":
            v = [float(x) for x in re.findall(NUM, body)]; assert len(v) == 49, m[2]
            out[m[2]] = {None: np.array(v).reshape(7, 7)}
        else:
            d = {}
            for e, mb in re.findall(r"\{\s*(\d+)\s*,\s*(\{\{.*?\}\})\s*\}", body, re.S):
                v = [float(x) for x in re.findall(NUM, mb)]; assert len(v) == 49, (m[2], e); d[int(e)] = np.array(v).reshape(7, 7)
            assert sorted(d) == ELEV, (m[2], sorted(d)); out[m[2]] = d
    return out

# (spec table) -> ns-3 symbol, per the selection branches in ThreeGppChannelModel::GetThreeGppTable (ns-3.49).
MAP = {"6.7.2-1a": "sqrtC_NTN_DenseUrban_LOS", "6.7.2-1b": "sqrtC_NTN_DenseUrban_LOS",
       "6.7.2-2a": "sqrtC_NTN_DenseUrban_NLOS", "6.7.2-2b": "sqrtC_NTN_DenseUrban_NLOS",
       "6.7.2-3a": "sqrtC_NTN_Urban_LOS", "6.7.2-3b": "sqrtC_NTN_Urban_LOS",
       "6.7.2-4a": "sqrtC_NTN_Urban_NLOS", "6.7.2-4b": "sqrtC_NTN_Urban_NLOS",
       "6.7.2-5a": "sqrtC_NTN_Suburban_LOS", "6.7.2-5b": "sqrtC_NTN_Suburban_LOS",
       "6.7.2-6a": "sqrtC_NTN_Suburban_NLOS", "6.7.2-6b": "sqrtC_NTN_Suburban_NLOS",
       "6.7.2-7a": "sqrtC_NTN_Rural_LOS", "6.7.2-7b": "sqrtC_NTN_Rural_LOS",
       "6.7.2-8a": "sqrtC_NTN_Rural_NLOS_S", "6.7.2-8b": "sqrtC_NTN_Rural_NLOS_Ka"}

def r2(x, ndp):  # round half away from zero to the spec's printed decimals
    q = Decimal(1).scaleb(-ndp)
    return float(Decimal(repr(float(x))).quantize(q, rounding=ROUND_HALF_UP))

def main():
    cc, zp = Path(sys.argv[1]), Path(sys.argv[2]); out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).parent
    src_b = cc.read_bytes(); zb = zp.read_bytes()
    assert sha(src_b) == PIN["ns3_sha256"], "ns-3 source hash mismatch"
    assert sha(zb) == PIN["spec_zip_sha256"], "spec zip hash mismatch"
    doc = zipfile.ZipFile(io.BytesIO(zb)).read(PIN["spec_member"]); assert sha(doc) == PIN["spec_member_sha256"]
    tabs = spec_tables(word_body(doc)); mats = ns3_matrices(src_b.decode())
    rows, summ = [], {}
    for t, sym in MAP.items():
        sc = tabs[t]["scenario"]; s = summ.setdefault(t, {"scenario": sc, "ns3": sym, "match": 0, "mismatch": 0, "spec_NA": 0, "max_absdiff": 0.0})
        for ei, e in enumerate(ELEV):
            L = mats[sym].get(e, mats[sym].get(None)); C = L @ L.T
            chol_err = float(np.abs(np.diag(C) - 1).max())
            for (a, b), vals in tabs[t]["corr"].items():
                sv = vals[ei]; ns = C[ORDER.index(a), ORDER.index(b)]
                if sv.upper() in ("N/A", "NA", "-", ""):
                    st, ndp, nr, d = "spec_NA", "", "", ""
                    s["spec_NA"] += 1
                else:
                    ndp = len(sv.split(".")[1]) if "." in sv else 0; ndp = max(ndp, 2)
                    nr = r2(ns, ndp); d = abs(nr - float(sv))
                    st = "match" if d < 1e-9 else "MISMATCH"; s[st.lower()] += 1
                    s["max_absdiff"] = float(max(s["max_absdiff"], round(abs(ns - float(sv)), 6)))
                rows.append([t, sc, sym, e, f"{a} vs {b}", sv, f"{ns:.6f}", nr, ndp, st, f"{chol_err:.2e}"])
    with open(out / "results.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["table", "scenario", "ns3_symbol", "elev_deg", "pair", "spec", "ns3_reconstructed", "ns3_rounded", "decimals", "status", "max_abs(diag(LL^T)-1)"]); w.writerows(rows)
    res = {"pins": PIN, "cells": len(rows), "per_table": summ,
           "totals": {k: sum(v[k] for v in summ.values()) for k in ("match", "mismatch", "spec_NA")}}
    (out / "results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res["totals"])); [print(t, v) for t, v in summ.items()]

if __name__ == "__main__": main()
