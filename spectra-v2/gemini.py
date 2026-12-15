"""Optional hosted reader. Key stays outside the project and request URLs."""
import os
from pathlib import Path
import httpx


async def generate(system, prompt):
    key=Path(os.environ['GEMINI_KEY_FILE']).read_text().strip()
    async with httpx.AsyncClient(timeout=45,trust_env=False) as client:
        result=await client.post('https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent',
            headers={'x-goog-api-key':key},json={
            'systemInstruction':{'parts':[{'text':system}]},
            'contents':[{'role':'user','parts':[{'text':prompt}]}],
            'generationConfig':{'temperature':0,'maxOutputTokens':85,'seed':42}})
        result.raise_for_status()
        data=result.json()
        usage=data['usageMetadata']
        return ''.join(p.get('text','') for p in data['candidates'][0]['content'].get('parts',[]) if not p.get('thought')),usage['promptTokenCount'],usage['totalTokenCount']-usage['promptTokenCount']
