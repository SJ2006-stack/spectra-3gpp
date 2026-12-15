import unittest
from unittest.mock import Mock, patch
import trial_failures as trial


class FailureTests(unittest.TestCase):
    def test_snapshot(self):
        path = Mock()
        path.read_bytes.return_value = b'{"id":1}\n{"id":'
        self.assertEqual(list(trial.snapshot(path)), [{'id': 1}])

    def test_literal(self):
        self.assertFalse(trial.literal('3', '13 3.2 0.3'))
        self.assertTrue(trial.literal('3', '3%'))

    def test_pairs(self):
        row = dict(id='a', arm='graph', answer='3', status='ok',
                   citations=[0], ids=['t'], context_sha256=trial.corpus.sha('[1] 2'))
        off = dict(row, arm='graph_off', ids=['x'], status='abstain', citations=[])
        doc = dict(title='', section='', text='2 3', table='')
        with patch.object(trial.engine, 'context', return_value='[1] 2'), \
                patch.object(trial.engine, 'BY_ID', {'t': doc}):
            result = trial.report([row, off], [('a','q','3','t'), ('b','q','3','t'),
                                               ('a','q',' ','t')])
        self.assertEqual(result['paired']['pairs'], 1)
        self.assertEqual(result['paired']['verified_win'], 1)
        self.assertEqual(result['graph']['clipped_exact'], 1)
        self.assertEqual(result['graph_off']['missed_abstain'], 1)
