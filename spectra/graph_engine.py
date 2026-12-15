"""Build and query the standards evidence graph with SelfGraph and HydraDB."""

import asyncio
import hashlib
import json
import logging
import os
import re
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import TypedDict

from selfgraph import HydraDBStore, SelfGraph, SelfGraphError

_LOG = logging.getLogger(__name__)
_VERSION = "2"
_NAMESPACE = os.environ.get("SPECTRA_GRAPH_NAMESPACE", "spectra-standards-v" + _VERSION)
_MANIFEST = "corpusmanifest:spectra"
_BATCH_SIZE = 24
_SPEC = re.compile(r"\b(?:3GPP\s+)?(?:TS|TR)\s*(\d{2}\.\d{3})\b", re.IGNORECASE)
_RELEASE = re.compile(r"\b(?:release|rel[.-]?)\s*[- ]?\s*(\d{1,2})\b", re.IGNORECASE)
_ADDRESS = r"(?:[A-Z]\.\d+(?:\.\d+)*|\d+(?:\.\d+)*|[A-Z])"
_TABLE_ADDRESS = rf"{_ADDRESS}[-–]\d+[a-z]*"
_TABLE = re.compile(rf"\btable\s+({_TABLE_ADDRESS})\b", re.IGNORECASE)
_CAPTION = re.compile(rf"^\s*table\s+({_TABLE_ADDRESS})\b", re.IGNORECASE)
_CLAUSE = re.compile(
    rf"\b(?:clause|section|annex)\s+({_ADDRESS})(?![\w.-])", re.IGNORECASE
)
_HEADING = re.compile(rf"^\s*(?:annex\s+)?({_ADDRESS})(?=\s|:|$)", re.IGNORECASE)
_TERM = re.compile(
    r"(?<![\w.-])(?:[A-Z][A-Z0-9]{1,9}(?:-[A-Z0-9]{1,9}){0,2}|[1-9]G)(?!\w)"
)
_NUMERIC = re.compile(r"[+-]?\d+(?:\.\d+)?")
_ROW_REQUEST = re.compile(
    r"(?<![\w.])(\d+(?:\.\d+)?)\s*([kmg]?hz|[kcm]?m|ms|dbm?)\b", re.IGNORECASE
)
_CONFIG_REQUEST = re.compile(
    r"\b(?:configuration|config)\s+type[- ]*(\d+)\b", re.IGNORECASE
)
_SCS = re.compile(r"\b(?:scs|subcarrier spacing)\b", re.IGNORECASE)
_UNIT = re.compile(r"\(([kmg]?hz|[kcm]?m|ms|dbm?)\)", re.IGNORECASE)
_EXCLUDED_TERMS = {
    "3GPP",
    "TS",
    "TR",
    "NOTE",
    "NOTES",
    "FIG",
    "TABLE",
    "REL",
    "LTE",
    "NR",
    "UE",
    "UES",
    "BS",
    "DL",
    "UL",
    "YES",
    "TBD",
    "FFS",
}

_graph: SelfGraph | None = None
_build_lock: asyncio.Lock | None = None
_build_loop: asyncio.AbstractEventLoop | None = None


class Expansion(TypedDict):
    id: str
    path: list[str]


class CellMatch(Expansion):
    row: int
    col: int
    value: str


def _scope(anchor_id: str) -> str:
    return anchor_id.split(":", 1)[1].split("/", 1)[0]


def _address(value: str) -> str:
    return value.upper().replace("–", "-")


def _connection() -> SelfGraph:
    global _graph
    if _graph is None:
        uri = os.environ.get("SELFGRAPH_URI", "bolt://127.0.0.1:7687")
        token = os.environ.get("SELFGRAPH_AUTH")
        if not token:
            token_file = Path(
                os.environ.get(
                    "SPECTRA_GRAPH_TOKEN_FILE",
                    Path(__file__).parent / ".hydradb" / "auth-token",
                )
            )
            if token_file.is_file():
                token = token_file.read_text(encoding="utf-8").strip()
        _graph = SelfGraph(
            HydraDBStore(uri, auth=token),
            namespace=_NAMESPACE,
            resolver="exact",
            contradiction="off",
        )
    return _graph


async def close() -> None:
    global _graph
    if _graph is not None:
        graph, _graph = _graph, None
        await graph.close()


async def ready() -> bool:
    """Check the corpus completion marker via HydraDB."""
    try:
        return await _connection().entities.get(_MANIFEST) is not None
    except (OSError, SelfGraphError):
        _LOG.debug("Unable to read the HydraDB corpus marker", exc_info=True)
        return False


