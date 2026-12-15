"""Replay the preregistered 80 training questions with their captured resolver hits."""
from collections import Counter
import json
from corpus import ROOT,questions
from engine import BY_ID
from packing import compact as base
from packing_graph import compact
from trial_failures import literal


def check(path):
    data=[json.loads(x) for x in path.read_text().splitlines()]
    train=questions('train',80)
    assert [x['id'] for x in data]==[i for i,*_ in train]
    counts=Counter()
    for row,(i,q,g,t) in zip(data,train):
        ids,hit=row['ids'],row['hit']
        counts['questions']+=1
        counts['hits']+=bool(hit)
        for key in ids:
            doc=BY_ID[key]
            old=base(doc,q)
            lex=compact(doc,q)
            guided=compact(doc,q,hit)
            assert max(len(x.encode()) for x in (old,lex,guided))<=1100
            if not doc['table']:
                assert old==lex==guided
            counts['changed_excerpts']+=lex!=guided
            if key!=t or not g.strip():
                continue
            counts['labeled_retrieved']+=1
            source=literal(g,doc['table']+'\n'+doc['text'])
            for name,excerpt in [('original',old),('lexical',lex),('graph',guided)]:
                counts[name+'_visible']+=literal(g,excerpt)
                counts[name+'_clipped']+=source and not literal(g,excerpt)
            counts['gained']+=literal(g,guided) and not literal(g,lex)
            counts['lost']+=literal(g,lex) and not literal(g,guided)
    return counts


if __name__=='__main__':
    import sys
    from pathlib import Path
    print(json.dumps(check(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'reader-study/train-hits.jsonl'),indent=2))
