import asyncio
import engine
from visible_trial import pair
from visible_replay import propose


def test_prompt_only(monkeypatch):
    calls=[]
    original=engine.SYSTEM
    async def read(q,src):
        calls.append((engine.SYSTEM,src))
        return '42',0,12,3
    monkeypatch.setattr(engine,'read',read)
    monkeypatch.setattr(engine,'HOSTED',False)
    ids=list(engine.BY_ID)[:3]
    out=asyncio.run(pair('example',ids,'new prompt',True))
    assert calls==[('new prompt',calls[0][1]),(original,calls[0][1])]
    assert engine.SYSTEM==original and out['ids']==ids


def test_no_ambiguous_override(monkeypatch):
    import visible_binding
    doc=dict(title='TR',section='S',release='R',text='Table',table='| A | B |\n| x | 5 |')
    monkeypatch.setattr(visible_binding,'select',lambda *_:('5',1,1))
    assert propose('q',[doc,doc],'UNKNOWN',[],'abstain')==('UNKNOWN',[])
    assert propose('q',[doc],'UNKNOWN',[],'abstain')==('5',[0])
    assert propose('q',[doc],'8',[0],'ok')==('8',[0])


def test_report_checks_context_and_score(monkeypatch):
    import pytest
    import visible_report
    import visible_prompt
    import corpus
    import reader_prompt
    monkeypatch.setattr(corpus,'questions',lambda split:[('sample','Q','42','target')]*851)
    monkeypatch.setattr(engine,'context',lambda ids,q:'same source')
    def output(prompt,answer):
        return dict(answer=answer,citation=0,inputs=50,outputs=3,
                    prompt_sha256=corpus.sha(prompt),exact=answer=='42',verified=answer=='42')
    row=dict(id='sample',ids=['target','b','c'],context_sha256=corpus.sha('same source'),
             outputs={'original':output(reader_prompt.SYSTEM,'41'),
                      'candidate':output(visible_prompt.SYSTEM,'42')})
    result=visible_report.summarize([row])
    assert result['paired']['wins']==1
    assert result['scores']['candidate']['verified']==1
    row['outputs']['original']['exact']=True
    with pytest.raises(AssertionError):
        visible_report.summarize([row])
    row['context_sha256']='changed'
    with pytest.raises(AssertionError):
        visible_report.summarize([row])


def test_resume_does_not_repeat_saved_questions(tmp_path,monkeypatch):
    import visible_trial
    import corpus
    import visible_report
    import json
    import visible_prompt
    import reader_prompt
    calls=[]
    ids=list(engine.BY_ID)[:3]
    rows=[('x','q','42',ids[0],ids),('y','q','42',ids[0],ids)]
    monkeypatch.setattr(visible_trial,'ROOT',tmp_path)
    monkeypatch.setattr(visible_trial,'cohort',lambda:iter(rows))
    monkeypatch.setattr(corpus,'questions',lambda split:[rows[0][:4]]*850+[r[:4] for r in rows])
    monkeypatch.setattr(engine,'HOSTED',False)
    async def fake(q,src):
        calls.append(engine.SYSTEM)
        return '42',0,3,2
    monkeypatch.setattr(engine,'read',fake)
    asyncio.run(visible_trial.run(1))
    asyncio.run(visible_trial.run(2,True))
    assert calls==[reader_prompt.SYSTEM,visible_prompt.SYSTEM,visible_prompt.SYSTEM,reader_prompt.SYSTEM]
    records=[json.loads(x) for x in (tmp_path/'reader-study'/'visible-prompt.jsonl').read_text().splitlines()]
    assert visible_report.summarize(records)['n']==2
