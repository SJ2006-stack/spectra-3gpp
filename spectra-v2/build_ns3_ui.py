"""Build the standalone ns-3 comparison from the audit and pinned source inputs."""
import argparse
import csv
import io
import itertools
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT.parent / "evidence" / "ns3-official"


def read_rows(spec_zip, proposed_source):
    sys.path.insert(0, str(EVIDENCE))
    import check_mr as audit

    verify = audit.v
    archive = verify.load(spec_zip, "spec_zip")
    with zipfile.ZipFile(io.BytesIO(archive)) as spec:
        doc = spec.read(verify.PINS["spec_doc"][0])
    patch = proposed_source.read_bytes()
    if verify.sha(doc) != verify.PINS["spec_doc"][1] or verify.sha(patch) != audit.digest:
        raise ValueError("Pinned source hash mismatch")
    source = patch.decode()
    word = verify.word_text(doc)
    tables = {table: verify.parse_table(word, table) for table in verify.TABLES}
    report = json.loads((EVIDENCE / "mr3096.json").read_text())
    if report["commit"] != audit.head or audit.compare(source, tables, True) != report["proposed"]:
        raise ValueError("Proposed source does not reproduce the recorded audit")

    with (EVIDENCE / "results.csv").open(newline="") as file:
        baseline = {
            (row["table"], row["kind"], int(row["elevation"]), row["param"]): row
            for row in csv.DictReader(file)
        }

    rows = []
    for table, (scenario, band) in verify.TABLES.items():
        band_source = source.replace(f"sqrtC_NTN_Urban_NLOS_{band}{{", "sqrtC_NTN_Urban_NLOS{")
        urban, suburban, lsp, _, _ = verify.ns3_parse(band_source)
        _, correlations, parameters = tables[table]
        name = "NTNUrbanNLOS" if scenario == "Urban NLOS" else "NTNSuburbanNLOS"
        counts = {revision: {"correlations": Counter(), "parameters": Counter()} for revision in ("baseline", "proposed")}
        for column, elevation in enumerate(verify.ELEV):
            matrix = verify.corr_of(urban[elevation] if scenario == "Urban NLOS" else suburban)
            cells = []
            for pair in itertools.combinations(range(len(verify.ORDER)), 2):
                labels = [verify.ORDER[index] for index in pair]
                cells.append(("corr", "-".join(labels), matrix[pair], correlations[frozenset(labels)][column]))
            for index, label in enumerate(verify.LSP_KEYS):
                reference = parameters[label][column]
                if re.fullmatch(r"-?\d+(\.\d+)?", reference):
                    cells.append((f"lsp(ns3 {band})", label, lsp[name, band][elevation][index], reference))
            for kind, label, value, reference in cells:
                previous = baseline[table, kind, elevation, label]
                if reference != previous["spec"]:
                    raise ValueError(f"Reference differs for {table}, {elevation}°, {label}")
                status, _ = verify.cmp(value, reference)
                category = "correlations" if kind == "corr" else "parameters"
                counts["baseline"][category][previous["status"]] += 1
                counts["proposed"][category][status] += 1
                rows.append([table, scenario, band, elevation, category, label, previous["ns3"],
                             f"{value:.6f}".rstrip("0").rstrip(".") if value else "0", reference,
                             previous["status"], status])
        if any(counts[revision] != report[revision][table] for revision in counts):
            raise ValueError(f"Per-cell results do not reproduce the recorded audit for {table}")
    # Correlation pairs are symmetric. Match named axes, never row offsets.
    def key(table, angle, pair):
        return table, int(angle), tuple(sorted(pair))
    cells = {key(r[0], r[3], r[5].split("-")): r for r in rows if r[4] == "correlations"}
    with (EVIDENCE.parent / "38811" / "changes.csv").open(newline="") as file:
        for change in csv.DictReader(file):
            pair = change["row_path"].split(" > ")[-1].split(" vs ")
            angle = change["col_path"].split(" > ")[-1].rstrip("°")
            cell = cells[key(change["table"].removeprefix("Table "), angle, pair)]
            if (len(cell) != 11 or change["verified"] != "true" or not change["cr"].startswith("0008 ")
                    or float(change["new"]) != float(cell[8]) or change["from_version"] != "15.3.0"
                    or change["to_version"] != "15.4.0" or cell[10] != "match"):
                raise ValueError("Invalid correction or duplicate coordinate")
            old = change["old"]
            old_match = verify.cmp(float(cell[6]), old)[0] == "match"
            ka = cells[key("6.7.2-4b", angle, pair)]
            if ka[9] != "match" or ka[6] != cell[6]:
                raise ValueError("Baseline does not reproduce the corresponding Ka-band value")
            cell.extend([old, "Already matches" if cell[9] == "match" else
                         "Matches older spec" if old_match else "Matches neither", ka[8]])
    if sum(len(r) == 14 for r in rows) != 77:
        raise ValueError("Incomplete CR0008 evidence")
    return rows


HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SPECTRA · ns-3 audit</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f4f7fa;color:#162943;font:15px/1.55 system-ui,sans-serif}
header{background:#101f36;color:white;padding:40px 0 54px}
.wrap{width:min(1100px,calc(100% - 36px));margin:auto}
a{color:#056960;text-underline-offset:4px}
header a{color:#91e3d4}
h1{font-size:clamp(32px,5vw,52px);line-height:1.05;letter-spacing:-.045em;margin:18px 0 12px}
header p{color:#ced9e5;margin:0;max-width:68ch}
.summary{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:-24px auto 22px}
.metric,.panel{background:white;border:1px solid #d8e2eb;border-radius:12px}
.metric{padding:14px 18px}
.metric strong{display:block;font-size:30px;line-height:1.2;font-variant-numeric:tabular-nums}
.metric:nth-child(1) strong{color:#a63830}.metric:nth-child(2) strong{color:#056960}
.panel{padding:18px}
.revisions{display:flex;flex-wrap:wrap;gap:7px;border:0;padding:0;margin:0 0 17px}
.revisions legend{font-weight:650;padding:0;margin-bottom:6px}
.revisions label{cursor:pointer;padding:7px 12px;border:1px solid #aabaca;border-radius:6px}
.revisions label:has(:checked){background:#e2f5f0;border-color:#087467;color:#075a50;font-weight:650}
input{accent-color:#087467}
.filters{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:10px}
.filters label{display:grid;gap:4px;font-weight:650}
select{width:100%;min-height:39px;border:1px solid #aabaca;border-radius:6px;background:white;color:inherit;font:inherit;font-weight:400;padding:4px 7px}
.toolbar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin:14px 0}
#count{margin:0;color:#42576e}
.table-wrap{overflow:auto;max-height:62vh;border:1px solid #d8e2eb;border-radius:8px}
table{width:100%;border-collapse:separate;border-spacing:0;text-align:left;font-variant-numeric:tabular-nums}
th,td{padding:8px 10px;border-bottom:1px solid #e5edf3;white-space:nowrap}
thead th{position:sticky;top:0;background:#edf2f7;z-index:1}
tbody tr:last-child td{border-bottom:0}.bad td{background:#fff1ee}
.status{font-weight:650;color:#056960}.bad .status{color:#9d332b}.na .status{color:#526577}
footer{padding:14px 0 32px;color:#42576e}
footer p{max-width:90ch}
:focus-visible{outline:2px solid #05786b;outline-offset:3px}
@media(max-width:560px){.summary{gap:5px}.metric{padding:10px 7px;font-size:12px}.metric strong{font-size:23px}.panel{padding:10px}}
</style>
</head>
<body>
<header><div class="wrap">
<a href="./index.html#analysis">← SPECTRA</a> · <a href="./impact.html">Trace one cell</a> · <a href="#impact">Export CR0008 checks</a> · <a href="./report.html">Audit report</a>
<h1>ns-3 before and after</h1>
<p>Compare the baseline with upstream merge request !3096 against the Urban and Suburban NLOS tables in 3GPP TR 38.811 v15.4.0.</p>
</div></header>
<main class="wrap">
<div class="summary">
<div class="metric"><strong id="baseline-total">330</strong>Baseline mismatches</div>
<div class="metric"><strong id="proposed-total">0</strong>Proposed mismatches</div>
<div class="metric"><strong id="comparable-total">1,260</strong>Comparable cells</div>
</div>
<section class="panel" aria-label="Cell comparison">
<fieldset class="revisions"><legend>ns-3 revision</legend>
<label><input type="radio" name="revision" value="baseline" checked> Baseline <code>49012d33</code></label>
<label><input type="radio" name="revision" value="proposed"> Proposed <code>77814d15</code></label>
</fieldset>
<div class="filters">
<label>Scenario<select id="scenario"></select></label>
<label>Band<select id="band"></select></label>
<label>Elevation<select id="elevation"></select></label>
<label>Category<select id="category"></select></label>
<label>Parameter<select id="parameter"></select></label>
</div>
<div class="toolbar">
<label><input type="checkbox" id="affected" checked> Baseline mismatches only</label>
<p id="count" aria-live="polite"></p>
</div>
<div class="table-wrap" tabindex="0" role="region" aria-label="Audit cell results">
<table>
<thead><tr><th scope="col">3GPP table</th><th scope="col">Band</th><th scope="col">Elevation</th><th scope="col">Parameter</th><th scope="col" id="revision-column">Baseline ns-3</th><th scope="col">3GPP value</th><th scope="col">Status</th></tr></thead>
<tbody id="rows"></tbody>
</table>
</div>
</section>
<section id="impact" class="panel" style="margin-top:20px">
<strong>RELEASE IMPACT &nbsp; / &nbsp; TR 38.811 · Table 6.7.2-4a</strong>
<h2>Wrong edition or wrong band?</h2>
<p><a href="https://www.3gpp.org/ftp/TSG_RAN/TSG_RAN/TSGR_89e/Docs/RP-201957.zip">CR0008</a> changed 77 Urban NLOS S-band correlations between <a href="https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f30.zip">v15.3.0</a> and v15.4.0. Follow each changed coordinate through both ns-3 revisions.</p>
<p id="diagnosis"></p>
<div class="toolbar"><label>Baseline classification<select id="impact-filter"><option value="">All changes</option><option>Matches neither</option><option>Matches older spec</option><option>Already matches</option></select></label>
<button type="button" id="export" style="background:#056960;color:white;padding:12px;border:none;border-radius:6px;cursor:pointer">Export selected checks · CSV</button></div>
<div class="table-wrap" tabindex="0"><table><thead><tr id="impact-head"></tr></thead><tbody id="impact-body"></tbody></table></div>
<p>All proposed values match v15.4.0 at the printed precision. A match with an older value cannot establish which edition the developer used. These checks cover source inputs only.</p>
</section>
<footer>
<p>Static source comparison across Tables 6.7.2-4a, 4b, 6a and 6b. Correlations are reconstructed from the source matrices. Match status uses half-up rounding to the reference precision, with at least two decimal places. Correlation cells marked N/A are excluded from the comparable-cell count.</p>
<p><a href="https://gitlab.com/nsnam/ns-3-dev/-/merge_requests/3096">Upstream merge request !3096</a> · <a href="https://github.com/nsnam/ns-3-dev-git/blob/49012d33cb62eb546bcd5eecbf0746dbd3ef187c/src/spectrum/model/three-gpp-channel-model.cc">Baseline source</a> · <a href="https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f40.zip">Official 3GPP archive</a></p>
</footer>
</main>
<script id="audit-data" type="application/json">__AUDIT_DATA__</script>
<script>
const rows = JSON.parse(document.getElementById('audit-data').textContent);
const get = id => document.getElementById(id);
const filters = [['scenario',1],['band',2],['elevation',3],['category',4],['parameter',5]];
function label(id, value) {
  if (id === 'elevation') return value + '°';
  if (value === 'parameters') return 'LSP and cluster parameters';
  if (value === 'correlations') return 'Correlations';
  return value;
}
function populate(id, values) {
  const select = get(id);
  const selected = select.value;
  select.replaceChildren(new Option('All', ''));
  for (const value of values) select.add(new Option(label(id, value), value));
  if (values.map(String).includes(selected)) select.value = selected;
}
for (const [id, index] of filters.slice(0, -1)) {
  populate(id, [...new Set(rows.map(row => row[index]))]);
}
for (const [id, index] of [['baseline-total', 9], ['proposed-total', 10]]) {
  get(id).textContent = rows.filter(row => row[index] === 'MISMATCH').length.toLocaleString('en');
}
get('comparable-total').textContent = rows.filter(row => row[9] !== 'na').length.toLocaleString('en');
function render() {
  const proposed = document.querySelector('input[name="revision"]:checked').value === 'proposed';
  const statusColumn = proposed ? 10 : 9;
  const valueColumn = proposed ? 7 : 6;
  const matching = rows.filter(row => (!get('affected').checked || row[9] === 'MISMATCH') &&
    filters.slice(0, -1).every(([id, index]) => !get(id).value || get(id).value === String(row[index])));
  populate('parameter', [...new Set(matching.map(row => row[5]))].sort());
  const visible = matching.filter(row => !get('parameter').value || get('parameter').value === row[5]);
  const mismatches = visible.filter(row => row[statusColumn] === 'MISMATCH').length;
  get('revision-column').textContent = proposed ? 'Proposed ns-3' : 'Baseline ns-3';
  get('count').textContent = visible.length.toLocaleString('en') +
    (visible.length === 1 ? ' row · ' : ' rows · ') +
    mismatches.toLocaleString('en') + (mismatches === 1 ? ' mismatch' : ' mismatches');
  const rendered = document.createDocumentFragment();
  for (const row of visible) {
    const tr = document.createElement('tr');
    const status = row[statusColumn];
    tr.className = status === 'MISMATCH' ? 'bad' : status;
    const statusLabel = {MISMATCH:'Mismatch', match:'Match', na:'N/A'}[status];
    for (const value of [row[0], row[2], row[3] + '°', row[5], row[valueColumn], row[8], statusLabel]) {
      tr.insertCell().textContent = value;
    }
    tr.lastElementChild.className = 'status';
    rendered.append(tr);
  }
  get('rows').replaceChildren(rendered);
}
document.querySelectorAll('input, select').forEach(control => control.addEventListener('change', render));
render();
const changes = rows.filter(r=>r.length===14);
const headings = ['Elevation (deg)','Pair','S v15.3.0','S v15.4.0','Baseline','Ka v15.4.0','Proposed','Baseline classification'];
const total = name => changes.filter(r=>r[12]===name).length;
get('diagnosis').textContent = total('Already matches')+' baseline values already match the correction. '+total('Matches older spec')+' match the older value. '+total('Matches neither')+' match neither S-band edition. Every one of those values matches the Ka-band column in Table 6.7.2-4b. Check the band selection first.';
for(const title of headings) {
  const th=document.createElement('th'); th.textContent=title; get('impact-head').append(th);
}
function selectedChanges(){
  return changes.filter(r=>!get('impact-filter').value || get('impact-filter').value===r[12])
    .map(r=>[r[3],r[5],r[11],r[8],r[6],r[13],r[7],r[12]]);
}
function showChanges(){
  const body=get('impact-body'); body.replaceChildren();
  for(const values of selectedChanges()){
    const tr=body.insertRow();
    for(const value of values) tr.insertCell().textContent=value;
  }
}
get('impact-filter').onchange=showChanges;
get('export').onclick=()=>{
  const csv=[headings,...selectedChanges()].map(row=>row.join(',')).join('\\r\\n');
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));
  link.download='TR38811-CR0008-4a-ns3-49012d33-77814d15.csv'; link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
showChanges();
if(location.hash==='#impact') get('impact').scrollIntoView();
</script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec_zip", type=Path)
    parser.add_argument("proposed_source", type=Path)
    args = parser.parse_args()
    rows = read_rows(args.spec_zip, args.proposed_source)
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (ROOT / "web" / "public" / "ns3.html").write_text(HTML.replace("__AUDIT_DATA__", data), encoding="utf-8")


if __name__ == "__main__":
    main()
