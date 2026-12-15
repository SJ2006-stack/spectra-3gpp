"""Compare three indexes on identical questions. Never open gold labels."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from lookup import key, parse, decide

HERE=Path(__file__).resolve().parent

def indexes():
    graph=json.loads((HERE/'traversals.json').read_text())
    data=(HERE/'records.jsonl').read_bytes()
    if graph['sha256']!=sha256(data).hexdigest():
        raise ValueError('Stale graph export')
    flat=defaultdict(list)
    blind=defaultdict(list)
    for r in map(json.loads,data.splitlines()):
        addr=key(r)
        flat[addr].append({k:r[k] for k in ('value','version','url')})
        blind[addr].append({'value':r['value']})
    for rows in flat.values():
        rows.sort(key=lambda row:row['version'])
    if graph['index']!=flat:
        raise ValueError('Traversal did not preserve source facts')
    return {'graph':graph['index'],'flat':flat,'blind':blind}


def infer(question,arm,index):
    try:
        address,version,release=parse(question)
    except ValueError:
        return dict(status='unsupported',candidates=[]),[]
    rows=index.get(address,[])
    result=decide(rows,version,release,blind=arm=='blind')
    paths=[]
    if arm=='graph':
        for c in result['candidates']:
            source=next(r['url'] for r in rows if r['version']==c['version'] and r['value']==c['value'])
            paths.append([address,'HAS_OBSERVATION',c['value'],'IN_EDITION',c['version'],source])
    return result,paths


def run(items,out):
    source=indexes()
    questions=list(map(json.loads,items.read_text().splitlines()))
    if len({q['id'] for q in questions})!=len(questions) or any(set(q)!={'id','question'} for q in questions):
        raise ValueError('Expected unique IDs and question text only')
    out.mkdir(parents=True,exist_ok=True)
    rows={a:[] for a in source}
    paths=[]
    for q in questions:
        for arm,index in source.items():
            result,trace=infer(q['question'],arm,index)
            rows[arm].append(dict(id=q['id'],**result))
            if arm=='graph':
                paths.append(dict(id=q['id'],paths=trace))
    for name,records in dict(rows,paths=paths).items():
        (out/(name+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records))
    print(len(questions),'items per arm,',len(paths),'trace records')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--items',type=Path,default=HERE/'items.jsonl')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    run(a.items,a.out)
