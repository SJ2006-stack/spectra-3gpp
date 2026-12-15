"""Small training-only paired reader diagnostic using identical evidence."""
import asyncio
import json
import os
import re
import time
from pathlib import Path
import httpx
import corpus
import engine
import graph_engine
from evaluate import norm


async def trial():
    model=os.getenv('TRIAL_MODEL','gemini-3.5-flash-lite')
    records=[]
    output=corpus.ROOT/'results'/'reader-trial.json'
    output.parent.mkdir(exist_ok=True)
    async with httpx.AsyncClient(timeout=60) as client:
        for i,q,g,target in corpus.questions('train',8):
            ids,_=await engine.rank(q,'graph_off')
            src=engine.context(ids,q)
            for name in (model,'qwen2.5:3b'):
                started=time.monotonic()
                if name==model:
                    response=await client.post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
                        headers={'x-goog-api-key':Path(os.environ['GEMINI_KEY_FILE']).read_text().strip()},
                        json={'systemInstruction':{'parts':[{'text':engine.SYSTEM}]},
                              'contents':[{'role':'user','parts':[{'text':'QUESTION: '+q+'\n'+src}]}],
                              'generationConfig':{'temperature':0,'maxOutputTokens':85,'seed':42}})
                    if response.status_code!=200:
                        print(name,response.status_code,flush=True)
                        return
                    parts=response.json()['candidates'][0]['content'].get('parts',[])
                    text=''.join(p.get('text','') for p in parts if not p.get('thought'))
                    m=re.search(r'\[([123])\]',text)
                    cited=int(m[1])-1 if m else -1
                    answer=re.sub(r'\[([123])\]','',text).strip(' \n.*')
                else:
                    engine.HOSTED=False
                    engine.MODEL=name
                    answer,cited,_,_=await engine.read(q,src)
                records.append(dict(id=i,model=name,context=corpus.sha(src),correct=bool(cited>=0 and norm(answer)==norm(g)),source_ok=cited>=0 and ids[cited]==target,seconds=round(time.monotonic()-started,2)))
                print(name,records[-1]['correct'],records[-1]['seconds'],flush=True)
                output.write_text(json.dumps(records,indent=2))


async def main():
    try:
        await trial()
    finally:
        await graph_engine.close()


if __name__=='__main__':
    asyncio.run(main())
