"""Build an offline evidence viewer after scoring. No annotation data enters inference."""
from collections import defaultdict
from html import escape
import json
from pathlib import Path
from corpus import ROOT, load_docs
from ambiguity_run import inputs

def build(folder):
    docs = {x['id']:x for x in load_docs()}
    qs = {i:(q,t) for i,q,t in inputs('test')}
    from retrieval import parse_table
    labels=json.loads((folder.parent/'test/labels-AC.json').read_text())['consensus']
    paths = defaultdict(list)
    for p in map(json.loads,(folder/'paths.jsonl').read_text().splitlines()):
        paths[p['id']].append(p)
    cases=[]
    for item in map(json.loads,(folder/'graph.jsonl').read_text().splitlines()):
        key=item['id']
        q,t=qs[key]
        doc=docs[t]
        assert len(paths[key])==len(item['candidates'])
        cells=[]
        grid=parse_table(doc['table'])
        coords=paths[key]
        # Display only. Find earlier source rows that differentiate repeated column labels.
        context=[]
        if len(coords)>1 and len({a['row'] for a in coords})==1:
            for header in grid[:coords[0]['row']]:
                if header and header[0] and all(a['col'] < len(header) for a in coords):
                    values=[header[a['col']] for a in coords]
                    if all(values) and len(set(values))>1:
                        context.append(header)
        for p in paths[key]:
            assert p['source']==t and p['path'][7]==t
            row,col=p['row'],p['col']
            cell=p['path']
            extra=' · '.join(escape(h[0])+' '+escape(h[col]) for h in context[:2])
            cells.append(f'<tr><td>{row}, {col}</td><td>{escape(cell[2])}</td><td>{escape(cell[6])}<br>{extra}</td><td><b>{escape(cell[4])}</b></td></tr>')
        table='<table><thead><tr><th>Row, column</th><th>Row label</th><th>Column label</th><th>Value</th></tr></thead><tbody>'+''.join(cells)+'</tbody></table>' if cells else '<p>No candidate cell selected.</p>'
        status=item['status']
        source=escape(doc['title']+' · '+doc['release']+' · '+doc['section'])
        label=labels.get(key,'DISPUTED')
        group='hit' if label=='AMBIGUOUS' and status=='ambiguous' else 'miss' if label=='AMBIGUOUS' else 'false' if label=='SINGLE' and status=='ambiguous' else 'other'
        cases.append(f'<article id="q{key}" data-group="{group}" data-status="{status}"><small>{status.upper()} · MODEL LABEL {label}</small><h2>{escape(q)}</h2><p>{source}</p>{table}<details><summary>Inspect source and IDs</summary><p>{escape(doc["text"])}</p><pre>{escape(doc["table"])}</pre>Passage {t} · Question {key}</details></article>')
    cases.sort(key=lambda html:'6cd4ce15-8b5a-42c4-b5a5-25531108d0b4' not in html)
    (folder/'review.html').write_text(PAGE+''.join(cases)+SCRIPT)

PAGE="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SPECTRA · Candidate review</title>
<style>body{margin:auto;max-width:960px;padding:28px 5%;font:16px/1.5 system-ui;color:#172536;background:#f4f7f9}article,header{border:1px solid #d7dfe3;border-radius:12px;padding:20px;background:white;margin:18px 0;overflow:auto}h1,h2{margin:6px 0;line-height:1.2}h2{font-size:20px}p{color:#526271}small{color:#036759;font-weight:700}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:8px;border-bottom:1px solid #dde6ec}summary{cursor:pointer;color:#006257;margin-top:16px}input,select{font:inherit;padding:8px;border:1px solid #aec0c6;border-radius:6px;max-width:100%}output{padding:8px}pre{overflow:auto;font-size:13px}</style>
<a href="./" id="back">← Workbench</a>
<header><small>SPECTRA / TELCO-DPR</small><h1>One case, two answers</h1>
<p>Case 1 gives <b>3.31 Mbps</b> at 20% resource utilization and <b>1.75 Mbps</b> at 50%. The question leaves out the load. Inspect the first source table to check both values.</p>
<p><b>38 of 78</b> ambiguous questions flagged · <b>30 of 343</b> clear questions falsely flagged. Two Haiku model raters supplied these labels. Graph and flat parsing made identical decisions. The additional source rows shown below are for review only.</p>
<p>Inspect recorded HydraDB candidates for 519 questions with the reference passage supplied. An ambiguity flag means the selector found distinct possible values. It can be wrong. Coordinates start at zero and include source headers.</p>
<select id="state" aria-label="Status"><option value="hit">Correct flags</option><option value="miss">Missed ambiguity</option><option value="false">False flags</option><option value="ambiguous">All flags</option><option value="single">Single</option><option value="unresolved">Unresolved</option><option value="unsupported">Unsupported</option><option value="">All cases</option></select>
<input type="search" id="search" placeholder="Find a question or source" aria-label="Filter cases"><output id="count"></output></header>"""
SCRIPT="""<script>
const rows=[...document.querySelectorAll('article')],filter=document.querySelector('#state'),box=document.querySelector('#search');
function update(){let n=0;for(const r of rows){r.hidden=!!((filter.value&&r.dataset.status!==filter.value&&r.dataset.group!==filter.value)||!r.textContent.toLowerCase().includes(box.value.toLowerCase()));if(!r.hidden)n++}document.querySelector('#count').textContent=n+' cases'}
filter.onchange=box.oninput=update;update()
</script></html>"""
if __name__=='__main__':
    import sys
    build(Path(sys.argv[1]))
