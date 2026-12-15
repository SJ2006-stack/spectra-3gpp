"""Derive headline numbers from per-question traces and the recorded source audit."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from build_impact_ui import read_changes
from corpus import ARMS, ROOT, check, load_docs, questions
from full_stats import answer_scores, percentile, summarize
from graph_contribution import paired
from paired_retrieval import compare


def source_audit():
    cells = read_changes()
    page = (ROOT / "web/public/ns3.html").read_text()
    rows = json.loads(page.split('id="audit-data" type="application/json">')[1].split("</script>")[0])
    comparable = [r for r in rows if r[9] != "na"]
    return dict(changes=len(cells), classifications=Counter(c["classification"] for c in cells),
                compared=len(comparable), baseline_mismatches=sum(r[9] == "MISMATCH" for r in comparable),
                proposed_mismatches=sum(r[10] == "MISMATCH" for r in comparable))


def report(folder):
    pop = questions()
    rows = list(map(json.loads, (folder / "answers.jsonl").read_text().splitlines()))
    config = json.loads((folder / "answers-config.json").read_text())
    stats = summarize(rows, pop, {d["id"] for d in load_docs() if d["table"]}, config)
    ranks = list(map(json.loads, (folder / "retrieval.jsonl").read_text().splitlines()))
    answers = {(r["id"], r["arm"]): r for r in rows}
    ranked = {(r["id"], r["arm"]): r["ids"] for r in ranks}
    if len(ranks) != len(rows) or ranked != {k: r["ids"] for k, r in answers.items()}:
        raise ValueError("Retrieval rankings differ from answer contexts")
    print(stats["model"], len(pop), "questions,", stats["accuracy"]["labeled"], "labeled")
    output = {}
    for arm in ARMS:
        times = [r["latency_ms"] for r in rows if r["arm"] == arm]
        hits = sum(source in ranked[qid, arm][:3] for qid, _, _, source in pop)
        scores = stats["accuracy"]["arms"][arm]
        output[arm] = dict(top3=hits, **scores, exact_percent=100*scores["exact"]/stats["accuracy"]["labeled"],
                           mean_seconds=mean(times)/1000, p95_seconds=percentile(times, .95)/1000,
                           mean_usd=stats["timing_and_cost"][arm]["mean_usd"])
    groups = defaultdict(Counter)
    for qid, _, gold, source in pop:
        if not gold.strip():
            continue
        g, c = answers[qid, "graph"], answers[qid, "graph_off"]
        delta = int(source in g["ids"][:3]) - int(source in c["ids"][:3])
        label = {1: "recovered", -1: "lost"}.get(delta)
        if label is None:
            label = "same_context" if g["context_sha256"] == c["context_sha256"] else "other_change"
        ge, gv = answer_scores(g, gold, source)
        ce, cv = answer_scores(c, gold, source)
        groups[label].update(n=1, graph_exact=ge, control_exact=ce, graph_verified=gv,
                             control_verified=cv, verified_wins=int(gv>cv), verified_losses=int(cv>gv))
    result = dict(methods=output, paired_answers=stats["paired"], paired_top3=compare(folder),
                  descriptive_groups=groups)
    if folder == ROOT / "results":
        expected = json.loads((ROOT / "docs/v2-complete.json").read_text())
        if stats != expected:
            raise ValueError("Published answer report does not reproduce")
        ablation = json.loads((ROOT / "docs/neighbor-results.json").read_text())["rows"]
        targets = {i:t for i,_,_,t in pop}
        if len(ablation) != len(pop) or {r["id"] for r in ablation} != set(targets):
            raise ValueError("Incomplete neighbor ablation")
        for r in ablation:
            if r["target"] != targets[r["id"]] or r["full"] != ranked[r["id"], "graph"]:
                raise ValueError("Neighbor ablation differs from archived run")
        result["archived_ablation"] = {
            name: paired([(r["target"] in r["full"][:3], r["target"] in r[name][:3]) for r in ablation])
            for name in ("direct", "no_ref")}
        result["recorded_ns3_source_audit"] = source_audit()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    check()
    print(json.dumps(report(args.folder.resolve()), indent=2))
