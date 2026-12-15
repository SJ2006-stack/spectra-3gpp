"""Reproducible deterministic reference resolution on fixed public passages."""
import hashlib,json,sys
from pathlib import Path
import flat
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/'spectra-v2'))
from corpus import load_docs

def load(name):
    return [json.loads(l) for l in (ROOT/name).read_text().splitlines()]

def graph(index,links,item):
    result=flat.resolve(index,item,follow=False)
    if result['value'] is not None:return result
    source=index.get(item['table'])
    if not source:return result
    key=source['id'],item['table']
    if key in links:
        destination=links[key]
        target=flat.table_number(destination)
        if target and flat.read_reference(source,item)==target:
            result['path'].append(destination['id'])
            result.update(value=flat.read_value(destination,item),target=target)
    return result

def predictions(items,docs):
    import engine
    from rerank import rerank
    index=flat.build(docs)
    byid={d['id']:d for d in docs}
    paths=json.loads((ROOT/'paths.json').read_text())['paths']
    links={(src,name):byid[dest] for src,name,dest in paths}
    assert len(links)==len(paths)
    ranker=engine.retriever()
    ranker.warm([i['question'] for i in items])
    for i in items:
        q=i['question']
        methods={}
        for arm in ('vector','hybrid','graph_off'):
            ids=ranker.rank(q,arm,10)
            if arm=='graph_off':ids=rerank(q,ids,byid)
            pred=dict(value=None,target=None,path=ids[:3])
            for key in ids[:3]:
                v=flat.read_value(byid[key],i)
                if v is not None:
                    pred.update(value=v,target=flat.table_number(byid[key]))
                    break
            methods[arm]=pred
        methods['named_only']=flat.resolve(index,i,follow=False)
        methods['join']=flat.resolve(index,i)
        methods['graph']=graph(index,links,i)
        yield dict(id=i['id'],arms=methods)

def score(items,preds,docs):
    gold={r['id']:r for r in load('gold.jsonl')}
    assert len(gold)==len(items)==len(preds)==len({i['id'] for i in items})
    tables=flat.build(docs)
    summary={}
    for i,p in zip(items,preds):
        assert i['id']==p['id']
        g=gold[i['id']]
        src=tables[i['table']]['id']
        dest=tables[g['target']]['id']
        for name,r in p['arms'].items():
            correct=r['value'] is not None and abs(r['value']-g['value'])<=1e-6
            cited=r['target']==g['target']
            found=dest in r['path']
            complete=correct and cited and found and src in r['path']
            m=summary.setdefault(g['kind'],{}).setdefault(name,{})
            for k,v in dict(n=1,correct=correct,destination=cited,complete=complete,
                            target_retrieved=found,abstain=r['value'] is None).items():
                m[k]=m.get(k,0)+int(v)
    return summary

if __name__=='__main__':
    for line in (ROOT/'freeze.sha256').read_text().splitlines():
        digest,name=line.split()
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise ValueError(name)
    items=load('items.jsonl')
    docs=load_docs()
    if '--replay' in sys.argv:
        preds=load('predictions.jsonl')
    else:
        preds=list(predictions(items,docs))
        (ROOT/'predictions.jsonl').write_text(''.join(json.dumps(p)+'\n' for p in preds))
    out=score(items,preds,docs)
    if '--replay' in sys.argv:
        assert out==json.loads((ROOT/'scores.json').read_text())
    else:
        (ROOT/'scores.json').write_text(json.dumps(out,indent=2)+'\n')
    for k,v in out.items():
        for name,m in v.items(): print(k,name,*m.values())
