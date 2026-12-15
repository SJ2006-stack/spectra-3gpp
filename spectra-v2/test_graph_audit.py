import unittest

from graph_audit import ROOT, audit, frozen, report


class GraphAuditTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(id='q', arm=arm, ids=list(ids), status='ok', graph_path=path)
                     for arm, ids, path in [
                         ('graph_off', 'abcde', []),
                         ('graph', 'badce', ['a', 'IN_CLAUSE', 'X', 'IN_CLAUSE', 'b'])]]

    def test_crossing_can_stay_in_seeds(self):
        counts, changes = audit(self.rows, {'q': 'd'})
        c = counts['Total']
        self.assertEqual((c['crossing'], c['seed_only'], c['first_win']), (1, 1, 0))
        self.assertEqual(changes[0][1:3], (4, 3))
        self.assertEqual(audit(self.rows, {'q': 'c'})[0]['Total']['losses'], 1)

    def test_invalid_pairs(self):
        for rows in (self.rows[:1], self.rows * 2):
            with self.assertRaises(ValueError):
                audit(rows, {'q': 'd'})
        self.rows[1]['graph_path'][0] = 'b'
        with self.assertRaises(ValueError):
            audit(self.rows, {'q': 'd'})

    def test_frozen_report(self):
        counts, changes = frozen()
        self.assertEqual(len(changes), 19)
        self.assertEqual(counts['Total']['new_win'], 2)
        self.assertEqual(report(counts, changes), (ROOT/'docs/graph-audit.md').read_text())
