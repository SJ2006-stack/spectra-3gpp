"""Paired test harness. Only questions reach retrieval. Scoring rejoins reference answers by ID."""
import argparse
import asyncio
from collections import Counter
import json
import math
import os
from pathlib import Path
import random
import re
import statistics as stats
import time
import unicodedata

import corpus
from corpus import ARMS, ROOT, questions, sha
import engine
import graph_engine

RESULTS=Path(os.getenv('SPECTRA_RESULTS',ROOT/'results'))


def norm(s):
    return ' '.join(unicodedata.normalize('NFKC',s).casefold().strip().rstrip('.').split())


def f1(a,b):
    x,y=(Counter(re.findall(r'[+-]?\d+(?:\.\d+)?|[^\W\d_]+|[%°]', norm(s))) for s in (a,b))
    return 2*sum((x&y).values())/max(1,sum(x.values())+sum(y.values()))


def config():
    sources=['execute_cells.py','extract.py','rerank.py','fusion.py','reader_prompt.py','packing.py','gemini.py','engine.py','corpus.py','graph_engine.py','retrieval.py','data/manifest.json']
    return dict(model=engine.MODEL, prompt=sha(engine.SYSTEM), options=({"temperature":0,"maxOutputTokens":85,"seed":42} if engine.HOSTED else engine.OPTIONS),
                files={f:sha((ROOT/f).read_text()) for f in sources})


def validate(rows, population, retrieval):
    seen=set()
    fingerprints=set()
    for r in rows:
        k=(r['id'],r['arm'])
        if k in seen or r['arm'] not in ARMS or r['id'] not in population:
            raise ValueError('Duplicate or unexpected trace record')
        seen.add(k)
        if r['question']!=population[r['id']][0]:
            raise ValueError('Wrong prompt')
        if any(not math.isfinite(r[x]) or r[x]<0 for x in ('usd','latency_ms')):
            raise ValueError('Invalid measurement')
        fingerprints.add(r['fingerprint'])
        if r['status']=='error':
            continue
        ids=r['ids']
        if len(set(ids))!=5 or len(ids)!=5 or any(i not in engine.BY_ID for i in ids):
            raise ValueError('Invalid passage IDs')
        if sha(engine.context(ids,r["question"]))!=r['context_sha256']:
            raise ValueError('Source content has changed')
        if not retrieval and r['status']=='ok' and (not r['answer'] or not r['citations'] or
              any(i not in range(3) for i in r['citations'])):
            raise ValueError('Missing answer or invalid citation')
        if r['arm']!='graph' and r.get('graph_candidates'):
            raise ValueError('Graph evidence leaked to control')
    if len(fingerprints)!=1 or len(seen)!=len(population)*4:
        raise ValueError('Unmatched comparisons')


def paired(data,metric):
    result={}
    for baseline in ARMS[:-1]:
        d={i:int(v[metric])-int(data[baseline][i][metric]) for i,v in data['graph'].items() if v[metric] is not None}
        if not d: continue
        rng=random.Random(2026)
        vals=list(d.values())
        samples=sorted(sum(rng.choices(vals,k=len(vals)))/len(vals) for _ in range(2000))
        result[baseline]={'delta':stats.mean(vals),'ci95':[samples[49],samples[1949]],
              'wins':[i for i,v in d.items() if v==1],'losses':[i for i,v in d.items() if v==-1],'ties':vals.count(0)}
    return result


def outcomes(case,rows,target):
    case['outcomes']={}
    for arm in ARMS:
        row=rows[case['id'],arm]
        ids=row.get('ids',[])
        idx=ids.index(target) if target in ids else None
        case['outcomes'][arm]=dict(rank=None if idx is None else idx+1,
            cited=idx is not None and idx in row.get('citations',[]),status=row['status'],
            correct=case['scores'][arm])
    del case['scores']


def summarize(rows, split, n, retrieval=False):
    pop={i:(q,g,t) for i,q,g,t in questions(split,n)}
    validate(rows,pop,retrieval)
    data={arm:{} for arm in ARMS}
    for r in rows:
        q,g,target=pop[r['id']]
        ids=r.get('ids',[])
        ok=r['status']=='ok'
        a=r.get('answer','')
        idx=ids.index(target)+1 if target in ids else 0
        hit=bool(idx and idx-1 in r.get('citations',[]))
        scores=dict(recall1=int(idx==1),recall3=int(0<idx<=3),recall5=int(idx>0),mrr5=1/idx if idx else 0,
            mean_ms=r['latency_ms'],mean_usd=r['usd'],error_rate=int(r['status']=='error'),
            graph_linked=int(bool(r.get('graph_path'))))
        if not retrieval:
            scores.update(accuracy=int(ok and norm(a)==norm(g)) if g.strip() else None,
                raw_accuracy=int(norm(r.get('raw_answer',''))==norm(g)) if g.strip() else None,
                f1=(f1(a,g) if ok else 0) if g.strip() else None,
                citation_recall=int(hit),verified_accuracy=int(ok and hit and norm(a)==norm(g)) if g.strip() else None,
                abstain_rate=int(r['status']=='abstain'))
        data[r['arm']][r['id']]=scores
    name=f'Telco-DPR · {split}'+(' subset' if n<len(questions(split)) else '')
    metrics=dict(n=len(pop),valid_gold=sum(bool(g.strip()) for _,g,_ in pop.values()),split=name,arms={},
                 cases=[],paired=paired(data,'recall5' if retrieval else 'accuracy'),model=rows[0]['model'])
    for arm,per in data.items():
        out=metrics['arms'][arm]={}
        for key in next(iter(per.values())):
            vals=[v[key] for v in per.values() if v[key]!=None]
            out[key]=stats.mean(vals) if vals else None
        out['p95_ms']=sorted(v['mean_ms'] for v in per.values())[math.ceil(.95*len(per))-1]
    if not retrieval:
        lookup={(r['id'],r['arm']):r for r in rows}
        for i,(q,g,target) in pop.items():
            case=dict(id=i,question=q,gold=g or 'No label',answers={a:lookup[i,a]['answer'] for a in ARMS},
                      scores={a:bool(data[a][i]['accuracy']) if g.strip() else None for a in ARMS})
            outcomes(case,lookup,target)
            metrics['cases'].append(case)
    return metrics


