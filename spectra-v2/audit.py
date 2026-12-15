"""Training-only diagnostic. No hosted calls or test queries."""
import asyncio
from collections import Counter
import json
import corpus
import engine
import graph_engine
from evaluate import norm


async def audit():
    queries=corpus.questions('train', 160)
    results={}
    try:
        for arm in ('vector','graph_off','graph'):
            counts=Counter()
            for _,q,g,target in queries:
                ids,paths=await engine.rank(q,arm)
                counts['questions']+=1
                counts['top1']+=ids[0]==target
                counts['top3']+=target in ids[:3]
                counts['top5']+=target in ids
                counts['source_and_literal_answer']+=bool(g.strip() and target in ids[:3] and norm(g) in norm(engine.packing.compact(engine.BY_ID[target],q)))
                cell=engine.check_cells(q,ids,'',-1)
                if cell:
                    counts['extracted']+=1
                    counts['correct_extractions']+=norm(cell[0])==norm(g) and ids[cell[1]]==target
                counts['cell_paths']+=any('HAS_CELL' in path for path in paths.values())
            results[arm]=dict(counts)
            print(arm,dict(counts),flush=True)
        (corpus.ROOT/'results').mkdir(exist_ok=True)
        (corpus.ROOT/'results/train-audit.json').write_text(json.dumps(results,indent=2))
    finally:
        await graph_engine.close()


if __name__=='__main__':
    asyncio.run(audit())
