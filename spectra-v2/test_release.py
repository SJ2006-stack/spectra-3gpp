import json
import app
import proof
from corpus import ROOT
from paired_retrieval import compare


def test_recorded_experience(monkeypatch):
    monkeypatch.setenv('SPECTRA_RECORDED','1')
    response=app.metrics()
    assert response['partial']
    assert (response['n'],response['valid_gold'],response['retrieval']['n'])==(245,241,523)
    assert len(app.review()['items'])==3
    assert len(app.recorded_proof()['cases'])==4
    assert len(app.recorded_proof()['recovered'])==19


def test_paired_counts():
    folder=ROOT/'frozen'
    report=compare(folder)
    assert report==json.loads((folder/'paired-top3.json').read_text())
    assert report['graph_off']['wins']==19 and report['graph_off']['losses']==0


def test_cell_ablation():
    from ablate_cells import summarize
    assert summarize()[3] == dict(disabled=400, enabled=414, gains=15, losses=1)