def _storage_key(sid: str) -> int:
    # Mirrors the pinned SelfGraph HydraDB adapter's surrogate key for indexed reads.
    digest = hashlib.blake2b(f"{_NAMESPACE}\x00{sid}".encode(), digest_size=8).digest()
    return int.from_bytes(digest, "big") >> 1


def _passage_id(passage_id: str) -> str:
    return f"passage:{passage_id.lower()}"


def _spec(title: str) -> str:
    match = _SPEC.search(title)
    return match[1] if match else hashlib.sha256(title.encode()).hexdigest()[:12]


def _terms(text: str) -> set[str]:
    return set(_TERM.findall(text)) - _EXCLUDED_TERMS


def _source_content(doc: dict[str, str]) -> str:
    return "\n\n".join(
        part
        for part in (
            doc["title"],
            doc["release"],
            doc["section"],
            doc["text"],
            doc["table"],
        )
        if part
    )


def _numeric_table(table: str) -> tuple[tuple[tuple[str, ...], ...], int] | None:
    from retrieval import parse_table

    rows = parse_table(table)
    if len(rows) < 3 or not 2 <= len(rows[0]) <= 8 or len(rows) * len(rows[0]) > 80:
        return None
    if any(len(row) != len(rows[0]) for row in rows):
        return None
    first = next((i for i, row in enumerate(rows) if _NUMERIC.fullmatch(row[0])), None)
    if first is None or first == 0 or not rows[first - 1][0]:
        return None
    if any(not cell for cell in rows[first - 1][1:]):
        return None
    if any(not all(_NUMERIC.fullmatch(cell) for cell in row) for row in rows[first:]):
        return None
    return rows, first


def _facts(
    docs: list[dict[str, str]],
    term_counts: Counter[str],
    numbered_tables: set[tuple[str, str]],
) -> dict:
    entities: dict[str, dict] = {}
    relations: dict[tuple[str, str, str], dict] = {}

    def entity(kind: str, key: str, name: str, **properties: str | int) -> str:
        sid = f"{kind.lower()}:{key.lower()}"
        entities[sid] = {
            "id": sid,
            "type": kind,
            "name": name,
            "properties": properties,
        }
        return sid

    def edge(start: str, kind: str, end: str, quote: str) -> None:
        row = {"from_entity": start, "type": kind, "to_entity": end}
        if quote:
            row["evidence"] = [{"quote": quote[:200]}]
        relations[start, kind, end] = row

    for doc in docs:
        passage = entity("Passage", doc["id"], doc["id"])
        spec_number = _spec(doc["title"])
        spec = entity("Specification", spec_number, doc["title"])
        edge(passage, "IN_SPECIFICATION", spec, doc["title"])

        if release := _RELEASE.search(doc["release"]):
            release_node = entity("Release", release[1], f"Release {release[1]}")
            edge(passage, "IN_RELEASE", release_node, doc["release"])

        headings = doc["section"].split("|")
        if heading := _HEADING.match(headings[-1]):
            address = _address(heading[1])
            clause = entity("Clause", f"{spec_number}/{address}", address)
            edge(passage, "IN_CLAUSE", clause, headings[-1].strip())

        text = doc["text"]
        caption = _CAPTION.match(text) if doc["table"] else None
        if caption:
            address = _address(caption[1])
            table = entity("Table", f"{spec_number}/{address}", address)
            edge(passage, "CONTAINS_TABLE", table, caption[0].strip())
            if numeric_table := _numeric_table(doc["table"]):
                rows, first = numeric_table
                headers = rows[first - 1]
                table_prefix = doc["id"]
                columns = []
                for col, header in enumerate(headers[1:], 1):
                    column = entity(
                        "TableColumn", f"{table_prefix}/{col}", header, index=col
                    )
                    columns.append(column)
                row_unit = _UNIT.search(headers[0])
                for index, values in enumerate(rows[first:], first):
                    row_name = f"{values[0]} {row_unit[1]}" if row_unit else values[0]
                    row = entity(
                        "TableRow",
                        f"{table_prefix}/{index}",
                        row_name,
                        index=index,
                        key_label=headers[0],
                    )
                    edge(table, "HAS_ROW", row, " | ".join(values))
                    for col, (column, value) in enumerate(zip(columns, values[1:]), 1):
                        cell = entity(
                            "TableCell", f"{table_prefix}/{index}/{col}", value
                        )
                        edge(row, "HAS_CELL", cell, value)
                        edge(cell, "IN_COLUMN", column, headers[col])

        for reference in _TABLE.finditer(text):
            address = _address(reference[1])
            if (caption and address == _address(caption[1])) or (
                spec_number,
                address,
            ) not in numbered_tables:
                continue
            # A numbered bibliographic citation can refer to a different standard.
            if re.match(r"\s+(?:of\s+)?\[\d+\]", text[reference.end() :]):
                continue
            table = entity("Table", f"{spec_number}/{address}", address)
            edge(passage, "REFERENCES_TABLE", table, reference[0])

        topic_text = "\n".join([headings[-1], text, doc["table"]])
        terms = sorted(
            (term for term in _terms(topic_text) if 2 <= term_counts[term] <= 40),
            key=lambda term: (term_counts[term], term),
        )[:16]
        for term in terms:
            concept = entity("TechnicalTerm", term, term)
            edge(passage, "MENTIONS_TERM", concept, term)

    return {"entities": list(entities.values()), "relations": list(relations.values())}


