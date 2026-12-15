"""Build the portable ns-3 audit report from the pinned evidence."""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT.parent / "evidence" / "ns3-official"
BASELINE = "49012d33cb62eb546bcd5eecbf0746dbd3ef187c"
SOURCE_PATH = "src/spectrum/model/three-gpp-channel-model.cc"
TABLES = {
    "6.7.2-4a": ("Urban NLOS", "S"),
    "6.7.2-4b": ("Urban NLOS", "Ka"),
    "6.7.2-6a": ("Suburban NLOS", "S"),
    "6.7.2-6b": ("Suburban NLOS", "Ka"),
}


def counts(table):
    return [table[kind].get("MISMATCH", 0) for kind in ("correlations", "parameters")]


def render():
    audit = json.loads((EVIDENCE / "mr3096.json").read_text())
    proposed = audit["commit"]
    baseline_total = sum(sum(counts(row)) for row in audit["baseline"].values())
    proposed_total = sum(sum(counts(row)) for row in audit["proposed"].values())
    compared = sum(
        group.get("match", 0) + group.get("MISMATCH", 0)
        for table in audit["proposed"].values()
        for group in table.values()
    )
    rows = []
    for table, (scenario, band) in TABLES.items():
        baseline = counts(audit["baseline"][table])
        patch = counts(audit["proposed"][table])
        values = "".join(f"<td>{value}</td>" for value in baseline + patch)
        rows.append(
            f'<tr><th scope="row">{table}</th><td>{scenario}</td><td>{band}</td>{values}</tr>'
        )
    raw = (
        "https://gitlab.com/api/v4/projects/14542635/repository/files/"
        "src%2Fspectrum%2Fmodel%2Fthree-gpp-channel-model.cc/raw?ref="
    )
    replacements = {
        "@BASELINE@": BASELINE,
        "@PROPOSED@": escape(proposed),
        "@BASE_TOTAL@": str(baseline_total),
        "@PATCH_TOTAL@": str(proposed_total),
        "@COMPARED@": f"{compared:,}",
        "@ROWS@": "\n".join(rows),
        "@BASE_URL@": f"https://github.com/nsnam/ns-3-dev-git/blob/{BASELINE}/{SOURCE_PATH}",
        "@PROPOSED_URL@": raw + escape(proposed),
        "@EVIDENCE@": json.dumps(audit, indent=2).replace("<", "\\u003c"),
    }
    result = PAGE
    for marker, value in replacements.items():
        result = result.replace(marker, value)
    return result


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SPECTRA | ns-3 NTN engineering audit</title>
<style>
:root{color-scheme:light;--navy:#0c2034;--ink:#182e40;--muted:#506576;--teal:#09675f;--pale:#e5f4f0;--line:#d2e1e5}
*{box-sizing:border-box}
body{margin:0;font:16px/1.55 system-ui,sans-serif;color:var(--ink);background:#f2f6f7}
a{color:var(--teal);text-underline-offset:.22em}
a:focus-visible,button:focus-visible{outline:3px solid #cb7d18;outline-offset:4px}
main,.bar-inner{max-width:960px;margin:auto}
.bar{background:white;border-bottom:1px solid var(--line)}
.bar-inner{padding:13px 24px;display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
.bar a{font-size:.9rem;font-weight:650}
nav,.actions{display:flex;flex-wrap:wrap;gap:16px;align-items:center}
button{font:inherit;font-size:.88rem;font-weight:700;border-radius:7px;border:1px solid var(--teal);padding:8px 12px;background:white;color:var(--teal);cursor:pointer}
button:first-child{background:var(--teal);color:white}
main{padding:26px 24px 46px}
header{background:var(--navy);color:white;border-radius:16px;padding:clamp(24px,5vw,48px)}
.kicker{font-weight:700;letter-spacing:.12em;text-transform:uppercase;font-size:.75rem;color:#8de5d5}
h1{font-size:clamp(2rem,5vw,3.65rem);line-height:1.03;letter-spacing:-.04em;margin:12px 0 16px}
header p{color:#cee2ec;max-width:63ch;margin:0}
.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:16px 0}
.metric{margin:0;padding:16px 20px;border:1px solid var(--line);border-radius:12px;background:white}
.metric:last-child{background:var(--pale)}
.metric dt{font-size:.84rem;color:var(--muted)}
.metric dd{margin:0;font-size:clamp(1.55rem,4vw,2.4rem);font-weight:750;line-height:1.15}
section{background:white;border:1px solid var(--line);border-radius:12px;padding:20px 24px;margin-top:14px}
h2{font-size:1.35rem;margin:0 0 8px;letter-spacing:-.02em}
h3{font-size:1.02rem;margin:0 0 4px}
p{margin:0 0 10px}p:last-child{margin-bottom:0}
.note{color:var(--muted);font-size:.88rem;margin-top:10px}
.table-wrap{overflow:auto}
table{border-collapse:collapse;width:100%;font-size:.9rem;font-variant-numeric:tabular-nums}
th,td{padding:8px;text-align:left;border-bottom:1px solid var(--line)}
thead th{background:var(--pale);vertical-align:bottom}
tbody td:nth-child(n+4){text-align:right;padding-right:14px}
.cases{display:grid;grid-template-columns:1fr 1fr;gap:16px}
article{border-left:3px solid #40a998;padding-left:12px}
ul{padding-left:20px;margin:8px 0}
li+li{margin-top:4px}
code{font-size:.9em;overflow-wrap:anywhere}
pre{white-space:pre-wrap;background:#f2f6f7;padding:8px 12px;border-radius:6px}
@media(max-width:540px){main{padding:16px 12px}.bar-inner{padding:12px}.cases{grid-template-columns:1fr}.metric{padding:11px 9px}section{padding:16px}.metric dt{font-size:.76rem}}
@page{margin:12mm}
@media print{
body{background:white;font-size:9pt;line-height:1.35}
.bar{display:none}main{max-width:none;padding:0}
header{padding:13px 16px;background:white;color:var(--navy);border:1px solid var(--line)}
header p,.kicker{color:var(--ink)}h1{font-size:23pt;margin:5px 0}
.metrics{margin:7px 0;gap:7px}.metric{padding:6px 10px}.metric dd{font-size:17pt}
section{margin-top:6px;padding:7px 10px}h2{font-size:11pt;margin-bottom:4px}h3{font-size:9pt}
section,.metrics,header,tr,article{break-inside:avoid}
p,ul,pre{margin-top:3px;margin-bottom:3px}.note{margin-top:4px}
table,.note,.metric dt{font-size:8pt}th,td{padding:3px 6px}
.table-wrap{overflow:visible}
}
</style>
</head>
<body>
<div class="bar"><div class="bar-inner">
<nav aria-label="SPECTRA tools"><a href="./index.html#analysis">SPECTRA analysis</a><a href="./ns3.html">Inspect ns-3 cells</a></nav>
<div class="actions"><button id="download" type="button">Download HTML</button><button id="print" type="button">Print / Save PDF</button></div>
</div></div>
<main>
<header>
<div class="kicker">SPECTRA engineering audit · 15 December 2026</div>
<h1>ns-3 NTN table conformance</h1>
<p>A static comparison of the ns-3 baseline and proposed upstream merge request !3096 against four NLOS tables in 3GPP TR 38.811 v15.4.0.</p>
</header>
<dl class="metrics">
<div class="metric"><dt>Comparable cells</dt><dd>@COMPARED@</dd></div>
<div class="metric"><dt>Baseline discrepancies</dt><dd>@BASE_TOTAL@</dd></div>
<div class="metric"><dt>Proposed discrepancies</dt><dd>@PATCH_TOTAL@</dd></div>
</dl>
<section>
<h2>Discrepancies by table</h2>
<div class="table-wrap"><table aria-label="Cell discrepancies by revision and table">
<thead><tr><th rowspan="2" scope="col">Table</th><th rowspan="2" scope="col">Scenario</th><th rowspan="2" scope="col">Band</th><th colspan="2" scope="colgroup">Baseline</th><th colspan="2" scope="colgroup">Proposed !3096</th></tr>
<tr><th scope="col">Correlations</th><th scope="col">Parameters</th><th scope="col">Correlations</th><th scope="col">Parameters</th></tr></thead>
<tbody>
@ROWS@
</tbody></table></div>
<p class="note">Each table contributes 135 correlations and 180 numeric large-scale parameters across nine elevations from 10° to 90°.</p>
</section>
<section>
<h2>What changed</h2>
<div class="cases">
<article><h3>Urban NLOS S band</h3><p>The baseline used Ka-band parameters for S band and shared the Ka-matching correlation matrices across both bands. That produced 119 parameter and 94 correlation discrepancies against Table 4a. At 90°, c<sub>ASA</sub> was 25.83 versus the specified 32.7. The proposed code selects the Urban correlation matrices by band and matches both tables.</p></article>
<article><h3>Suburban NLOS S band</h3><p>The baseline duplicated the Ka parameters in the S-band block, producing 117 discrepancies against Table 6a. At 80° and 90°, mean XPR was 15.6 versus the specified 11.7. The spec gives both bands the same correlation values. The proposed parameters match Table 6a.</p></article>
</div>
</section>
<section>
<h2>Method and scope</h2>
<p>The audit parsed the official Word file and read the C++ tables at the pinned revisions. It reconstructed correlations as <code>L·Lᵀ</code> and compared numeric cells using half-up rounding to the spec’s printed precision, with a minimum of two decimals. N/A correlations and the externally referenced σ<sub>SF</sub> row were excluded.</p>
<p>The evidence covers Urban and Suburban NLOS for S and Ka bands in this one spec edition. The audit used static source inspection. Runtime simulation impact, other scenarios and the remaining merge request changes are outside the audit scope. The ns-3 developers opened !3096 on 18 November 2026. SPECTRA independently verified these four tables.</p>
</section>
<section>
<h2>Pinned inputs and evidence</h2>
<ul>
<li>3GPP TR 38.811 v15.4.0, Word member <code>38811-f40.doc</code>. <a href="https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f40.zip">Official 3GPP archive</a></li>
<li>Reference commit <code>@BASELINE@</code>. <a href="@BASE_URL@">Baseline C++ source</a></li>
<li>Proposed commit <code>@PROPOSED@</code>. <a href="@PROPOSED_URL@">Proposed C++ source</a> · <a href="https://gitlab.com/nsnam/ns-3-dev/-/merge_requests/3096">Upstream merge request !3096</a></li>
</ul>
<p class="note">Recorded counts are embedded from <code>evidence/ns3-official/mr3096.json</code>. The verifier checks these SHA-256 digests.</p>
<ul class="note">
<li>3GPP ZIP <code>fff99141ab5f93fcfbca8321de8c4eb48b98347d01c5be53baf5c782308f37b3</code></li>
<li>Word member <code>88fa9b28cc982a93affc40ec207bf17cfc25a83113c64ac2e3681532880620d6</code></li>
<li>Baseline C++ <code>68e235f90c87feb62dca9b96a944f0fd18c35b6fa1a27514d8671a07112d4de6</code></li>
<li>Proposed C++ <code>f4098747957a3d14da3cea7edfdad4e8b70e02cdb88bbff1e2f2290402a423ed</code></li>
</ul>
<p class="note">From <code>evidence/ns3-official/</code>, with the three pinned inputs and the verifier dependencies described in <code>REPORT.md</code>, reproduce the recorded comparison with:</p>
<pre><code>python check_mr.py 38811-f40.zip three-gpp-channel-model.cc proposed.cc | diff -u mr3096.json -</code></pre>
</section>
</main>
<script type="application/json" id="audit-evidence">
@EVIDENCE@
</script>
<script>
document.getElementById("print").addEventListener("click", () => window.print());
document.getElementById("download").addEventListener("click", () => {
  const copy = document.documentElement.cloneNode(true);
  if (location.protocol === "https:" || location.protocol === "http:") {
    for (const link of copy.querySelectorAll('nav a[href^="./"]')) {
      link.href = new URL(link.getAttribute("href"), document.baseURI).href;
    }
  }
  const file = new Blob(["<!doctype html>\\n", copy.outerHTML], {type: "text/html;charset=utf-8"});
  const url = URL.createObjectURL(file);
  const link = document.createElement("a");
  link.href = url;
  link.download = "SPECTRA-ns3-engineering-audit.html";
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
</script>
</body>
</html>
"""


if __name__ == "__main__":
    (ROOT / "web" / "public" / "report.html").write_text(render(), encoding="utf-8")
