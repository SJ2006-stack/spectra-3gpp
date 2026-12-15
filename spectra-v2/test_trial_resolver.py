import unittest

import trial_resolver as trial


CHECKPOINT = trial.corpus.ROOT / 'frozen/answers.jsonl'


class ResolverTests(unittest.IsolatedAsyncioTestCase):
    async def test_checkpoint_bounds(self):
        self.assertEqual(await trial.audit(CHECKPOINT), {
            'pairs': 241,
            'visible_hits': 27,
            'ambiguous': 16,
            'graph': 88,
            'graph_cited': 79,
            'control': 87,
            'control_cited': 79,
            'without_resolver_min': 80,
            'without_resolver_max': 88,
            'without_resolver_cited_min': 65,
            'without_resolver_cited_max': 79,
        })

    async def test_saved_cell_can_hide_raw_citation(self):
        row = next(row for row in trial.snapshot(CHECKPOINT)
                   if row['id'] == '63a18e68-2076-43b3-a8d6-5c49c608933d'
                   and row['arm'] == 'graph')
        self.assertEqual(await trial.alternatives(row), {
            ('7', (0,)), ('7', (1,)), ('7', (2,)), ('Insufficient evidence', ()),
        })
        with self.assertRaisesRegex(ValueError, 'No consistent raw citation'):
            await trial.alternatives(dict(row, highlight=None))

    async def test_no_visible_hit_preserves_saved_answer(self):
        row = dict(answer='7', citations=[1], executed_cell=None, cell_verified=True)
        self.assertEqual(await trial.alternatives(row), {('7', (1,))})
