import proof


def test_examples_are_trace_backed():
    a,b,c,d=proof.cases()
    for win in (a,b):
        assert win['graph']['exact'] and win['graph']['cited']
        assert not win['control']['exact'] and not win['vector']['exact']
    assert (a['control']['rank'],a['graph']['rank'])==(5,1)
    assert (b['control']['rank'],b['graph']['rank'])==(4,3)
    assert c['control']['exact'] and not c['graph']['exact']
    assert d['gold']=='99.62' and d['graph']['answer']=='99.95'
    assert '99.62 | 99.95' in d['table']


def test_complete_recovery_set():
    import json
    from corpus import ROOT,questions
    folder=ROOT/'frozen'
    traces={(r['id'],r['arm']):r['ids'] for r in map(json.loads,(folder/'retrieval.jsonl').read_text().splitlines())}
    expected={i for i,_,_,t in questions() if t not in traces[i,'graph_off'][:3] and t in traces[i,'graph'][:3]}
    records=proof.recovered()
    assert len(records)==len(expected)==19
    assert expected=={r['id'] for r in records}
    assert all(r['same'] and r['route'] and r['after']<=3 for r in records)
    for r in json.loads((folder/'replayed-wins.json').read_text()):
        assert r['original_control']==traces[r['id'],'graph_off']
        assert r['original_graph']==traces[r['id'],'graph']


def test_case_provenance_matches_frozen_trace():
    import json
    from hashlib import sha256
    from corpus import ROOT

    trace = (ROOT/'frozen'/'answers.jsonl').read_bytes()
    rows = {(row['id'], row['arm']): row for row in map(json.loads, trace.splitlines())}
    for case in proof.cases():
        assert case['trace_sha256'] == sha256(trace).hexdigest()[:12]
        for arm in ('graph', 'graph_off', 'vector'):
            row = rows[case['id'], arm]
            assert case['question'] == row['question']
            assert case['model'] == row['model']
