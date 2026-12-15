"""Execute the four joins with bounded one-hop reads, preserving path multiplicity."""
from collections import defaultdict
from types import SimpleNamespace
from cell_batches import CellBatches
from graph_engine import _CELL_TRAVERSAL

class Adjacency(CellBatches):
    async def run_cypher(self,query,params):
        if query!=_CELL_TRAVERSAL.format(seek='t.id IN $keys'):
            return await super().run_cypher(query,params)
        async def edges(start,end,kind,keys,projection,reverse=False):
            query=f"""MATCH ({start}:Entity)-[e:RELATES]->({end}:Entity)
            WHERE {end if reverse else start}.id IN $keys AND NOT e.etype <> '{kind}'
            AND e.is_current = true { 'AND NOT p.ns <> $ns' if start=='p' else ''}
            RETURN {projection}"""
            keys=sorted(set(keys))
            for offset in range(0,len(keys),96):
                result=await self._read(query,dict(ns=params['ns'],keys=keys[offset:offset+96]))
                for row in result.rows:
                    yield row
        owners=defaultdict(list)
        async for a in edges('p','t','CONTAINS_TABLE',params['keys'],'t.id AS k,p.name AS passage,t.name AS table_address,t.sid AS table_id',True):
            owners[a['k']].append(dict(passage=a['passage'],table_address=a['table_address'],table_id=a['table_id']))
        rows=defaultdict(list)
        async for a in edges('t','r','HAS_ROW',owners,'t.id AS k,r.id AS rk,r.name AS row_label,r.doc AS row_doc'):
            for owner in owners[a['k']]:
                rows[a['rk']].append(dict(owner,row_label=a['row_label'],row_doc=a['row_doc']))
        cells=defaultdict(list)
        async for a in edges('r','c','HAS_CELL',rows,'r.id AS rk,c.id AS ck,c.name AS value,c.sid AS cell_id'):
            for row in rows[a['rk']]:
                cells[a['ck']].append(dict(row,value=a['value'],cell_id=a['cell_id']))
        out=[]
        async for a in edges('c','h','IN_COLUMN',cells,'c.id AS ck,h.name AS column_label,h.doc AS column_doc'):
            for cell in cells[a['ck']]:
                out.append(dict(cell,column_label=a['column_label'],column_doc=a['column_doc']))
        return SimpleNamespace(rows=out)
