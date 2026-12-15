"""Group the immutable graph's cell traversal by row label for seed-table queries."""
from collections import defaultdict
import graph_engine as g


class RowIndex:
    def __init__(self, records):
        self.tables = defaultdict(lambda: defaultdict(list))
        props = {}
        for r in records:
            if r['cell_id'].split(':',1)[1].split('/',1)[0] != r['passage']:
                continue
            for key in ('row_doc','column_doc'):
                if r[key] not in props:
                    props[r[key]] = g._entity_properties(r[key])
            row = props[r['row_doc']]
            col = props[r['column_doc']]['index']
            if not row['is_data'] or col == 0:
                continue
            spec = g._scope(r['table_id'])
            path = [f"3GPP {spec} Table {r['table_address']}", 'HAS_ROW', r['row_label'],
                    'HAS_CELL', r['value'], 'IN_COLUMN', r['column_label'], r['passage']]
            hit = dict(id=r['passage'], row=row['index'], col=col, value=r['value'], path=path)
            self.tables[r['table_key']][r['row_label']].append((spec, r['column_label'], hit))

    def search(self, question, keys, limit):
        words = g._label_words(g._SPEC.sub('',question))
        specs = set(g._SPEC.findall(question))
        scores = {}
        matches = []
        def score(label):
            if label not in scores:
                scores[label] = g._label_score(label,words)
            return scores[label]
        for key in sorted(set(keys)):
            for label, cells in self.tables.get(key,{}).items():
                row_score = score(label)
                if not row_score:
                    continue
                for spec, column, hit in cells:
                    if specs and spec not in specs:
                        continue
                    column_score = score(column)
                    if column_score:
                        matches.append((row_score+column_score,hit))
        matches.sort(key=lambda pair:(-pair[0],pair[1]['id'],pair[1]['row'],pair[1]['col']))
        return [dict(hit,path=list(hit['path'])) for _,hit in matches[:limit]]
