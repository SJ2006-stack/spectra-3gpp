"""One reader, one context policy, four retrieval arms."""
import asyncio
import os
import re
import time
from functools import lru_cache
import httpx
from corpus import ARMS, load_docs, sha
from retrieval import parse_table, Retriever

HOSTED = bool(os.getenv('GEMINI_KEY_FILE'))
MODEL = 'gemini-3.5-flash-lite' if HOSTED else os.getenv('SPECTRA_MODEL', 'qwen2.5:3b')
OLLAMA = 'http://127.0.0.1:11434'
DOCS = load_docs()
BY_ID = {d['id']:d for d in DOCS}
DEFAULT = 'For SCS of 60 kHz, what is the minimum supported coherence bandwidth in Configuration type 2?'
EXAMPLES = [DEFAULT,'What is the minimum coherence bandwidth for PDSCH with SCS 30 kHz in configuration type 1?',
            'What is the Doppler shift at 20 GHz for GEO and a terminal on board an aircraft in opposition direction?',
            'What is the Doppler shift at 30 GHz for a high speed train in Table 5.3.2.3-1?']
from reader_prompt import SYSTEM
from fusion import fuse
import packing
OPTIONS = {'temperature':0,'seed':42,'num_predict':85,'num_ctx':4096}
LOCK=asyncio.Semaphore(int(os.getenv('SPECTRA_WORKERS','1')))

@lru_cache(maxsize=1)
def retriever():
    return Retriever(DOCS)


def label(d):
    return d['text'].split(':')[0][:72] if d['table'] else d['section'].split('|')[-1].strip()[:72]


def path_to(d):
    return [d['title'].split(' - ')[0], d['release'], d['section'].split('|')[-1].strip(), label(d)]


def example():
    d=next(d for d in DOCS if d['text'].startswith('Table 7.3.5.1.1-1:'))
    row=next(i for i,r in enumerate(parse_table(d['table'])) if r[0]=='60')
    value=parse_table(d['table'])[row][2]+' kHz'
    return dict(question=DEFAULT,arm='graph',answer=value,model='Source lookup',latency_ms=0,usd=0,status='ok',
                path=path_to(d)+['SCS 60 kHz','Configuration type 2',value],evidence=[d],citations=[0],
                highlight=dict(doc_id=d['id'],row=row,col=2),mode='example')


def compact(doc):
    cols=[doc['title'].split(' - ')[0],doc['release'],doc['section'].split('|')[-1].strip(),doc['text']]
    if doc['table']:
        rows=parse_table(doc['table'])
        if rows and len(rows)>2 and not rows[0][0] and len(rows[0])==len(rows[1]):
            cols.append(' | '.join(dict.fromkeys(v for v in rows[0] if v)))
            rows=rows[1:]
        if rows and len(rows[0])>=2 and len(rows[0])<=5 and len(rows)>1 and all(len(r)==len(rows[0]) for r in rows):
            cols.extend('; '.join(f'{k}: {v}' for k,v in zip(rows[0],r)) for r in rows[1:])
        else:
            cols.extend(line for line in doc['table'].splitlines() if not re.fullmatch(r'[+=\-\s]+',line))
    return '\n'.join(re.sub(r'\s+', ' ',x).strip() for x in cols if x)


def context(ids,question=""):
    # Equal source-byte caps for all arms. Keep IDs stable even for long tables.
    return '\n\n'.join(f'[{n}] '+packing.compact(BY_ID[i],question).encode()[:1100].decode(errors='ignore') for n,i in enumerate(ids[:3],1))


async def rank(question,arm,evidence=None):
    if arm not in ARMS:
        raise ValueError('Bad arm')
    ids=await asyncio.to_thread(retriever().rank,question,'graph_off' if arm=='graph' else arm,10)
    if arm in ('graph_off','graph'):
        from rerank import rerank
        ids=rerank(question,ids,BY_ID)
    if arm!='graph':
        return ids[:5],{}
    import graph_engine
    hits=await graph_engine.expand(question,ids[:5],limit=24,evidence=evidence)
    paths={h['id']:h['path'] for h in hits if h['id'] in BY_ID}
    return fuse(ids,paths),paths


async def read(question,source):
    if HOSTED:
        from gemini import generate
        text,inputs,outputs=await generate(SYSTEM,'QUESTION: '+question+'\n'+source)
        raw=dict(prompt_eval_count=inputs,eval_count=outputs)
    else:
        async with httpx.AsyncClient(timeout=150,trust_env=False) as client:
            response=await client.post(OLLAMA+'/api/chat',json={'model':MODEL,'stream':False,
                'messages':[{'role':'system','content':SYSTEM},{'role':'user','content':'QUESTION: '+question+'\n'+source}],
                'options':OPTIONS,'keep_alive':'20m'})
            response.raise_for_status()
            raw=response.json()
            text=raw['message']['content'].strip()
    m=re.search(r'\[([123])\]',text)
    value=re.sub(r'\[([123])\]', '', text).strip(' \n.*')
    data={'answer':value,'source':m[1] if m else 0}
    return data['answer'].strip(),int(data['source'])-1,raw.get('prompt_eval_count',0),raw.get('eval_count',0)
