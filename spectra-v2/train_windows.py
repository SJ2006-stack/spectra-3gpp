"""Reader budget diagnostic on training data only. Gold joins after retrieval."""
from collections import Counter
from corpus import questions
from engine import BY_ID, retriever
from packing import compact
from experimental_pack import compact as candidate
from rerank import rerank
from evaluate import norm


def compare(rows):
    counts=Counter()
    index=retriever()
    for _,q,g,target in rows:
        if not g.strip(): continue
        counts['labeled']+=1
        ids=rerank(q,index.rank(q,'graph_off',10),BY_ID)[:5]
        for label,packer in [("original",compact),("candidate",candidate)]:
            excerpts=[packer(BY_ID[i],q).encode() for i in ids]
            for k,budget in ((3,1100),(5,660),(5,1100)):
                tag=f'{label} {k}x{budget}'
                counts[tag,'top']+=target in ids[:k]
                if target in ids[:k]:
                    text=excerpts[ids.index(target)][:budget].decode(errors='ignore')
                    counts[tag,'literal']+=bool(g.strip() and norm(g) in norm(text))
    return counts


if __name__=='__main__':
    rows=questions('train')
    print('first 160',compare(rows[:160]),flush=True)
    print('remaining',compare(rows[160:]))
