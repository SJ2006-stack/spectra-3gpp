import asyncio

import graph_engine as graph
import pytest
from fast_adjacency import FastAdjacency


def test_projection_runs_existing_graph_expansion(monkeypatch):
    documents = [
        {
            "id": passage,
            "title": f"3GPP TS {spec}",
            "section": "4.1 Procedure",
            "text": "HARQ",
            "table": "",
            "release": f"Release {release}",
        }
        for passage, spec, release in [
            ("p1", "38.211", 17),
            ("p2", "38.211", 17),
            ("p3", "38.211", 18),
            ("p4", "38.212", 17),
        ]
    ]
    projection = FastAdjacency.from_documents(documents)
    monkeypatch.setattr(graph, "_graph", projection)

    result = asyncio.run(
        graph.expand(
            "In 3GPP TS 38.211 Release 17, what does clause 4.1 say about HARQ?", ["p2"]
        )
    )
    assert result == [
        {
            "id": "p2",
            "path": ["Question names 3GPP 38.211 Clause 4.1", "IN_CLAUSE", "p2"],
        },
        {
            "id": "p1",
            "path": ["Question names 3GPP 38.211 Clause 4.1", "IN_CLAUSE", "p1"],
        },
    ]


def test_snapshot_preserves_typed_anchors_and_edge_multiplicity():
    async def check():
        projection = FastAdjacency("test", *[
                [
                    {"key": 1, "name": "4.1", "type": "Clause"},
                    {"key": 2, "name": "4.1", "type": "TableRow"},
                ],
                [
                    {
                        "source_key": 3,
                        "source": "p1",
                        "target_key": 1,
                        "target_id": "clause:38.211/4.1",
                        "target": "4.1",
                        "relation": "IN_CLAUSE",
                    }
                ]
                * 2,
        ])
        typed = await projection.run_cypher(
            graph._ANCHOR_QUERY.format(type_filter="AND a.type = $type"),
            {"ns": "test", "names": ["4.1"], "type": "TableRow"},
        )
        assert typed.rows == [{"anchor_key": 2}]
        params = {"anchors": [1, 1], "types": ["IN_CLAUSE"]}
        found = await projection.run_cypher(graph._INCOMING_QUERY, params)
        assert (
            found.rows
            == [
                {
                    "passage": "p1",
                    "anchor": "4.1",
                    "anchor_id": "clause:38.211/4.1",
                    "anchor_key": 1,
                    "relation": "IN_CLAUSE",
                }
            ]
            * 2
        )
        found.rows[0]["passage"] = "changed"
        assert (await projection.run_cypher(graph._INCOMING_QUERY, params)).rows[0][
            "passage"
        ] == "p1"
        with pytest.raises(ValueError, match="outside"):
            await projection.run_cypher("CREATE (:Entity)", {})

    asyncio.run(check())
