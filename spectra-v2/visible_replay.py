"""Exploratory replay on the whole original cohort, including successes.

No fresh model generations. Baseline is the stored answer, not the raw LLM output.
"""
import json
from collections import Counter

import corpus
import engine
import packing
from evaluate import norm
from trial_failures import snapshot, visibility


def propose(q, docs, answer, citations, status):
    from visible_binding import select
    from visible_format import restore
    if status not in ('ok','abstain'):
        return answer, citations
    windows = [packing.compact(doc,q) for doc in docs]
    if status=='ok' and len(citations)==1:
        n=citations[0]
        if docs[n]['table']:
            return restore(q,docs[n],windows[n],answer), citations
        return answer,citations
    if status!='abstain':
        return answer,citations
    candidates=[]
    for n,(doc,window) in enumerate(zip(docs,windows)):
        if not doc['table']:
            continue
        cell=select(q,doc,window)
        if cell:
            value,r,c=cell
            rows=engine.parse_table(doc['table'])
            headers=rows[:packing._header_count(rows)]
            if (0<=r<len(rows) and 0<=c<len(rows[r]) and value.strip()
                    and all(packing._line(x) in window.splitlines() for x in [*headers,rows[r]])):
                candidates.append((value,[n]))
    return candidates[0] if len(candidates)==1 else (answer,citations)


def replay(path):
    data={}
    for row in snapshot(path):
        key=row['id'],row['arm']
        if key in data:
            raise ValueError('Duplicate response')
        data[key]=row
    if len({r['fingerprint'] for r in data.values()})!=1:
        raise ValueError('Mixed results')
    counts={a:Counter() for a in corpus.ARMS}
    for i,q,g,t in [x for x in corpus.questions() if x[2].strip()][:231]:
        for arm in corpus.ARMS:
            r=data[i,arm]
            ids=r['ids'][:3]
            if r['question']!=q or corpus.sha(engine.context(ids,q))!=r['context_sha256']:
                raise ValueError('Source mismatch')
            a,c=propose(q,[engine.BY_ID[k] for k in ids],r['answer'],r['citations'],r['status'])
            before=r['status']=='ok' and norm(r['answer'])==norm(g)
            after=bool(c) and norm(a)==norm(g)
            v=visibility(r,q,g,t)=='present'
            stats=counts[arm]
            stats['n']+=1
            stats['visible_misses']+=v and not before
            stats['changed']+=(a,c)!=(r['answer'],r['citations'])
            stats['before']+=before
            stats['after']+=after
            stats['gained']+=after and not before
            stats['lost']+=before and not after
            stats['visible_recovered']+=v and after and not before
            stats['verified_before']+=before and ids[r['citations'][0]]==t
            stats['verified_after']+=after and ids[c[0]]==t
    return counts


if __name__=='__main__':
    print(json.dumps(replay(corpus.ROOT/'frozen/answers.jsonl'),indent=2))
