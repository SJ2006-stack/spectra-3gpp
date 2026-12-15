import os
from pathlib import Path
"""Post-hoc inspection of the frozen top-three recoveries. No reader calls."""
import asyncio
import json
from adjacency import Adjacency
from corpus import ROOT, questions
import engine
import graph_engine
from evaluate import retry_graph


async def replay():
    frozen = ROOT / 'frozen'
    traces = {(r['id'],r['arm']):r['ids'] for r in
              map(json.loads,(frozen/'retrieval.jsonl').read_text().splitlines())}
    graph_engine._graph=Adjacency(graph_engine._connection())
    records=[]
    try:
        for i,q,_,target in questions():
            old=traces[i,'graph_off']
            new=traces[i,'graph']
            if target not in new[:3] or target in old[:3]:
                continue
            ids,paths=await retry_graph(engine.rank,q,'graph')
            route=paths.get(target,[])
            records.append(dict(id=i, question=q, target=target,
                original_control=old, original_graph=new, replay_graph=ids,
                same_order=ids==new, route=route))
            print(len(records),i,ids==new,route[1:2],flush=True)
        output=Path(os.getenv('SPECTRA_AUDIT_DIR',frozen))/'replayed-wins.json'
        output.write_text(json.dumps(records,indent=2,ensure_ascii=False)+'\n')
    finally:
        await graph_engine.close()


if __name__=='__main__':
    asyncio.run(replay())
