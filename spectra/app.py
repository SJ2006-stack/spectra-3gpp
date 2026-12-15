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
    yield
    await graph.close()

app=FastAPI(title='SPECTRA',lifespan=life,docs_url='/api/reference')

class Request(BaseModel):
    question: str = Field(min_length=3,max_length=700,pattern=r'\S')
    arm: Literal['vector','hybrid','graph_off','graph']='graph'

async def connected():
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
    return dict(graph=await connected(),model=en.MODEL,articles=len(en.DOCS),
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

@app.get('/api/metrics')
def metrics():
    path=ROOT/'results/metrics.json'
    report=json.loads(path.read_text()) if path.exists() else dict(n=0,split='No run yet',arms={},cases=[])
    full=ROOT/'results/retrieval.json'
    if full.exists():
        report['retrieval']=json.loads(full.read_text())
    return report

if (ROOT/'web/dist/index.html').exists():
    app.mount('/',StaticFiles(directory=ROOT/'web/dist',html=True),name='workspace')
