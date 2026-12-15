"""Build the interactive version check solely from sourced changes."""
import csv
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parent
sources=json.loads((ROOT/'38901/sources.json').read_text())
versions=['19.0.0','19.1.0']
rows=[]
with (ROOT/'38901/changes.csv').open() as f:
    for r in csv.DictReader(f):
        if r['table']!='7.7.5.1-1' or r['col_path']!='Scale Factor (ZOA)' or not r['row_path'].startswith('CDL-A /'):
            continue
        assert r['verified'].lower()=='true' and [r['from_version'],r['to_version']]==versions
        degrees=int(re.search(r'(\d+)°',r['row_path'])[1])
        rows.append(dict(degrees=degrees,values=[r['old'],r['new']]))
assert sorted(x['degrees'] for x in rows)==[5,10,15]
data=dict(rows=sorted(rows,key=lambda x:x['degrees']),editions=[dict(version=v,**sources[v]['archive']) for v in versions],
          pdf=sources['19.1.0']['url']+'#page=97')
(ROOT.parent/'spectra-v2/web/src/edition-data.json').write_text(json.dumps(data,indent=2)+'\n')
manifest=json.loads((ROOT/'38811/source_manifest.json').read_text())
with (ROOT/'38811/changes.csv').open() as f:
    changes=[r for r in csv.DictReader(f) if r['table']=='Table 6.7.2-4a' and r['category']=='value_changed' and r['row_path'].startswith('Cross-Correlations >')]
assert len(changes)==77
assert len({(r['row_path'],r['col_path']) for r in changes})==77
assert all(r['verified']=='true' and r['cr_status']=='linked' and 'RP-201957' in r['cr'] for r in changes)
ntn=dict(changes=[dict(pair=r['row_path'].split(' > ')[1],angle=r['col_path'].split(' > ')[1],
          old=r['old'],new=r['new']) for r in changes],
          source=changes[0]['source_urls'].split(' | '),request=changes[0]['cr'].split()[-1])
(ROOT.parent/'spectra-v2/web/src/ntn-data.json').write_text(json.dumps(ntn,indent=2)+'\n')
