import asyncio
import engine
import packing
import trial_ask
import trial_windows
from trial_reader import fallback

Q = 'What is the mean throughput for Case 3 with 4 Mbps offered traffic per cell?'
DOC = dict(id='example', title='TR', release='R1', section='S', text='Table 1: Cases',
           table="""| Offered Traffic Per Cell [Mbps] | 2 | 4 |
| Aerial UE Ratio Case | Case 3 | Case 3 |
| Mean throughput [Mbps] | 1.50 | 3.70 |""")


def test_hint_never_becomes_answer(monkeypatch):
    original = packing.compact
    monkeypatch.setitem(engine.BY_ID, DOC['id'], DOC)
    async def ask(q, arm):
        assert packing.compact is trial_windows.compact
        return dict(status='abstain',answer='Insufficient evidence',raw_answer='UNKNOWN',
                    citations=[],evidence=[DOC])
    monkeypatch.setattr(engine,'ask',ask)
    out = asyncio.run(trial_ask.run(Q, 'graph'))
    assert packing.compact is original
    assert out['answer']=='Insufficient evidence' and out['citations']==[]
    assert out['review_hint']['coordinates']==dict(doc_id='example',row=2,col=2)
    assert out['review_hint']['candidate']=='3.70'
    assert trial_ask.review_hint(Q, dict(out,status='ok')) is None


def test_no_hidden_or_ambiguous_suggestion(monkeypatch):
    monkeypatch.setitem(engine.BY_ID,'a',DOC)
    monkeypatch.setitem(engine.BY_ID,'b',dict(DOC,id='b'))
    assert fallback(Q,['a','b'],'UNKNOWN',-1) is None
    assert fallback(Q,['a'],'9.0',0) is None
    monkeypatch.setattr(packing,'compact',lambda *_: 'Table 1')
    assert fallback(Q,['a'],'UNKNOWN',-1) is None


def test_corpus_window_invariants():
    for doc in engine.DOCS:
        rows = engine.parse_table(doc['table'])
        text = trial_windows.compact(doc,engine.DEFAULT)
        assert len(text.encode()) <= packing.BYTE_LIMIT
        if rows:
            headers = rows[:packing._header_count(rows)]
            assert all(packing._line(row) in text.splitlines() for row in headers)
        else:
            assert text == packing.compact(doc,engine.DEFAULT)


def test_paired_trial_uses_one_read_for_identical_context(monkeypatch):
    import trial_paired
    calls = []
    async def read(q,source):
        calls.append(source)
        return 'UNKNOWN',-1,1,1
    monkeypatch.setattr(engine,'HOSTED',False)
    monkeypatch.setattr(engine,'read',read)
    ids = [d['id'] for d in engine.DOCS if not d['table']][:3]
    pair = asyncio.run(trial_paired.compare(Q,'graph',ids))
    assert len(calls)==1
    assert pair['trial']==pair['baseline']
    assert pair['trial']['raw_citation']==-1
