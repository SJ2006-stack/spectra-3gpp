"""Offline, post-hoc diagnosis on full V1. No inference or retuning."""
import json
from collections import Counter
from math import comb
from pathlib import Path
from corpus import questions
from routing_study import score, normalize, V1

def paired(pairs):
    wins=sum(g and not c for g,c in pairs)
    losses=sum(c and not g for g,c in pairs)
    n=wins+losses
    p=min(1,2*sum(comb(n,k) for k in range(min(wins,losses)+1))/2**n)
    return dict(graph=sum(g for g,c in pairs),control=sum(c for g,c in pairs),
                wins=wins, losses=losses,n=len(pairs),exact_mcnemar=p)

def main():
    rows={}
    for line in (V1/'results/answers.jsonl').read_text().splitlines():
        r=json.loads(line)
        key=r['id'],r['arm']
        assert key not in rows
        rows[key]=r
    pop=questions()
    assert len(pop)==523 and len(rows)==2092
    stats={}; groups=Counter(); rescued=[]
    for qid,q,gold,target in pop:
        pair=[rows[qid,a] for a in ('graph','graph_off')]
        assert all(r['question']==q and len(r['ids'])==5 for r in pair)
        ranks=[r['ids'].index(target)+1 if target in r['ids'] else 6 for r in pair]
        def add(k,x):
            stats.setdefault(k,[]).append(tuple(x))
        for k in range(1,6):
            add(f'top{k}',[x<=k for x in ranks])
        cited=[x<=3 and x-1 in r['citations'] for x,r in zip(ranks,pair)]
        add('cited',cited)
        if not gold.strip():continue
        scores=[score(r,gold,target) for r in pair]
        group=('rescued' if ranks[0]<=3<ranks[1] else 'lost' if ranks[1]<=3<ranks[0]
               else 'same_context' if pair[0]['context_sha256']==pair[1]['context_sha256'] else 'other_changed')
        groups[group]+=1
        if group=='rescued':
            rescued.append(dict(id=qid,rank=ranks[0],control_rank=ranks[1] if ranks[1]<=5 else None,
                                citation=cited[0],status=pair[0]['status'],exact=scores[0][0]))
        for prefix in ('all',group):
            add(prefix+'_exact',[s[0] for s in scores])
            add(prefix+'_verified',[s[1] for s in scores])
            add(prefix+'_raw',[normalize(r['raw_answer'])==normalize(gold) for r in pair])
    data={k:paired(v) for k,v in stats.items()}
    assert data['all_exact']['n']==519
    print(json.dumps(dict(metrics=data,groups=groups,rescued=rescued),indent=2))

if __name__=='__main__':main()
