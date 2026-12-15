"""Capture training-only HydraDB hits before the visibility gate."""
import asyncio
import json
from corpus import ROOT,questions
import engine
import graph_engine
from adjacency import Adjacency
from execute_cells import resolve
from evaluate import retry_graph


async def main():
    path=ROOT/'reader-study/train-hits.jsonl'
    path.parent.mkdir(exist_ok=True)
    cohort=questions('train',80)
    prior=[json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    assert [r['id'] for r in prior]==[i for i,*_ in cohort[:len(prior)]]
    graph_engine._graph=Adjacency(graph_engine._connection())
    try:
        with path.open('a') as f:
            for i,q,_,_ in cohort[len(prior):]:
                async def rank():
                    evidence=[]
                    ids,_=await engine.rank(q,'graph',evidence)
                    return ids[:3],await resolve(q,ids[:3],engine.BY_ID,evidence)
                ids,hit=await retry_graph(rank)
                print(json.dumps(dict(id=i,ids=ids,hit=hit)),file=f,flush=True)
    finally:
        await graph_engine.close()


if __name__=='__main__':
    asyncio.run(main())
