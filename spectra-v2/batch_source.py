"""Local, source-validated 3GPP TR 38.811 lookups for user-provided rows."""
import asyncio
import json
from corpus import ROOT,sha
from engine import BY_ID
from retrieval import parse_table
from review_desk import TABLE,review

ARCHIVE=ROOT/'frozen'/'batch-paths.json'


def verified(records=None):
    if records is None:
        records=json.loads(ARCHIVE.read_text())
    review(records)
    ids={x['hit']['id'] for x in records}
    if len(ids)!=1:
        raise ValueError('Expected a single mapped table')
    doc=BY_ID[next(iter(ids))]
    table=parse_table(doc['table'])
    coords={(row,col) for row in range(2,len(table)) for col in (1,2)}
    if doc['release']!='Release 15' or {(x['hit']['row'],x['hit']['col']) for x in records}!=coords:
        raise ValueError('Wrong release or incomplete cell set')
    cells=[]
    for rec in records:
        hit=rec['hit']
        cells.append(dict(scs=rec['scs'],kind=rec['kind'],value=int(hit['value']),
                     path=hit['path'],row=hit['row'],col=hit['col']))
    return dict(source=f"3GPP TR 38.811 · {doc['release']} · Table {TABLE}",
                headers=table[:2],rows=table[2:],cells=cells)


async def fetch():
    import graph_engine
    records=[]
    # All CSV rows share one source. Fetch both columns in a single traversal.
    q=f'3GPP TR 38.811 Table {TABLE} SCS 15 kHz 30 kHz 60 kHz 120 kHz'
    hits=await graph_engine.lookup_cells(q,limit=100)
    for scs in (15,30,60,120):
        for kind in (1,2):
            matches=[h for h in hits if h['col']==kind and h['path'][2].casefold()==f'{scs} khz']
            if len(matches)!=1:
                raise ValueError('Missing or ambiguous cell')
            h=matches[0]
            records.append(dict(scs=scs,kind=kind,hit=h,query=q,table_hash=sha(BY_ID[h['id']]['table'])))
    verified(records)
    return records


async def capture():
    import graph_engine
    try:
        records=await fetch()
        ARCHIVE.write_text(json.dumps(records,indent=2)+'\n')
    finally:
        await graph_engine.close()


if __name__=='__main__':
    asyncio.run(capture())
