"""One isolated live request with experimental excerpts and review-only cell hints."""
import argparse
import asyncio
import json
from unittest.mock import patch

import engine
import graph_engine
import packing
import trial_windows
from corpus import ARMS
from trial_reader import fallback


def review_hint(question, result):
    if result['status'] != 'abstain':
        return None
    ids = [d['id'] for d in result['evidence'][:3]]
    candidate = fallback(question, ids, result['raw_answer'], -1)
    if not candidate:
        return None
    value, index, mark = candidate
    doc = result['evidence'][index]
    rows = engine.parse_table(doc['table'])
    return dict(status='needs_human_review', candidate=value,
                source=engine.path_to(doc), coordinates=mark,
                headers=rows[:packing._header_count(rows)], row=rows[mark['row']])


async def run(question, arm):
    # CLI only. The app and benchmark processes never import this module.
    with patch.object(packing, 'compact', trial_windows.compact):
        result = await engine.ask(question, arm)
        result['review_hint'] = review_hint(question, result)
        result['experimental'] = True
        return result


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('question')
    parser.add_argument('--arm', choices=ARMS, default='graph')
    args = parser.parse_args()
    try:
        result = await run(args.question, args.arm)
        result['evidence'] = [doc['id'] for doc in result['evidence']]
        print(json.dumps(result, indent=2, ensure_ascii=False))
    finally:
        await graph_engine.close()


if __name__ == '__main__':
    asyncio.run(main())
