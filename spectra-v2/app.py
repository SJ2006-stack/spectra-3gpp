import os
from pathlib import Path
from contextlib import asynccontextmanager
import asyncio
import json
import logging
from typing import Literal
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import engine as en
import graph_engine as graph
from corpus import ROOT, ARMS

@asynccontextmanager
async def life(app):
    try:
        if os.getenv('SPECTRA_PROJECTION') == '1':
            from projection import install
            await install()
        yield
    finally:
        await graph.close()

app=FastAPI(title='SPECTRA',lifespan=life,docs_url='/api/reference')

class Request(BaseModel):
    question: str = Field(min_length=3,max_length=700,pattern=r'\S')
    arm: Literal['vector','hybrid','graph_off','graph']='graph'

def projected():
    from projection import Projection
    return isinstance(graph._graph, Projection)


async def connected():
    if projected():
        return True
    try:
        return await asyncio.wait_for(graph.ready(),timeout=4)
    except Exception:
        return False

@app.get('/api/status')
async def status():
    try:
        async with httpx.AsyncClient(timeout=2,trust_env=False) as client:
            models=(await client.get(en.OLLAMA+'/api/tags')).json()['models']
            available=any(m['name']==en.MODEL for m in models)
    except Exception:
        available=False
    return dict(graph=await connected(),projected=projected(),model=en.MODEL,articles=len(en.DOCS),
                tables=sum(bool(d['table']) for d in en.DOCS),questions=523,ready=en.HOSTED or available)

@app.get('/api/examples')
def examples():
    return {'default':en.example(),'questions':en.EXAMPLES}

@app.get('/api/docs')
def docs(table:str|None=None):
    return en.DOCS if not table else [d for d in en.DOCS if d['text'].startswith('Table '+table+':')]

@app.post('/api/ask')
async def ask(req:Request):
    if req.arm=='graph' and not await connected():
        raise HTTPException(503,'HydraDB index unavailable. Run make index or select another retrieval method.')
    try:
        return await en.ask(req.question.strip(),req.arm)
    except httpx.HTTPError as exc:
        raise HTTPException(503,'Reader unavailable. Check the provider, model and quota.') from exc
    except Exception as exc:
        logging.exception('Query failed')
        raise HTTPException(500,'Could not verify this query. Check the server log.') from exc

@app.post('/api/compare')
async def compare(req:Request):
    if not await connected():
        raise HTTPException(503,'A comparison requires the HydraDB index. Run make index.')
    return dict(results=[await ask(Request(question=req.question,arm=a)) for a in ARMS])

@app.get('/api/review')
def review():
    from review_desk import review as load_review
    return load_review()


@app.get('/api/proof')
def recorded_proof():
    import proof
    return {'cases':proof.cases(),'recovered':proof.recovered()}


def batch():
    from batch_source import verified
    return dict(verified(), mode='recorded')


@app.get('/api/batch')
async def current_batch():
    from batch_source import fetch, verified
    try:
        records = await asyncio.wait_for(fetch(), timeout=8)
        return dict(verified(records), mode='projected' if projected() else 'live')
    except Exception as error:
        logging.warning('Batch lookup unavailable (%s), using verified recording', type(error).__name__)
        return batch()


@app.get('/api/metrics-v1')
def metrics_v1():
    return json.loads((ROOT/'frozen/v1-display.json').read_text())


@app.get('/api/metrics')
def metrics():
    if os.getenv('SPECTRA_RECORDED') or not (ROOT/'results/answers.jsonl').exists():
        frozen=ROOT/'frozen'
        report=json.loads((frozen/'metrics.json').read_text())
        report['retrieval']=json.loads((frozen/'retrieval.json').read_text())
        report['partial']=True
        report['split']='V2 · frozen test subset'
        from recorded_runs import enrich
        return enrich(report,frozen)
    if os.getenv('SPECTRA_V1_RESULTS'):
        from report import snapshot
        directory=Path(os.environ['SPECTRA_V1_RESULTS'])
        return snapshot(directory,'V1', (directory/'answers.jsonl').stat().st_mtime_ns//30_000_000_000)
    trace=ROOT/'results/answers.jsonl'
    if trace.exists():
        from report import snapshot
        return snapshot(trace.parent,'V2',trace.stat().st_mtime_ns//30_000_000_000)
    path=ROOT/'results/metrics.json' 
    report=json.loads(path.read_text()) if path.exists() else dict(n=0,split='No run yet',arms={},cases=[])
    full=ROOT/'results/retrieval.json'
    if full.exists():
        report['retrieval']=json.loads(full.read_text())
    return report

if (ROOT/'web/dist/index.html').exists():
    app.mount('/',StaticFiles(directory=ROOT/'web/dist',html=True),name='workspace')
