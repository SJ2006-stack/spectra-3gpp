"""Bound hydration per Cypher request for the evaluation's read-only table traversal."""

import asyncio
from types import SimpleNamespace

_TABLE_ROWS = """
MATCH (t:Entity)-[at_row:RELATES]->(r:Entity)
WHERE t.id IN $keys
  AND NOT at_row.etype <> 'HAS_ROW' AND at_row.is_current = true
RETURN DISTINCT r.id AS anchor_key
"""

_ROW_CELLS = """
MATCH (r:Entity)-[at_cell:RELATES]->(c:Entity)
WHERE r.id IN $row_keys
  AND NOT at_cell.etype <> 'HAS_CELL' AND at_cell.is_current = true
RETURN DISTINCT c.id AS anchor_key
"""


def _deadline(error):
    return any(
        reason in str(error).lower()
        for reason in ("query timeout", "query stream deadline elapsed")
    )


class CellBatches:
    def __init__(self, graph):
        self.graph = graph

    def __getattr__(self, name):
        return getattr(self.graph, name)

    async def _read(self, query, params):
        for attempt in range(3):
            try:
                return await self.graph.run_cypher(query, params)
            except Exception as error:
                if not _deadline(error) or attempt == 2:
                    raise
                await asyncio.sleep(2**attempt)

    async def run_cypher(self, query, params):
        keys = params.get("keys", [])
        table_anchor = "t.id IN $keys" in query
        row_anchor = "r.id IN $keys" in query
        if (
            "RETURN p.name" not in query
            or "AS cell_id" not in query
            or not keys
            or not (table_anchor or row_anchor)
        ):
            return await self.graph.run_cypher(query, params)

        rows = []
        for key in dict.fromkeys(keys):
            anchor_params = {**params, "keys": [key]}
            try:
                result = await self.graph.run_cypher(query, anchor_params)
            except Exception as error:
                if not _deadline(error):
                    raise
                rows.extend(await self._split_rows(query, anchor_params, table_anchor))
            else:
                rows.extend(result.rows)
        return SimpleNamespace(rows=rows)

    async def _split_rows(self, query, params, table_anchor):
        if table_anchor:
            result = await self._read(_TABLE_ROWS, params)
            row_keys = sorted({record["anchor_key"] for record in result.rows})
        else:
            row_keys = params["keys"]

        rows = []
        row_query = query.replace("RETURN p.name", "  AND r.id IN $row_keys\nRETURN p.name")
        cell_query = row_query.replace("RETURN p.name", "  AND c.id IN $cell_keys\nRETURN p.name")
        for row_key in row_keys:
            row_params = {**params, "row_keys": [row_key]}
            if table_anchor:
                try:
                    result = await self.graph.run_cypher(row_query, row_params)
                except Exception as error:
                    if not _deadline(error):
                        raise
                else:
                    rows.extend(result.rows)
                    continue

            cells = await self._read(_ROW_CELLS, row_params)
            cell_keys = sorted({record["anchor_key"] for record in cells.rows})
            for cell_key in cell_keys:
                result = await self._read(cell_query, {**row_params, "cell_keys": [cell_key]})
                rows.extend(result.rows)
        return rows
