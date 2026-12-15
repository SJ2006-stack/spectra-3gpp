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

from retrieval import parse_table

_LOG = logging.getLogger(__name__)
_VERSION = "3"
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
_UNIT = re.compile(r"[\[(]([kmg]?hz|[kcm]?m|ms|dbm?)[\])]", re.IGNORECASE)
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


def _table_headers(rows: tuple[tuple[str, ...], ...]) -> tuple[tuple[str, ...], int]:
    """Combine stacked headers while keeping the source column coordinates."""
    header = rows[0]
    # These grids have group headers above a line of case or combination labels.
    case = re.compile(r"^(?:case|combination)\s*[a-z]*\d+\b", re.IGNORECASE)
    first_data = 1
    for index, candidate in enumerate(rows[1:3], 1):
        if len(candidate) != len(header):
            continue
        repeated_group = not header[0] and len(set(header[1:])) == 1 and all(candidate)
        if repeated_group or sum(bool(case.match(value)) for value in candidate[1:]) >= 2:
            header = tuple(
                " / ".join(dict.fromkeys(filter(None, (above, below))))
                for above, below in zip(header, candidate)
            )
            first_data = index + 1
    return header, first_data


def _row_key(value: str, header: str) -> str:
    if _NUMERIC.fullmatch(value) and (unit := _UNIT.search(header)):
        return f"{value} {unit[1].casefold()}"
    return value


def _facts(
    docs: list[dict[str, str]],
    term_counts: Counter[str],
    numbered_tables: set[tuple[str, str]],
) -> dict:
    entities: dict[str, dict] = {}
    relations: dict[tuple[str, str, str], dict] = {}

    def entity(kind: str, key: str, name: str, **properties: str | int) -> str:
        name = "".join(ch if ch.isprintable() else " " for ch in name).strip() or key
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
            rows = parse_table(doc["table"])
            if rows:
                headers, first_data = _table_headers(rows)
                headers += ("",) * (max(map(len, rows)) - len(headers))
                columns = [
                    entity(
                        "TableColumn", f"{doc['id']}/{col}", label or f"Column {col + 1}",
                        index=col,
                    )
                    for col, label in enumerate(headers)
                ]
                for index, values in enumerate(rows):
                    row_label = _row_key(values[0], headers[0])
                    row = entity(
                        "TableRow",
                        f"{doc['id']}/{index}",
                        row_label or f"Row {index + 1}",
                        index=index,
                        key_label=headers[0],
                        is_data=int(index >= first_data),
                    )
                    edge(table, "HAS_ROW", row, " | ".join(values))
                    for col, value in enumerate(values):
                        if not value:
                            continue
                        cell = entity(
                            "TableCell", f"{doc['id']}/{index}/{col}", value
                        )
                        edge(row, "HAS_CELL", cell, value)
                        edge(cell, "IN_COLUMN", columns[col], headers[col])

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


_CELL_TRAVERSAL = """
MATCH (p:Entity)-[ownership:RELATES]->(t:Entity)-[at_row:RELATES]->(r:Entity)
      -[at_cell:RELATES]->(c:Entity)-[at_column:RELATES]->(h:Entity)
WHERE NOT p.ns <> $ns AND {seek}
  AND NOT ownership.etype <> 'CONTAINS_TABLE' AND ownership.is_current = true
  AND NOT at_row.etype <> 'HAS_ROW' AND at_row.is_current = true
  AND NOT at_cell.etype <> 'HAS_CELL' AND at_cell.is_current = true
  AND NOT at_column.etype <> 'IN_COLUMN' AND at_column.is_current = true
RETURN p.name AS passage, t.name AS table_address, t.sid AS table_id,
       r.name AS row_label, r.doc AS row_doc,
       c.name AS value, h.name AS column_label, h.doc AS column_doc, c.sid AS cell_id
"""

_SCS = re.compile(r"\b(?:scs|subcarrier spacing)\b", re.IGNORECASE)

_STOP_WORDS = {
    "a", "an", "and", "at", "by", "for", "in", "is", "of", "on", "or", "the", "to",
    "value", "values", "with", "what", "which", "are",
}


def _label_words(label: str) -> set[str]:
    label = _SCS.sub("scs", label.casefold())
    label = re.sub(r"(\d)\s*(?:%|percentile\b|percent\b)", r"\1percent", label)
    label = _ROW_REQUEST.sub(lambda match: match[1] + match[2], label)
    return set(re.findall(r"[^\W_]+(?:\.\d+)?(?:[a-z]+)?", label)) - _STOP_WORDS


def _label_score(label: str, words: set[str]) -> float:
    segments = [_label_words(segment) for segment in label.split(" / ")]
    best = 0.0
    for segment in segments:
        if not segment or not segment & words:
            continue
        if {word for word in segment if word[0].isdigit()} - words:
            continue
        overlap = len(segment & words)
        coverage = overlap / len(segment)
        if coverage >= 0.5:
            best = max(best, coverage * (1 + min(overlap, 5) / 5))
    return best


