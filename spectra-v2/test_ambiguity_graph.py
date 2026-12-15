import json

import export_projection
from ambiguity_graph import GraphCells


def test_graph_cells_use_owned_nonblank_source_coordinates(tmp_path, monkeypatch):
    def properties(**fields):
        return json.dumps({"properties_json": json.dumps(fields)})

    def record(row, col, *, owner="passage", value="42", is_data=1):
        return {
            "passage": "passage",
            "cell_id": f"TableCell:{owner}/{row}/{col}",
            "row_doc": properties(index=row, is_data=is_data),
            "column_doc": properties(index=col),
            "row_label": "Row label",
            "column_label": "Column label",
            "value": value,
            "table_id": "Table:38.123/5.1",
            "table_address": "5.1",
        }

    projection = tmp_path / "projection.json"
    projection.write_text(
        json.dumps(
            {
                "cells": [
                    record(3, 2),
                    record(2, 1),
                    record(0, 1, is_data=0),
                    record(2, 0),
                    record(2, 3, value="  "),
                    record(4, 2, owner="different-passage"),
                    record(2, 1),
                ]
            }
        )
    )
    monkeypatch.setattr(export_projection, "FILE", projection)
    graph = GraphCells()
    doc = {"id": "passage"}
    assert graph.cells(doc) == [
        {
            "row": 2,
            "col": 1,
            "value": "42",
            "row_label": "Row label",
            "column_label": "Column label",
        },
        {
            "row": 3,
            "col": 2,
            "value": "42",
            "row_label": "Row label",
            "column_label": "Column label",
        },
    ]
    assert graph.path(doc, 3, 2) == [
        "3GPP 38.123 Table 5.1",
        "HAS_ROW",
        "Row label",
        "HAS_CELL",
        "42",
        "IN_COLUMN",
        "Column label",
        "passage",
    ]
    assert graph.path(doc, 4, 2) == []
    assert graph.cells({"id": "missing"}) == []
