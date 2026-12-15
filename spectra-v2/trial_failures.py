"""Offline paired counts. Literal presence in the reference is a proxy for visibility."""
from collections import Counter
import json
import re

import corpus
import engine
from evaluate import norm

ARMS = ('graph', 'graph_off')


def snapshot(path):
    data = path.read_bytes()
    for line in data.split(b'\n')[:-1]:
        yield json.loads(line)


def literal(value, text):
    return bool(re.search(r'(?<!\w)(?<!\d\.)' + re.escape(norm(value)) +
                          r'(?!\w|\.\d)', norm(text)))


def visibility(row, question, gold, target):
    ids = row['ids'][:3]
    if target not in ids:
        return 'missed'
    if corpus.sha(engine.context(ids, question)) != row.get('context_sha256'):
        return 'unverified_context'
    doc = engine.BY_ID[target]
    visible = engine.context([target], question).partition('] ')[2]
    if literal(gold, visible):
        return 'present'
    source = '\n'.join(doc[k] for k in ('title', 'section', 'text', 'table'))
    return 'clipped' if literal(gold, source) else 'no_source_literal'


def report(rows, labels):
    pairs = {}
    fingerprints = set()
    for row in rows:
        arm = row['arm']
        if arm in ARMS:
            pair = pairs.setdefault(row['id'], {})
            fingerprints.add(row.get('fingerprint'))
            if arm in pair or len(fingerprints) > 1:
                raise ValueError('Duplicate arm or mixed runs')
            pair[arm] = row
    counts = {arm: Counter() for arm in ARMS}
    paired = Counter(pairs=0)
    for key, question, gold, target in labels:
        pair = pairs.get(key, {})
        if len(pair) != 2 or not gold.strip():
            continue
        paired['pairs'] += 1
        scores = {}
        for arm, row in pair.items():
            ids = row['ids'][:3]
            cited = target in ids and ids.index(target) in row['citations']
            exact = row['status'] == 'ok' and norm(row['answer']) == norm(gold)
            scores[arm] = dict(exact=exact, verified=exact and cited)
            outcome = ('exact' if exact else 'abstain' if row['status'] == 'abstain'
                       else 'wrong' if row['status'] == 'ok' else 'error')
            evidence = visibility(row, question, gold, target)
            counts[arm].update([outcome, evidence, evidence + '_' + outcome])
            counts[arm]['reference_cited'] += cited
            counts[arm]['verified'] += exact and cited
        for metric, graph in scores['graph'].items():
            off = scores['graph_off'][metric]
            result = 'tie' if graph == off else 'win' if graph else 'loss'
            paired[metric + '_' + result] += 1
    return dict(paired=paired, **counts)


if __name__ == '__main__':
    print(json.dumps(report(snapshot(corpus.ROOT/'results'/'answers.jsonl'),
                            corpus.questions()), indent=2))
