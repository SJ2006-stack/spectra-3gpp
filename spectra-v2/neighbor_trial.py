"""Rerun graph expansion with shared cell access but no seed-neighbor offers."""
import asyncio, json
from unittest.mock import patch
import engine, graph_engine as graph, projection, packing
from graph_contribution import paired
from corpus import ROOT, questions, sha
from rerank import rerank
from fusion import fuse
from collections import defaultdict
import random

def cluster(rows):
    groups=defaultdict(list)
    for target,a,b in rows: groups[target].append(int(a)-int(b))
    data=[(sum(g),len(g)) for g in groups.values()]
    rng=random.Random(20261215)
    vals=[]
    for _ in range(10000):
        d,n=map(sum,zip(*rng.choices(data,k=len(data))))
        vals.append(d/n)
    vals.sort()
    return [vals[249],vals[9749]]

async def run():
    cases=questions()
    frozen={(r['id'],r['arm']):r for r in map(json.loads,(ROOT/'frozen/retrieval.jsonl').read_text().splitlines())}
    proj,_=projection.load(projection.FILE)
    proj.original_lookup=graph._lookup_cells
    graph._graph=proj
    graph._lookup_cells=proj.lookup
    engine.retriever().warm([q for _,q,_,_ in cases])
    results=[]
    for key,q,_,target in cases:
        base=rerank(q,engine.retriever().rank(q,'graph_off',10),engine.BY_ID)
        assert base[:5]==frozen[key,'graph_off']['ids']
        edges=await graph._seed_edges(base[:5])
        table_keys={e['anchor_key'] for e in edges if e['relation'] in {'CONTAINS_TABLE','REFERENCES_TABLE'}}
        async def shared_cells(question,limit,unused,evidence):
            return await proj.lookup(question,limit,table_keys,evidence)
        async def ranking():
            hits=await graph.expand(q,base[:5],limit=24)
            return fuse(base,{h['id']:h['path'] for h in hits if h['id'] in engine.BY_ID})
        full=await ranking()
        assert full==frozen[key,'graph']['ids']
        with patch.object(graph,'_seed_edges',return_value=[]),patch.object(graph,'_lookup_cells',shared_cells):
            direct=await ranking()
        with patch.object(graph,'_seed_edges',return_value=[e for e in edges if e['relation']!='REFERENCES_TABLE']):
            no_ref=await ranking()
        results.append(dict(id=key,target=target,full=full,direct=direct,no_ref=no_ref,control=base[:5]))
    assert len(results)==523
    out={}
    for name in ['direct','no_ref','control']:
        rows=[(r['target'],r['target'] in r['full'][:3],r['target'] in r[name][:3]) for r in results]
        out[name]=dict(**paired([(a,b) for _,a,b in rows]),ci=cluster(rows))
    print(out)
    (ROOT/'docs/neighbor-results.json').write_text(json.dumps(dict(summary=out,rows=results),indent=1)+'\n')

if __name__=='__main__':asyncio.run(run())
