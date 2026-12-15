import os
from pathlib import Path
"""Exploratory full-test retrieval comparison with cell traversal disabled."""
import asyncio
import json
from unittest.mock import patch
from corpus import ROOT, questions
import graph_engine
import engine
from evaluate import retry_graph


async def no_cells(*args, **kwargs):
    return []


async def run():
    folder=Path(os.getenv('SPECTRA_RESULTS',ROOT/'frozen'))
    traces={(r['id'],r['arm']):r['ids'] for r in map(json.loads,(folder/'retrieval.jsonl').read_text().splitlines())}
    path=Path(os.getenv('SPECTRA_AUDIT_DIR',folder))/'no-cells.jsonl'
    temp=path.with_suffix('.partial')
    prior=[json.loads(row) for row in temp.read_text().splitlines()] if temp.exists() else []
    subset=questions()
    assert [r['id'] for r in prior]==[r[0] for r in subset[:len(prior)]]
    try:
        with patch.object(graph_engine,'_lookup_cells',no_cells),temp.open('a') as out:
            for index,(i,q,_,_) in enumerate(subset[len(prior):],len(prior)+1):
                seeds,_=await engine.rank(q,'graph_off')
                if seeds!=traces[i,'graph_off']:
                    raise ValueError('Seed ranking changed')
                ids,_=await retry_graph(engine.rank,q,'graph')
                out.write(json.dumps(dict(id=i,ids=ids))+'\n')
                out.flush()
                if index%25==0:print(index,flush=True)
        temp.replace(path)
    finally:
        await graph_engine.close()


def summarize():
    folder=Path(os.getenv('SPECTRA_RESULTS',ROOT/'frozen'))
    traces={(r['id'],r['arm']):r['ids'] for r in map(json.loads,(folder/'retrieval.jsonl').read_text().splitlines())}
    records=[json.loads(row) for row in (Path(os.getenv('SPECTRA_AUDIT_DIR',folder))/'no-cells.jsonl').read_text().splitlines()]
    cohort=questions()
    assert [r['id'] for r in records]==[r[0] for r in cohort]
    result={}
    for k in [1,3,5]:
        pairs=[(target in row['ids'][:k],target in traces[i,'graph'][:k]) for (i,_,_,target),row in zip(cohort,records)]
        result[k]=dict(disabled=sum(a for a,b in pairs),enabled=sum(b for a,b in pairs),
                       gains=pairs.count((False,True)),losses=pairs.count((True,False)))
    return result


if __name__=='__main__':
    import sys
    if '--replay' not in sys.argv:
        asyncio.run(run())
    print(summarize())
