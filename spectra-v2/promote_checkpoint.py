"""Validate the 245-question reader checkpoint and stage a new frozen snapshot."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent
READER_FILES = ('answers-config.json', 'answers.jsonl', 'metrics.json')
GRAPH_FILES = (
    'retrieval-config.json',
    'retrieval.jsonl',
    'retrieval.json',
    'no-cells.jsonl',
    'paired-top3.json',
    'review-paths.json',
    'replayed-wins.json',
)
FILES = READER_FILES + GRAPH_FILES
ARMS = ('vector', 'hybrid', 'graph_off', 'graph')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate_reader(files, order, labeled):
    count = len(order)
    config = json.loads(files['answers-config.json'])
    fingerprint = digest(json.dumps(config, sort_keys=True).encode())
    trace = files['answers.jsonl']
    if not trace.endswith(b'\n'):
        raise ValueError('Unterminated reader trace')

    rows = {}
    expected = {(question_id, arm) for question_id in order for arm in ARMS}
    for line in trace.split(b'\n')[:-1]:
        row = json.loads(line)
        key = row['id'], row['arm']
        if key not in expected or key in rows:
            raise ValueError(f'Duplicate or unexpected reader record {key}')
        if row['status'] not in ('ok', 'abstain'):
            raise ValueError(f'Incomplete reader record {key}')
        if row['fingerprint'] != fingerprint or row['model'] != config['model']:
            raise ValueError(f'Reader configuration mismatch for {key}')
        rows[key] = row
    if rows.keys() != expected:
        raise ValueError('Reader trace does not cover all four arms of the manifest prefix')

    metrics = json.loads(files['metrics.json'])
    cases = metrics['cases']
    if (
        metrics['n'] != count
        or metrics['valid_gold'] != labeled
        or metrics['model'] != config['model']
        or set(metrics['arms']) != set(ARMS)
        or [case['id'] for case in cases] != order
    ):
        raise ValueError('Reader metrics do not match the manifest prefix')
    for case in cases:
        for arm in ARMS:
            row = rows[case['id'], arm]
            if case['question'] != row['question'] or case['answers'][arm] != row['answer']:
                raise ValueError(f'Metrics and reader trace disagree for {case["id"]}, {arm}')
    return cases


def stage(destination):
    frozen = ROOT / 'frozen'
    results = ROOT / 'results'
    checkpoint = results / 'checkpoint-245'
    destination = destination.resolve()
    if any(destination.is_relative_to(folder) for folder in (frozen, results)):
        raise ValueError('Choose a staging directory outside frozen and results')

    original = {name: (frozen / name).read_bytes() for name in FILES}
    checksums = {}
    for line in (frozen / 'SHA256SUMS').read_text().splitlines():
        checksum, name = line.split(maxsplit=1)
        if name in checksums or name not in original or digest(original[name]) != checksum:
            raise ValueError(f'Invalid frozen checksum for {name}')
        checksums[name] = checksum
    required_checksums = set(FILES) - {'metrics.json', 'retrieval.json', 'paired-top3.json'}
    if not required_checksums.issubset(checksums):
        raise ValueError('Frozen manifest is missing required checksums')

    promoted = {name: (checkpoint / name).read_bytes() for name in READER_FILES}
    if promoted['answers-config.json'] != original['answers-config.json']:
        raise ValueError('Reader configuration changed')
    if not promoted['answers.jsonl'].startswith(original['answers.jsonl']):
        raise ValueError('Reader trace changed within the frozen prefix')

    test_order = json.loads((ROOT / 'data' / 'manifest.json').read_bytes())['test_order']
    old_cases = validate_reader(original, test_order[:160], labeled=157)
    new_cases = validate_reader(promoted, test_order[:245], labeled=241)
    if old_cases != new_cases[:160]:
        raise ValueError('Reader metrics changed within the frozen prefix')

    staged = {**original, **promoted}
    staged['SHA256SUMS'] = ''.join(
        f'{digest(staged[name])}  {name}\n' for name in sorted(staged)
    ).encode()
    destination.mkdir()
    try:
        for name, data in staged.items():
            (destination / name).write_bytes(data)
    except BaseException:
        shutil.rmtree(destination)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='new directory for the staged snapshot')
    args = parser.parse_args()
    try:
        stage(args.destination)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f'{error}\n')
    print(f'Staged 245 reader questions in {args.destination}')


if __name__ == '__main__':
    main()
