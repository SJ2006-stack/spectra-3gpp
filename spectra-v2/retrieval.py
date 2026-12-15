"""Offline dense, lexical+dense, and source-structure retrieval baselines."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import shutil
import sqlite3
import tempfile
from threading import Lock
import urllib.request

import numpy as np
import onnxruntime as ort
from rank_bm25 import BM25Okapi
from tokenizers import Tokenizer


CACHE = Path(__file__).resolve().parent / ".cache"
MODEL_REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
MODEL_URL = f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{MODEL_REVISION}"
TOKENIZER_HASH = "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037"
ARM64_HASH = "4278337fd0ff3c68bfb6291042cad8ab363e1d9fbc43dcb499fe91c871902474"
PORTABLE_HASH = "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452"
MODEL_NAME = "model_qint8_arm64.onnx" if platform.machine() in {"arm64", "aarch64"} else "model.onnx"
DENSE_VERSION = f"{MODEL_REVISION}:{MODEL_NAME}:passages-v1"
TABLE_ID = re.compile(r"\btable\s+((?:[a-z]\.)?\d+(?:\.\d+)*[-–]\d+[a-z]?|[a-z][-–]\d+[a-z]?)\b", re.I)
SPEC_ID = re.compile(r"\b(?:[2345]\s*gpp\s+)?(?:tr|ts)\s*(\d{2}\s*\.\s*\d{3})\b", re.I)
RELEASE_ID = re.compile(r"\b(?:release|rel)[\s-]*(\d{1,2})\b", re.I)
STOP_WORDS = frozenset(
    "a an and are as at be been by can could did do does for from has have how in into is it "
    "its may of on or per should than that the their these they this to was were what when "
    "where which who why will with would according following table".split()
)


def model_files() -> Path:
    """Fetch the pinned model once so retrieval can run with networking disabled."""
    dest = CACHE / "model"
    dest.mkdir(parents=True, exist_ok=True)
    assets = (
        ("tokenizer.json", "tokenizer.json", TOKENIZER_HASH),
        (f"onnx/{MODEL_NAME}", MODEL_NAME, ARM64_HASH if MODEL_NAME != "model.onnx" else PORTABLE_HASH),
    )
    for remote, local, expected in assets:
        path = dest / local
        if path.is_file() and sha256(path.read_bytes()).hexdigest() == expected:
            continue
        with tempfile.NamedTemporaryFile(dir=dest, delete=False) as temporary:
            downloaded = Path(temporary.name)
        try:
            with urllib.request.urlopen(f"{MODEL_URL}/{remote}", timeout=120) as response:
                with downloaded.open("wb") as output:
                    shutil.copyfileobj(response, output)
            if sha256(downloaded.read_bytes()).hexdigest() != expected:
                raise ValueError(f"Unexpected checksum for {remote}")
            downloaded.replace(path)
        finally:
            downloaded.unlink(missing_ok=True)
    return dest


def tokenize(text: str) -> list[str]:
    """Keep technical identifiers alongside their component terms."""
    text = text.lower().translate(str.maketrans("–—−", "---"))
    text = re.sub(r"(?<=\d)\s+(?=(?:[gmk]?hz|km|ms|db|dbm)\b)", "", text)
    return re.findall(r"[^\W_]+", text) + re.findall(
        r"(?<!\w)[a-z0-9]+(?:[.-][a-z0-9]+)+(?!\w)", text
    )


def parse_table(table: str) -> tuple[tuple[str, ...], ...]:
    """Parse pipe-delimited source rows, including multiline cells and grid rules."""
    rows = []
    pending = []
    for line in table.splitlines():
        stripped = line.strip()
        if re.fullmatch(r"(?:\+[-=]+)+\+", stripped) or re.fullmatch(r"[|:\-\s]+", stripped):
            continue
        if stripped.startswith("|") and pending:
            # A new row can follow an unclosed continuation in malformed input.
            rows.append(tuple(cell.strip() for cell in " ".join(pending).strip(" |").split("|")))
            pending.clear()
        if stripped.startswith("|") or pending:
            pending.append(stripped)
            if stripped.endswith("|") and stripped != "|":
                rows.append(tuple(cell.strip() for cell in " ".join(pending).strip()[1:-1].split("|")))
                pending.clear()
    if pending:
        rows.append(tuple(cell.strip() for cell in " ".join(pending).strip(" |").split("|")))
    return tuple(row for row in rows if any(row))


def _table_text(table: str, rows: tuple[tuple[str, ...], ...]) -> str:
    if not rows:
        return table
    return "\n".join(" | ".join(row) for row in rows)


def _table_ids(text: str) -> set[str]:
    return {value.lower().replace("–", "-") for value in TABLE_ID.findall(text)}


def _spec_ids(text: str) -> set[str]:
    return {re.sub(r"\s+", "", value) for value in SPEC_ID.findall(text)}


class _Encoder:
    def __init__(self):
        dest = model_files()
        self.tokenizer = Tokenizer.from_file(str(dest / "tokenizer.json"))
        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()
        self.cls = self.tokenizer.token_to_id("[CLS]")
        self.sep = self.tokenizer.token_to_id("[SEP]")
        self.pad = self.tokenizer.token_to_id("[PAD]")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        options.inter_op_num_threads = 1
        options.log_severity_level = 3
        self.session = ort.InferenceSession(
            str(dest / MODEL_NAME), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self.input_names = {item.name for item in self.session.get_inputs()}

    def ids(self, texts):
        return [
            encoding.ids for encoding in self.tokenizer.encode_batch(texts, add_special_tokens=False)
        ]

    def encode(self, token_ids):
        vectors = np.empty((len(token_ids), 384), dtype=np.float32)
        order = sorted(range(len(token_ids)), key=lambda index: len(token_ids[index]))
        for start in range(0, len(order), 32):
            batch = order[start : start + 32]
            lengths = [len(token_ids[index]) + 2 for index in batch]
            ids = np.full((len(batch), max(lengths)), self.pad, dtype=np.int64)
            mask = np.zeros_like(ids)
            for row, (index, length) in enumerate(zip(batch, lengths)):
                ids[row, :length] = [self.cls, *token_ids[index], self.sep]
                mask[row, :length] = 1
            inputs = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in self.input_names:
                inputs["token_type_ids"] = np.zeros_like(ids)
            token_vectors = self.session.run(None, inputs)[0]
            pooled = (token_vectors * mask[:, :, None].astype(np.float32)).sum(axis=1)
            norms = np.linalg.norm(pooled, axis=1, keepdims=True)
            vectors[batch] = pooled / np.maximum(norms, 1e-12)
        return vectors


class Retriever:
    """Rank stable document IDs for the vector, hybrid, and graph_off arms."""

    def __init__(self, docs):
        docs = sorted(docs, key=lambda doc: doc["id"])
        self.ids = [doc["id"] for doc in docs]
        if len(set(self.ids)) != len(self.ids):
            raise ValueError("Document IDs must be unique")

        self._texts = []
        self._fields = []
        self._all_terms = []
        self._row_terms = []
        self._table_refs = []
        self._spec_refs = []
        self._releases = []
        lexical = []
        for doc in docs:
            rows = parse_table(doc["table"])
            table_text = _table_text(doc["table"], rows)
            heading = " ".join((doc["title"], doc["section"], doc["release"]))
            body = "\n".join((doc["text"], table_text)).strip()
            terms = tokenize(f"{heading}\n{body}")
            lexical.append(terms)
            self._texts.append((heading, body))
            self._all_terms.append(frozenset(terms))
            caption = doc["text"].lstrip().partition("\n")[0]
            self._fields.append(frozenset(tokenize(f"{doc['section']}\n{caption}")))
            self._row_terms.append([frozenset(tokenize(" ".join(row))) for row in rows])
            table_ids = _table_ids(caption) if doc["table"] else set()
            self._table_refs.append(table_ids)
            self._spec_refs.append(_spec_ids(doc["title"]))
            self._releases.append(set(RELEASE_ID.findall(doc["release"])) | {doc["release"].strip()})

        self._bm25 = BM25Okapi(lexical) if docs and any(lexical) else None
        df = Counter(term for terms in self._all_terms for term in terms)
        self._idf = {term: float(np.log1p(len(docs) / freq)) for term, freq in df.items()}
        self._encoder = None
        self._vectors = None
        self._starts = None
        self._query_cache = {}
        self._warm_lock = Lock()

    def _get_encoder(self):
        if self._encoder is None:
            self._encoder = _Encoder()
        return self._encoder

    def _load_index(self):
        if self._vectors is not None:
            return
        CACHE.mkdir(parents=True, exist_ok=True)
        digest = sha256(json.dumps([DENSE_VERSION, self.ids, self._texts]).encode()).hexdigest()
        path = CACHE / f"dense-{digest}.npz"
        if path.is_file():
            with np.load(path) as data:
                self._vectors, self._starts = data["vectors"], data["starts"]
            return
        encoder = self._get_encoder()
        prefixes = encoder.ids([heading for heading, _ in self._texts])
        bodies = encoder.ids([body for _, body in self._texts])
        passages = []
        starts = []
        for prefix, body in zip(prefixes, bodies):
            starts.append(len(passages))
            prefix = prefix[:62]
            window = 254 - len(prefix)
            offsets = list(range(0, max(1, len(body) - 27), window - 28))
            if len(offsets) > 8:
                indices = np.linspace(0, len(offsets) - 1, num=8, dtype=int)
                offsets = [offsets[index] for index in indices]
            passages.extend(prefix + body[start : start + window] for start in offsets)
        self._vectors = encoder.encode(passages)
        self._starts = np.array(starts, dtype=np.intp)
        with tempfile.NamedTemporaryFile(dir=CACHE, delete=False) as temporary:
            np.savez(temporary, vectors=self._vectors, starts=self._starts)
            name = temporary.name
        Path(name).replace(path)

    def warm(self, questions):
        """Precompute corpus and query vectors, persisting both to the local cache."""
        if not self.ids:
            return
        with self._warm_lock:
            self._warm(questions)

    def _warm(self, questions):
        self._load_index()
        unseen = list(dict.fromkeys(q for q in questions if q not in self._query_cache))
        if not unseen:
            return
        keys = [sha256(f"{DENSE_VERSION}\0{q}".encode()).digest() for q in unseen]
        with sqlite3.connect(CACHE / "queries.sqlite3") as db:
            db.execute("CREATE TABLE IF NOT EXISTS vectors (key BLOB PRIMARY KEY, vector BLOB NOT NULL)")
            missing = []
            for key, question in zip(keys, unseen):
                row = db.execute("SELECT vector FROM vectors WHERE key = ?", (key,)).fetchone()
                if row is None:
                    missing.append((key, question))
                else:
                    self._query_cache[question] = np.frombuffer(row[0], dtype=np.float32)
            if not missing:
                return
            encoder = self._get_encoder()
            tokens = encoder.ids([question for _, question in missing])
            vectors = encoder.encode([ids[:254] for ids in tokens])
            self._query_cache.update((question, vector) for (_, question), vector in zip(missing, vectors))
            db.executemany(
                "INSERT OR IGNORE INTO vectors VALUES (?, ?)",
                ((key, vector.tobytes()) for (key, _), vector in zip(missing, vectors)),
            )

    @staticmethod
    def _rrf(scores):
        order = np.argsort(-scores, kind="stable")
        ordered = scores[order]
        first_in_tie = np.r_[True, ordered[1:] != ordered[:-1]]
        positions = np.arange(1, len(order) + 1)
        ranks = np.empty_like(order)
        ranks[order] = np.maximum.accumulate(np.where(first_in_tie, positions, 0))
        return 1.0 / (60 + ranks)

    def _structure(self, question, query_terms, hybrid):
        table_ids = _table_ids(question)
        spec_ids = _spec_ids(question)
        release_ids = set(RELEASE_ID.findall(question))
        weighted_terms = {
            term: self._idf[term] for term in set(query_terms) - STOP_WORDS if term in self._idf
        }
        weight = sum(weighted_terms.values()) or 1.0
        scores = hybrid.copy()
        for index in range(len(self.ids)):
            scores[index] += 0.05 * bool(table_ids & self._table_refs[index])
            scores[index] += 0.018 * bool(spec_ids & self._spec_refs[index])
            scores[index] += 0.010 * bool(release_ids & self._releases[index])

        # Row and heading evidence refine the top hybrid candidates.
        for index in np.argsort(-scores, kind="stable")[:100]:
            heading_match = sum(
                value for term, value in weighted_terms.items() if term in self._fields[index]
            )
            row_match = max(
                (sum(value for term, value in weighted_terms.items() if term in row)
                 for row in self._row_terms[index]),
                default=0.0,
            )
            scores[index] += (0.004 * heading_match + 0.007 * row_match) / weight
        return scores

    def rank(self, question, arm, limit=10):
        """Return up to limit document IDs in descending retrieval score."""
        if arm not in {"vector", "hybrid", "graph_off"}:
            raise ValueError(f"Unknown retrieval arm: {arm}")
        if not self.ids or limit <= 0:
            return []
        self.warm([question])
        dense = np.maximum.reduceat(self._vectors @ self._query_cache[question], self._starts)
        scores = dense
        if arm != "vector":
            query_terms = tokenize(question)
            scores = self._rrf(dense)
            if self._bm25 is not None and any(term in self._idf for term in query_terms):
                scores += self._rrf(self._bm25.get_scores(query_terms))
            if arm == "graph_off":
                scores = self._structure(question, query_terms, scores)
        order = np.lexsort((-dense, -scores))
        return [self.ids[index] for index in order[:limit]]


if __name__ == "__main__":
    print(model_files())