async def build(docs: list[dict[str, str]]) -> dict:
    """Upsert the released corpus and verify that all passages are reachable."""
    global _build_lock, _build_loop
    loop = asyncio.get_running_loop()
    if _build_loop is not loop:
        _build_loop = loop
        _build_lock = asyncio.Lock()
    async with _build_lock:
        started = time.perf_counter()
        docs = sorted(docs, key=lambda doc: doc["id"])
        if not docs or len({doc["id"] for doc in docs}) != len(docs):
            raise ValueError("A non-empty corpus with unique passage ids is required")
        fingerprint = hashlib.sha256(
            json.dumps(docs, sort_keys=True).encode()
        ).hexdigest()
        graph = _connection()
        manifest = await graph.entities.get(_MANIFEST)
        if manifest is not None and manifest.properties.get("sha256") != fingerprint:
            raise ValueError(
                "Corpus differs from the indexed corpus. Set SPECTRA_GRAPH_NAMESPACE to a new namespace."
            )
        reused = manifest is not None
        if not reused:
            term_counts = Counter(
                term
                for doc in docs
                for term in _terms(
                    " ".join([doc["section"], doc["text"], doc["table"]])
                )
            )
            numbered_tables = {
                (_spec(doc["title"]), _address(heading[1]))
                for doc in docs
                if doc["table"] and (heading := _CAPTION.match(doc["text"]))
            }
            for index in range(0, len(docs), _BATCH_SIZE):
                batch = docs[index : index + _BATCH_SIZE]
                await graph.insert.text(
                    "\n\n".join(_source_content(doc) for doc in batch),
                    source_id=f"spectra:{fingerprint}:{index // _BATCH_SIZE}",
                    metadata={"passage_ids": [doc["id"] for doc in batch]},
                    facts=_facts(batch, term_counts, numbered_tables),
                    replace_source=True,
                )
                _LOG.debug("Indexed %s/%s passages", index + len(batch), len(docs))
        summary = await graph.run_cypher(
            """
            MATCH (p:Entity)-[r:RELATES]->(s:Entity)
            WHERE NOT p.ns <> $ns AND p.type = 'Passage'
              AND NOT r.etype <> 'IN_SPECIFICATION' AND r.is_current = true
            RETURN count(*) AS passages
            """,
            {"ns": _NAMESPACE},
        )
        count = summary.rows[0]["passages"]
        if count != len(docs):
            raise RuntimeError(
                f"HydraDB contains {count} connected passages, expected {len(docs)}"
            )
        if not reused:
            await graph.insert.facts(
                {
                    "entities": [
                        {
                            "id": _MANIFEST,
                            "type": "CorpusManifest",
                            "name": "SPECTRA corpus",
                            "properties": {"sha256": fingerprint, "passages": count},
                        }
                    ]
                }
            )
        return {
            "passages": count,
            "seconds": round(time.perf_counter() - started, 3),
            "reused": reused,
        }


_CELLS_QUERY = """
MATCH (p:Entity)-[ownership:RELATES]->(t:Entity)-[at_row:RELATES]->(r:Entity)
      -[at_cell:RELATES]->(c:Entity)-[at_column:RELATES]->(h:Entity)
WHERE NOT p.ns <> $ns AND r.id IN $rows
  AND NOT ownership.etype <> 'CONTAINS_TABLE' AND ownership.is_current = true
  AND NOT at_row.etype <> 'HAS_ROW' AND at_row.is_current = true
  AND NOT at_cell.etype <> 'HAS_CELL' AND at_cell.is_current = true
  AND NOT at_column.etype <> 'IN_COLUMN' AND at_column.is_current = true
RETURN p.name AS passage, t.name AS table_address, t.sid AS table_id,
       r.name AS row_label, r.doc AS row_doc,
       c.name AS value, h.name AS column_label, h.doc AS column_doc, c.sid AS cell_id
"""


