"""Paired source recovery at the reader's three-passage cutoff."""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from corpus import ROOT, questions


def compare(folder):
    rows = {}
    for line in (folder / 'retrieval.jsonl').read_text().splitlines():
        row = json.loads(line)
        rows[row['id'], row['arm']] = row['ids'][:3]
    output = {}
    for baseline in ('vector', 'graph_off'):
        groups = defaultdict(list)
        changes = []
        for i, _, _, source in questions():
            diff = int(source in rows[i, 'graph']) - int(source in rows[i, baseline])
            groups[source].append(diff)
            changes.append(diff)
        # Sample whole reference passages to keep related questions together.
        rng = np.random.default_rng(2026)
        clusters = list(groups.values())
        samples = rng.integers(len(clusters), size=(5000, len(clusters)))
        sums = np.array(list(map(sum, clusters)))
        sizes = np.array(list(map(len, clusters)))
        delta = sums[samples].sum(axis=1) / sizes[samples].sum(axis=1)
        output[baseline] = dict(n=len(changes), source_groups=len(groups),
            wins=changes.count(1), losses=changes.count(-1), ties=changes.count(0),
            delta=sum(changes)/len(changes), ci95=np.quantile(delta,[.025,.975]).tolist())
    return output


if __name__ == '__main__':
    import sys
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'frozen'
    report=json.dumps(compare(folder),indent=2)
    (folder/'paired-top3.json').write_text(report+'\n')
    print(report)
