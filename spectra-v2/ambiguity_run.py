"""Run the two fixed selectors on the same documents, before attaching any annotations."""
import argparse
import json
from pathlib import Path
import duckdb
from corpus import DATA, ROOT, load_docs, sha


def inputs(split):
    if split not in ('train', 'test'):
        raise ValueError('Invalid split')
    with duckdb.connect() as db:
        return db.execute("""
            SELECT q.id, q.question, t.corpus_id
            FROM read_parquet(?) t JOIN read_parquet(?) q ON t.query_id = q.id
            WHERE length(trim(q.answer)) > 0 ORDER BY q.id
        """, [str(DATA / (split + '.parquet')), str(DATA/'queries.parquet')]).fetchall()


def run(split, out):
    from ambiguity_selector import select
    from ambiguity_graph import GraphCells
    from ambiguity_flat import cells
    from retrieval import parse_table
    docs = {doc['id']:doc for doc in load_docs()}
    cases = inputs(split)
    if split=='test' and (len(cases)!=519 or len({i for i,_,_ in cases})!=519):
        raise ValueError('Incomplete test population')
    graph = GraphCells()
    predictions = {'graph':[], 'flat':[]}
    evidence = []
    mismatches = []
    for key, question, ref in cases:
        doc = docs[ref]
        table = parse_table(doc['table'])
        sources = {}
        for arm, lookup in [('graph',graph.cells), ('flat',cells)]:
            available = sorted(lookup(doc),key=lambda c:(c['row'],c['col'],c['value']))
            sources[arm] = available
            decision = select(question, available)
            result = dict(id=key,status=decision['status'],candidates=[])
            coordinates = {(c['row'],c['col']):c for c in available}
            for match in decision['candidates']:
                r,c,v = match['row'], match['col'], match['value']
                assert coordinates[r,c]['value']==v
                result['candidates'].append(dict(row=r,col=c,value=v))
                if arm=='graph':
                    path = graph.path(doc,r,c)
                    if not path or v!=path[4] or path[-1]!=ref:
                        raise ValueError('Candidate path mismatch')
                    evidence.append(dict(id=key,source=ref,row=r,col=c,value=v,path=path,
                                         raw=table[r][c]))
            predictions[arm].append(result)
        if sources['graph'] != sources['flat']:
            mismatches.append(key)
    out.mkdir(parents=True, exist_ok=True)
    for name,rows in {**predictions,'paths':evidence}.items():
        (out/(name+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    files = [ROOT/f'ambiguity_{name}.py' for name in ('flat','graph','selector','run')]
    files += [ROOT.parent/'ambiguity'/name for name in ('STEP3.md','score_step3.py') if (ROOT.parent/'ambiguity'/name).exists()]
    manifest = dict(split=split,n=len(cases),source_differences=mismatches,
        decision_differences=[g['id'] for g,f in zip(*predictions.values()) if g!=f],
        paths=len(evidence),checksums={p.name:sha(p.read_text()) for p in files+list(out.glob('*.jsonl'))})
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(split,len(cases),'source differences',len(mismatches),'decision differences',len(manifest['decision_differences']),'paths',len(evidence))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--split',choices=['train','test'],required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    run(args.split,args.out)
