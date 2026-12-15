"""Audit OpenNTN channel-model parameter files against TR 38.811 tables in the pinned Telco-DPR corpus.
Read-only: parses JSON from a local OpenNTN clone; executes none of its code.
Usage (from spectra-v2/): .venv/bin/python ../openntn-audit/audit_openntn.py <openntn_clone_dir>
"""
import json, re, sys, csv
from pathlib import Path
sys.path.insert(0, '.')
from corpus import load_docs
from retrieval import parse_table

clone = Path(sys.argv[1]); out = Path(__file__).parent
SCEN = {'Dense_Urban': (1, 2), 'Urban': (3, 4), 'Sub_Urban': (5, 6), 'Rural': (7, 8)}
docs = {d['text'].split(':')[0].strip().rstrip('.'): d for d in load_docs() if d['title'].startswith('3GPP TR 38.811')}

def key(r0, r1):
    s = (r1 or r0).replace('', 'mu').replace('', 'sigma').replace('', 'K').replace('', 'Tau').replace('', 'zeta')
    r0n = r0.replace('', 'Tau')
    if r0 == 'Cross-Correlations':
        a, b = [x.strip() for x in s.split('vs')]; return f'corr{a}vs{b}'
    if r0.startswith('Correlation distance'): return 'corrDist' + s.strip()
    if r0.startswith('Cluster '): return 'c' + r0.split()[1]
    if r0.startswith('Delay scaling'): return 'rTau'
    if r0.startswith('Number of clusters'): return 'numClusters'
    if r0.startswith('Per cluster shadowing'): return 'zeta'
    m = re.match(r'(mu|sigma)lg?(\w+)', s)
    if m: return m.group(1) + m.group(2)
    return None

def num(v):
    try: return float(str(v).replace('−', '-').replace('–', '-'))
    except Exception: return None

rows, files = [], sorted(clone.glob('openntn/models/*_band_*.json'))
for f in files:
    m = re.match(r'(Dense_Urban|Sub_Urban|Urban|Rural)_(LOS|NLOS)_(S|Ka)_band_(DL|UL)', f.stem)
    if not m: continue
    sc, los, band, link = m.groups()
    tid = f"Table 6.7.2-{SCEN[sc][0 if los == 'LOS' else 1]}{'a' if band == 'S' else 'b'}"
    doc = docs.get(tid)
    if not doc: rows.append(dict(file=f.name, table=tid, param='*', status='TABLE_MISSING')); continue
    params = json.loads(f.read_text())
    t = parse_table(doc['table'])
    cols = [i for i, c in enumerate(t[1]) if re.fullmatch(r'\d+°', c.strip())]
    elev = [t[1][i].strip().rstrip('°') for i in cols]
    for r in t[2:]:
        k = key(r[0], r[1])
        if not k: continue
        for e, spec in zip(elev, [r[i] if i < len(r) else '' for i in cols]):
            pk = f'{k}_{e}'
            if pk not in params: rows.append(dict(file=f.name, table=tid, param=pk, spec=spec, code='', status='KEY_ABSENT')); continue
            code = params[pk]; a, b = num(spec), num(code)
            if a is None: status = 'NON_NUMERIC_SPEC'
            elif b is None: status = 'NON_NUMERIC_CODE'
            else: status = 'MATCH' if abs(a - b) < 1e-9 else 'MISMATCH'
            rows.append(dict(file=f.name, table=tid, param=pk, spec=spec, code=code, status=status))
with open(out / 'openntn-vs-tr38811.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=['file', 'table', 'param', 'spec', 'code', 'status']); w.writeheader(); w.writerows(rows)
from collections import Counter
print(json.dumps(dict(files=len(files), compared=len(rows), status=Counter(r['status'] for r in rows)), indent=1))
for r in rows:
    if r['status'] == 'MISMATCH': print(r['file'], r['table'], r['param'], 'spec', r['spec'], 'code', r['code'])