def _entity_properties(document: str) -> dict:
    return json.loads(json.loads(document)["properties_json"])


async def lookup_cells(question: str, limit: int = 5) -> list[CellMatch]:
    """Return source coordinates for named table rows and columns."""
    return await _lookup_cells(question, limit)


async def _lookup_cells(
    question: str, limit: int, seed_table_keys: set[int] | None = None, evidence=None
) -> list[CellMatch]:
    if limit <= 0:
        return []
    table_addresses = {_address(value) for value in _TABLE.findall(question)}
    requested_specs = set(_SPEC.findall(question))
    config = _CONFIG_REQUEST.search(question)
    query_text = _SPEC.sub("", _TABLE.sub("", question))
    words = _label_words(query_text)
    if table_addresses and requested_specs:
        keys = {
            _storage_key(f"table:{spec}/{address.lower()}")
            for spec in requested_specs for address in table_addresses
        }
    elif table_addresses:
        keys = await _anchor_ids(table_addresses, entity_type="Table")
    else:
        keys = seed_table_keys or set()
    seek = "t.id IN $keys"
    if config and not table_addresses and not keys:
        row_names = {f"{value} {unit.casefold()}" for value, unit in _ROW_REQUEST.findall(question)}
        row_keys = await _anchor_ids(row_names, entity_type="TableRow")
        if row_keys:
            keys = row_keys
            seek = "r.id IN $keys"
    if not keys:
        return []

    result = await _connection().run_cypher(
        _CELL_TRAVERSAL.format(seek=seek), {"ns": _NAMESPACE, "keys": sorted(keys)}
    )
    if evidence is not None:
        evidence.extend(result.rows)
    cells: list[tuple[float, CellMatch]] = []
    row_properties: dict[str, dict] = {}
    column_properties: dict[str, dict] = {}
    for record in result.rows:
        address = record["table_address"]
        spec = _scope(record["table_id"])
        if requested_specs and spec not in requested_specs:
            continue
        cell_passage = record["cell_id"].split(":", 1)[1].split("/", 1)[0]
        if cell_passage != record["passage"]:
            continue
        row_doc, column_doc = record["row_doc"], record["column_doc"]
        if row_doc not in row_properties:
            row_properties[row_doc] = _entity_properties(row_doc)
        if column_doc not in column_properties:
            column_properties[column_doc] = _entity_properties(column_doc)
        row_props, column_props = row_properties[row_doc], column_properties[column_doc]
        row, col = row_props["index"], column_props["index"]
        if not row_props["is_data"] or col == 0:
            continue
        row_label, column_label = record["row_label"], record["column_label"]
        if config and not any(
            f"configuration type {config[1]}" == segment
            for segment in column_label.casefold().split(" / ")
        ):
            continue
        if config and _SCS.search(question) and not _SCS.search(row_props["key_label"]):
            continue
        row_score = _label_score(row_label, words)
        column_score = _label_score(column_label, words)
        if not row_score or (not column_score and not table_addresses and not config):
            continue
        value = record["value"]
        cells.append(
            (
                row_score + column_score,
                {
                    "id": record["passage"],
                    "row": row,
                    "col": col,
                    "value": value,
                    "path": [
                        f"3GPP {spec} Table {address}",
                        "HAS_ROW",
                        row_label,
                        "HAS_CELL",
                        value,
                        "IN_COLUMN",
                        column_label,
                        record["passage"],
                    ],
                },
            )
        )
    cells.sort(key=lambda pair: (-pair[0], pair[1]["id"], pair[1]["row"], pair[1]["col"]))
    return [cell for _, cell in cells[:limit]]


_ANCHOR_QUERY = """
MATCH (a:Entity)
WHERE a.name IN $names AND NOT a.ns <> $ns {type_filter}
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


async def _anchor_ids(names: set[str], entity_type: str | None = None) -> set[int]:
    if not names:
        return set()
    parameters = {"ns": _NAMESPACE, "names": sorted(names)}
    type_filter = ""
    if entity_type:
        parameters["type"] = entity_type
        type_filter = "AND a.type = $type"
    result = await _connection().run_cypher(
        _ANCHOR_QUERY.format(type_filter=type_filter), parameters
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


async def expand(question: str, seeds: list[str], limit: int = 10, evidence=None) -> list[Expansion]:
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

    seed_table_keys = {
        edge["anchor_key"]
        for edge in seed_edges
        if edge["relation"] in {"CONTAINS_TABLE", "REFERENCES_TABLE"}
    }
    for cell in await _lookup_cells(question, limit, seed_table_keys, evidence):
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
