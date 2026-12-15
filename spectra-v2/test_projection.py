import asyncio
import json
import pytest
import graph_engine as g
from projection import load, Projection
from projection_lookup import RowIndex
from fast_cells import CellIndex

from corpus import ROOT


def test_mismatched_projection(tmp_path):
    path=tmp_path/'bad.json'
    path.write_text(json.dumps(dict(namespace='another corpus')))
    with pytest.raises(ValueError, match='namespace'):
        load(path)


def test_grouped_selector_preserves_paths(monkeypatch):
    records=[]
    for item in json.loads((ROOT/'frozen/batch-paths.json').read_text()):
        hit=item['hit']
        path=hit['path']
        def doc(**props):
            return json.dumps(dict(properties_json=json.dumps(props)))
        records.append(dict(table_key=1,row_key=hit['row'],passage=hit['id'],
            table_address='7.3.5.1.1-1',table_id='table:38.811/7.3.5.1.1-1',
            row_doc=doc(index=hit['row'],is_data=1,key_label='SCS'),column_doc=doc(index=hit['col']),
            cell_id='tablecell:'+hit['id']+'/0/0',row_label=path[2],column_label=path[6],value=hit['value']))
    proj=Projection(g._NAMESPACE,[],[],cells=CellIndex(records))
    monkeypatch.setattr(g,'_graph',proj)
    proj.index=RowIndex(records)
    proj.original_lookup=g._lookup_cells
    for q in ['60 kHz '+records[1]['column_label'].split(' / ')[0], '60 kHz '+records[1]['column_label'], 'TR 38.811 30 kHz '+records[0]['column_label'],
              'TR 38.999 30 kHz '+records[0]['column_label'], 'No match']:
        expected=asyncio.run(g._lookup_cells(q,24,{1}))
        assert asyncio.run(proj.lookup(q,24,{1}))==expected
        if q.startswith('60'):
            assert expected
