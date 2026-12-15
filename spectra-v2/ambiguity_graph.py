"""Read source-coordinate table cells and their provenance from the local graph."""

import json
from collections import defaultdict
from functools import lru_cache

import export_projection
from graph_engine import _entity_properties, _scope


class GraphCells:
    def __init__(self):
        records = json.loads(export_projection.FILE.read_text())["cells"]
        properties = lru_cache(maxsize=None)(_entity_properties)
        self._cells = defaultdict(dict)
        self._paths = defaultdict(dict)
        for record in records:
            passage = record["passage"]
            if _scope(record["cell_id"]) != passage:
                continue
            row_properties = properties(record["row_doc"])
            col = properties(record["column_doc"])["index"]
            value = record["value"]
            if not row_properties["is_data"] or col == 0 or not value.strip():
                continue
            row = row_properties["index"]
            row_label = record["row_label"]
            column_label = record["column_label"]
            self._cells[passage][row, col] = {
                "row": row,
                "col": col,
                "value": value,
                "row_label": row_label,
                "column_label": column_label,
            }
            spec = _scope(record["table_id"])
            self._paths[passage][row, col] = [
                f"3GPP {spec} Table {record['table_address']}",
                "HAS_ROW",
                row_label,
                "HAS_CELL",
                value,
                "IN_COLUMN",
                column_label,
                passage,
            ]

    def cells(self, doc):
        """Return data cells in source row and column order."""
        cells = self._cells.get(doc["id"], {})
        return [dict(cells[coordinate]) for coordinate in sorted(cells)]

    def path(self, doc, row, col):
        """Return the projection traversal for a source coordinate, if present."""
        return list(self._paths.get(doc["id"], {}).get((row, col), ()))
