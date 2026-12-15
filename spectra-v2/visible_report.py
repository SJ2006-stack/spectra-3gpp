"""Validate and summarize the paired Gemini prompt experiment."""
import json
from collections import Counter
from pathlib import Path
import corpus
import engine
import reader_prompt
import visible_prompt
from evaluate import norm


def summarize(rows):
    labels={i:(q,g,t) for i,q,g,t in corpus.questions('train')[850:]}
    prompts={'original':reader_prompt.SYSTEM,'candidate':visible_prompt.SYSTEM}
    scores={k:Counter() for k in prompts}
    seen=set()
    pairs=Counter()
    for row in rows:
        key=row['id']
        assert key not in seen and key in labels
        seen.add(key)
        q,g,target=labels[key]
        ids=row['ids']
        assert g.strip() and len(set(ids))==len(ids)==3
        assert row['context_sha256']==corpus.sha(engine.context(ids,q))
        assert set(row['outputs'])==set(prompts)
        for arm,prompt in prompts.items():
            out=row['outputs'][arm]
            assert out['prompt_sha256']==corpus.sha(prompt)
            index=out['citation']
            ok=0<=index<3 and 'UNKNOWN' not in out['answer'].upper()
            exact=ok and norm(out['answer'])==norm(g)
            assert exact==out['exact'] and (exact and ids[index]==target)==out['verified']
            scores[arm].update(dict(exact=int(exact),verified=int(out['verified']),
                                    abstained=int(not ok),inputs=out['inputs'],outputs=out['outputs']))
        change=int(row['outputs']['candidate']['exact'])-int(row['outputs']['original']['exact'])
        pairs[{1:'wins',-1:'losses',0:'ties'}[change]]+=1
    return dict(n=len(seen),scores=scores,paired=pairs)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--recorded',action='store_true')
    path=Path(__file__).parent/('docs/prompt-pilot.jsonl' if parser.parse_args().recorded else 'reader-study/visible-prompt.jsonl')
    print(json.dumps(summarize([json.loads(x) for x in path.read_text().splitlines()]),indent=2))
