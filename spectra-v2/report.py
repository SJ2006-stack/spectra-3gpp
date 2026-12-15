"""Read complete paired groups from an append-only evaluation without changing it."""
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from corpus import ARMS, questions, sha
from evaluate import summarize


@lru_cache(maxsize=2)
def snapshot(directory,version,revision):
    directory=Path(directory)
    trace=directory/'answers.jsonl'
    cfg=json.loads((directory/'answers-config.json').read_text())
    fingerprint=sha(json.dumps(cfg,sort_keys=True))
    with trace.open() as f:
        rows=[json.loads(line) for line in f if line.endswith('\n')]
    if any(r['fingerprint']!=fingerprint or r['model']!=cfg['model'] for r in rows):
        raise ValueError('Mismatched model or run configuration')
    counts=Counter(r['id'] for r in rows)
    n=0
    for i,*_ in questions():
        if counts[i]!=len(ARMS):
            break
        n+=1
    if not n:
        return dict(n=0,arms={},cases=[],partial=True,split='Waiting for paired answers')
    ids={r[0] for r in questions('test',n)}
    paired=[r for r in rows if r['id'] in ids]
    report=summarize(paired,'test',n)
    report['partial']=n<523
    report['split']=version+' · '+report['split']
    retrieval=directory/'retrieval.json'
    if retrieval.exists():
        report['retrieval']=json.loads(retrieval.read_text())
    return report
