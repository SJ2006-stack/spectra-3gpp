
from fast_cells import CellIndex


def test_bulk_cells_index_preserves_raw_rows_and_order():
    rows = [
        {"table_key": 2, "row_key": 10, "passage": "first", "value": "1"},
        {"table_key": 1, "row_key": 20, "passage": "second", "value": "2"},
        {"table_key": 2, "row_key": 10, "passage": "third", "value": "1"},
    ]

    index = CellIndex(rows)
    expected = [
        {"passage": "first", "value": "1"},
        {"passage": "second", "value": "2"},
        {"passage": "third", "value": "1"},
    ]
    assert index.traverse([1, 2, 1]) == expected
    assert index.traverse([10], by_row=True) == [expected[0], expected[2]]
    assert index.traverse([10]) == []
    result = index.traverse([1])
    result[0]["value"] = "modified"
    assert index.traverse([1]) == [expected[1]]
