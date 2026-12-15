import unittest

from visible_audit import audit, category, corpus, snapshot


class VisibleAuditTest(unittest.TestCase):
    def test_categories(self):
        row = dict(ids=['ref'], citations=[0], status='ok')
        for answer, expected in [('2.0 %', 'formatting'), ('3%', 'different_numbers'),
                                 ('2', 'same_numbers_other_text'), ('2%', 'exact')]:
            row['answer'] = answer
            self.assertEqual(category(row, '2%', 'ref'), expected)
        row.update(answer='3%', citations=[])
        self.assertEqual(category(row, '2%', 'ref'), 'reference_not_cited')
        row.update(status='abstain')
        self.assertEqual(category(row, '2%', 'ref'), 'abstain')

    def test_checkpoint(self):
        path = corpus.ROOT / 'frozen/answers.jsonl'
        result = audit(snapshot(path), corpus.questions())
        self.assertEqual((result['pairs'], result['visible'], result['exact'],
                          result['misses']), (231, 136, 77, 59))
