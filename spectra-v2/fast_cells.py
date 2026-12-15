"""Bulk-load the cell traversal used by the standards graph."""

from collections import defaultdict
from heapq import merge



class CellIndex:
    """Index raw HydraDB traversal rows by both supported start keys."""

    def __init__(self, rows):
        self._rows = []
        self._tables = defaultdict(list)
        self._table_rows = defaultdict(list)
        for record in rows:
            offset = len(self._rows)
            self._tables[record["table_key"]].append(offset)
            self._table_rows[record["row_key"]].append(offset)
            self._rows.append({
                field: value for field, value in record.items()
                if field not in {"table_key", "row_key"}
            })

    def traverse(self, keys, *, by_row=False):
        """Return the legacy projection in bulk traversal order."""
        index = self._table_rows if by_row else self._tables
        offsets = merge(*(index.get(key, ()) for key in set(keys)))
        return [self._rows[offset].copy() for offset in offsets]
