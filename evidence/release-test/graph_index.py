"""Index document observations in an isolated SelfGraph namespace, without evaluation inputs."""
import asyncio
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter
from lookup import key

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'records.jsonl'
def digest(data):
    return sha256(data.encode()).hexdigest()

def entities(row):
    address=key(row)
    edition=f"{row['spec']}@{row['version']}"
    aid='address:'+digest(address)
    vid='edition:'+digest(edition)
    oid='observation:'+digest(address+'@'+edition)
    return [dict(id=aid,type='Address',name=address),
            dict(id=oid,type='Observation',name=row['value']),
            dict(id=vid,type='Edition',name=row['version'],properties={'url':row['url']})]


async def build():
    raw=SOURCE.read_text()
    records=list(map(json.loads,raw.splitlines()))
    namespace='spectra-editions-'+digest('v1'+raw)[:16]
    os.environ['SPECTRA_GRAPH_NAMESPACE']=namespace
    sys.path.insert(0,str(ROOT.parents[1]/'spectra-v2'))
    import graph_engine as g
    assert g._NAMESPACE==namespace and g._graph is None
    db=g._connection()
    groups=defaultdict(list)
    for r in records:
        groups[key(r)].append(r)
    assert len({(key(r),r['version']) for r in records})==len(records)
    start=perf_counter()
    try:
        block=list(groups)
        for i in range(0,len(block),20):
            batch=block[i:i+20]
            marker=f"batch:{i}"
            if await db.entities.get(marker) is not None:
                continue
            nodes,edges,text={},[],[]
            for address in batch:
                for r in groups[address]:
                    a,o,v=entities(r)
                    for n in (a,o,v):
                        nodes[n['id']]=n
                    line=f"3GPP TR {r['spec']} v{r['version']} Table {r['table']} | {r['row_path']} | {r['col_path']} | {r['value']}"
                    text.append(line)
                    for src,rel,tgt in [(a,'HAS_OBSERVATION',o),(o,'IN_EDITION',v)]:
                        edges.append(dict(from_entity=src['id'],to_entity=tgt['id'],type=rel,evidence=[dict(quote=line)]))
            nodes[marker]=dict(id=marker,type='Batch',name=f'Batch {i}')
            await db.insert.text('\n'.join(text),source_id=f'{namespace}:{i}',facts=dict(entities=list(nodes.values()),relations=edges),replace_source=True)
            print('Indexed',min(i+20,len(block)),flush=True)
        loaded=perf_counter()
        query="""MATCH (a:Entity)-[r:RELATES]->(o:Entity)-[s:RELATES]->(v:Entity)
        WHERE a.id IN $keys AND NOT a.ns <> $ns AND r.is_current = true AND s.is_current = true
        AND NOT r.etype <> 'HAS_OBSERVATION' AND NOT s.etype <> 'IN_EDITION'
        RETURN a.name AS address, o.name AS value, v.name AS version, v.doc AS version_doc"""
        snapshot=defaultdict(list)
        for i in range(0,len(block),20):
            rows=(await db.run_cypher(query,dict(ns=namespace,keys=[g._storage_key('address:'+digest(a)) for a in block[i:i+20]]))).rows
            for r in rows:
                url=g._entity_properties(r['version_doc'])['url']
                snapshot[r['address']].append(dict(version=r['version'],value=r['value'],url=url))
        for address, entries in snapshot.items():
            entries.sort(key=lambda r:r['version'])
        expected={a:sorted([{k:r[k] for k in ('version','value','url')} for r in rows],key=lambda r:r['version']) for a,rows in groups.items()}
        if snapshot!=expected:
            raise ValueError(f"Graph readback differs from source: {len(snapshot)} addresses, expected {len(groups)}")
        result=dict(namespace=namespace,sha256=digest(raw),index=snapshot)
        (ROOT/'traversals.json').write_text(json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2)+'\n')
        print(len(records),'records verified, build/reuse and readback seconds',round(loaded-start,2),round(perf_counter()-loaded,2))
    finally:
        await g.close()

if __name__=='__main__':
    asyncio.run(build())
