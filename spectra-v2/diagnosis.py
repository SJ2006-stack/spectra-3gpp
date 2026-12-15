"""Aggregate diagnostics for complete, labeled test pairs. No ranking changes."""
from collections import Counter, defaultdict
from pathlib import Path
import json
from corpus import questions,ARMS
from evaluate import norm,f1


def report(path):
    records=defaultdict(dict)
    for line in Path(path).read_text().splitlines(keepends=True):
        if line.endswith('\n'):
            row=json.loads(line)
            records[row['id']][row['arm']]=row
    scores=Counter()
    for i,_,g,t in questions():
        if not g.strip() or set(records[i])!=set(ARMS):
            continue
        scores['n']+=1
        for arm,r in records[i].items():
            ok=r['status']=='ok' and norm(r['answer'])==norm(g)
            scores[arm]+=int(ok)
            if arm!='graph':
                continue
            scores['graph_cells']+=int(bool(r.get('executed_cell')))
            scores['graph_verified']+=int(bool(r.get('cell_verified')))
            if ok:
                continue
            docs=r['ids'][:3]
            if t not in docs:
                reason='source_absent'
            elif r['status']!='ok':
                reason='abstention'
            elif docs.index(t) not in r['citations']:
                reason='wrong_source'
            else:
                reason='cited_but_not_exact'
            scores[reason]+=1
    return dict(scores)


if __name__=='__main__':
    import sys
    for p in sys.argv[1:]:
        print(p,report(p))
