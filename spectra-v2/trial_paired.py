"""Isolated training-only A/B run. Each variant uses all arms without graph-only answer replacement."""
import asyncio
import json
from unittest.mock import patch

import corpus
import engine
import execute_cells
import graph_engine
import packing
import trial_windows
from evaluate import norm


async def compare(q, arm, ids):
    async def fixed_rank(*args):
        return ids, {}

    cache = {}
    original = engine.read
    async def reader(question, source):
        if source not in cache:
            if engine.HOSTED:
                await asyncio.sleep(4.1)
            cache[source] = await original(question,source)
        return cache[source]

    out = {}
    with patch.object(engine,'rank',fixed_rank), patch.object(engine,'read',reader), \
            patch.object(execute_cells,'resolve',return_value=None):
        for name,packer in [('baseline',packing.compact),('trial',trial_windows.compact)]:
            with patch.object(packing,'compact',packer):
                result = await engine.ask(q,arm)
                source = engine.context(ids,q)
                out[name] = {k:result[k] for k in ('answer','status','citations','context_sha256','raw_answer')}
                out[name]['raw_citation'] = cache[source][1]
    return out


async def main(limit):
    path = corpus.ROOT/'reader-study'/'paired.jsonl'
    path.parent.mkdir(exist_ok=True)
    try:
        with path.open('x') as f:
            for i,q,g,t in corpus.questions('train')[850:850+limit]:
                for arm in corpus.ARMS:
                    ids,_ = await engine.rank(q,arm)
                    pair = await compare(q,arm,ids)
                    for row in pair.values():
                        exact = row['status']=='ok' and norm(row['answer'])==norm(g)
                        row['exact'] = exact if g.strip() else None
                        row['verified'] = (exact and any(ids[c]==t for c in row['citations'])) if g.strip() else None
                    print(json.dumps(dict(id=i,arm=arm,ids=ids,model=engine.MODEL,pair=pair)),file=f,flush=True)
    finally:
        await graph_engine.close()


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--limit',type=int,required=True,choices=range(1,369),metavar='1..368')
    asyncio.run(main(parser.parse_args().limit))
