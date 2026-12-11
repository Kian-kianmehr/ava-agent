from typing import Protocol

import httpx

from app.core.config import settings
from app.schemas import Evidence


class ResearchProvider(Protocol):
    async def search(self, query: str, *, limit: int = 5) -> list[Evidence]: ...


class DisabledResearchProvider:
    async def search(self, query: str, *, limit: int = 5) -> list[Evidence]:
        return []


class TavilyResearchProvider:
    async def search(self, query: str, *, limit: int = 5) -> list[Evidence]:
        if not settings.tavily_api_key:
            raise RuntimeError("Research is enabled but TAVILY_API_KEY is not configured.")
        payload = {
            "api_key": settings.tavily_api_key,
            "query": query,
            "search_depth": "advanced",
            "max_results": max(1, min(limit, 10)),
            "include_raw_content": False,
            "include_answer": False,
        }
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
            response = await client.post("https://api.tavily.com/search", json=payload)
            response.raise_for_status()
            data = response.json()
        results = data.get("results", [])
        return [
            Evidence(
                title=str(item.get("title") or "Untitled source")[:500],
                url=item.get("url"),
                excerpt=str(item.get("content") or "")[: settings.max_source_chars],
                source_type="web",
            )
            for item in results
            if item.get("url") and item.get("content")
        ]
