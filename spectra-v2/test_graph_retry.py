from graph_engine import _CELL_TRAVERSAL
import asyncio
from unittest.mock import AsyncMock
import pytest
from selfgraph.errors import StoreError
from evaluate import retry_graph


@pytest.mark.parametrize('message',['query stream deadline elapsed','cypher_match exceeded query timeout'])
def test_graph_timeout(monkeypatch,message):
    monkeypatch.setattr(asyncio,'sleep',AsyncMock())
    op=AsyncMock(side_effect=[StoreError(message),'done'])
    assert asyncio.run(retry_graph(op))=='done'
    assert op.await_count==2


def test_other_errors_are_not_retried():
    op=AsyncMock(side_effect=StoreError('invalid query'))
    with pytest.raises(StoreError):
        asyncio.run(retry_graph(op))
    assert op.await_count==1


def test_table_batches_preserve_all_rows():
    from cell_batches import CellBatches
    from types import SimpleNamespace
    graph=AsyncMock()
    graph.run_cypher.side_effect=[SimpleNamespace(rows=[1,2]),SimpleNamespace(rows=[3])]
    params={'keys':[5,6],'ns':'test'}
    out=asyncio.run(CellBatches(graph).run_cypher(_CELL_TRAVERSAL.format(seek='t.id IN $keys'),params))
    assert out.rows==[1,2,3]
    assert [call.args[1] for call in graph.run_cypher.call_args_list]==[{'keys':[k],'ns':'test'} for k in [5,6]]
