"""Capture a read-only HydraDB projection with keyed, one-hop reads."""
import asyncio
import json
import time
from collections import defaultdict
from pathlib import Path
import graph_engine as graph
from corpus import ROOT, load_docs, sha
from fast_adjacency import _EDGE_TYPES

FILE = ROOT/'.cache'/('projection-'+sha(graph._NAMESPACE)[:12]+'.json')


async def read(live, keys, relations, fields):
    query = f"""MATCH (s:Entity)-[r:RELATES]->(a:Entity)
    WHERE s.id IN $keys AND r.is_current = true AND r.etype IN $types
    RETURN s.id AS src, a.id AS dst, {fields}"""
    keys = sorted(set(keys))
    for offset in range(0,len(keys),96):
        result = await live.run_cypher(query, {'keys':keys[offset:offset+96],'types':relations})
        for row in result.rows:
            yield row


async def capture():
    start = time.perf_counter()
    if not await graph.ready():
        raise RuntimeError('Missing graph manifest')
    docs = load_docs()
    live = graph._connection()
    keys = [graph._storage_key(graph._passage_id(d['id'])) for d in docs]
    fields = 's.name AS source, a.name AS target, a.sid AS target_id, a.type AS kind, r.etype AS relation'
    edges, entities, owners = [], {}, defaultdict(list)
    async for e in read(live, keys, _EDGE_TYPES, fields):
        k = e.pop('dst')
        entities[k] = dict(key=k, name=e['target'], type=e.pop('kind'))
        e.update(source_key=e.pop('src'),target_key=k)
        edges.append(e)
        if e['relation']=='CONTAINS_TABLE':
            owners[k].append(dict(passage=e['source'],table_key=k,table_address=e['target'],table_id=e['target_id']))
    if {e['source_key'] for e in edges if e['relation']=='IN_SPECIFICATION'} != set(keys):
        raise ValueError('Incomplete projection of passage edges')
    print('structural edges',len(edges),time.perf_counter()-start,flush=True)
    previous=owners
    for relation, fields in [
        ('HAS_ROW','a.name AS row_label, a.doc AS row_doc'),
        ('HAS_CELL','a.name AS value, a.sid AS cell_id'),
        ('IN_COLUMN','a.name AS column_label, a.doc AS column_doc'),
    ]:
        current=defaultdict(list)
        async for e in read(live,previous,[relation],fields):
            src,dst=e.pop('src'),e.pop('dst')
            if relation=='HAS_ROW':
                entities[dst]=dict(key=dst,name=e['row_label'],type='TableRow')
                e['row_key']=dst
            for parent in previous[src]:
                current[dst].append(dict(parent,**e))
        if not current:
            raise RuntimeError('Missing '+relation)
        print(relation,len(current),time.perf_counter()-start,flush=True)
        previous=current
    data=dict(namespace=graph._NAMESPACE,manifest=sha((ROOT/'data/manifest.json').read_text()),
              edges=edges,entities=list(entities.values()),cells=[c for group in current.values() for c in group])
    data['export_s']=round(time.perf_counter()-start,3)
    FILE.parent.mkdir(exist_ok=True)
    temp=FILE.with_suffix('.tmp')
    temp.write_text(json.dumps(data))
    temp.replace(FILE)


async def main():
    try:
        await capture()
    finally:
        await graph.close()


if __name__=='__main__':
    asyncio.run(main())
