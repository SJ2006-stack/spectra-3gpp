"""Regenerate the offline CR0008 evidence graph from the recorded source audit."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "web" / "public"


def coordinate(table, elevation, pair):
    return table.removeprefix("Table "), int(elevation.rstrip("°")), tuple(sorted(pair))


def read_changes():
    audit_html = (PUBLIC / "ns3.html").read_text(encoding="utf-8")
    audit = json.loads(re.search(
        r'<script id="audit-data" type="application/json">(.*?)</script>',
        audit_html, re.S,
    )[1])
    audit_cells = {
        coordinate(row[0], str(row[3]), row[5].split("-")): row
        for row in audit if len(row) == 14
    }
    with (ROOT.parent / "evidence" / "38811" / "changes.csv").open(newline="", encoding="utf-8") as file:
        changes = list(csv.DictReader(file))
    result = []
    for change in changes:
        key = coordinate(
            change["table"], change["col_path"].split(" > ")[-1],
            change["row_path"].split(" > ")[-1].split(" vs "),
        )
        row = audit_cells.pop(key)
        if (
            (change["from_version"], change["to_version"]) != ("15.3.0", "15.4.0")
            or change["verified"] != "true" or not change["cr"].startswith("0008 ")
            or float(change["old"]) != float(row[11]) or float(change["new"]) != float(row[8])
        ):
            raise ValueError(f"Invalid recorded change at {key}")
        result.append(dict(
            pair=row[5], angle=row[3], older=change["old"], corrected=change["new"],
            baseline=row[6], ka=row[13], proposed=row[7], classification=row[12],
            sources=change["source_urls"].split(" | "), pages=change["pages"].split(" | "),
            cr=change["cr"].split()[-1],
        ))
    if audit_cells or len(result) != 77 or sum(r["classification"] == "Matches neither" for r in result) != 52:
        raise ValueError("Unexpected CR0008 coverage")
    return sorted(result, key=lambda row: (row["pair"], row["angle"]))


HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SPECTRA · CR0008 evidence graph</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f4f7fa;color:#162943;font:15px/1.55 system-ui,sans-serif}
.wrap{width:min(1140px,calc(100% - 36px));margin:auto}
header{background:#101f36;color:white;padding:30px 0 49px}
nav{display:flex;flex-wrap:wrap;gap:12px 25px}
a{color:#056960;text-underline-offset:4px}
header a{color:#a8ecdf}
h1{font-size:clamp(33px,6vw,59px);line-height:1.04;letter-spacing:-.045em;margin:20px 0 12px}
header p{color:#d6e3ef;margin:0;max-width:68ch}
main{margin-top:-22px!important;padding-bottom:36px}
.panel{background:white;border:1px solid #d8e2eb;border-radius:14px;padding:clamp(14px,3vw,27px)}
.controls{display:flex;align-items:end;flex-wrap:wrap;gap:14px 28px}
label{display:grid;gap:5px;font-weight:650}
select{padding:10px 14px;border:1px solid #8b9fb4;border-radius:7px;background:#fff;color:inherit;font:inherit}
#count{color:#42566a;margin:0 0 10px}
h2{font-size:22px;line-height:1.2;margin:0 0 8px;letter-spacing:-.025em}
#graphHeading{margin:26px 0 5px}
#context{margin:0 0 14px;color:#42566a}
.path{list-style:none;display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:19px;padding:0;margin:0}
.path li{position:relative;min-width:0}
.path li+li::before{content:"";position:absolute;left:-19px;top:50%;width:19px;border-top:2px solid #749a9b}
.path li+li::after{content:"";position:absolute;left:-7px;top:calc(50% - 3px);width:5px;height:5px;border-top:2px solid #749a9b;border-right:2px solid #749a9b;transform:rotate(45deg)}
.node{position:relative;text-align:left;color:inherit;width:100%;min-height:94px;height:100%;padding:12px;border:1px solid #adbfce;border-radius:9px;background:#f6f9fb;cursor:pointer;font:inherit}
.node span{display:block;color:#385369;font-size:.85rem}
.node strong{display:block;margin-top:4px;font-size:clamp(.94rem,1.65vw,1.17rem);font-variant-numeric:tabular-nums}
.node:hover{border-color:#08786e;background:#ecf8f5}
.node[aria-pressed=true]{border-color:#08786e;background:#e4f5f1;box-shadow:inset 0 -3px #08786e}
:focus-visible{outline:3px solid #2879ba;outline-offset:3px}
.detail{margin-top:18px;padding:18px;border-left:4px solid #08786e;background:#f2f7fa;border-radius:4px 9px 9px 4px}
.detail p{margin:0 0 8px}
.links{display:flex;flex-wrap:wrap;gap:6px 20px}
footer{color:#42566a;font-size:.92rem;margin-top:16px}
footer p{margin:5px 0}
@media(max-width:760px){
.path{grid-template-columns:1fr;gap:14px}
.path li+li::before{left:26px;top:-14px;width:0;height:14px;border-top:0;border-left:2px solid #749a9b}
.path li+li::after{left:23.5px;top:-8px;transform:rotate(135deg)}
.node{min-height:55px;display:flex;gap:12px;align-items:center;justify-content:space-between;text-align:left}
.node strong{margin:0;text-align:right}
}
#modes button{border:1px solid #95aab9;color:#163551;background:white;padding:10px 14px;cursor:pointer;font:inherit;border-radius:7px}
#modes button[aria-pressed=true]{background:#075e57;color:white}
#positions{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;margin:0 0 20px}
#positions span{padding:14px 0;text-align:center;background:#ddeae9;border-radius:4px}
#positions span:nth-child(n+4){background:#e3e6ea}
#positions span:nth-child(3){border-right:3px solid #0b7769}
#positions span.hit{color:white;background:#07665c}
#positions span.miss{color:white;background:#994629}
</style>
</head>
<body>
<header>
<div class="wrap">
<nav aria-label="Related SPECTRA pages"><a href="./index.html#analysis">← SPECTRA analysis</a><a href="./ns3.html#impact">ns-3 audit table</a><a href="#cutoff">Test the graph cutoff</a><a href="#retrieval">19 HydraDB paths</a><a href="./walkthrough.mp4">Watch 60 seconds</a></nav>
<h1>Wrong edition or wrong band?</h1>
<p>52 of 77 baseline values matched neither S-band edition. All 52 matched Ka-band. Select a step to inspect its source.</p>
</div>
</header>
<main class="wrap">
<section class="panel" aria-labelledby="graphHeading">
<div class="controls">
<label>Baseline classification
<select id="filter">
<option value="">All changes</option>
<option>Matches neither</option>
<option>Matches older spec</option>
<option>Already matches</option>
</select>
</label>
<label>Correlation and elevation<select id="coordinate"></select></label>
<p id="count" role="status"></p>
</div>
<h2 id="graphHeading">Evidence path</h2>
<p id="context"></p>
<p>Examples &nbsp; <a href="#DS-ZSD-10">10° DS–ZSD</a> · <a href="#ASD-ZSD-50">50° ASD–ZSD</a></p>
<ol class="path" aria-label="Evidence path steps">
<li><button class="node" type="button" aria-controls="detail" aria-pressed="false"><span>Change request</span><strong></strong></button></li>
<li><button class="node" type="button" aria-controls="detail" aria-pressed="false"><span>S-band revisions</span><strong></strong></button></li>
<li><button class="node" type="button" aria-controls="detail" aria-pressed="false"><span>ns-3 baseline</span><strong></strong></button></li>
<li><button class="node" type="button" aria-controls="detail" aria-pressed="false"><span>Ka-band comparison</span><strong></strong></button></li>
<li><button class="node" type="button" aria-controls="detail" aria-pressed="false"><span>Proposed fix</span><strong></strong></button></li>
</ol>
<div class="detail" id="detail" role="region" aria-labelledby="detail-title" aria-live="polite">
<h2 id="detail-title"></h2><p id="detail-copy"></p><div class="links" id="sources"></div>
</div>
<noscript><p>Enable JavaScript to explore the evidence graph.</p></noscript>
</section>
<footer>
<p>Recorded static joins by table, correlation pair and elevation. These source checks do not establish which edition the developer used or validate runtime behavior.</p>
<p>Across the 77 corrections, 52 baseline values match neither S-band edition and match the corresponding Ka-band cells at the audit precision. All 77 proposed values match the corrected S-band references at the audit precision.</p>
</footer>
<section id="cutoff" class="panel" style="margin-bottom:24px">
<h2>Can one table reference change the answer?</h2>
<p>Telco-DPR · Recorded V2 rankings. The reader sees only the first three passages. Switch methods to see where the mapped source landed.</p>
<label>All six cases where neighbor scoring changed top-three coverage
<select id="case-choice" style="min-width:0;width:100%"></select></label>
<p id="case-question"></p>
<div id="modes" style="display:flex;flex-wrap:wrap;gap:8px">
<button type="button" data-method="control">Structured control</button>
<button type="button" data-method="direct">Direct cell access</button>
<button type="button" data-method="no_ref">No table references</button>
<button type="button" data-method="full">Full graph</button>
</div>
<div class="detail" aria-live="polite">
<div id="positions" aria-hidden="true"></div>
<h2 id="visibility"></h2>
<p id="case-answer"></p>
<a id="case-link">See the original answers and citations</a>
</div>
<p>Against direct cell access, the full graph gained five top-three hits and lost one across 523 questions (p = 0.219). Only one of those five gains produced an exact answer with the mapped citation. The two middle settings were tested for retrieval only.</p>
<a href="https://github.com/SJ2006-stack/spectra-3gpp/blob/main/podium-review/JUDGE-NOTES.md">Inspect the six cases and the full breakdown</a>
</section>
<script id="cuts-data" type="application/json">__CUTS__</script>
<section id="retrieval" class="panel">
<h2>What did the graph retrieve?</h2>
<p>Separate from the simulator audit, these recorded HydraDB paths show all 19 questions where the graph brought the mapped passage into the first three results. It lost no top-three hits against the structured control on 523 Telco-DPR questions. Giving the control direct cell access reduced the net gain to four hits.</p>
<p>Among those 19, the graph pipeline got nine exact answers versus one for the control. All nine cited the mapped source. These questions were selected by the retrieval outcome. Across the 194 other labeled questions with changed context, verified answers fell from 73 to 64. Across all 519 labeled questions, the total was 172 versus 171.</p>
<label>Choose a retrieval win<select style="width:100%;min-width:0" id="win"></select></label>
<div class="detail" style="overflow-wrap:anywhere" aria-live="polite">
<h2 id="ranks"></h2><p id="question"></p><p id="route"></p>
<a id="compare">Compare both readers and all four methods</a>
</div>
<p>17 passages were already ranked fourth or fifth. Two were outside the first five. Route values explain retrieval and can differ from the answer. V2 exact accuracy was 35.65% for the graph pipeline, 35.45% for the structured control and 19.85% for vector RAG.</p>
<a href="https://github.com/SJ2006-stack/spectra-3gpp/blob/main/spectra-v2/frozen/replayed-wins.json">Inspect the replay records</a> · <a href="./pilot.html">Pilot and pricing</a>
</section>
<script id="wins-data" type="application/json">__WINS__</script>
</main>
<script id="impact-data" type="application/json">__DATA__</script>
<script>
const byId = id => document.getElementById(id);
const rows = JSON.parse(byId('impact-data').textContent);
const nodes = Array.from(document.querySelectorAll('.node'));
const filter = byId('filter');
const coordinate = byId('coordinate');
const baselineSource = 'https://github.com/nsnam/ns-3-dev-git/blob/49012d33cb62eb546bcd5eecbf0746dbd3ef187c/src/spectrum/model/three-gpp-channel-model.cc';
const mergeRequest = 'https://gitlab.com/nsnam/ns-3-dev/-/merge_requests/3096';
let selected = rows.findIndex(row => row.pair === 'DS-ZSD' && row.angle === 10);
function fromHash(){
  const index=rows.findIndex(row=>'#'+row.pair+'-'+row.angle===location.hash);
  if(index>=0){ selected=index; filter.value=''; }
}
fromHash();
let active = 1;

function draw() {
  const row = rows[selected];
  const label = row.pair.replace('-', '–') + ' at ' + row.angle + '°';
  const steps = [
    ['CR0008', 'Change request CR0008', 'RP-201957 records the change request linked to the Urban NLOS S-band table corrections.',
      [['3GPP RP-201957 archive', row.cr]]],
    [row.older + ' → ' + row.corrected, 'S-band correction', label + ' changes from ' + row.older + ' in v15.3.0 to ' + row.corrected + ' in v15.4.0 (Table 6.7.2-4a).',
      [['v15.3.0 archive · p. ' + row.pages[0], row.sources[0]], ['v15.4.0 archive · p. ' + row.pages[1], row.sources[1]]]],
    [row.baseline, 'ns-3 baseline', 'The audit reconstructs ' + row.baseline + ' from the baseline source at commit 49012d33. Baseline classification: ' + row.classification.toLowerCase() + '.',
      [['Pinned baseline source', baselineSource], ['Recorded ns-3 audit', './ns3.html#impact']]],
    [row.ka, 'Ka-band comparison', 'The corresponding v15.4.0 Ka-band cell is ' + row.ka + ' (Table 6.7.2-4b). The baseline matches that cell at the audit precision.',
      [['v15.4.0 archive · Table 6.7.2-4b', row.sources[1]], ['Recorded ns-3 audit', './ns3.html#impact']]],
    [row.proposed, 'Proposed fix', 'The proposed source at commit 77814d15 reconstructs ' + row.proposed + ', matching the corrected S-band reference ' + row.corrected + ' at the audit precision.',
      [['Upstream merge request !3096', mergeRequest], ['Recorded ns-3 audit', './ns3.html#impact']]],
  ];
  byId('context').textContent = label + ' · Urban NLOS · Table 6.7.2-4a';
  nodes.forEach((node, index) => {
    node.querySelector('strong').textContent = steps[index][0];
    node.setAttribute('aria-pressed', String(index === active));
  });
  const [, title, copy, links] = steps[active];
  byId('detail-title').textContent = title;
  byId('detail-copy').textContent = copy;
  byId('sources').replaceChildren(...links.map(([label, href]) => {
    const link = document.createElement('a');
    link.textContent = label;
    link.href = href;
    return link;
  }));
}

function updateFilter() {
  const options = rows.flatMap((row, index) => {
    if (filter.value && row.classification !== filter.value) return [];
    const label = row.pair.replace('-', '–') + ' · ' + row.angle + '°';
    return [new Option(label, index, false, index === selected)];
  });
  coordinate.replaceChildren(...options);
  selected = Number(coordinate.value);
  byId('count').textContent = options.length + ' of ' + rows.length + ' changes';
  draw();
}

window.addEventListener('hashchange',()=>{fromHash(); updateFilter();});
filter.addEventListener('change', updateFilter);
coordinate.addEventListener('change', () => {
  selected = Number(coordinate.value);
  draw();
});
nodes.forEach((node, index) => node.addEventListener('click', () => {
  active = index;
  draw();
}));
updateFilter();
const wins = JSON.parse(byId('wins-data').textContent);
const win = byId('win');
wins.forEach((w,i)=>win.add(new Option((i+1)+' · '+w.question,i)));
function showWin(){
  const w=wins[Number(win.value)];
  const rank=w.original_control.indexOf(w.target)+1;
  byId('ranks').textContent='Graph-off '+(rank?'#'+rank:'outside top five')+' → Graph #'+(w.original_graph.indexOf(w.target)+1);
  byId('question').textContent=w.question;
  byId('route').textContent=w.route.join(' → ');
  byId('compare').href='./compare.html#'+w.id;
}
win.selectedIndex=wins.findIndex(w=>!w.original_control.includes(w.target));
win.onchange=showWin;
showWin();
const cuts=JSON.parse(byId('cuts-data').textContent);
const chooser=byId('case-choice');
cuts.forEach((x,i)=>chooser.add(new Option((i+1)+' · '+x.question,i)));
let method='control';
function drawCut(){
  const item=cuts[Number(chooser.value)];
  const rank=item.rank[method];
  const seen=rank!==null && rank<=3;
  byId('case-question').textContent=item.question;
  document.querySelectorAll('[data-method]').forEach(b=>b.setAttribute('aria-pressed',String(method===b.dataset.method)));
  byId('positions').replaceChildren(...[1,2,3,4,5].map(i=>{
    const el=document.createElement('span');
    el.textContent='#'+i;
    if(i===rank) el.className=seen?'hit':'miss';
    return el;
  }));
  byId('visibility').textContent=(rank?'Rank '+rank:'Outside top five')+' · '+(seen?'Source in reader context':'Source outside reader context');
  byId('case-answer').textContent=['full','control'].includes(method)
    ? 'Recorded response · '+(method==='full'?item.graph_answer:item.control_answer)+' · '+((method==='full'?item.verified:item.control_verified)?'Exact answer and mapped citation':'Did not pass both checks')
    : 'Retrieval only. No answer was generated for this setting.';
  byId('case-link').href='./compare.html#'+item.id;
}
document.querySelectorAll('[data-method]').forEach(b=>b.onclick=()=>{method=b.dataset.method;drawCut()});
chooser.onchange=drawCut;
drawCut();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    wins = json.loads((ROOT / "frozen/replayed-wins.json").read_text())
    if (len(wins) != 19 or sum(w["target"] not in w["original_control"] for w in wins) != 2
            or any(w["route"][-1] != w["target"] or w["target"] not in w["original_graph"][:3]
                   or w["target"] in w["original_control"][:3] or w["replay_graph"] != w["original_graph"]
                   for w in wins)):
        raise ValueError("Unexpected retrieval replay")
    cuts = json.loads((ROOT.parent / "podium-review/neighbor_cases.json").read_text())
    if len(cuts)!=6 or sum(c["rank"]["full"] <= 3 for c in cuts)!=5:
        raise ValueError("Unexpected cutoff cases")
    HTML = HTML.replace("__CUTS__", json.dumps(cuts).replace("<", r"\u003c"))
    HTML = HTML.replace("__WINS__", json.dumps(wins).replace("<", r"\u003c"))
    data = json.dumps(read_changes(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (PUBLIC / "impact.html").write_text(HTML.replace("__DATA__", data), encoding="utf-8")
