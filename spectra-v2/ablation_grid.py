"""Run the train-only reader ablation without changing the production engine."""

import argparse
import asyncio
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass, replace

import httpx

import corpus
import engine
import execute_cells
import packing
from evaluate import norm

EXCERPT_COUNTS = (3, 5)
CITATION = re.compile(r'\[([1-5])\]')


@dataclass(frozen=True)
class Setting:
    arm: str
    resolver: bool
    packing: str
    k: int


def settings():
    return tuple(
        Setting(arm, resolver, pack, k)
        for arm in corpus.ARMS
        for resolver in (False, True)
        for k in EXCERPT_COUNTS
        for pack in (('lexical', 'graph-guided') if arm == 'graph' else ('lexical',))
    )


def system_prompt(k):
    citations = ', '.join(f'[{i}]' for i in range(1, k))
    return engine.SYSTEM.replace('[1], [2], or [3]', f'{citations}, or [{k}]')


async def read_ollama(model, question, source, k):
    async with httpx.AsyncClient(timeout=150, trust_env=False) as client:
        response = await client.post(engine.OLLAMA + '/api/chat', json={
            'model': model,
            'stream': False,
            'messages': [
                {'role': 'system', 'content': system_prompt(k)},
                {'role': 'user', 'content': f'QUESTION: {question}\n{source}'},
            ],
            'options': engine.OPTIONS,
        })
        response.raise_for_status()
        return response.json()['message']['content']


def visible_hit(hit, excerpts):
    if not hit or hit['id'] not in excerpts:
        return False
    from graph_engine import _table_headers
    from packing_graph import _line

    rows = engine.parse_table(engine.BY_ID[hit['id']]['table'])
    row, col = hit['row'], hit['col']
    if not (0 <= row < len(rows) and 0 <= col < len(rows[row])):
        return False
    lines = excerpts[hit['id']].splitlines()
    _, graph_first_data = _table_headers(rows)
    first_data = max(packing._header_count(rows), graph_first_data)
    required = (*rows[:first_data], rows[row])
    return (rows[row][col].strip() == hit['value'].strip()
            and all(_line(values) in lines for values in required))


def score(setting, raw, excerpts, hit, gold, target):
    match = CITATION.search(raw)
    answer = CITATION.sub('', raw).strip(' \n.*')
    ids = list(excerpts)
    citation = int(match[1]) - 1 if match else -1
    resolved = False
    if setting.resolver and visible_hit(hit, excerpts):
        value = hit['value'].strip()
        if value.casefold() == answer.casefold() or (
            (not answer or answer.upper() == 'UNKNOWN')
            and len(value) <= 70 and re.search(r'\d', value)
        ):
            answer, citation = value, ids.index(hit['id'])
            resolved = True
    ok = 0 <= citation < len(ids) and bool(re.search(r'\w', answer)) and 'UNKNOWN' not in answer.upper()
    exact = ok and norm(answer) == norm(gold)
    return {'raw': raw, 'answer': answer if ok else 'Insufficient evidence',
                'cited_id': ids[citation] if ok else None, 'exact': exact,
                'cited_exact': exact and ids[citation] == target, 'resolved': resolved}


def excerpts_for(question, ids, setting, hit):
    from packing_graph import compact

    guide = hit if setting.packing == 'graph-guided' else None
    return {
        passage: packing._clip(
            compact(engine.BY_ID[passage], question, hit=guide), packing.BYTE_LIMIT,
        )
        for passage in ids
    }


def comparison(counts, scores, reference, treatment, label):
    for metric in ('exact', 'cited_exact'):
        base = scores[reference][metric]
        graph = scores[treatment][metric]
        row = counts[label, treatment.resolver, treatment.k, metric]
        row['pairs'] += 1
        row['control'] += base
        row['graph'] += graph
        row['wins'] += graph and not base
        row['losses'] += base and not graph
        row['ties'] += base == graph


async def run(model, labels, read=read_ollama):
    traces = []
    counts = {}
    grid = settings()
    arms = {setting: Counter(total=0, exact=0, cited_exact=0, resolved=0) for setting in grid}
    for setting in grid:
        if setting.arm == 'graph':
            label = 'graph_retrieval' if setting.packing == 'lexical' else 'graph_packing'
            for metric in ('exact', 'cited_exact'):
                counts[label, setting.resolver, setting.k, metric] = Counter(
                    pairs=0, control=0, graph=0, wins=0, losses=0, ties=0,
                )
    for key, question, gold, target in labels:
        if not gold.strip():
            continue
        ranks = {arm: (await engine.rank(question, arm))[0] for arm in corpus.ARMS}
        hits = {}
        inputs = {}
        scores = {}
        for setting in grid:
            ids = ranks[setting.arm][:setting.k]
            # Avoid a retrieval-arm-specific resolver evidence cache.
            ranked_key = tuple(ids)
            if ranked_key not in hits:
                hits[ranked_key] = await execute_cells.resolve(question, ids, engine.BY_ID)
            hit = hits[ranked_key]
            excerpts = excerpts_for(question, ids, setting, hit)
            source = '\n\n'.join(f'[{i}] {text}' for i, text in enumerate(excerpts.values(), 1))
            read_key = (setting.k, source)
            if read_key not in inputs:
                inputs[read_key] = await read(model, question, source, setting.k)
            result = score(setting, inputs[read_key], excerpts, hit, gold, target)
            scores[setting] = result
            arms[setting].update(total=1, exact=result['exact'],
                                 cited_exact=result['cited_exact'], resolved=result['resolved'])
            traces.append(dict(id=key, model=model, **asdict(setting), ids=list(excerpts),
                               context_sha256=corpus.sha(source), **result))
        for setting in grid:
            if setting.arm != 'graph':
                continue
            if setting.packing == 'lexical':
                comparison(counts, scores, replace(setting, arm='graph_off'), setting, 'graph_retrieval')
            else:
                comparison(counts, scores, replace(setting, packing='lexical'), setting, 'graph_packing')
    summary = [
        dict(comparison=label, resolver=resolver, k=k, metric=metric,
             delta=row['graph'] - row['control'], **row)
        for (label, resolver, k, metric), row in counts.items()
    ]
    totals = [dict(**asdict(setting), **row) for setting, row in arms.items()]
    return {'model': model, 'summary': summary, 'totals': totals, 'traces': traces}


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', help='enable live train retrieval and local generation')
    parser.add_argument('--limit', type=int, default=0, help='first N train questions, or all when zero')
    parser.add_argument('--model', default='qwen2.5:3b')
    parser.add_argument('--stronger-model', help='run a second installed Ollama model as sensitivity analysis')
    args = parser.parse_args()
    if args.limit < 0:
        parser.error('--limit must be nonnegative')
    if args.stronger_model == args.model:
        parser.error('--stronger-model must differ from --model')
    report = {'split': 'train', 'limit': args.limit, 'settings': [asdict(s) for s in settings()],
                  'model': args.model, 'stronger_model': args.stronger_model, 'executed': args.run}
    if args.run:
        import graph_engine

        try:
            labels = corpus.questions(split='train', limit=args.limit)
            report['primary'] = await run(args.model, labels)
            if args.stronger_model:
                report['sensitivity'] = await run(args.stronger_model, labels)
        finally:
            await graph_engine.close()
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    asyncio.run(main())
