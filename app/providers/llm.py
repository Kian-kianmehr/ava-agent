from __future__ import annotations

import asyncio

import httpx

from app.core.config import settings


class ProviderUnavailable(RuntimeError):
    pass


class LLMAuthError(RuntimeError):
    pass


class LLMRateLimitError(RuntimeError):
    pass


class LLMQuotaError(RuntimeError):
    pass


class LLMTimeoutError(RuntimeError):
    pass


class LLMEmptyResponse(RuntimeError):
    pass


class OpenAICompatibleProvider:
    async def complete(
        self,
        prompt: str,
        *,
        task: str = "simple",
        system: str = "You are a careful Persian podcast editor.",
    ) -> str:
        if not settings.openai_api_key:
            raise ProviderUnavailable("LLM provider is not configured; set OPENAI_API_KEY.")

        model = settings.llm_strong_model if task in {"synthesis", "editorial"} else settings.llm_model
        timeout = (
            settings.llm_synthesis_timeout_seconds
            if task in {"synthesis", "editorial"}
            else settings.llm_timeout_seconds
        )
        body = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.65,
        }
        headers = {"Authorization": "Bearer " + settings.openai_api_key}

        async with httpx.AsyncClient(timeout=timeout) as client:
            for attempt in range(3):
                try:
                    response = await client.post(
                        settings.llm_base_url.rstrip("/") + "/chat/completions",
                        json=body,
                        headers=headers,
                    )
                    if response.status_code == 401:
                        raise LLMAuthError("OPENAI_AUTH_FAILED: invalid or revoked API key")
                    if response.status_code == 429:
                        text = (response.text or "").lower()
                        if "quota" in text or "billing" in text or "insufficient" in text:
                            raise LLMQuotaError("OPENAI_QUOTA_EXCEEDED: " + response.text[:200])
                        if attempt < 2:
                            await asyncio.sleep(0.8 * (2 ** attempt))
                            continue
                        raise LLMRateLimitError("OPENAI_RATE_LIMITED: " + response.text[:200])
                    if response.status_code in {500, 502, 503, 504} and attempt < 2:
                        await asyncio.sleep(0.5 * (2 ** attempt))
                        continue
                    if response.status_code == 404:
                        raise RuntimeError(f"OPENAI_MODEL_UNAVAILABLE: model={model}")
                    response.raise_for_status()
                    data = response.json()
                    content = (
                        data.get("choices", [{}])[0]
                        .get("message", {})
                        .get("content")
                    )
                    if not isinstance(content, str) or not content.strip():
                        raise LLMEmptyResponse("OPENAI_EMPTY_RESPONSE: model returned no text")
                    return content.strip()
                except httpx.TimeoutException:
                    if attempt == 2:
                        raise LLMTimeoutError(
                            f"OPENAI_TIMEOUT: no response within {timeout}s for task={task}"
                        )
                    await asyncio.sleep(0.5 * (2 ** attempt))
                except httpx.TransportError as exc:
                    if attempt == 2:
                        raise RuntimeError(f"OPENAI_CONNECTION_FAILED: {exc}") from exc
                    await asyncio.sleep(0.5 * (2 ** attempt))

        raise RuntimeError("LLM retry budget exhausted")
