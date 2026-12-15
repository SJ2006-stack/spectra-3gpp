"""Build the standalone reader cost calculator from the frozen full runs."""

import json
from math import ceil, fsum
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ARMS = {"vector": "Vector", "hybrid": "Hybrid", "graph_off": "Graph-off", "graph": "Graph"}


def summarize():
    cited = json.loads((HERE / "docs/review-yield.json").read_text())["summary"]
    editions = []
    for version, root in (("v1", HERE.parent / "spectra"), ("v2", HERE)):
        results = root / "results"
        report = json.loads((results / "metrics.json").read_text())
        with (results / "answers.jsonl").open() as stream:
            records = [json.loads(line) for line in stream]
        expected_ids = {case["id"] for case in report["cases"]}
        if len(records) != 4 * 523 or len(expected_ids) != 523:
            raise ValueError(f"Expected a full 523-question run for {version}")
        if report["valid_gold"] != 519:
            raise ValueError(f"Expected 519 labeled questions for {version}")
        arms = []
        for key, label in ARMS.items():
            rows = [row for row in records if row["arm"] == key]
            if len(rows) != 523 or {row["id"] for row in rows} != expected_ids:
                raise ValueError(f"Incomplete or duplicate traces for {version} {key}")
            totals = cited[version][key]
            counts = totals["groups"]["all"]
            cost = fsum(row["usd"] for row in rows)
            if abs(cost - totals["estimated_cost"]) > 1e-9:
                raise ValueError(f"Cost mismatch for {version} {key}")
            if any(counts[field] / 519 != report["arms"][key][metric]
                   for field, metric in (("exact", "accuracy"), ("cited_exact", "verified_accuracy"))):
                raise ValueError(f"Accuracy mismatch for {version} {key}")
            timings = sorted(row["latency_ms"] for row in rows)
            arms.append(dict(name=label, cost=cost, exact=counts["exact"],
                             cited=counts["cited_exact"], p50=median(timings),
                             p95=timings[ceil(len(timings) * .95) - 1]))
        editions.append(dict(name=version.upper(), model=report["model"], arms=arms))
    return editions


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Reader cost and accuracy | SPECTRA</title>
<style>
:root{color-scheme:dark;--navy:#0c172a;--panel:#14233a;--line:#30435c;--text:#ecf3fa;--muted:#b4c4d7;--teal:#6ee7d0}
*{box-sizing:border-box}
body{margin:0;background:var(--navy);color:var(--text);font:16px/1.55 system-ui,sans-serif}
main{max-width:1220px;margin:auto;padding:28px clamp(16px,4vw,56px) 64px}
a{color:var(--teal);text-underline-offset:4px}
h1{font-size:clamp(2rem,5vw,3.75rem);line-height:1.06;letter-spacing:-.05em;margin:28px 0 10px}
h2{font-size:1.15rem;margin:0 0 8px}
p{margin:0;color:var(--muted)}
.controls{display:flex;flex-wrap:wrap;gap:20px;align-items:center;margin:27px 0;padding:18px;background:var(--panel);border:1px solid var(--line);border-radius:12px}
label{font-weight:700;display:block;margin-bottom:5px}
input{font:inherit;color:var(--text);background:var(--navy);padding:8px 10px;border:1px solid #647a96;border-radius:6px;width:160px}
input:focus-visible,a:focus-visible,.table-wrap:focus-visible{outline:2px solid var(--teal);outline-offset:3px}
section{margin-top:24px}
.table-wrap{overflow:auto;border:1px solid var(--line);border-radius:12px;background:var(--panel)}
table{border-collapse:collapse;width:100%;text-align:right;font-variant-numeric:tabular-nums}
th,td{padding:10px 12px;border-bottom:1px solid var(--line)}
thead th{vertical-align:bottom;color:var(--muted);font-size:.82rem}
tbody tr:last-child>*{border-bottom:0}
th:first-child{text-align:left;white-space:nowrap}
td{white-space:nowrap}
.graph{background:#163339}
small{font-size:.84rem;color:var(--muted)}
.model{font-weight:400;color:var(--muted);margin-left:6px}
.notes{max-width:78ch}
.notes p + p{margin-top:8px}
</style>
</head>
<body>
<main>
<a href="./index.html#analysis">← SPECTRA analysis</a>
<h1>Reader cost and accuracy</h1>
<p>Compare four retrieval methods with each of the two archived Gemini readers.</p>
<div class="controls">
<div><label for="volume">Question volume</label><input id="volume" type="number" min="1" max="1000000000" step="1" value="10000" aria-describedby="volume-help"></div>
<p id="volume-help">Enter 1 to 1 billion questions to project reader spend at the archived average.</p>
</div>
<div id="results"></div>
<noscript><p>Enable JavaScript to use the calculator.</p></noscript>
<section class="notes" aria-labelledby="assumptions">
<h2 id="assumptions">How estimates are calculated</h2>
<p>Spend uses archived token-based reader estimates in USD. Actual billed costs may differ. Each average includes all 523 questions, including abstentions and four questions without labels. Projected spend multiplies the average by your volume and assumes the same question mix and rates.</p>
<p>Accuracy uses the 519 labeled questions. An exact answer with a mapped citation matches the reference answer and cites the passage mapped to the question. Cost per cited exact divides total reader cost for all 523 questions by the number of these results. Archived p50 and p95 report end-to-end latency per question, including retrieval.</p>
<p>The estimate excludes infrastructure, indexing and human review labor. The runs provide no measurement of labor savings.</p>
</section>
</main>
<script id="archive" type="application/json"><!--ARCHIVE--></script>
<script>
const editions = JSON.parse(document.querySelector("#archive").textContent);
const volume = document.querySelector("#volume");
const results = document.querySelector("#results");
const usd = (value, digits) => new Intl.NumberFormat("en-US", {
  style: "currency", currency: "USD", minimumFractionDigits: digits, maximumFractionDigits: digits
}).format(value);
const rate = count => `${(count / 519 * 100).toFixed(1)}%`;
const seconds = ms => `${(ms / 1000).toFixed(2)} s`;

results.innerHTML = editions.map(({name, model, arms}) => `
<section aria-labelledby="${name}">
<h2 id="${name}">${name} <span class="model">${model}</span></h2>
<div class="table-wrap" tabindex="0" role="region" aria-labelledby="${name}">
<table aria-labelledby="${name}">
<thead><tr><th scope="col">Retrieval</th><th scope="col">Exact</th><th scope="col">Exact + mapped citation</th>
<th scope="col">Estimated cost / question</th><th scope="col">Estimated cost / cited exact</th>
<th scope="col">Latency p50 / p95</th><th scope="col">Projected reader spend</th></tr></thead>
<tbody>${arms.map(arm => `
<tr class="${arm.name === "Graph" ? "graph" : ""}"><th scope="row">${arm.name}</th>
<td>${rate(arm.exact)}<br><small>${arm.exact} / 519</small></td>
<td>${rate(arm.cited)}<br><small>${arm.cited} / 519</small></td>
<td>${usd(arm.cost / 523, 6)}</td><td>${usd(arm.cost / arm.cited, 6)}</td>
<td>${seconds(arm.p50)} / ${seconds(arm.p95)}</td><td data-cost="${arm.cost}"></td></tr>`).join("")}</tbody>
</table>
</div>
</section>`).join("");

function updateSpend() {
  const count = volume.valueAsNumber;
  const valid = volume.validity.valid && Number.isInteger(count);
  volume.setAttribute("aria-invalid", String(!valid));
  for (const cell of results.querySelectorAll("[data-cost]")) {
    cell.textContent = valid ? usd(Number(cell.dataset.cost) / 523 * count, count < 100 ? 4 : 2) : "—";
  }
}

volume.addEventListener("input", updateSpend);
updateSpend();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    output = HERE / "web/public/cost.html"
    encoded = json.dumps(summarize(), separators=(",", ":")).replace("<", "\\u003c")
    output.write_text(HTML.replace("<!--ARCHIVE-->", encoded), encoding="utf-8")
