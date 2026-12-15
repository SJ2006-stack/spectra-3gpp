"""Frozen Telco-DPR small corpus, separated from the query and scoring files."""
import hashlib
import json
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
REV = '487c88f90b769efc189caf6ae50886e38eef9f7e'
ARMS = ('vector','hybrid','graph_off','graph')


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def load_docs():
    records = duckdb.read_parquet(str(DATA/'corpus.parquet')).project(
        'id, Document_title, Section_name, text, "Table", Document_release').order('id').fetchall()
    docs = [dict(zip(('id','title','section','text','table','release'), (v or '' for v in row))) for row in records]
    if len(set(x['id'] for x in docs)) != 984:
        raise ValueError('Expected 984 unique passages')
    return docs


def questions(split='test', limit=0):
    if split not in ('train','test'):
        raise ValueError(split)
    con = duckdb.connect()
    try:
        rows = con.execute('SELECT q.id,q.question,q.answer,t.corpus_id FROM read_parquet(?) t JOIN read_parquet(?) q ON q.id=t.query_id',
                           [str(DATA/f'{split}.parquet'),str(DATA/'queries.parquet')]).fetchall()
    finally:
        con.close()
    ordered = sorted(rows, key=lambda r: sha('spectra-v1/'+r[0]))
    return ordered[:limit] if limit else ordered


def manifest():
    return {'revision':REV,'files':{p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(DATA.glob('*.parquet'))},
            'test_order':[q[0] for q in questions()]}


def check():
    if json.loads((DATA/'manifest.json').read_text()) != manifest():
        raise ValueError('Frozen inputs changed')
    train, test = questions('train'), questions()
    ids={d['id'] for d in load_docs()}
    assert len(train)==1218 and len(test)==523
    assert not {x[0] for x in train}.intersection(x[0] for x in test)
    assert all(ref in ids for _,_,a,ref in train+test)
    assert sum(not x[2].strip() for x in test)==4
    print('Verified 984 passages, 1218 train questions and 523 test questions.')


if __name__=='__main__':
    check()
