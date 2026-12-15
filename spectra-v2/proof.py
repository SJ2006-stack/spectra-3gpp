"""Judge-facing examples drawn only from archived observations, never live inference."""
import json
from functools import lru_cache
from hashlib import sha256
from corpus import ROOT, questions, sha
from engine import BY_ID, context
from evaluate import norm

CASES = [
    ('000608', 'win', 'The matched control ranked the table fifth. Only three excerpts reach the reader. Following the row and column brought it to first place, and the reader cited that table.'),
    ('01ef7b', 'win', 'The fast-fading clause points to Table 7.5-4. Following that reference moved the table from fourth to third, just inside the reader budget. Look under 20 clusters.'),
    ('11676c', 'loss', 'The control returned the reference value alone. The graph answer added conditions, so it failed exact match. SPECTRA strict scoring counts that loss.'),
    ('6749e7', 'disputed', 'Read the 50 PRB row under 30 m. The reference uses the 1.5 m value. All methods returned 99.95, which scores as a miss. The retrieved graph cell was also misaligned at 50 m. The reader used the table to answer.'),
]


@lru_cache(maxsize=1)
def cases():
    archive=ROOT/'frozen'
    config=json.loads((archive/'answers-config.json').read_text())
    fingerprint=sha(json.dumps(config,sort_keys=True))
    trace=(archive/'answers.jsonl').read_bytes()
    trace_sha256=sha256(trace).hexdigest()[:12]
    lookup={}
    for line in trace.splitlines():
        row=json.loads(line)
        lookup[row['id'],row['arm']]=row
    cohort=questions('test',245)
    out=[]
    for prefix,kind,reason in CASES:
        [(i,q,g,t)]=[item for item in cohort if item[0].startswith(prefix)]
        source=BY_ID[t]
        example=dict(id=i,question=q,gold=g,source=' · '.join((source['title'].split(' - ')[0],
            source['release'],source['text'].split(':')[0])),table=source['table'],
            version='V2 · '+config['model'],model=config['model'],trace_sha256=trace_sha256,
            kind=kind,explanation=reason)
        for key,arm in [('graph','graph'),('control','graph_off'),('vector','vector')]:
            r=lookup[i,arm]
            if (r['fingerprint']!=fingerprint or r['question']!=q or r['model']!=example['model'] or
                sha(context(r['ids'],q))!=r['context_sha256']):
                raise ValueError('Recorded evidence mismatch')
            rank=r['ids'].index(t)+1 if t in r['ids'] else None
            example[key]=dict(answer=r['answer'],path=r['path'],rank=rank,
                cited=bool(rank and rank-1 in r['citations']),
                exact=r['status']=='ok' and norm(r['answer'])==norm(g))
        out.append(example)
    return out


@lru_cache(maxsize=1)
def recovered():
    """Inspect all recorded top-three recoveries, including those without answers."""
    records=json.loads((ROOT/'frozen'/'replayed-wins.json').read_text())
    items=[]
    for record in records:
        target=record['target']
        before=record['original_control']
        after=record['original_graph']
        doc=BY_ID[target]
        from engine import label
        items.append(dict(id=record['id'],question=record['question'],
            before=before.index(target)+1 if target in before else None,
            after=after.index(target)+1,source=doc['title'].split(' - ')[0]+' · '+label(doc),
            route=[label(BY_ID[token]) if token in BY_ID else token for token in record['route']],
            same=after==record['replay_graph']))
    return items
