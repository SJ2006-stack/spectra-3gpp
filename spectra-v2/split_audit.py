"""Report cross-split overlaps without changing scores or exposing answers."""
from collections import defaultdict
import json
from corpus import questions


def audit():
    train,test=questions('train'),questions('test')
    seen=defaultdict(set)
    for _,q,g,t in train:
        seen[q.strip().casefold()].add((g,t))
    targets={t for _,_,_,t in train}
    clashes=[i for i,q,g,t in test if any(g!=a and t!=b for a,b in seen.get(q.strip().casefold(),()))]
    return dict(shared_ids=len({x[0] for x in train}&{x[0] for x in test}),
                test_questions_with_shared_target=sum(t in targets for _,_,_,t in test),
                conflicting_prompts=clashes)


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))
