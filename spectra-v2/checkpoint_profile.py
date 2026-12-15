"""Profile a saved four-arm checkpoint without invoking the model."""
import json
import statistics
from corpus import ARMS, ROOT, questions
from evaluate import norm
from trial_failures import snapshot


def profile(path):
    records=list(snapshot(path))
    groups={a:{} for a in ARMS}
    if len({r['fingerprint'] for r in records})!=1:
        raise ValueError('Mixed runs')
    for r in records:
        group=groups[r['arm']]
        if r['status']=='error' or r['id'] in group:
            raise ValueError('Failed or duplicated row')
        group[r['id']]=r
    common=set.intersection(*(set(g) for g in groups.values()))
    gold={i:(a,t) for i,q,a,t in questions() if i in common and a.strip()}
    out=dict(complete=len(common),labeled=len(gold),methods={})
    for arm,group in groups.items():
        rows=[group[i] for i in common]
        good={i for i,(a,t) in gold.items() if group[i]['status']=='ok' and norm(group[i]['answer'])==norm(a)}
        verified=sum(any(group[i]['ids'][n]==gold[i][1] for n in group[i]['citations']) for i in good)
        out['methods'][arm]=dict(exact=len(good),verified=verified,
            retrieval_ms=round(statistics.mean(r['retrieval_ms'] for r in rows),2),
            remaining_ms=round(statistics.mean(r['latency_ms']-r['retrieval_ms'] for r in rows),2),
            estimated_usd=round(statistics.mean(r['usd'] for r in rows),8))
    return out


if __name__=='__main__':
    print(json.dumps(profile(ROOT/'frozen/answers.jsonl'),indent=2))
