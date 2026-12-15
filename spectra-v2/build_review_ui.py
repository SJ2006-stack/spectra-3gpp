"""Generate the standalone disagreement review dashboard from archived results."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Disagreement review · SPECTRA</title>
<style>
:root{color-scheme:light;--navy:#10263a;--teal:#076b65;--ink:#142e42;--muted:#4c6275;--line:#d6e1e9;--paper:#f1f6f8}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 system-ui,sans-serif}
.wrap{max-width:1200px;margin:auto;padding-inline:clamp(16px,4vw,48px)}header{background:var(--navy);color:white;padding:18px 0 45px}
nav,.toolbar,.case-head,.links{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
a{color:var(--teal);text-underline-offset:3px}header a{color:#b5eee6}.brand{font-weight:800;letter-spacing:.13em}
h1{font-size:clamp(2rem,5vw,3.4rem);letter-spacing:-.045em;margin:30px 0 4px}header p{max-width:780px;margin:0;color:#d9e8f0}
.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px;margin:-22px 0 24px}
.metric,.case,.controls{background:white;border:1px solid var(--line);border-radius:12px;padding:16px}
.metric strong{display:block;font-size:1.7rem;font-variant-numeric:tabular-nums}.metric span,small{color:var(--muted)}
.filters,.answers{display:grid;grid-template-columns:2fr 1fr 1fr;gap:12px}.answers{grid-template-columns:repeat(3,minmax(0,1fr));margin-block:12px}
label{display:grid;gap:4px;font-size:.875rem;font-weight:650}input,select,button{font:inherit;border:1px solid #9aafbd;border-radius:7px;padding:8px 10px;background:white;color:var(--ink);min-width:0}
button{background:var(--teal);color:white;border-color:var(--teal);cursor:pointer;font-weight:650}button:disabled{opacity:.5;cursor:default}
.toolbar{margin-top:12px}.case{margin:12px 0}.case h2{font-size:1.13rem;line-height:1.35;margin:10px 0}
.badge{font-size:.78rem;font-weight:700;border-radius:5px;background:#d8f2ed;color:#07524e;padding:3px 7px}.failed{background:#fff0d7;color:#744300}
.answer{background:var(--paper);border-radius:8px;padding:12px;overflow-wrap:anywhere}.answer h3{font-size:.8rem;margin:0;color:var(--muted)}.answer p{white-space:pre-wrap;margin:4px 0 8px}.answer small{font-size:.72rem}
.pages{justify-content:center;margin:20px 0 28px}.links{justify-content:flex-start}.note{font-size:.9rem;color:var(--muted)}[role=status]{min-height:1.5em}
@media(max-width:650px){.filters,.answers{grid-template-columns:1fr}.case-head label{width:100%}}
</style>
</head>
<body>
<header><div class="wrap">
<nav><a class="brand" href="./index.html#analysis">SPECTRA</a><a href="./compare.html">Compare versions</a></nav>
<h1>Disagreement review</h1>
<p>Review answered V2 Graph cases where V1 abstained or the answers or citations differ. The strict check requires an exact answer and a mapped citation. A failed check can reflect formatting or a benchmark label issue as well as an answer or citation error.</p>
</div></header>
<main class="wrap">
<section class="metrics" aria-label="Queue metrics" id="metrics"></section>
<section class="controls" aria-label="Filter review queue">
<div class="filters">
<label>Search queue<input id="search" type="search" placeholder="Question, answer, or source ID"></label>
<label>Strict check<select id="check"><option value="">All results</option><option value="0">Failed</option><option value="1">Passed</option></select></label>
<label>Review status<select id="status"><option value="">All statuses</option></select></label>
</div>
<div class="toolbar"><span id="count" role="status"></span><button id="download" type="button">Download review CSV</button></div>
<div id="storage-message" class="note" role="status">Review decisions are saved in this browser. The CSV includes the full queue.</div>
</section>
<section id="cases" aria-label="Review cases"></section>
<nav class="toolbar pages" aria-label="Queue pagination">
<button id="prev" type="button">Previous</button><span id="page"></span><button id="next" type="button">Next</button>
</nav>
</main>
<template id="case-template">
<article class="case">
<div class="case-head"><span class="badge"></span><label>Review decision<select></select></label></div>
<h2></h2>
<div class="answers"></div>
<div class="links"><a class="compare">Compare case</a><a class="explorer" href="./explorer.html">Inspect evidence</a></div>
</article>
</template>
<script id="payload" type="application/json">__PAYLOAD__</script>
<script>
"use strict";
const {rows, fields, stats} = JSON.parse(document.getElementById("payload").textContent);
const byId = id => document.getElementById(id);
const storageKey = "spectra-disagreement-review-v1";
const statuses = {
  pending: "Unreviewed",
  supported: "V2 answer and evidence supported",
  answer_error: "V2 answer error",
  citation_error: "V2 citation error",
  both_errors: "V2 answer and citation errors",
  benchmark_issue: "Benchmark issue",
  unclear: "Needs further review"
};
const search = byId("search");
const check = byId("check");
const status = byId("status");
const saved = Object.create(null);
function storageWarning() {
  byId("storage-message").textContent = "Browser storage is unavailable. Download the CSV to keep this session’s decisions.";
}
try {
  const stored = JSON.parse(localStorage.getItem(storageKey) || "{}");
  for (const {id} of rows) {
    if (Object.hasOwn(statuses, stored[id])) saved[id] = stored[id];
  }
} catch {
  storageWarning();
}
const decision = row => saved[row.id] || "pending";
const addOptions = select => {
  for (const [value, label] of Object.entries(statuses)) select.add(new Option(label, value));
};
addOptions(status);
const reviewed = document.createElement("strong");
for (const [value, label] of [
  [stats.n, "Queued cases"],
  [stats.miss, "Failed strict checks"],
  [stats.n - stats.miss, "Passed strict checks"],
  [null, "Reviewed cases"]
]) {
  const box = document.createElement("div");
  box.className = "metric";
  const number = value === null ? reviewed : document.createElement("strong");
  if (value !== null) number.textContent = value;
  const description = document.createElement("span");
  description.textContent = label;
  box.append(number, description);
  byId("metrics").append(box);
}
const searchable = rows.map(row => ({
  row,
  text: fields.filter(key => key !== "explorer" && key !== "cited_exact")
    .map(key => row[key]).join(" ").toLowerCase()
}));
const pageSize = 15;
let page = 0;
function answer(label, value, source) {
  const box = document.createElement("div");
  box.className = "answer";
  const title = document.createElement("h3");
  title.textContent = label;
  const content = document.createElement("p");
  content.textContent = value || "Unavailable";
  const citation = document.createElement("small");
  citation.textContent = source ? "Source " + source : "No source";
  box.append(title, content, citation);
  return box;
}
function makeCase(row) {
  const card = byId("case-template").content.cloneNode(true);
  const title = card.querySelector("h2");
  title.textContent = row.question;
  const badge = card.querySelector(".badge");
  const passed = row.cited_exact === "1";
  badge.textContent = passed ? "Strict check passed" : "Strict check failed";
  badge.classList.toggle("failed", !passed);
  const select = card.querySelector("select");
  addOptions(select);
  select.value = decision(row);
  select.setAttribute("aria-label", "Review decision for " + row.question);
  select.addEventListener("change", () => {
    if (select.value === "pending") delete saved[row.id];
    else saved[row.id] = select.value;
    try {
      localStorage.setItem(storageKey, JSON.stringify(saved));
    } catch {
      storageWarning();
    }
    if (status.value) {
      render();
      status.focus();
    } else {
      updateReviewed();
    }
  });
  card.querySelector(".answers").append(
    answer("V1", row.v1_answer, row.v1_source),
    answer("V2 Graph", row.v2_answer, row.v2_source),
    answer("Benchmark answer", row.gold, row.mapped_source)
  );
  const hash = "#" + encodeURIComponent(row.id);
  card.querySelector(".compare").href = "./compare.html" + hash;
  card.querySelector(".explorer").href = "./explorer.html" + hash;
  return card;
}
function updateReviewed() {
  reviewed.textContent = Object.keys(saved).length;
}
function render() {
  const terms = search.value.trim().toLowerCase().split(/ +/);
  const matches = searchable.filter(({row, text}) =>
    (!check.value || row.cited_exact === check.value) &&
    (!status.value || decision(row) === status.value) &&
    terms.every(term => text.includes(term))
  ).map(({row}) => row);
  const pages = Math.ceil(matches.length / pageSize);
  page = Math.min(page, Math.max(0, pages - 1));
  const start = page * pageSize;
  byId("count").textContent = matches.length
    ? "Showing " + (start + 1) + "–" + Math.min(start + pageSize, matches.length) + " of " + matches.length + " cases"
    : "No matching cases";
  byId("cases").replaceChildren(...matches.slice(start, start + pageSize).map(makeCase));
  byId("page").textContent = pages ? "Page " + (page + 1) + " of " + pages : "";
  byId("prev").disabled = page === 0;
  byId("next").disabled = page + 1 >= pages;
  updateReviewed();
}
for (const filter of [search, check, status]) filter.addEventListener("input", () => {
  page = 0;
  render();
});
for (const [id, delta] of [["prev", -1], ["next", 1]]) byId(id).addEventListener("click", () => {
  page += delta;
  render();
});
function csvCell(value) {
  const safe = /^[\\s]*[=+@-]|^[\\t\\r\\n]/.test(value) && !/^-\\d+(?:\\.\\d+)?$/.test(value)
    ? "'" + value : value;
  return '"' + safe.replaceAll('"', '""') + '"';
}
byId("download").addEventListener("click", () => {
  const records = [[...fields, "review_status"], ...rows.map(row => [
    ...fields.map(key => row[key]), decision(row)
  ])];
  const csv = records.map(record => record.map(csvCell).join(",")).join("\\r\\n") + "\\r\\n";
  const url = URL.createObjectURL(new Blob([csv], {type: "text/csv;charset=utf-8"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = "spectra-review.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
render();
</script>
</body>
</html>
"""


def main():
    with (ROOT / "docs/review-queue.csv").open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames
        rows = list(reader)
    stats = json.loads((ROOT / "docs/review-yield.json").read_text(encoding="utf-8"))["review"]
    if len(rows) != stats["n"] or sum(row["cited_exact"] == "0" for row in rows) != stats["miss"]:
        raise ValueError("Review queue counts disagree with the archived summary")
    payload = json.dumps(dict(rows=rows, fields=fields, stats=stats), ensure_ascii=False)
    payload = payload.replace("<", "\\u003c")
    (ROOT / "web/public/review.html").write_text(PAGE.replace("__PAYLOAD__", payload), encoding="utf-8")


if __name__ == "__main__":
    main()
