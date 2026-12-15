"""Abstain when a unique cell has weak source support."""
import packing
import trial_windows
from rerank import _constraints
from retrieval import _table_ids, _spec_ids


def accept(q, docs, index):
    """Check a fallback's zero-based citation against the three reader sources."""
    if not 0 <= index < min(3, len(docs)) or not docs[index].get("table"):
        return False
    refs, specs = _table_ids(q), _spec_ids(q)
    wanted = _constraints(q)
    words = packing._tokens(q) - {"table", "value", "given"}
    scores = {}
    for rank, doc in enumerate(docs[:3]):
        if not doc.get("table"):
            continue
        caption = doc["text"].strip().split(":", 1)[0]
        if refs and not refs.intersection(_table_ids(caption)):
            continue
        if specs and not specs.intersection(_spec_ids(doc.get("title", ""))):
            continue
        heading = " ".join(doc.get(k, "") for k in ("title", "release", "section", "text"))
        visible = trial_windows.compact(doc, q)
        evidence = heading + "\n" + visible
        scores[rank] = (len(wanted & _constraints(evidence)),
                        len(words & packing._tokens(evidence)))
    if index not in scores:
        return False
    # Only explicit source identifiers can override retrieval priority.
    if index and not (refs or specs):
        return False
    return index == max(scores, key=scores.get)
