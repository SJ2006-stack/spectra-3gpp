import engine
import pytest


def test_ambiguous_cells_are_not_used(monkeypatch):
    import extract
    docs=[d['id'] for d in engine.DOCS if d['table']][:3]
    monkeypatch.setattr(extract,'extract',lambda *args: ('42',1,1))
    assert engine.check_cells('Which quantity applies?',docs,'',-1) is None


def test_single_visible_cell_has_source_coordinates(monkeypatch):
    import extract
    docs=[d['id'] for d in engine.DOCS if d['table']][:3]
    def select(q,d,v,a):
        if d['id']==docs[1]:
            return '42',1,1
    monkeypatch.setattr(extract,'extract',select)
    value,idx,mark=engine.check_cells('Which quantity applies?',docs,'',-1)
    assert (value,idx,mark['doc_id'])==('42',1,docs[1])


def test_controls_bypass_reranker(monkeypatch):
    import asyncio
    import rerank
    class Fake:
        def rank(self,q,arm,n):
            return list(engine.BY_ID)[:n]
    monkeypatch.setattr(engine,'retriever',Fake)
    monkeypatch.setattr(rerank,'rerank',lambda *args:pytest.fail('unexpected reranking'))
    for arm in ('vector','hybrid'):
        assert asyncio.run(engine.rank('example',arm))==(list(engine.BY_ID)[:5],{})
