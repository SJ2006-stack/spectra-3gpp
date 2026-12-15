"""Fuse retrieval and graph rankings using the graph path relations."""
from collections.abc import Mapping, Sequence


_DIRECT_ANCHORS = frozenset({"CONTAINS_TABLE", "IN_CLAUSE"})


def fuse(ids: Sequence[str], paths: Mapping[str, Sequence[str]]) -> list[str]:
    """Return up to five passage IDs from base and graph results in rank order."""
    scores = {passage: 1 / (4 + rank) for rank, passage in enumerate(ids)}

    for rank, (passage, path) in enumerate(paths.items()):
        direct_anchor = len(path) == 3 and path[1] in _DIRECT_ANCHORS
        if "HAS_CELL" in path or direct_anchor:
            weight = 0.20
        elif "REFERENCES_TABLE" in path:
            weight = 0.08
        elif "MENTIONS_TERM" in path:
            weight = 0.10
        else:
            weight = 0.015
        scores[passage] = scores.get(passage, 0.0) + weight / (1 + 0.2 * rank)

    return sorted(scores, key=scores.__getitem__, reverse=True)[:5]
