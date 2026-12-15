"""Build the static breakdown of the frozen V1 and V2 evaluations."""
from collections import defaultdict
import json
from pathlib import Path

from build_compare_ui import archive
from corpus import ARMS, load_docs, questions

HERE = Path(__file__).resolve().parent


def retrieval_hits(root, references):
    summary = json.loads((root / "results/retrieval.json").read_text())
    ranks = {}
    with (root / "results/retrieval.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            key = row["id"], row["arm"]
            assert key not in ranks and key[1] in ARMS, key
            reference = references[key[0]]
            ids = row["ids"]
            ranks[key] = ids.index(reference) + 1 if reference in ids else float("inf")
    assert len(ranks) == len(references) * len(ARMS)
    for arm in ARMS:
        for cutoff in (1, 3, 5):
            metric = f"recall{cutoff}"
            if metric in summary["arms"][arm]:
                rate = sum(ranks[qid, arm] <= cutoff for qid in references) / len(references)
                assert rate == summary["arms"][arm][metric], (root, arm, metric)
    return {key: rank <= 3 for key, rank in ranks.items()}


def table_type(doc):
    table = doc["table"].strip()
    if not table:
        return "Prose passage"
    border = table.splitlines()[0]
    assert border.startswith("+") and border.endswith("+"), doc["id"]
    columns = border.count("+") - 1
    assert columns > 0, doc["id"]
    if columns <= 3:
        return "Narrow · 1–3 columns"
    if columns <= 7:
        return "Medium · 4–7 columns"
    return "Wide · 8+ columns"


def build():
    test = questions()
    references = {qid: ref for qid, _, _, ref in test}
    docs = {doc["id"]: doc for doc in load_docs()}
    partitions = {name: defaultdict(list) for name in ("spec", "shape", "table")}
    for qid, question, _, ref in test:
        doc = docs[ref]
        title = doc["title"]
        shape = table_type(doc)
        caption = doc["text"].strip() if doc["table"].strip() else "Prose passages"
        partitions["spec"][title, ""].append((qid, question))
        partitions["shape"][shape, ""].append((qid, question))
        partitions["table"][caption, title].append((qid, question))
    versions = []
    for root in (HERE.parent / "spectra", HERE):
        model, cases, answers = archive(root, references)
        assert cases.keys() == references.keys()
        hits = retrieval_hits(root, references)
        report = json.loads((root / "results/metrics.json").read_text())
        versions.append((model, answers, hits, report))

    def summarize(label, spec, members):
        qids = [qid for qid, _ in members]
        labeled = sum(versions[0][1][qid][ARMS[0]]["exact"] is not None for qid in qids)
        stats = []
        for _, answers, hits, _ in versions:
            by_arm = {}
            for arm in ARMS:
                rows = [answers[qid][arm] for qid in qids]
                assert sum(row["exact"] is not None for row in rows) == labeled
                by_arm[arm] = [
                    sum(hits[qid, arm] for qid in qids),
                    sum(row["exact"] is True for row in rows),
                    sum(row["exact"] is True and row["cited"] for row in rows),
                ]
            stats.append(by_arm)
        return dict(label=label, spec=spec, n=len(qids), labeled=labeled,
                    scores=stats, cases=members)

    overall = summarize("All questions", "", [(qid, question) for qid, question, _, _ in test])
    groups = {}
    for name, partition in partitions.items():
        rows = [summarize(label, spec, members) for (label, spec), members in partition.items()]
        assert sum(row["n"] for row in rows) == overall["n"]
        assert sum(row["labeled"] for row in rows) == overall["labeled"]
        for version, (_, _, _, report) in enumerate(versions):
            assert overall["n"] == report["n"] and overall["labeled"] == report["valid_gold"]
            for arm in ARMS:
                counts = overall["scores"][version][arm]
                assert [sum(row["scores"][version][arm][i] for row in rows) for i in range(3)] == counts
                metrics = report["arms"][arm]
                assert counts[1] / overall["labeled"] == metrics["accuracy"]
                assert counts[2] / overall["labeled"] == metrics["verified_accuracy"]
                if "recall3" in metrics:
                    assert counts[0] / overall["n"] == metrics["recall3"]
        groups[name] = sorted(rows, key=lambda row: (-row["n"], row["spec"], row["label"]))

    payload = dict(models=[item[0] for item in versions], overall=overall, groups=groups)
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    output = HERE / "web/public/breakdown.html"
    output.write_text(HTML.replace("<!--DATA-->", data), encoding="utf-8")
    print("Reconciled 523 questions, 519 labeled answers and 4,184 runs across "
          + ", ".join(f"{len(rows)} {name} groups" for name, rows in groups.items()))


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Performance breakdown · SPECTRA</title>
<style>
:root{color-scheme:light;--navy:#10263a;--teal:#09685f;--muted:#546779;--line:#ccd9e2;--paper:#f0f5f8}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--navy);font:16px/1.55 system-ui,sans-serif}a{color:var(--teal)}
header{background:var(--navy);color:white;padding:24px max(20px,calc((100vw - 1160px)/2)) 38px}nav{display:flex;gap:24px;align-items:center;flex-wrap:wrap}nav a{color:#b7eee6}nav strong{letter-spacing:.12em}h1{font-size:clamp(2rem,5vw,3.4rem);line-height:1.08;margin:30px 0 10px}header p{margin:0;color:#d1e1ed}
main{max-width:1200px;margin:auto;padding:24px 20px 50px}.controls{display:grid;grid-template-columns:1fr 1fr 2fr;gap:14px}label{display:grid;gap:5px;font-weight:700}input,select{width:100%;min-width:0;border:1px solid #a9bdcb;border-radius:8px;background:white;padding:9px 12px;color:inherit;font:inherit}
.card{background:white;border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:12px 0}.card h2,.card h3{line-height:1.25;margin:0 0 4px}.card p{margin:3px 0 10px}.meta,#count{color:var(--muted);font-size:.9rem}.small{display:inline-block;background:#faebcd;color:#64410d;border-radius:5px;padding:0 6px;margin-left:8px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:620px;text-align:right;font-variant-numeric:tabular-nums;font-size:.9rem}th,td{padding:6px 10px;border-bottom:1px solid var(--line)}th[scope=row],th[rowspan]{text-align:left}.edition{text-align:center;background:#eaf1f5}.edition:last-child{background:#def2ee}td:nth-child(5),thead tr:last-child th:nth-child(4){border-left:1px solid var(--line)}
details{margin-top:10px}summary{cursor:pointer;color:var(--teal)}ul{padding-left:20px}.questions{max-height:22rem;overflow:auto}a:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid #11897f;outline-offset:2px}@media(max-width:660px){.controls{grid-template-columns:1fr 1fr}.controls label:last-child{grid-column:1/-1}.card{padding:12px}.scroll{border-right:1px solid var(--line)}}
</style>
</head>
<body>
<header><nav aria-label="SPECTRA pages"><strong>SPECTRA</strong><a href="./index.html#analysis">Analysis</a><a href="./compare.html">Compare answers</a></nav>
<h1>Performance breakdown</h1><p>V1 and V2 · 523 questions · 4 retrieval arms · 4,184 evaluated runs</p></header>
<main>
<section class="controls" aria-label="Breakdown filters">
<label>Group by<select id="group"><option value="spec">3GPP specification</option><option value="shape">Table type</option><option value="table">Table name</option></select></label>
<label>Retrieval arm<select id="arm"><option value="">All four arms</option></select></label>
<label>Filter groups<input id="search" type="search" placeholder="Specification number, table type, or caption"></label>
</section>
<section class="card" id="overall" aria-label="Overall results"></section>
<details class="card">
<summary>How groups and metrics are calculated</summary>
<p>Each question belongs to one group in each view, based on its Telco-DPR reference passage. The specification view uses the document title. Table types use the number of columns in the corpus table’s first grid border. Narrow tables have 1–3 columns, medium tables have 4–7, and wide tables have 8 or more. A reference with no table field is classified as prose. Named tables are grouped by specification and the caption stored in the corpus.</p>
<p>Recall@3 counts questions whose reference passage appears in the first three retrieved passages. Exact match requires a successful answer that matches the gold text after normalization. Verified match additionally requires the answer to cite the reference passage. Recall uses all questions. Exact and verified match use the labeled questions, omitting four questions with no gold answer.</p>
<p>Groups with fewer than 20 questions or fewer than 20 labels are marked as small samples. A single case can move those rates by several percentage points. Each edition uses its own archived retrieval and answer outputs.</p>
</details>
<p id="count" role="status"></p>
<div id="groups"></div>
</main>
<script type="application/json" id="data"><!--DATA--></script>
<script>
"use strict";
const {models,overall,groups} = JSON.parse(document.getElementById("data").textContent);
const arms = {vector:"Vector",hybrid:"Hybrid",graph_off:"Graph off",graph:"Graph"};
const metrics = ["Recall@3", "Exact match", "Verified match"];
const el = id => document.getElementById(id);
function add(parent, tag, content, className) {
    const item = document.createElement(tag);
    if (content !== undefined) item.textContent = content;
    if (className) item.className = className;
    parent.append(item);
    return item;
}
for (const [key,label] of Object.entries(arms)) add(el("arm"),"option",label).value = key;
function results(card, group, selected, isOverall) {
    add(card,isOverall ? "h2" : "h3",group.label);
    if (group.spec) add(card,"p",group.spec,"meta");
    const meta = add(card,"p",group.n + " questions · " + group.labeled + " labeled","meta");
    if (group.n < 20 || group.labeled < 20) add(meta,"span","Small sample","small");
    const viewport = add(card,"div",undefined,"scroll");
    viewport.tabIndex = 0;
    viewport.setAttribute("role","region");
    viewport.setAttribute("aria-label",group.label + " metrics");
    const table = add(viewport,"table");
    const head = add(table,"thead");
    const editionRow = add(head,"tr");
    add(editionRow,"th","Arm").rowSpan = 2;
    models.forEach((model,index) => {
        const cell = add(editionRow,"th","V" + (index + 1) + " · " + model,"edition");
        cell.colSpan = 3;
        cell.scope = "colgroup";
    });
    const metricRow = add(head,"tr");
    [...metrics,...metrics].forEach(metric => add(metricRow,"th",metric).scope = "col");
    const body = add(table,"tbody");
    for (const arm of selected) {
        const row = add(body,"tr");
        add(row,"th",arms[arm]).scope = "row";
        for (const version of group.scores) {
            version[arm].forEach((count,index) => {
                const total = index === 0 ? group.n : group.labeled;
                const text = total ? (100 * count / total).toFixed(1) + "% · " + count + "/" + total : "—";
                add(row,"td",text);
            });
        }
    }
    if (isOverall) return;
    const details = add(card,"details");
    add(details,"summary","Browse " + group.n + " archived questions");
    details.addEventListener("toggle",() => {
        if (!details.open || details.querySelector("ul")) return;
        const list = add(details,"ul",undefined,"questions");
        for (const [id,question] of group.cases) {
            const link = add(add(list,"li"),"a",question);
            link.href = "./compare.html#" + encodeURIComponent(id);
        }
    });
}
function render() {
    const selected = el("arm").value ? [el("arm").value] : Object.keys(arms);
    el("overall").replaceChildren();
    results(el("overall"),overall,selected,true);
    const candidates = groups[el("group").value];
    const terms = el("search").value.trim().toLowerCase().split(/\s+/);
    const matching = candidates.filter(group => terms.every(term =>
        (group.label + " " + group.spec).toLowerCase().includes(term)));
    el("count").textContent = matching.length + " of " + candidates.length + " groups · "
        + matching.reduce((count,group) => count + group.n,0) + " questions shown";
    const fragment = document.createDocumentFragment();
    for (const group of matching) results(add(fragment,"article",undefined,"card"),group,selected,false);
    el("groups").replaceChildren(fragment);
}
el("group").addEventListener("change",render);
el("arm").addEventListener("change",render);
el("search").addEventListener("input",render);
render();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
