"""Review sample assumptions against recorded, source-checked HydraDB paths."""
import asyncio
import json

from corpus import ROOT, sha
from engine import BY_ID
from retrieval import parse_table

FILE = ROOT/'frozen'/'review-paths.json'
TABLE = '7.3.5.1.1-1'
# Synthetic assumptions, not test labels. One scenario deliberately omits the column.
SCENARIOS = (('A01',60,2,120), ('A02',30,1,60), ('A03',60,None,120))


async def capture():
    import graph_engine
    records=[]
    try:
        for scs,kind in ((60,2),(30,1),(60,1)):
            q=f'3GPP TR 38.811 Table {TABLE} SCS {scs} kHz configuration type {kind}'
            hits=await graph_engine.lookup_cells(q,limit=100)
            matches=[h for h in hits if h['col']==kind and h['path'][2].casefold()==f'{scs} khz']
            if len(matches)!=1:
                raise ValueError(f'Expected a unique match for {q}, got {len(matches)}')
            h=matches[0]
            records.append(dict(scs=scs,kind=kind,hit=h,query=q,table_hash=sha(BY_ID[h['id']]['table'])))
        review(records)
        FILE.write_text(json.dumps(records,indent=2)+'\n')
    finally:
        await graph_engine.close()


def review(records=None):
    if records is None:
        records=json.loads(FILE.read_text())
    verified={}
    for rec in records:
        h=rec['hit']
        doc=BY_ID[h['id']]
        table=parse_table(doc['table'])
        r,c=h['row'],h['col']
        key=rec['scs'],rec['kind']
        path=h['path']
        if (sha(doc['table'])!=rec['table_hash'] or not doc['text'].startswith('Table '+TABLE+':')
            or '38.811' not in doc['title'] or not 2<=r<len(table) or c not in (1,2)
            or table[r][0]!=str(key[0]) or c!=key[1] or table[1][c]!=f'Configuration type {c}'
            or table[r][c]!=h['value'] or path[4]!=h['value'] or path[-1]!=h['id']
            or path[2].casefold()!=f'{key[0]} khz' or table[1][c] not in path[6]
            or path[1:6:2]!=['HAS_ROW','HAS_CELL','IN_COLUMN'] or key in verified):
            raise ValueError('Graph path does not match source table')
        verified[key]=(doc,table,r,h)
    items=[]
    for identifier,scs,kind,proposed in SCENARIOS:
        options=[verified[scs,k] for k in ([kind] if kind else [1,2])]
        doc,table,r,h=options[0]
        values=[o[3]['value']+' kHz' for o in options]
        status='ambiguous' if not kind else 'match' if str(proposed)==h['value'] else 'conflict'
        source=f"3GPP TR 38.811 · {doc['release']} · Table {TABLE}"
        items.append(dict(id=identifier,parameter='Minimum supported coherence bandwidth',
            scenario=f"{scs} kHz SCS · "+(f"Configuration type {kind}" if kind else "Configuration unspecified"),
            proposed=f'{proposed} kHz',observed=' or '.join(values),source=source,
            quote=' | '.join(table[1])+'\n'+' | '.join(table[r])+'\nBandwidth in kHz',
            path=h['path'][:-1] if kind else [h['path'][0],'HAS_ROW',h['path'][2],*[f"Type {o[3]['col']} → {o[3]['value']} kHz" for o in options]],
            status=status))
    return dict(items=items)


if __name__=='__main__':
    asyncio.run(capture())
