"""Isolated table-reader evaluation on the final 368 training questions."""
import json
from collections import Counter
from unittest.mock import patch
import engine
import packing
import trial_coordinates
import trial_windows
from trial_value import refine
from corpus import questions
from evaluate import norm
from rerank import rerank


def cohort():
    rows = questions('train')[850:]
    index = engine.retriever()
    index.warm([q for _,q,_,_ in rows])
    for i,q,g,t in rows:
        ids = rerank(q,index.rank(q,'graph_off',10),engine.BY_ID)[:3]
        yield i,q,g,t,ids


def fallback(question, ids, answer, citation):
    """Only suggest a unique visible cell following an explicit abstention."""
    if answer.strip().upper() not in ('', 'UNKNOWN'):
        return None
    matches = []
    for n, key in enumerate(ids[:3]):
        doc = engine.BY_ID[key]
        result = trial_coordinates.extract(question, doc)
        if result:
            value, r, c = result
            rows = engine.parse_table(doc['table'])
            if engine.visible_match(dict(id=key,row=r,col=c,value=rows[r][c]),ids,question):
                matches.append((refine(question,doc,r,c,value),n,dict(doc_id=key,row=r,col=c)))
    return matches[0] if len(matches)==1 else None


def measure():
    counts = Counter()
    losses = []
    for i,q,g,t,ids in cohort():
        if not g.strip():
            continue
        counts['labeled'] += 1
        if not engine.BY_ID[t]['table']:
            continue
        counts['table'] += 1
        counts['retrieved'] += t in ids
        before = engine.check_cells(q,ids,'',-1)
        visible = t in ids and norm(g) in norm(packing.compact(engine.BY_ID[t],q))
        with patch.object(packing,'compact',trial_windows.compact):
            for key in ids:
                assert len(packing.compact(engine.BY_ID[key],q).encode()) <= packing.BYTE_LIMIT
            if before:
                _,_,mark = before
                r,c,key = mark['row'],mark['col'],mark['doc_id']
                raw = engine.parse_table(engine.BY_ID[key]['table'])[r][c]
                counts['prior_cell_hidden'] += not engine.visible_match(
                    dict(id=key,row=r,col=c,value=raw),ids,q)
            after = engine.check_cells(q,ids,'',-1)
            extra = None if after else fallback(q,ids,'',-1)
            now = t in ids and norm(g) in norm(packing.compact(engine.BY_ID[t],q))
        if visible and not now:
            losses.append(i)
        counts['literal_before'] += visible
        counts['literal_after'] += now
        counts['literal_gains'] += now and not visible
        counts['literal_losses'] += visible and not now
        for name,cell in [('before',before),('windows',after),('fallback_only',extra),('combined',after or extra)]:
            if cell:
                counts[name+'_attempts'] += 1
                counts[name+'_right_source'] += ids[cell[1]] == t
                counts[name+'_exact_cited'] += ids[cell[1]] == t and norm(cell[0]) == norm(g)
    print(json.dumps(dict(counts,lost_question_ids=losses),indent=2,sort_keys=True))


if __name__ == '__main__':
    measure()
