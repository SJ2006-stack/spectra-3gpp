"""Offline comparison of the frozen graph and graph_off rankings."""
import hashlib
import json
from collections import Counter, defaultdict

from corpus import DATA, ROOT, questions


def audit(rows, gold):
    pairs = defaultdict(dict)
    for row in rows:
        arm, q = row['arm'], row['id']
        if arm not in ('graph', 'graph_off'):
            continue
        ids = row['ids']
        if (q not in gold or arm in pairs[q] or row['status'] != 'ok'
                or len(ids) != 5 or len(set(ids)) != 5):
            raise ValueError((q, arm))
        pairs[q][arm] = row

    counts = defaultdict(Counter)
    changes = []
    for q, source in gold.items():
        if len(pairs[q]) != 2:
            raise ValueError(f'Incomplete pair {q}')
        seeds = pairs[q]['graph_off']['ids']
        graph = pairs[q]['graph']
        ids, path = graph['ids'], graph['graph_path']
        if path and path[-1] != ids[0]:
            raise ValueError(f'Wrong endpoint {q}')
        if len(path) == 5 and (path[0] not in seeds or path[0] == ids[0]):
            raise ValueError(f'Invalid crossing {q}')
        label = ' → '.join(path[1:7:2]) if path else 'No recorded path'
        before, after = source in seeds[:3], source in ids[:3]
        for key in (label, 'Total'):
            counts[key].update(n=1, crossing=len(path) == 5, seed_only=set(ids[:3]) <= set(seeds),
                               first_out=ids[0] not in seeds, wins=after and not before,
                               losses=before and not after, both=before and after,
                               first_win=not before and source == ids[0],
                               new_win=after and source not in seeds)
        if before != after:
            def rank(items):
                return items.index(source) + 1 if source in items else '>5'
            changes.append((q, rank(seeds), rank(ids), label))
    return counts, changes


def frozen():
    folder = ROOT / 'frozen'
    trace = folder / 'retrieval.jsonl'
    expected = next(line.split()[0] for line in (folder/'SHA256SUMS').read_text().splitlines()
                    if line.split()[-1] == trace.name)
    manifest = json.loads((DATA/'manifest.json').read_text())
    for file, digest in [(trace, expected), *((DATA/name, manifest['files'][name])
                                             for name in ('queries.parquet', 'test.parquet'))]:
        if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Checksum mismatch {file}')
    gold = {q: source for q, _, _, source in questions()}
    if list(gold) != manifest['test_order'] or len(gold) != 523:
        raise ValueError('Unexpected test split')
    return audit(map(json.loads, trace.read_text().splitlines()), gold)


def report(counts, changes):
    total = counts['Total']
    lines = ['# What changed at the three-passage cutoff?', '',
             f"Graph recovered {total['wins']} additional reference passages and lost "
             f"{total['losses']} across {total['n']} paired test questions versus graph_off. "
             f"Both hit on {total['both']}. Of the wins, {total['wins']-total['new_win']} "
             f"promoted a seed from rank four or five and {total['new_win']} brought the "
             "reference in from outside the five seeds.", '',
             '## Recorded path to the first result', '',
             '| Relations | Questions | All top 3 seeded | First outside seeds | Wins | Losses | Wins with reference first |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for label in sorted(counts, key=lambda k: (k == 'Total', k)):
        c = counts[label]
        lines.append(f"| {label} | {c['n']} | {c['seed_only']} | {c['first_out']} | "
                     f"{c['wins']} | {c['losses']} | {c['first_win']} |")
    lines.extend(['', f"{total['crossing']} first-result paths crossed between distinct passages. "
                  f"{total['seed_only']} questions kept all three results within the seed pool.", '',
                  'The five graph_off results are the expansion seeds. A clause or table-reference '
                  'crossing connects two distinct passages, which can both be seeds. Cell paths '
                  'show table structure. Direct table and term paths start at the question. '
                  'Seed membership alone says nothing about whether graph scoring changed the order.', '',
                  'Only rank one has a path field. For wins at ranks two and three the reference route '
                  'is unknown. A missing path at rank one leaves other candidates unobserved. '
                  'Fusion also scores ten base candidates, so outside the five seeds does not imply '
                  'absent from the base ranking. These descriptive groups cannot isolate individual '
                  'edge effects or establish answer accuracy.', '',
                  '## Changed questions', '',
                  '| Question ID | graph_off reference rank | Graph reference rank | Graph first-result relations |',
                  '|---|---:|---:|---|'])
    lines.extend(f'| {q} | {a} | {b} | {label} |' for q, a, b, label in changes)
    lines.extend(['', 'Run `python graph_audit.py` from the project root. The script checks the frozen '
                  'retrieval log and local Parquet inputs against their manifests. See '
                  '[paired estimates](../frozen/paired-top3.json) for source-cluster uncertainty.', ''])
    return '\n'.join(lines)


if __name__ == '__main__':
    (ROOT/'docs/graph-audit.md').write_text(report(*frozen()))
