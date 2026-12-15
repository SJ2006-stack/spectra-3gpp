"""Generate a standalone trace explorer from scored release-test artifacts."""
import json
from pathlib import Path

BASE=Path(__file__).resolve().parent

def read(path):
    return {x['id']:x for x in map(json.loads,path.read_text().splitlines())}


def build(out):
    items=read(BASE/'items.jsonl')
    arms={arm:read(out/(arm+'.jsonl')) for arm in ('graph','flat','blind','paths')}
    cases=[dict(id=i,question=q['question'],**{arm:rows[i] for arm,rows in arms.items()}) for i,q in items.items()]
    (out/'review.html').write_text(PAGE.replace('/*DATA*/',json.dumps(cases,ensure_ascii=True).replace('<',r'\u003c')))


PAGE="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SPECTRA · Edition benchmark</title>
<style>*{box-sizing:border-box}body{background:#f3f6fa;color:#152d41;margin:auto;max-width:960px;padding:28px 4%;font:16px/1.5 system-ui}small{color:#00655b;font-weight:700;letter-spacing:.07em}h1{font-size:clamp(26px,5vw,40px);margin:.3em 0;line-height:1.15}h2{font-size:18px}p{color:#526378}input,select{padding:10px;max-width:100%;font:inherit;border:1px solid #bdccd9;border-radius:6px}article{padding:20px;margin:16px auto;background:white;border:1px solid #d5e0e7;border-radius:12px}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}div{padding:12px;border-radius:8px;background:#eff5fb;font-size:14px}b{display:block;font-size:16px;margin:5px 0}a{color:#075ea4;display:block;margin:8px 0;overflow-wrap:anywhere}summary{cursor:pointer;margin-top:12px}output{padding:10px;display:inline-block}</style>
<small>SPECTRA / SUPPLEMENTARY BENCHMARK</small>
<h1>What changes when the version is missing?</h1>
<p>Compare the same question using HydraDB paths, a flat table with version fields, and a flat table stripped of version fields. All three use one deterministic parser. These are generated lookups over selected tables from two reports. No language model was involved.</p>
<select aria-label="Filter" id="mode"><option value="all">All questions</option><option value="changed">Version changes the answer</option><option value="stable">Same value across editions</option><option value="mismatch">Graph and flat disagree</option></select>
<input type="search" id="term" placeholder="Search a table or parameter" aria-label="Search"><output id="count"></output>
<main></main><script>
const data=/*DATA*/, main=document.querySelector('main'), mode=document.querySelector('#mode'), box=document.querySelector('#term');
function add(p,t,s){const e=document.createElement(t);e.textContent=s||'';p.append(e);return e}
function draw(){
 main.replaceChildren();let n=0;
 for(const r of data){
 const change=r.blind.status==='ambiguous';
 if(mode.value==='changed'&&!change||mode.value==='stable'&&r.blind.status!=='single'||mode.value==='mismatch'&&JSON.stringify(r.graph)===JSON.stringify(r.flat)||!r.question.toLowerCase().includes(box.value.toLowerCase()))continue;
 n++;const a=add(main,'article');add(a,'small',r.id);add(a,'h2',r.question);const g=add(a,'section');
 for(const [k,title] of [['graph','HydraDB'],['flat','Versioned flat'],['blind','Metadata removed']]){
 const e=add(g,'div');add(e,'small',title);add(e,'b',r[k].status);
 for(const c of r[k].candidates)add(e,'span',(c.version?'v'+c.version+' → ':'')+c.value+'  ').style.display='block'}
 const d=add(a,'details');add(d,'summary','Inspect source paths');
 for(const path of r.paths.paths){let e=add(d,'a',path.slice(0,-1).join(' → ')+' · 3GPP archive (ZIP)');e.href=path.at(-1)}
 }document.querySelector('#count').textContent=n+' of '+data.length}
mode.onchange=box.oninput=draw;draw()
</script></html>"""

if __name__=='__main__':
    build(BASE/'results')