def verify_cell(question, ids):
    """Same post-reader cross-check for every arm, only on visible, unambiguous cells."""
    cells=[]
    q=question.casefold().replace('subcarrier spacing','scs')
    def mentioned(label):
        return bool(label and re.search(r'(?<!\w)'+re.escape(label.casefold())+r'(?!\w)',q))
    for n,i in enumerate(ids[:3]):
        doc=BY_ID[i]
        rows=parse_table(doc['table'])
        if len(rows)<3 or not rows[0] or rows[0][0]:
            continue
        headers=rows[1]
        key=re.fullmatch(r'(.+?)\s*\(([a-zA-Z%]+)\)',headers[0])
        if not key or not mentioned(key[1]):
            continue
        visible=packing.compact(doc,question).encode()[:1100].decode(errors='ignore')
        for c,title in enumerate(headers[1:],1):
            if c>=len(rows[0]) or not mentioned(title):
                continue
            group=rows[0][c]
            unit=re.search(r'\(([a-zA-Z%]+)\)$',group)
            terms=set(re.findall(r'[a-z]{4,}',group.casefold()))
            if not unit or len(terms.intersection(re.findall(r'[a-z]+',q)))<2:
                continue
            for r,values in enumerate(rows[2:],2):
                if c>=len(values) or not re.fullmatch(r'[-+]?\d+(?:\.\d+)?',values[c]):
                    continue
                if not mentioned(values[0]+' '+key[2]):
                    continue
                line=packing._line(values)
                if line in visible.splitlines():
                    cells.append((values[c]+' '+unit[1],n,dict(doc_id=i,row=r,col=c)))
    return cells[0] if len(cells)==1 else None


def check_cells(question,ids,answer,citation):
    from extract import extract
    verified=verify_cell(question,ids)
    if verified:
        return verified
    matches=[]
    for n,i in enumerate(ids[:3]):
        doc=BY_ID[i]
        if not doc['table']:
            continue
        if citation in range(3) and n!=citation and answer and answer.upper()!="UNKNOWN":
            continue
        candidate=extract(question,doc,packing.compact(doc,question),answer if citation==n else '')
        if candidate:
            value,row,col=candidate
            matches.append((value,n,dict(doc_id=i,row=row,col=col)))
    if len(matches)==1:
        return matches[0]
    return None


def highlight(doc,answer):
    matches=[]
    for row,values in enumerate(parse_table(doc['table'])):
        for col,v in enumerate(values):
            if v and (v.casefold()==answer.casefold() or re.fullmatch(re.escape(v)+r'\s*(?:[kmg]?hz|ms|km|db|s|%)',answer,re.I)):
                matches.append(dict(doc_id=doc['id'],row=row,col=col))
    return matches[0] if len(matches)==1 else None


def visible_match(hit,ids,question):
    if not hit or hit['id'] not in ids[:3]:
        return False
    doc=BY_ID[hit['id']]
    rows=parse_table(doc['table'])
    r,c=hit['row'],hit['col']
    if not (0<=r<len(rows) and 0<=c<len(rows[r])):
        return False
    lines=packing.compact(doc,question).splitlines()
    return (rows[r][c].strip()==hit['value'].strip()
            and packing._line(rows[r]) in lines
            and all(packing._line(header) in lines for header in rows[:packing._header_count(rows)]))


async def ask(question,arm):
    async with LOCK:
        start=time.perf_counter()
        evidence=[]
        ids,paths=await rank(question,arm,evidence)
        hit=None
        if arm=='graph':
            from execute_cells import resolve
            candidate=await resolve(question,ids[:3],BY_ID,evidence)
            if visible_match(candidate,ids,question):
                hit=candidate
        retrieval_ms=(time.perf_counter()-start)*1000
        src=context(ids,question)
        answer,citation,inputs,outputs=await read(question,src)
        raw_answer=answer
        cell=check_cells(question,ids,answer,citation)
        if hit and not cell:
            value=hit['value'].strip()
            consistent=value.casefold()==answer.casefold()
            abstained=not answer or answer.upper()=='UNKNOWN'
            if consistent or (abstained and len(value)<=70 and re.search(r'\d',value)):
                cell=value,ids.index(hit['id']),dict(doc_id=hit['id'],row=hit['row'],col=hit['col'])
                paths[hit['id']]=hit['path']
        if cell:
            answer,citation,mark=cell
        if citation<0 and re.search(r'\d',answer):
            matches=[n for n,i in enumerate(ids[:3]) if answer.casefold() in packing.compact(BY_ID[i],question).encode()[:1100].decode(errors='ignore').casefold()]
            if len(matches)==1:
                citation=matches[0]
        ok=0<=citation<min(3,len(ids)) and bool(re.search(r'\w',answer)) and 'UNKNOWN' not in answer.upper()
        key=ids[citation if ok else 0]
        doc=BY_ID[key]
        path=[label(BY_ID[s]) if s in BY_ID else s for s in paths.get(key,[])]
        if not path:
            path=([{'graph':'Seed retained','graph_off':'Structure','hybrid':'Hybrid','vector':'Vector'}[arm]]+path_to(doc))
        return dict(question=question,arm=arm,answer=answer if ok else 'Insufficient evidence',model=MODEL,
            latency_ms=round((time.perf_counter()-start)*1000,2),retrieval_ms=round(retrieval_ms,2),usd=(inputs*.30+outputs*2.5)/1e6 if HOSTED else 0.0,
            status='ok' if ok else 'abstain',path=path,evidence=[BY_ID[i] for i in ids],citations=[citation] if ok else [],
            raw_answer=raw_answer,executed_cell=hit,cell_verified=bool(cell),highlight=mark if cell else highlight(doc,answer) if ok else None,mode='live',context_sha256=sha(src),
            input_tokens=inputs,output_tokens=outputs,graph_candidates=len(paths),graph_path=paths.get(key,[]))
