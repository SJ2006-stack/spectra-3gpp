"""Reconstruct predictions and paired metrics, then compare with the release."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
import sys
import json
from predict import run, HERE


def verify():
    for filename in ['freeze.sha256','method.sha256']:
        for line in (HERE/filename).read_text().splitlines():
            digest,name=line.split(maxsplit=1)
            if hashlib.sha256((HERE.parents[1]/name).read_bytes()).hexdigest()!=digest:
                raise ValueError('Hash mismatch '+name)
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)
        run(HERE/'items.jsonl',target)
        for arm in ['graph','flat','blind','paths']:
            name=arm+'.jsonl'
            if (target/name).read_bytes()!=(HERE/'results'/name).read_bytes():
                raise ValueError('Replay mismatch '+arm)
        metrics=json.loads(subprocess.check_output([sys.executable,str(HERE/'score.py'),str(HERE/'gold.jsonl'),
            *(str(target/(a+'.jsonl')) for a in ['graph','flat','blind'])]))
        if metrics!=json.loads((HERE/'results/metrics.json').read_text()):
            raise ValueError('Scoring mismatch')
        print('Verified three decision files, graph paths and paired release metrics')

if __name__=='__main__':
    verify()
