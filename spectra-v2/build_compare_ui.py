"""Build a standalone explorer for the two frozen SPECTRA answer archives."""
import json
from pathlib import Path
import unicodedata

import duckdb

HERE = Path(__file__).resolve().parent
ARMS = ("vector", "hybrid", "graph_off", "graph")


def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().strip().rstrip(".").split())


def archive(root, references):
    results = root / "results"
    report = json.loads((results / "metrics.json").read_text())
    cases = {row["id"]: row for row in report["cases"]}
    answers = {qid: {} for qid in cases}
    with (results / "answers.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            qid, arm = row["id"], row["arm"]
            case = cases[qid]
            assert arm in ARMS and arm not in answers[qid], (qid, arm)
            assert row["question"] == case["question"] and row["answer"] == case["answers"][arm], (qid, arm)
            gold = case["gold"]
            exact = None if gold == "No label" else row["status"] == "ok" and normalize(row["answer"]) == normalize(gold)
            citations = [row["ids"][index] for index in row["citations"]]
            cited = references[qid] in citations
            answers[qid][arm] = dict(answer=row["answer"], normalized=normalize(row["answer"]),
                                      status=row["status"], exact=exact, cited=cited,
                                      ms=row["latency_ms"], retrieval=row["retrieval_ms"],
                                      cost=row["usd"], path=row.get("path") or [],
                                      citations=citations, passages=row["ids"])
    assert len(cases) == 523 and all(set(rows) == set(ARMS) for rows in answers.values())
    for arm in ARMS:
        rows = [answers[qid][arm] for qid in cases]
        labeled = [row for row in rows if row["exact"] is not None]
        assert len(labeled) == report["valid_gold"]
        assert sum(row["exact"] for row in labeled) / len(labeled) == report["arms"][arm]["accuracy"]
        assert sum(row["cited"] for row in rows) / len(rows) == report["arms"][arm]["citation_recall"]
        assert sum(row["exact"] and row["cited"] for row in labeled) / len(labeled) == report["arms"][arm]["verified_accuracy"]
    return report["model"], cases, answers


def build():
    with duckdb.connect() as db:
        refs = dict(db.read_parquet(str(HERE / "data/test.parquet")).project("query_id, corpus_id").fetchall())
        documents = db.read_parquet(str(HERE / "data/corpus.parquet")).project("id, Document_title, Section_name")
        docs = {key: [title, section] for key, title, section in documents.fetchall()}
    first, second = [archive(root, refs) for root in (HERE.parent / "spectra", HERE)]
    assert first[1].keys() == second[1].keys() == refs.keys()
    cases = []
    used_docs = set()
    for qid, case in first[1].items():
        assert all(case[key] == second[1][qid][key] for key in ("question", "gold")), qid
        versions = [first[2][qid], second[2][qid]]
        cases.append(dict(id=qid, question=case["question"], gold=case["gold"], ref=refs[qid], versions=versions))
        used_docs.add(refs[qid])
        used_docs.update(passage for edition in versions for row in edition.values() for passage in row["passages"])
    payload = dict(models=[first[0], second[0]], cases=cases, docs={key: docs[key] for key in sorted(used_docs)})
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    output = HERE / "web/public/compare.html"
    output.write_text(HTML.replace("<!--ARCHIVE-->", encoded), encoding="utf-8")
    print(f"Embedded {len(cases)} questions and {sum(len(rows) for case in cases for rows in case['versions'])} archived answers in {output}")


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Compare archived runs · SPECTRA</title>
<style>
:root{color-scheme:light;--navy:#10263a;--muted:#546779;--teal:#09685f;--line:#ccd9e2;--paper:#f0f5f8}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--navy);font:16px/1.55 system-ui,sans-serif}a{color:var(--teal)}header{background:var(--navy);color:white;padding:20px max(24px,calc((100vw - 1300px)/2)) 36px}nav{display:flex;align-items:center;gap:22px;flex-wrap:wrap}nav a{color:#b7eee6}nav strong{letter-spacing:.12em}h1{font-size:clamp(2rem,5vw,3.4rem);line-height:1.05;margin:32px 0 12px}header p{margin:0;color:#d1e1ed}main{max-width:1348px;margin:auto;padding:24px}label{display:grid;gap:5px;font-weight:700}input,select{background:white;border:1px solid #a9bdcb;padding:10px 12px;border-radius:8px;color:inherit;font:inherit;min-width:0;width:100%}input:focus-visible,select:focus-visible,a:focus-visible,summary:focus-visible{outline:3px solid #11897f;outline-offset:2px}
.filters{display:grid;grid-template-columns:2fr repeat(3,1fr);gap:12px}.layout{display:grid;grid-template-columns:minmax(230px,1fr) minmax(0,3fr);gap:18px;align-items:start}.results{max-height:72vh;overflow:auto;background:white;border:1px solid var(--line);border-radius:10px}.results a{display:block;padding:11px 13px;border-bottom:1px solid var(--line);color:inherit;text-decoration:none;font-size:.88rem}.results a:last-child{border-bottom:0}.results a:hover,.results a[aria-current]{background:#dff4ef;color:#07584f}.results a[aria-current]{box-shadow:inset 4px 0 0 #117d71}.detail,.card{background:white;border:1px solid var(--line);border-radius:10px;padding:16px;overflow-wrap:anywhere}.detail h2{font-size:1.45rem;line-height:1.3;margin:0 0 9px}.detail h3{margin:20px 0 8px}.detail p{margin:6px 0}.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.card h4{margin:0}.answer{white-space:pre-wrap}.meta,#count{color:var(--muted);font-size:.88rem}.stamp{display:inline-block;font-size:.8rem;background:#eaf0f4;padding:2px 7px;border-radius:5px;margin:4px 5px 3px 0}.good{background:#dcf2eb;color:#07584f}.bad{background:#fbeae5;color:#852d1c}summary{cursor:pointer;color:var(--teal)}ul{padding-left:18px}code{font-size:.78rem}details{margin-top:9px}.copy{font-size:.86rem}dt{font-weight:700}dd{margin:0}dl{display:grid;grid-template-columns:auto 1fr;gap:3px 12px;font-size:.88rem;margin:12px 0}
@media(max-width:850px){.filters{grid-template-columns:repeat(2,1fr)}.layout{grid-template-columns:1fr}.results{max-height:32vh}}
@media(max-width:540px){main{padding:16px}.filters,.pair{grid-template-columns:1fr}}
</style>
</head>
<body>
<header><nav aria-label="SPECTRA pages"><strong>SPECTRA</strong><a href="./index.html#analysis">Home</a><a href="./review.html">Review desk</a></nav><h1>Compare archived runs</h1><p>V1 and V2 · 523 questions · 4,184 answers</p></header>
<main>
<section class="filters" aria-label="Question filters">
<label>Search <input id="search" type="search" placeholder="Question, answer, passage, or ID"></label>
<label>Arm <select id="arm"><option value="">All four arms</option></select></label>
<label>Version <select id="version"><option value="">Both versions</option><option value="0">V1</option><option value="1">V2</option></select></label>
<label>Disagreements <select id="filter"><option value="">All questions</option><option value="answer">Answer text changed</option><option value="exact">Exact match changed</option><option value="cited">Reference citation changed</option><option value="improved">V2 became exact</option><option value="regressed">V1 was exact</option><option value="arms">Arms disagree on exact match</option></select></label>
</section>
<p id="count" role="status"></p>
<div class="layout"><aside class="results" id="results" aria-label="Matching questions"></aside><article class="detail" id="detail" aria-label="Archived answers"></article></div>
</main>
<script id="archive" type="application/json"><!--ARCHIVE--></script>
<script>
"use strict";
const {models,cases,docs} = JSON.parse(document.getElementById("archive").textContent);
const arms = {vector:"Vector",hybrid:"Hybrid",graph_off:"Graph off",graph:"Graph"};
const byId = new Map(cases.map(row => [row.id,row]));
const el = id => document.getElementById(id);
function add(parent, tag, content, css) {
  const item = document.createElement(tag);
  if (content !== undefined) item.textContent = content;
  if (css) item.className = css;
  parent.append(item);
  return item;
}
for (const [key,label] of Object.entries(arms)) add(el("arm"),"option",label).value = key;
const passage = id => docs[id]?.filter(Boolean).join(" · ") || id;
function selectedArms() { return el("arm").value ? [el("arm").value] : Object.keys(arms); }
function selectedVersions() { return el("version").value ? [Number(el("version").value)] : [0,1]; }
const searchText = new Map(cases.map(row => [row.id, row.versions.map(version =>
  Object.fromEntries(Object.entries(version).map(([arm,result]) => [arm,
    [result.answer,...result.path,...result.passages.flatMap(id => [id,passage(id)])].join(" ").toLowerCase()
  ]))
)]));
let active;
let visible = [];
function matches(row, keys, versions, filter, terms) {
  const base = [row.id,row.question,row.gold,row.ref,passage(row.ref)].join(" ").toLowerCase();
  if (terms.length) {
    const corpus = [base,...versions.flatMap(version => keys.map(arm => searchText.get(row.id)[version][arm]))].join(" ");
    if (!terms.every(term => corpus.includes(term))) return false;
  }
  if (!filter) return true;
  if (filter === "arms") return versions.some(version => {
    const scores = Object.values(row.versions[version]).map(result => result.exact);
    return scores.includes(true) && scores.includes(false);
  });
  return keys.some(arm => {
    const [v1,v2] = row.versions.map(version => version[arm]);
    if (filter === "improved") return v1.exact === false && v2.exact === true;
    if (filter === "regressed") return v1.exact === true && v2.exact === false;
    if (filter === "answer") return v1.normalized !== v2.normalized || v1.status !== v2.status;
    return v1[filter] !== v2[filter];
  });
}
function card(parent, result, version) {
  const box = add(parent,"section",undefined,"card");
  add(box,"h4","V" + (version + 1));
  add(box,"div",models[version],"meta");
  add(box,"p",result.answer || "No answer","answer");
  const exact = result.exact;
  add(box,"span",exact === null ? "No gold label" : exact ? "Exact match" : "No exact match","stamp " + (exact ? "good" : exact === false ? "bad" : ""));
  add(box,"span",result.cited ? "Reference cited" : "Reference uncited","stamp " + (result.cited ? "good" : ""));
  add(box,"span",result.status,"stamp");
  const readings = add(box,"dl");
  for (const [label,value] of [["Latency",result.ms.toLocaleString() + " ms"],["Retrieval",result.retrieval.toLocaleString() + " ms"],["Cost","$" + result.cost.toFixed(8)]]) {
    add(readings,"dt",label); add(readings,"dd",value);
  }
  add(box,"p",result.path.length ? result.path.join(" → ") : "No saved path","meta");
  const evidence = add(box,"details");
  add(evidence,"summary","Citations (" + result.citations.length + ") and retrieved passages (" + result.passages.length + ")");
  const list = add(evidence,"ul");
  for (const [index,id] of result.passages.entries()) {
    const item = add(list,"li",(index + 1) + ". " + passage(id) + (result.citations.includes(id) ? " · cited" : ""));
    add(item,"div",id,"meta");
  }
}
function show(row) {
  const detail = el("detail");
  detail.replaceChildren();
  active = row?.id;
  for (const link of el("results").children) {
    if (link.hash === "#" + active) link.setAttribute("aria-current","true");
    else link.removeAttribute("aria-current");
  }
  if (!row) { add(detail,"p","No questions match the current filters."); return; }
  const direct = add(detail,"a","Link to this question","copy");
  direct.href = "#" + row.id;
  add(detail,"h2",row.question);
  add(detail,"p","Gold answer · " + row.gold);
  add(detail,"p","Reference passage · " + passage(row.ref),"meta");
  add(detail,"code",row.ref);
  for (const arm of selectedArms()) {
    add(detail,"h3",arms[arm]);
    const pair = add(detail,"div",undefined,"pair");
    for (const version of selectedVersions()) card(pair,row.versions[version][arm],version);
  }
}
function hashRow() { return byId.get(location.hash.slice(1)); }
function refresh() {
  const keys = selectedArms(), versions = selectedVersions();
  const terms = el("search").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  visible = cases.filter(row => matches(row,keys,versions,el("filter").value,terms));
  const results = el("results");
  results.replaceChildren();
  for (const row of visible) {
    const link = add(results,"a",row.question);
    link.href = "#" + row.id;
    link.addEventListener("click",() => show(row));
  }
  el("count").textContent = visible.length + " of " + cases.length + " questions";
  const current = visible.find(row => row.id === active);
  const linked = hashRow();
  show(current || (linked && visible.includes(linked) ? linked : visible[0]));
}
for (const id of ["search","arm","version","filter"]) el(id).addEventListener(id === "search" ? "input" : "change",refresh);
window.addEventListener("hashchange",() => {
  const row = hashRow();
  if (row && !visible.includes(row)) {
    el("filter").value = "";
    el("search").value = "";
    refresh();
  }
  if (row) show(row);
});
refresh();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