async def lookup_cells(question: str, limit: int = 5) -> list[CellMatch]:
    """Return source coordinates for numeric table row and column matches."""
    table_addresses = {_address(value) for value in _TABLE.findall(question)}
    requested_specs = set(_SPEC.findall(question))
    row_requests = {f"{value} {unit}" for value, unit in _ROW_REQUEST.findall(question)}
    config = _CONFIG_REQUEST.search(question)
    if limit <= 0 or not row_requests or not (config or table_addresses):
        return []
    variants = {
        value[: value.index(" ") + 1] + unit
        for value in row_requests
        for unit in (
            value.split()[-1].lower(),
            value.split()[-1].lower().capitalize(),
            value.split()[-1].lower().replace("hz", "Hz"),
        )
    }
    row_ids = await _anchor_ids(variants)
    if not row_ids:
        return []
    result = await _connection().run_cypher(
        _CELLS_QUERY, {"ns": _NAMESPACE, "rows": sorted(row_ids)}
    )
    cells: list[CellMatch] = []
    for record in result.rows:
        address = record["table_address"]
        spec = _scope(record["table_id"])
        if table_addresses and address not in table_addresses:
            continue
        if requested_specs and spec not in requested_specs:
            continue
        row_props = json.loads(json.loads(record["row_doc"])["properties_json"])
        column_props = json.loads(json.loads(record["column_doc"])["properties_json"])
        if _SCS.search(question) and not _SCS.search(row_props["key_label"]):
            continue
        column_label = record["column_label"]
        if config and column_label.casefold() != f"configuration type {config[1]}":
            continue
        cell_passage = record["cell_id"].split(":", 1)[1].split("/", 1)[0]
        if cell_passage != record["passage"]:
            continue
        row, col, value = row_props["index"], column_props["index"], record["value"]
        cells.append(
            {
                "id": record["passage"],
                "row": row,
                "col": col,
                "value": value,
                "path": [
                    f"3GPP {spec} Table {address}",
                    "HAS_ROW",
                    f"{row_props['key_label']}: {record['row_label']}",
                    "HAS_CELL",
                    value,
                    "IN_COLUMN",
                    column_label,
                    record["passage"],
                ],
            }
        )
    return sorted(cells, key=lambda cell: (cell["id"], cell["row"], cell["col"]))[
        :limit
    ]


_ANCHOR_QUERY = """
MATCH (a:Entity)
WHERE a.name IN $names AND NOT a.ns <> $ns
RETURN a.id AS anchor_key
"""

_OUTGOING_QUERY = """
MATCH (s:Entity)-[r:RELATES]->(a:Entity)
WHERE s.id IN $seeds AND r.is_current = true AND r.etype IN $types
RETURN s.name AS seed, a.id AS anchor_key, r.etype AS relation
"""

_INCOMING_QUERY = """
MATCH (a:Entity)<-[r:RELATES]-(p:Entity)
WHERE a.id IN $anchors AND r.is_current = true AND r.etype IN $types
RETURN p.name AS passage, a.name AS anchor, a.sid AS anchor_id, a.id AS anchor_key, r.etype AS relation
"""

_SPECIFICATION_QUERY = """
MATCH (s:Entity)<-[r:RELATES]-(p:Entity)
WHERE s.id IN $specs AND r.is_current = true AND NOT r.etype <> 'IN_SPECIFICATION'
RETURN p.name AS passage
"""


async def _anchor_ids(names: set[str]) -> set[int]:
    if not names:
        return set()
    result = await _connection().run_cypher(
        _ANCHOR_QUERY, {"ns": _NAMESPACE, "names": sorted(names)}
    )
    return {row["anchor_key"] for row in result.rows}


async def _seed_edges(seeds: list[str]) -> list[dict]:
    if not seeds:
        return []
    result = await _connection().run_cypher(
        _OUTGOING_QUERY,
        {
            "seeds": [_storage_key(_passage_id(seed)) for seed in seeds],
            "types": [
                "IN_CLAUSE",
                "CONTAINS_TABLE",
                "REFERENCES_TABLE",
                "MENTIONS_TERM",
            ],
        },
    )
    return result.rows


