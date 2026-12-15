import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
from adjacency import Adjacency
from graph_engine import _CELL_TRAVERSAL


def test_all_owners_and_duplicate_edges_retained():
    graph=AsyncMock()
    graph.run_cypher.side_effect=[SimpleNamespace(rows=rows) for rows in [
        [dict(k=1,passage=p,table_address="T",table_id="table:t") for p in ["one","two"]],
        [dict(k=1,rk=2,row_label="r",row_doc="row")],
        [dict(rk=2,ck=3,value="300",cell_id="cell:3")]*2,
        [dict(ck=3,column_label="c",column_doc="col")]]]
    result=asyncio.run(Adjacency(graph).run_cypher(_CELL_TRAVERSAL.format(seek="t.id IN $keys"),dict(keys=[1],ns="test")))
    assert [row["passage"] for row in result.rows]==["one","two"]*2
    assert all(row["value"]=="300" for row in result.rows)
