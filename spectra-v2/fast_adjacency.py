"""Read-only indexes for the structural graph expansion queries."""

import hashlib
from collections import Counter, defaultdict
from types import SimpleNamespace

import graph_engine as graph

_OUTGOING_TYPES = ("IN_CLAUSE", "CONTAINS_TABLE", "REFERENCES_TABLE", "MENTIONS_TERM")
_INCOMING_TYPES = ("CONTAINS_TABLE", "IN_CLAUSE", "IN_RELEASE", "MENTIONS_TERM")
_EDGE_TYPES = sorted(set(_OUTGOING_TYPES + _INCOMING_TYPES + ("IN_SPECIFICATION",)))
_ANCHOR_QUERIES = (
    graph._ANCHOR_QUERY.format(type_filter=""),
    graph._ANCHOR_QUERY.format(type_filter="AND a.type = $type"),
)
_CELL_QUERIES = {
    graph._CELL_TRAVERSAL.format(seek="t.id IN $keys"): False,
    graph._CELL_TRAVERSAL.format(seek="r.id IN $keys"): True,
}
class FastAdjacency:
    """Project the graph namespace into indexes keyed by names and endpoint IDs."""

    def __init__(self, namespace, entities, edges, *, cells=None):
        self.namespace = namespace
        self.cells = cells
        self._names = defaultdict(list)
        self._typed_names = defaultdict(list)
        for entity in entities:
            name, entity_type, key = (entity[k] for k in ("name", "type", "key"))
            self._names[name].append(key)
            self._typed_names[entity_type, name].append(key)

        self._outgoing = defaultdict(list)
        self._incoming = defaultdict(list)
        self._specifications = defaultdict(list)
        for position, edge in enumerate(edges):
            source_key, source, target_key, target, target_id, relation = (
                edge[k]
                for k in (
                    "source_key",
                    "source",
                    "target_key",
                    "target",
                    "target_id",
                    "relation",
                )
            )
            if relation in _OUTGOING_TYPES:
                self._outgoing[source_key].append(
                    (position, source, target_key, relation)
                )
            if relation in _INCOMING_TYPES:
                self._incoming[target_key].append(
                    (position, source, target, target_id, target_key, relation)
                )
            if relation == "IN_SPECIFICATION":
                self._specifications[target_key].append((position, source))

    @classmethod
    def from_documents(cls, docs, namespace=graph._NAMESPACE, *, cells=None):
        """Use the same fact builder as HydraDB ingestion for the released corpus."""
        docs = sorted(docs, key=lambda doc: doc["id"])
        term_counts = Counter(
            term
            for doc in docs
            for term in graph._terms(
                " ".join([doc["section"], doc["text"], doc["table"]])
            )
        )
        numbered_tables = {
            (graph._spec(doc["title"]), graph._address(heading[1]))
            for doc in docs
            if doc["table"] and (heading := graph._CAPTION.match(doc["text"]))
        }
        facts = graph._facts(docs, term_counts, numbered_tables)
        entities = {}
        for entity in facts["entities"]:
            digest = hashlib.blake2b(
                f"{namespace}\x00{entity['id']}".encode(), digest_size=8
            ).digest()
            entities[entity["id"]] = {
                "key": int.from_bytes(digest, "big") >> 1,
                "name": entity["name"],
                "type": entity["type"],
            }

        def relevant_edges():
            for edge in facts["relations"]:
                if edge["type"] not in _EDGE_TYPES:
                    continue
                target_id = edge["to_entity"]
                source = entities[edge["from_entity"]]
                target = entities[target_id]
                yield {
                    "source_key": source["key"],
                    "source": source["name"],
                    "target_key": target["key"],
                    "target": target["name"],
                    "target_id": target_id,
                    "relation": edge["type"],
                }

        return cls(namespace, entities.values(), relevant_edges(), cells=cells)

    async def run_cypher(self, query, params):
        """Serve the exact query shapes used by graph expansion."""
        if "ns" in params and params["ns"] != self.namespace:
            raise ValueError("Query namespace differs from the adjacency projection")
        if query in _ANCHOR_QUERIES:
            rows = [
                {"anchor_key": key}
                for name in dict.fromkeys(params["names"])
                for key in (
                    self._typed_names.get((params["type"], name), ())
                    if "type" in params
                    else self._names.get(name, ())
                )
            ]
        elif query == graph._OUTGOING_QUERY:
            types = set(params["types"])
            rows = [
                {"seed": seed, "anchor_key": target, "relation": relation}
                for _, seed, target, relation in self._lookup(
                    self._outgoing, params["seeds"]
                )
                if relation in types
            ]
        elif query == graph._INCOMING_QUERY:
            types = set(params["types"])
            rows = [
                {
                    "passage": passage,
                    "anchor": anchor,
                    "anchor_id": anchor_id,
                    "anchor_key": key,
                    "relation": relation,
                }
                for _, passage, anchor, anchor_id, key, relation in self._lookup(
                    self._incoming, params["anchors"]
                )
                if relation in types
            ]
        elif query == graph._SPECIFICATION_QUERY:
            rows = [
                {"passage": passage}
                for _, passage in self._lookup(self._specifications, params["specs"])
            ]
        elif self.cells is not None and query in _CELL_QUERIES:
            rows = self.cells.traverse(params["keys"], by_row=_CELL_QUERIES[query])
        else:
            raise ValueError("Query is outside the adjacency projection")
        return SimpleNamespace(rows=rows)

    @staticmethod
    def _lookup(index, keys):
        return sorted(record for key in set(keys) for record in index.get(key, ()))
