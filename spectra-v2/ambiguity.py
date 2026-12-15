"""Reconstruct the blinded sample, score agreement and audit the complete V1 reader."""
from collections import Counter
import json
import random
from corpus import ROOT, ARMS, questions, load_docs
from evaluate import norm

DOCS = ROOT/'docs'
LABELS = ('clear','ambiguous','unclear')


def sample(split):
    docs = {x['id']:x for x in load_docs()}
    pop = {i:(q,docs[t]) for i,q,g,t in questions(split) if g.strip() and docs[t]['table']}
    ids = random.Random(38115).sample(sorted(pop),30)
    return [dict(id=i,q=pop[i][0],text=pop[i][1]['text'],table=pop[i][1]['table']) for i in ids]


def ratings(split, rater, ids):
    items=json.loads((DOCS/f'amb-{rater}-{split}.json').read_text())
    assert [r['id'] for r in items]==ids
    assert all(r['reason'] and r['label'] in LABELS for r in items)
    return {r['id']:r['label'] for r in items}


def audit(split):
    ids=[r['id'] for r in sample(split)]
    a,b=[ratings(split,r,ids) for r in 'ab']
    n=len(ids)
    left,right=Counter(a.values()),Counter(b.values())
    same=sum(a[i]==b[i] for i in ids)
    pe=sum(left[l]*right[l] for l in LABELS)/n**2
    report=dict(n=n,agree=same,kappa=round((same/n-pe)/(1-pe),4) if pe<1 else None,
                a=left,b=right,unanimous=Counter(a[i] for i in ids if a[i]==b[i]))
    if split=='test':
        gold={i:g for i,_,g,_ in questions()}
        rows=list(map(json.loads,(ROOT.parent/'spectra/results/answers.jsonl').read_text().splitlines()))
        report['v1']={}
        for label in ('clear','ambiguous'):
            include={i for i in ids if a[i]==b[i]==label}
            report['v1'][label]={}
            for arm in ARMS:
                records=[r for r in rows if r['arm']==arm and r['id'] in include]
                assert len(records)==len(include)==len(set(r['id'] for r in records))
                statuses=Counter(r['status'] for r in records)
                statuses['answered_mismatch']=sum(r['status']=='ok' and norm(r['answer'])!=norm(gold[r['id']]) for r in records)
                report['v1'][label][arm]=statuses
    return report


if __name__=='__main__':
    print(json.dumps({s:audit(s) for s in ('train','test')},indent=2))
