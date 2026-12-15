"""Replay the source-byte and reference hit curves from V2 without a reader."""
import json
from corpus import ROOT,load_docs,questions,sha
import packing

def main():
    docs={r['id']:r for r in load_docs()}
    frozen={(r['id'],r['arm']):r for r in map(json.loads,(ROOT/'frozen/retrieval.jsonl').read_text().splitlines())}
    results={}
    sets={}
    for arm in ('graph','graph_off'):
        hits=[set() for k in range(5)]
        sizes=[0]*5
        for key,q,_,ref in questions():
            row=frozen[key,arm]
            assert row['question']==q and len(row['ids'])==5
            excerpts=[]
            for i,pid in enumerate(row['ids']):
                doc=packing.compact(docs[pid],q).encode()[:1100].decode(errors='ignore')
                excerpts.append(f'[{i+1}] '+doc)
                context='\n\n'.join(excerpts)
                if i==2:assert sha(context)==row['context_sha256']
                sizes[i]+=len(context.encode())
                if ref in row['ids'][:i+1]:hits[i].add(key)
        sets[arm]=hits
        results[arm]=dict(hits=list(map(len,hits)),source_bytes=sizes)
    a,b=sets['graph'][2],sets['graph_off'][3]
    results['graph3_vs_control4']=dict(shared=len(a&b),graph_only=len(a-b),control_only=len(b-a),
        byte_reduction=1-results['graph']['source_bytes'][2]/results['graph_off']['source_bytes'][3])
    print(json.dumps(results,indent=2))

if __name__=='__main__':main()
