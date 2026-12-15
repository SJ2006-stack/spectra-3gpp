"""Post-hoc review workload diagnostics across both completed runs, no fitting."""
import json, csv
from pathlib import Path
from collections import defaultdict
from corpus import questions, ARMS
from full_stats import answer_scores, norm

ROOT=Path(__file__).resolve().parent.parent
labels=json.loads((ROOT/'ambiguity/test/labels-AC.json').read_text())['consensus']
data={}
for version,folder in [('v1','spectra'),('v2','spectra-v2')]:
    rows=list(map(json.loads,(ROOT/folder/'results/answers.jsonl').read_text().splitlines()))
    data[version]={(r['id'],r['arm']):r for r in rows}
    assert len(rows)==len(data[version])==2092
summary={}
for v,traces in data.items():
    summary[v]={}
    for arm in ARMS:
        cost=sum(r['usd'] for (_,a),r in traces.items() if a==arm)
        buckets=defaultdict(lambda:dict(n=0,answered=0,exact=0,cited_exact=0))
        for key,_,gold,target in questions():
            if not gold.strip():continue
            r=traces[key,arm]
            exact,cited=answer_scores(r,gold,target)
            for group in ['all',labels.get(key,'OTHER')]:
                b=buckets[group]
                b['n']+=1
                b['answered']+=int(r['status']=='ok')
                b['exact']+=exact
                b['cited_exact']+=cited
        assert buckets['all']['n']==519
        summary[v][arm]=dict(estimated_cost=round(cost,9),usd_per_cited_exact=cost/buckets['all']['cited_exact'],groups=buckets)
def signature(r):
    if r['status']!='ok':return None
    return norm(r['answer']),tuple(sorted(r['ids'][i] for i in r['citations']))
groups=defaultdict(list)
queue=[]
for key,q,gold,target in questions():
    if not gold.strip():continue
    runs=[v[key,'graph'] for v in data.values()]
    signatures=[signature(r) for r in runs]
    bucket='both_abstained' if not any(signatures) else 'same_answer_and_source' if signatures[0]==signatures[1] else 'needs_review'
    if runs[1]['status']=='ok' and bucket=='needs_review':
        row=dict(id=key,question=q)
        for version,r in zip(('v1','v2'),runs):
            row[version+'_answer']=r['answer']
            row[version+'_source']=' | '.join(r['ids'][i] for i in r['citations'])
        row['gold']=gold
        row['mapped_source']=target
        row['cited_exact']=answer_scores(runs[1],gold,target)[1]
        row['explorer']='https://sj2006-stack.github.io/spectra-3gpp/explorer.html#'+key
        queue.append(row)
    groups[bucket].append(dict(id=key,question=q,annotation=labels.get(key,'OTHER'),v2_cited_exact=answer_scores(runs[1],gold,target)[1]))
with (ROOT/'spectra-v2/docs/review-queue.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(queue[0]))
    writer.writeheader()
    for row in queue:
        writer.writerow({k:("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for k,v in row.items()})
counts=summary['v2']['graph']['groups']['all']
n=len(queue)
miss=sum(1-r['cited_exact'] for r in queue)
failures=counts['answered']-counts['cited_exact']
assert n+len(groups['same_answer_and_source'])==counts['answered']
review=dict(n=n,miss=miss,total_misses=failures,expected_random_misses=n*failures/counts['answered'])
print(json.dumps(dict(review=review,summary=summary,agreement={k:dict(n=len(rows),v2_cited_exact=sum(x['v2_cited_exact'] for x in rows)) for k,rows in groups.items()},cases=groups),indent=2))
