import engine
import evaluate


def test_outcomes_distinguish_rank_citation_and_accuracy():
    case={'id':'a','scores':dict.fromkeys(evaluate.ARMS,None)}
    rows={('a',arm):dict(ids=['x','y'],citations=[0],status='ok') for arm in evaluate.ARMS}
    evaluate.outcomes(case,rows,'y')
    assert case['outcomes']['graph']==dict(rank=2,cited=False,correct=None,status='ok')


def test_visible_graph_evidence_rejects_changed_values():
    item=engine.example()
    doc=item['evidence'][0]
    hit=dict(id=doc['id'],row=item['highlight']['row'],col=2,value='300')
    assert engine.visible_match(hit,[doc['id']],engine.DEFAULT)
    assert not engine.visible_match({**hit,'value':'999'},[doc['id']],engine.DEFAULT)
    assert not engine.visible_match(hit,[],engine.DEFAULT)


def test_verified_path_uses_only_returned_graph_rows(monkeypatch):
    import asyncio
    import execute_cells
    import graph_engine
    def forbid():
        raise AssertionError('resolver made a second graph request')
    monkeypatch.setattr(graph_engine,'_connection',forbid)
    ids=[engine.example()['evidence'][0]['id']]
    assert asyncio.run(execute_cells.resolve(engine.DEFAULT,ids,engine.BY_ID,[])) is None