_LABELS = {
    "IN_CLAUSE": "Clause",
    "IN_RELEASE": "Release",
    "CONTAINS_TABLE": "Table",
    "REFERENCES_TABLE": "Table",
    "MENTIONS_TERM": "Technical term",
}


async def expand(question: str, seeds: list[str], limit: int = 10) -> list[Expansion]:
    """Traverse explicit 3GPP references and seed neighbors in HydraDB."""
    if limit <= 0:
        return []
    graph = _connection()
    seeds = list(dict.fromkeys(seeds))[:20]
    seed_rank = {passage_id: rank for rank, passage_id in enumerate(seeds)}
    requested_specs = set(_SPEC.findall(question))
    tables = {_address(address) for address in _TABLE.findall(question)}
    clauses = {_address(address) for address in _CLAUSE.findall(question)}
    releases = {f"Release {number}" for number in _RELEASE.findall(question)}
    terms = _terms(question)
    scores: dict[str, float] = {}
    best_path: dict[str, list[str]] = {}
    supported_anchors: dict[str, set[str]] = defaultdict(set)
    release_passages: set[str] = set()

    def offer(passage: str, score: float, path: list[str], anchor_id: str) -> None:
        if score > scores.get(passage, 0):
            scores[passage] = score
            best_path[passage] = path
        supported_anchors[passage].add(anchor_id)

    explicit_keys, seed_edges = await asyncio.gather(
        _anchor_ids(tables | clauses | releases | terms), _seed_edges(seeds)
    )
    by_anchor: dict[int, list[dict]] = defaultdict(list)
    for edge in seed_edges:
        by_anchor[edge["anchor_key"]].append(edge)

    if anchor_keys := explicit_keys | by_anchor.keys():
        result = await graph.run_cypher(
            _INCOMING_QUERY,
            {
                "anchors": sorted(anchor_keys),
                "types": ["CONTAINS_TABLE", "IN_CLAUSE", "IN_RELEASE", "MENTIONS_TERM"],
            },
        )
        for row in result.rows:
            passage, anchor, relation = row["passage"], row["anchor"], row["relation"]
            anchor_id, anchor_key = row["anchor_id"], row["anchor_key"]
            if anchor_key in explicit_keys:
                if relation == "CONTAINS_TABLE" and anchor in tables:
                    offer(
                        passage,
                        25.0,
                        [
                            f"Question names 3GPP {_scope(anchor_id)} Table {anchor}",
                            relation,
                            passage,
                        ],
                        anchor_id,
                    )
                elif relation == "IN_CLAUSE" and anchor in clauses:
                    offer(
                        passage,
                        16.0,
                        [
                            f"Question names 3GPP {_scope(anchor_id)} Clause {anchor}",
                            relation,
                            passage,
                        ],
                        anchor_id,
                    )
                elif relation == "IN_RELEASE" and anchor in releases:
                    release_passages.add(passage)
                elif relation == "MENTIONS_TERM" and anchor in terms:
                    offer(
                        passage,
                        4.0,
                        [f"Question names {anchor}", relation, passage],
                        anchor_id,
                    )

            if anchor_key in by_anchor and relation != "IN_RELEASE":
                bonus = {"CONTAINS_TABLE": 9.0, "IN_CLAUSE": 3.0, "MENTIONS_TERM": 1.0}[
                    relation
                ]
                for edge in by_anchor[anchor_key]:
                    seed = edge["seed"]
                    if passage != seed:
                        offer(
                            passage,
                            bonus / (1 + seed_rank[seed] * 0.35),
                            [
                                seed,
                                edge["relation"],
                                f"{_LABELS[relation]} {anchor}",
                                relation,
                                passage,
                            ],
                            anchor_id,
                        )

    for cell in await lookup_cells(question, limit=limit):
        offer(cell["id"], 30.0, cell["path"], cell["path"][0])

    eligible = set(scores)
    if requested_specs and eligible:
        result = await graph.run_cypher(
            _SPECIFICATION_QUERY,
            {
                "specs": [
                    _storage_key(f"specification:{spec}")
                    for spec in sorted(requested_specs)
                ]
            },
        )
        eligible.intersection_update(row["passage"] for row in result.rows)
    if releases:
        eligible.intersection_update(release_passages)

    ranked = sorted(
        eligible,
        key=lambda passage: (
            -(scores[passage] + 0.12 * min(len(supported_anchors[passage]), 8)),
            seed_rank.get(passage, len(seeds)),
            passage,
        ),
    )
    return [{"id": passage, "path": best_path[passage]} for passage in ranked[:limit]]
