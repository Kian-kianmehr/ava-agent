from typing import Protocol
from app.schemas import Evidence
class ResearchProvider(Protocol):
 async def search(self,query:str,*,limit:int=5)->list[Evidence]: ...
class DisabledResearchProvider:
 async def search(self,query:str,*,limit:int=5)->list[Evidence]: return []
