import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import ablation_grid as grid
from packing_graph import _line


class AblationTests(unittest.IsolatedAsyncioTestCase):
    def test_settings_cover_every_arm_and_excerpt_count(self):
        lexical = [s for s in grid.settings() if s.packing == 'lexical']
        self.assertEqual(len(lexical), 16)
        self.assertEqual({(s.arm, s.resolver, s.k) for s in lexical}, {
            (arm, resolver, k) for arm in grid.corpus.ARMS
            for resolver in (True, False) for k in (3, 5)
        })
        self.assertEqual(len(grid.settings()), 20)
        self.assertNotIn('[5]', grid.system_prompt(3))
        self.assertIn('[5]', grid.system_prompt(5))

    def test_resolver_gates_same_visible_cell_for_every_arm(self):
        rows = [['Scenario', 'Value'], ['A', '7']]
        shown = '\n'.join(map(_line, rows))
        hit = {'id': 'e', 'row': 1, 'col': 1, 'value': '7'}
        excerpts = {'a': '', 'b': '', 'c': '', 'd': '', 'e': shown}
        with patch.object(grid.engine, 'BY_ID', {'e': {'table': 'test'}}), \
                patch.object(grid.engine, 'parse_table', return_value=rows):
            for arm in grid.corpus.ARMS:
                on = grid.Setting(arm, True, 'lexical', 5)
                off = grid.Setting(arm, False, 'lexical', 5)
                self.assertTrue(grid.score(on, 'UNKNOWN', excerpts, hit, '7', 'e')['resolved'])
                self.assertFalse(grid.score(off, 'UNKNOWN', excerpts, hit, '7', 'e')['exact'])
                self.assertTrue(grid.score(off, '7 [5]', excerpts, hit, '7', 'e')['cited_exact'])
                clipped = dict(excerpts, e=_line(rows[0]))
                self.assertFalse(grid.score(on, 'UNKNOWN', clipped, hit, '7', 'e')['resolved'])

    async def test_train_runner_pairs_fixed_factors_and_shares_reader_inputs(self):
        async def rank(question, arm):
            return (['b', 'a', 'c', 'd', 'e'] if arm == 'graph' else ['a', 'b', 'c', 'd', 'e']), {}

        async def read(model, question, source, k):
            return '7 [1]' if source.startswith('[1] b') else 'UNKNOWN'

        reader = AsyncMock(side_effect=read)
        resolver = AsyncMock(return_value=None)
        guided = Mock(side_effect=lambda doc, question, hit: doc['id'])
        docs = {key: {'id': key} for key in 'abcde'}
        with patch.object(grid.engine, 'BY_ID', docs), \
                patch.object(grid.engine, 'rank', side_effect=rank), \
                patch.object(grid.execute_cells, 'resolve', resolver), \
                patch.dict(sys.modules, packing_graph=SimpleNamespace(compact=guided)):
            result = await grid.run('stub', [('q', 'question', '7', 'b')], read=reader)

        self.assertEqual(len(result['traces']), 20)
        self.assertEqual(reader.await_count, 4)
        self.assertEqual(resolver.await_count, 4)
        for row in result['summary']:
            self.assertEqual(row['pairs'], 1)
            self.assertEqual(row['delta'], int(row['comparison'] == 'graph_retrieval'))
        self.assertTrue(guided.called)
