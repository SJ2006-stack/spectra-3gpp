"""Gemini 3.1 train-only adapter for the ablation smoke test."""
import asyncio
import json
import os
from pathlib import Path
import httpx
import ablation_grid as grid
import graph_engine
from adjacency import Adjacency
from corpus import questions, ROOT,sha

MODEL='gemini-3.1-flash-lite'
OUT=ROOT/'reader-study'


async def main():
    OUT.mkdir(exist_ok=True)
    cache=OUT/'grid-raw.jsonl'
    saved={r['key']:r for r in map(json.loads,cache.read_text().splitlines())} if cache.exists() else {}
    key=Path(os.environ['GEMINI_KEY_FILE']).read_text().strip()
    async def read(model,question,source,k):
        assert model==MODEL
        system=grid.system_prompt(k)
        prompt='QUESTION: '+question+'\n'+source
        identifier=sha(json.dumps([model,system,prompt]))
        if identifier in saved:
            return saved[identifier]['raw']
        if len(saved)>=80:
            raise RuntimeError('Pilot cap')
        request=dict(systemInstruction={'parts':[{'text':system}]},
                     contents=[{'role':'user','parts':[{'text':prompt}]}],
                     generationConfig=dict(temperature=0,maxOutputTokens=85,seed=42))
        for attempt in range(4):
            await asyncio.sleep(4.2+10*attempt)
            async with httpx.AsyncClient(timeout=45,trust_env=False) as client:
                result=await client.post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
                    headers={'x-goog-api-key':key},json=request)
            if result.status_code not in (429,503) or 'PerDay' in result.text:
                break
        result.raise_for_status()
        data=result.json()
        raw=data['candidates'][0]['content']['parts'][0]['text']
        row=dict(key=identifier,raw=raw,tokens=data['usageMetadata']['totalTokenCount'])
        saved[identifier]=row
        with cache.open('a') as f:
            print(json.dumps(row),file=f)
        return raw
    try:
        graph_engine._graph=Adjacency(graph_engine._connection())
        cohort=[q for q in questions('train') if q[2].strip()][:8]
        report=await grid.run(MODEL,cohort,read)
        report['calls']=len(saved)
        (OUT/'train-grid.json').write_text(json.dumps(report,indent=2))
    finally:
        await graph_engine.close()


if __name__=='__main__':
    asyncio.run(main())
