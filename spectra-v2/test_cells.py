import asyncio
import json
from collections import Counter
from types import SimpleNamespace

import graph_engine as graph


def _doc(passage, address, table, spec="38.811"):
    return {
        "id": passage,
        "title": f"3GPP TR {spec}",
        "release": "Release 15",
        "section": "7.1 Parameters",
        "text": f"Table {address}: Parameters",
        "table": table,
    }


class _OfflineGraph:
    """Evaluate the cell path from generated facts with namespace key semantics."""

    def __init__(self, docs):
        facts = graph._facts(docs, Counter(), set())
        self.entities = {entity["id"]: entity for entity in facts["entities"]}
        self.edges = {}
        for edge in facts["relations"]:
            self.edges.setdefault((edge["type"], edge["from_entity"]), []).append(
                edge["to_entity"]
            )

    def related(self, kind, source):
        return self.edges.get((kind, source), [])

    def properties(self, entity_id):
        return json.dumps(
            {"properties_json": json.dumps(self.entities[entity_id]["properties"])}
        )

    async def run_cypher(self, query, parameters):
        assert parameters["ns"] == graph._NAMESPACE
        if "RETURN a.id AS anchor_key" in query:
            return SimpleNamespace(rows=[
                {"anchor_key": graph._storage_key(entity["id"])}
                for entity in self.entities.values()
                if entity["type"] == parameters["type"]
                and entity["name"] in parameters["names"]
            ])
        assert "t.id IN $keys" in query or "r.id IN $keys" in query
        records = []
        for passage in self.entities:
            for table in self.related("CONTAINS_TABLE", passage):
                for row in self.related("HAS_ROW", table):
                    seek_id = table if "t.id IN $keys" in query else row
                    if graph._storage_key(seek_id) not in parameters["keys"]:
                        continue
                    for cell in self.related("HAS_CELL", row):
                        for column in self.related("IN_COLUMN", cell):
                            records.append({
                                "passage": self.entities[passage]["name"],
                                "table_address": self.entities[table]["name"],
                                "table_id": table,
                                "row_label": self.entities[row]["name"],
                                "row_doc": self.properties(row),
                                "column_label": self.entities[column]["name"],
                                "column_doc": self.properties(column),
                                "value": self.entities[cell]["name"],
                                "cell_id": cell,
                            })
        return SimpleNamespace(rows=records)


def test_stacked_numeric_table_matches_config(monkeypatch):
    doc = _doc("scs", "7.3.5-1", """
| | Coherence bandwidth (kHz) | Coherence bandwidth (kHz) |
| SCS (kHz) | Configuration type 1 | Configuration type 2 |
| 30 | 60 | 150 |
| 60 | 120 | 300 |
    """)
    monkeypatch.setattr(graph, "_graph", _OfflineGraph([doc]))
    match, = asyncio.run(graph.lookup_cells(
        "For a subcarrier spacing of 60 kHz, what is the bandwidth for Configuration type 2?"
    ))
    assert (match["id"], match["row"], match["col"], match["value"]) == (
        "scs", 3, 2, "300"
    )


def test_transposed_frequency_and_spec_scoping(monkeypatch):
    table = """
| Frequency | 2GHz | 30GHz |
| Doppler shift (Hz) | -707 | -10612 |
    """
    monkeypatch.setattr(graph, "_graph", _OfflineGraph([
        _doc("doppler", "5.3-1", table),
        _doc("other-spec", "5.3-1", table, spec="38.901"),
    ]))
    results = asyncio.run(graph.lookup_cells(
        "For 3GPP TR 38.811 Table 5.3-1 what is the Doppler shift at 30 GHz?"
    ))
    assert (results[0]["id"], results[0]["row"], results[0]["col"],
            results[0]["value"]) == ("doppler", 1, 2, "-10612")
    assert {match["id"] for match in results} == {"doppler"}


def test_duplicate_addresses_preserve_passage_and_ragged_coordinates(monkeypatch):
    a = _doc("a", "D.2-1", """
| Metric | Aerial | Terrestrial | |
| Scenario | Case 3 | Case 5 | Category |
| RU (%) | | 95.4 | estimated |
| Throughput | 1.1 |
    """)
    b = _doc("b", "D.2-1", """
| Metric | Aerial | Terrestrial |
| Scenario | Case 3 | Case 5 |
| RU (%) | 75.13 | 99.5 |
    """)
    monkeypatch.setattr(graph, "_graph", _OfflineGraph([a, b]))
    matches = asyncio.run(graph.lookup_cells("What is the RU (%) for Case 5 in Table D.2-1?"))
    assert [(match["id"], match["row"], match["col"], match["value"])
            for match in matches[:2]] == [("a", 2, 2, "95.4"), ("b", 2, 2, "99.5")]
    assert "IN_COLUMN" in matches[0]["path"]


def test_seeded_categorical_lookup_without_table_reference(monkeypatch):
    doc = _doc("connectivity", "4.2-1", """
| Scenario | Connectivity type |
| Fixed cell connectivity | Fixed broadband |
| Mobile cell connectivity | Mobile broadband |
    """)
    offline = _OfflineGraph([doc])
    monkeypatch.setattr(graph, "_graph", offline)
    question = "What connectivity type does fixed cell connectivity provide?"
    assert asyncio.run(graph.lookup_cells(question)) == []
    key = graph._storage_key("table:38.811/4.2-1")
    results = asyncio.run(graph._lookup_cells(question, 1, {key}))
    assert (results[0]["row"], results[0]["col"], results[0]["value"]) == (
        1, 1, "Fixed broadband"
    )
