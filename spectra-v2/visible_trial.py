"""Compare prompts on the same training evidence. Runs separately from official evaluation."""
import argparse
import asyncio
import json
from unittest.mock import patch

import engine
from corpus import ROOT, sha
from evaluate import norm
from trial_reader import cohort


async def pair(q, ids, candidate, reverse=False):
    context=engine.context(ids,q)
    prompts=[('original',engine.SYSTEM),('candidate',candidate)]
    outputs={}
    for name,prompt in (reversed(prompts) if reverse else prompts):
        if engine.HOSTED:
            await asyncio.sleep(4.1)
        for attempt in range(4):
            try:
                with patch.object(engine,'SYSTEM',prompt):
                    answer,citation,inputs,outputs_n=await engine.read(q,context)
                break
            except engine.httpx.HTTPStatusError as error:
                response=error.response
                if response.status_code not in (429,503) or 'PerDay' in response.text or attempt==3:
                    raise
                print('Backoff',response.status_code,flush=True)
                await asyncio.sleep(10*(attempt+1))
        outputs[name]=dict(answer=answer,citation=citation,inputs=inputs,outputs=outputs_n,
                           prompt_sha256=sha(prompt))
    return dict(model=engine.MODEL,context_sha256=sha(context),ids=ids,outputs=outputs)


async def run(limit, resume=False):
    from visible_prompt import SYSTEM
    directory=ROOT/'reader-study'
    directory.mkdir(exist_ok=True)
    path=directory/'visible-prompt.jsonl'
    prior=[]
    if resume:
        from visible_report import summarize
        prior=[json.loads(line) for line in path.read_text().splitlines()]
        summarize(prior)
        if len(prior)>limit or any(r['model']!=engine.MODEL for r in prior):
            raise ValueError('Incompatible prompt checkpoint')
    with path.open('a' if resume else 'x') as f:
        n=0
        for i,q,g,t,ids in cohort():
            if not g.strip():
                continue
            if n==limit:
                break
            if n<len(prior):
                if prior[n]['id']!=i or prior[n]['ids']!=ids:
                    raise ValueError('Changed retrieval or order')
                n+=1
                continue
            result=await pair(q,ids,SYSTEM,n%2)
            result['id']=i
            for output in result['outputs'].values():
                citation=output['citation']
                ok=0<=citation<len(ids) and 'UNKNOWN' not in output['answer'].upper()
                output['exact']=ok and norm(output['answer'])==norm(g)
                output['verified']=output['exact'] and ids[citation]==t
            print(json.dumps(result),file=f,flush=True)
            n+=1
            if n==limit:
                break


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--limit',type=int,choices=range(1,366),metavar='1..365',required=True)
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args()
    asyncio.run(run(args.limit,args.resume))
