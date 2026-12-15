"""SelfGraph ingestion of source-row references. No questions or labels are read."""
import asyncio, json, os, sys
from pathlib import Path
import flat
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'spectra-v2'))
from corpus import load_docs,sha

def records():
    tables=flat.build(load_docs())
    rows=[]
    for name,doc in sorted(tables.items()):
        for n,row in enumerate(flat._rows(doc)):
            if not row or 'shadow fading' not in row[0].lower():continue
            for ref in sorted({m[1] for x in row if (m:=flat.REFERENCE.fullmatch(x))}):
                if ref in tables:
                    rows.append([name,n,ref,doc['id'],tables[ref]['id'],' | '.join(row)])
    return rows

async def main():
    rows=records()
    assert rows
    ns='spectra-reference-'+sha(json.dumps(rows))[:16]
    os.environ['SPECTRA_GRAPH_NAMESPACE']=ns
    import graph_engine as g
    assert g._NAMESPACE==ns
    db=g._connection()
    nodes,links,lines={},[],[]
    for name,n,ref,src,dst,quote in rows:
        a_id,b_id,row_id="passage:"+src,"passage:"+dst,"referencerow:"+src+"-"+str(n)
        for key,kind,label in [(a_id,'Passage',src),(row_id,'ReferenceRow',name),(b_id,'Passage',dst)]:
            nodes[key]=dict(id=key,type=kind,name=label)
        line=f'Table {name} | {quote}'
        lines.append(line)
        for a,rel,b in [(a_id,'HAS_ROW',row_id),(row_id,'REFERENCES_TABLE',b_id)]:
            links.append(dict(from_entity=a,to_entity=b,type=rel,evidence=[dict(quote=line)]))
    try:
        if await db.entities.get('passage:'+rows[0][3]) is None:
            await db.insert.text('\n'.join(lines),source_id=ns,facts=dict(entities=list(nodes.values()),relations=links),replace_source=True)
        query="""MATCH (p:Entity)-[r:RELATES]->(s:Entity)-[t:RELATES]->(d:Entity)
        WHERE p.id IN $keys AND NOT p.ns <> $ns AND r.is_current = true AND t.is_current = true
        AND NOT r.etype <> 'HAS_ROW' AND NOT t.etype <> 'REFERENCES_TABLE'
        RETURN p.name AS src, s.name AS tab, d.name AS dst"""
        res=await db.run_cypher(query,dict(keys=[g._storage_key('passage:'+r[3]) for r in rows],ns=ns))
        paths=sorted([r['src'],r['tab'],r['dst']] for r in res.rows)
        assert paths==sorted([src,name,dst] for name,n,ref,src,dst,quote in rows)
        (HERE/'paths.json').write_text(json.dumps(dict(namespace=ns,paths=paths),indent=2)+'\n')
        print(len(paths),'two-hop paths verified')
    finally:await g.close()

if __name__=='__main__':asyncio.run(main())
