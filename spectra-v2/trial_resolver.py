"""Bound the effect of removing the graph-only resolver without calling the reader."""
import asyncio
from collections import Counter
import json
from unittest.mock import patch

import corpus
import engine
from evaluate import norm
from trial_failures import snapshot


def observed(result):
    return tuple(result[k] for k in ('answer','status','citations','cell_verified','highlight'))


async def alternatives(row):
    if not row['executed_cell'] or not row['cell_verified']:
        return {(row['answer'],tuple(row['citations']))}
    q = row['question']
    ids = row['ids']
    assert corpus.sha(engine.context(ids,q)) == row['context_sha256']
    outcomes = set()
    # Raw citation was not saved. Keep every possibility consistent with the trace.
    for citation in (-1,0,1,2):
        async def rank(*args):
            return ids, {}
        async def read(*args):
            return row['raw_answer'], citation, 0, 0
        with patch.object(engine,'rank',rank), patch.object(engine,'read',read):
            with patch('execute_cells.resolve',return_value=row['executed_cell']):
                original = await engine.ask(q,'graph')
            if observed(original) != observed(row):
                continue
            with patch('execute_cells.resolve',return_value=None):
                off = await engine.ask(q,'graph')
            outcomes.add((off['answer'],tuple(off['citations'])))
    if not outcomes:
        raise ValueError('No consistent raw citation for '+row['id'])
    return outcomes


async def audit(path):
    rows = {(r['id'],r['arm']):r for r in snapshot(path)}
    counts = Counter()
    for i,q,g,t in corpus.questions():
        if not g.strip() or (i,'graph') not in rows or (i,'graph_off') not in rows:
            continue
        graph = rows[i,'graph']
        control = rows[i,'graph_off']
        assert graph['fingerprint']==control['fingerprint']
        counts['pairs']+=1
        counts['visible_hits']+=bool(graph['executed_cell'])
        opts = await alternatives(graph)
        counts['ambiguous']+=len(opts)>1
        for key, row in [('graph',graph),('control',control)]:
            exact = row['status']=='ok' and norm(row['answer'])==norm(g)
            counts[key]+=exact
            counts[key+'_cited']+=exact and any(row['ids'][n]==t for n in row['citations'])
        for cited in (False,True):
            scores = [bool(c) and norm(a)==norm(g) and (not cited or graph['ids'][c[0]]==t) for a,c in opts]
            prefix = 'without_resolver'+('_cited' if cited else '')
            counts[prefix+'_min']+=min(scores)
            counts[prefix+'_max']+=max(scores)
    return dict(counts)


if __name__ == '__main__':
    for folder in ['frozen','results']:
        path = corpus.ROOT/folder/'answers.jsonl'
        if path.exists():
            print(folder,json.dumps(asyncio.run(audit(path))))