async def retry_graph(operation,*args):
    """Repeat only read-only graph lookups that hit HydraDB's transaction timeout."""
    for attempt in range(4):
        try:
            return await operation(*args)
        except graph_engine.SelfGraphError as exc:
            transient = any(reason in str(exc).lower() for reason in (
                'query timeout', 'query stream deadline elapsed'))
            if not transient or attempt==3:
                raise
            print('Retrying timed-out graph lookup',attempt+1,flush=True)
            await asyncio.sleep(2**attempt)


async def execute(args):
    corpus.check()
    results=RESULTS
    results.mkdir(exist_ok=True)
    retrieval=args.retrieval
    prefix='retrieval' if retrieval else 'answers'
    path=results/(prefix+'.jsonl')
    if not args.replay:
        if not await graph_engine.ready():
            raise RuntimeError('Run make index first')
        from adjacency import Adjacency as CellBatches
        if not isinstance(graph_engine._connection(),CellBatches):
            graph_engine._graph=CellBatches(graph_engine._connection())
        subset=questions(args.split,args.limit)
        if not subset: raise ValueError('Empty split')
        cfg=config()
        fp=sha(json.dumps(cfg,sort_keys=True))
        cached=[]
        if args.resume and path.exists():
            cached=[json.loads(line) for line in path.read_text().splitlines()]
            if any(r['fingerprint']!=fp for r in cached): raise ValueError('Code changed. Start a clean run.')
        done={(r['id'],r['arm']) for r in cached}
        (results/(prefix+'-config.json')).write_text(json.dumps(cfg,indent=2))
        # Shared pre-encoded query vectors for all arms. Timings are warm index measurements.
        engine.retriever().warm([q for _,q,_,_ in subset])
        workers=int(os.getenv('SPECTRA_WORKERS','4' if engine.HOSTED else '1'))
        engine.LOCK=asyncio.Semaphore(workers)
        queue=asyncio.Queue()
        for i,q,_,_ in subset:
            order=list(ARMS)
            random.Random(i).shuffle(order)
            for arm in order:
                if (i,arm) not in done:
                    queue.put_nowait((i,q,arm))
        with path.open('a' if args.resume else 'w') as f:
            gate=asyncio.Lock()
            next_request=0.0
            async def worker():
                nonlocal next_request
                while not queue.empty():
                    i,q,arm=queue.get_nowait()
                    started=time.perf_counter()
                    if retrieval:
                        ids,paths=await retry_graph(engine.rank,q,arm)
                        row=dict(ids=ids,latency_ms=(time.perf_counter()-started)*1000,
                            status='ok',usd=0,graph_candidates=len(paths),graph_path=paths.get(ids[0],[]),
                            context_sha256=sha(engine.context(ids,q)))
                    else:
                        for attempt in range(8):
                            try:
                                if engine.HOSTED:
                                    async with gate:
                                        await asyncio.sleep(max(0,next_request-time.monotonic()))
                                        next_request=time.monotonic()+4.1
                                row=await retry_graph(engine.ask,q,arm)
                                break
                            except (engine.httpx.HTTPError,KeyError,IndexError) as exc:
                                code=getattr(getattr(exc,'response',None),'status_code',0)
                                if code in (400,401,403,404) or attempt==7:
                                    raise
                                if code==429:
                                    details=exc.response.json().get("error",{}).get("details",[])
                                    quotas=[v.get("quotaId","") for d in details for v in d.get("violations",[])]
                                    if any("PerDay" in x for x in quotas):
                                        raise RuntimeError("Daily quota exhausted")
                                    print(quotas,flush=True)
                                print("Provider backoff",code,flush=True)
                                await asyncio.sleep(min(60,5*2**attempt))
                        row['ids']=[d['id'] for d in row.pop('evidence')]
                    row.update(id=i,arm=arm,question=q,model=engine.MODEL,fingerprint=fp)
                    f.write(json.dumps(row,ensure_ascii=False)+'\n')
                    f.flush()
                    done.add((i,arm))
                    if len(done)%20==0: print(len(done),flush=True)
            await asyncio.gather(*(worker() for _ in range(1 if retrieval else workers)))
    rows=[json.loads(line) for line in path.read_text().splitlines()]
    saved=json.loads((results/(prefix+'-config.json')).read_text())
    fingerprint=sha(json.dumps(saved,sort_keys=True))
    if saved['files']!=config()['files']:
        raise ValueError('Implementation or dataset has changed since this run')
    if any(row['fingerprint']!=fingerprint or row['model']!=saved['model'] for row in rows):
        raise ValueError('Trace does not match recorded configuration')
    report=summarize(rows,args.split,args.limit,retrieval)
    output=results/('retrieval.json' if retrieval else 'metrics.json')
    temp=output.with_suffix('.tmp')
    temp.write_text(json.dumps(report,indent=2,ensure_ascii=False))
    temp.replace(output)
    print(report['arms'])


async def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--split',choices=['train','test'],default='test')
    parser.add_argument('--limit',type=int,default=12)
    parser.add_argument('--replay',action='store_true')
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--retrieval',action='store_true')
    args=parser.parse_args()
    try:
        await execute(args)
    finally:
        await graph_engine.close()


if __name__=='__main__':
    asyncio.run(main())
