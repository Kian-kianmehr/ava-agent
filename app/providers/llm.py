import asyncio
import httpx
from app.core.config import settings
class ProviderUnavailable(RuntimeError): pass
class OpenAICompatibleProvider:
 async def complete(self,prompt:str,*,task:str="simple",system:str="You are a careful Persian podcast editor.") -> str:
  if not settings.openai_api_key: raise ProviderUnavailable("LLM provider is not configured; set OPENAI_API_KEY.")
  model=settings.llm_strong_model if task in {"synthesis","editorial"} else settings.llm_model
  body={"model":model,"messages":[{"role":"system","content":system},{"role":"user","content":prompt}],"temperature":0.65}
  async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
   for attempt in range(3):
    try:
     response=await client.post(settings.llm_base_url.rstrip("/")+"/chat/completions",json=body,headers={"Authorization":"Bearer "+settings.openai_api_key})
     if response.status_code in {429,500,502,503,504} and attempt<2: await asyncio.sleep(.5*2**attempt); continue
     response.raise_for_status(); return response.json()["choices"][0]["message"]["content"].strip()
    except (httpx.TimeoutException,httpx.TransportError):
     if attempt==2: raise
     await asyncio.sleep(.5*2**attempt)
  raise RuntimeError("LLM retry budget exhausted")
