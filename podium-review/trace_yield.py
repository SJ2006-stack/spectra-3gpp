"""Descriptive attribution of recorded retrieval and answer differences. No inference."""
import json
from collections import Counter,defaultdict
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'spectra-v2'))
from full_stats import questions,answer_scores
recorded={w['id'] for w in json.loads((root/'spectra-v2/frozen/replayed-wins.json').read_text())}
out={}
for folder in ['spectra','spectra-v2']:
    rows=list(map(json.loads,(root/folder/'results/answers.jsonl').read_text().splitlines()))
    data={(r['id'],r['arm']):r for r in rows}
    assert len(rows)==len(data)==2092
    groups=defaultdict(Counter)
    examples=[]
    for k,q,g,t in questions():
        a,b=data[k,'graph'],data[k,'graph_off']
        assert a['question']==b['question']==q
        recovered=t in a['ids'][:3] and t not in b['ids'][:3]
        lost=t not in a['ids'][:3] and t in b['ids'][:3]
        if folder=='spectra-v2':
            assert recovered==(k in recorded) and not lost
        if not g:continue
        if not (a.get('context_sha256') and b.get('context_sha256')):
            same=a['ids'][:3]==b['ids'][:3]
            unit='passage order'
        else:
            same=a['context_sha256']==b['context_sha256']
            unit='context hash'
        group='rescued' if recovered else 'lost' if lost else 'same' if same else 'other changes'
        e,v=answer_scores(a,g,t)
        f,u=answer_scores(b,g,t)
        groups[group].update(n=1,graph_exact=e,graph_verified=v,control_exact=f,control_verified=u,verified_wins=int(v>u),verified_losses=int(v<u),graph_cited=int(t in [a['ids'][i] for i in a['citations']]))
        if v!=u:
            examples.append(dict(id=k,group=group,graph_verified=v,question=q,link='https://sj2006-stack.github.io/spectra-3gpp/compare.html#'+k))
    assert sum(c['n'] for c in groups.values())==519
    out[folder]=dict(unit=unit,groups=dict(groups),examples=examples)
    print(folder,unit,dict(groups))
Path(__file__).with_name('trace_yield.json').write_text(json.dumps(out,indent=2)+'\n')
gold_by_id={i:g for i,_,g,_ in questions()}
diffs=[]
for row in json.loads((root/'spectra-v2/docs/neighbor-results.json').read_text())['rows']:
    t=row['target']
    if (t in row['full'][:3]) == (t in row['direct'][:3]):
        continue
    k=row['id']
    a=data[k,'graph']
    assert a['ids']==row['full']
    ranks={name:(row[name].index(t)+1 if t in row[name] else None) for name in ('full','direct','no_ref','control')}
    diffs.append(dict(id=k,question=a['question'],rank=ranks,graph_answer=a['answer'], control_answer=data[k,'graph_off']['answer'],control_verified=answer_scores(data[k,'graph_off'],gold_by_id[k],t)[1],verified=answer_scores(a,gold_by_id[k],t)[1]))
assert len(diffs)==6
Path(__file__).with_name('neighbor_cases.json').write_text(json.dumps(diffs,indent=2)+'\n')
