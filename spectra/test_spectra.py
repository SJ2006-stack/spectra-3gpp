import pytest
import corpus
import engine
import evaluate


def test_snapshot():
    corpus.check()


def test_cell_requires_both_axes_and_visible_source():
    ids=[engine.example()['evidence'][0]['id']]
    assert engine.verify_cell(engine.DEFAULT,ids)[:2]==('300 kHz',0)
    assert engine.verify_cell(engine.DEFAULT.replace('60','120'),ids)[0]=='600 kHz'
    assert engine.verify_cell(engine.DEFAULT.replace('type 2','type 1'),ids)[0]=='120 kHz'
    assert engine.verify_cell(engine.DEFAULT.replace('60','65'),ids) is None
    assert engine.verify_cell(engine.DEFAULT,[]) is None


def test_invalid_evidence_is_rejected():
    ids=list(engine.BY_ID)[:5]
    row=dict(id='x',arm='vector',question='q',usd=0,latency_ms=1,fingerprint='a',
             ids=ids,status='ok',context_sha256='bad')
    with pytest.raises(ValueError,match='Source content'):
        evaluate.validate([row],{'x':('q','a',ids[0])},True)


def test_units_matter():
    assert evaluate.norm(' 300 KHZ.')==evaluate.norm('300 kHz')
    assert evaluate.norm('300 MHz')!=evaluate.norm('300 kHz')
