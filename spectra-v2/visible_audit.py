"""Aggregate only. Numeric agreement alone does not establish equivalence."""
from collections import Counter
from decimal import Decimal
import json
import re

import corpus
from trial_failures import ARMS, norm, report, snapshot, visibility

NUMBER = re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?')


def parts(value):
    text = norm(value).replace('−', '-')
    return (tuple(map(Decimal, NUMBER.findall(text))),
            ''.join(NUMBER.sub('#', text).split()))


def category(row, gold, target):
    if row['status'] != 'ok':
        return 'abstain' if row['status'] == 'abstain' else 'error'
    if norm(row['answer']) == norm(gold):
        return 'exact'
    if row['ids'][:3].index(target) not in row['citations']:
        return 'reference_not_cited'
    actual, a = parts(row['answer'])
    expected, b = parts(gold)
    if actual == expected and a == b:
        return 'formatting'
    if actual and expected:
        return 'different_numbers' if actual != expected else 'same_numbers_other_text'
    return 'other'


def audit(rows, labels, limit=231):
    rows = list(rows)
    arms = {}
    for row in rows:
        if row['arm'] in ARMS:
            arms.setdefault(row['id'], {})[row['arm']] = row
    selected = [q for q in labels if q[2].strip() and
                len(arms.get(q[0], {})) == len(ARMS)][:limit]
    baseline = report(rows, selected)['graph']
    counts = Counter()
    for key, question, gold, target in selected:
        row = arms[key]['graph']
        if visibility(row, question, gold, target) == 'present':
            counts[category(row, gold, target)] += 1
    exact = counts.pop('exact', 0)
    misses = sum(counts.values())
    assert exact == baseline['present_exact'] and misses == baseline['present'] - exact
    return dict(pairs=len(selected), visible=baseline['present'], exact=exact,
                misses=misses, categories=counts)


if __name__ == '__main__':
    path = corpus.ROOT / 'frozen/answers.jsonl'
    print(json.dumps(audit(snapshot(path), corpus.questions()), indent=2))
