"""Verify the shipped records without making model or network calls."""
from pathlib import Path
import json, hashlib
from transfer import HERE, score
for line in (HERE/'freeze.sha256').read_text().splitlines():
    digest,path=line.split(maxsplit=1)
    if hashlib.sha256((HERE.parent/path).read_bytes()).hexdigest()!=digest:
        raise ValueError(path)
assert score(HERE/'predictions.jsonl') == json.loads((HERE/'scores.json').read_text())
print("Verified 774 transfer predictions and reproduced all transfer metrics")
