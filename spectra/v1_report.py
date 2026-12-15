"""Generate an evidence sheet only from a complete V1 answer evaluation."""
from collections import Counter
from pathlib import Path
import json
import statistics

from corpus import ROOT, questions
from evaluate import norm
from v1_pairs import summarize


def report(folder):
    metrics=json.loads((folder/'metrics.json').read_text())
    labels=questions()
    target={i:t for i,_,_,t in labels}
    names={'vector':'Vector','hybrid':'Hybrid','graph_off':'Structure','graph':'Graph'}
    records=list(map(json.loads,(folder/'answers.jsonl').read_text().splitlines()))
    assert metrics['n']==523 and metrics['valid_gold']==519
    assert Counter((r['id'],r['arm']) for r in records)==Counter((i,a) for i in target for a in names)
    assert all(r['model']==metrics['model']=='gemini-3.1-flash-lite' and r['status'] in ('ok','abstain') for r in records)
    pairs=summarize(records,labels,norm)['comparisons']
    lines=['# SPECTRA V1 · Complete Telco-DPR answer run','',
        'All 523 test questions were processed with Gemini 3.1 Flash-Lite in each of four pipelines. The 519 labeled questions determine answer scores. Source coverage, latency and estimated cost include all 523.','',
        '| Method | Exact / 519 | Verified / 519 | Top-3 source / 523 | Mean retrieval | Mean total | p95 total | Estimated USD per question |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for a,title in names.items():
        m=metrics['arms'][a]
        rows=[r for r in records if r['arm']==a]
        hits=sum(target[r['id']] in r['ids'][:3] for r in rows)
        retrieval=statistics.mean(r['retrieval_ms'] for r in rows)
        lines.append(f"| {title} | {round(m['accuracy']*519)} ({m['accuracy']:.2%}) | {round(m['verified_accuracy']*519)} | {hits} | {retrieval:.1f} ms | {m['mean_ms']/1000:.2f} s | {m['p95_ms']/1000:.2f} s | {m['mean_usd']:.6f} |")
    lines.extend(['','Exact requires a normalized match and a citation. Verified also requires citing the mapped passage. All methods use the same reader, prompt, three 1,100-byte excerpts, visible-cell check and citation recovery. V1 changes only the ranking step between structure and graph.','','## Paired answer comparisons',''])
    for name,comparison in pairs.items():
        for key,item in comparison.items():
            metric='exact' if key=='accuracy' else 'verified'
            lines.append(f"- Graph versus {name}, {metric} answers. {item['wins']} wins, {item['losses']} losses, {item['ties']} ties. Two-sided exact McNemar p = {item['p_value']:.4g}.")
    lines.extend(['','These exploratory tests treat questions as independent even where they share a document. The benchmark resumed across multiple sessions. Latency excludes external rate-limit waits and retries. Token estimates assume $0.25 per million input tokens and $1.50 per million output tokens. They do not measure billing.','','This is a separate pipeline from SPECTRA V2, which uses Gemini 3.5 Flash-Lite and different retrieval and cell checks. Keep those scores separate. See [configuration](results/answers-config.json) and [raw responses](results/answers.jsonl).'])
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    text=report(ROOT/'results')
    (ROOT/'V1-results.md').write_text(text)
    print(text)
