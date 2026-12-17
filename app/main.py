import logging

import structlog
from fastapi import FastAPI

from app.api.routes import router
from app.core.config import settings

logging.basicConfig(level=settings.log_level)
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)

app = FastAPI(
    title=settings.app_name,
    version="0.1.1",
    description="Independent Persian AI podcast production engine",
)
app.include_router(router)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "ava-agent",
        "version": "0.1.1",
        "openai_configured": settings.openai_configured,
        "research_enabled": settings.research_enabled,
        "research_ready": settings.research_ready,
        "tts_ready": settings.tts_ready,
        "auth_configured": bool(settings.service_api_key),
    }


@app.get("/diagnostics")
async def diagnostics():
    """Configuration status only — never returns secret values."""
    return {
        "service": "ava-agent",
        "version": "0.1.1",
        "environment": settings.environment,
        "openai": "configured" if settings.openai_configured else "missing",
        "openai_connection": "not_probed",
        "llm_base_url_set": bool(settings.llm_base_url),
        "llm_model": settings.llm_model,
        "llm_strong_model": settings.llm_strong_model,
        "research": (
            "ready"
            if settings.research_ready
            else ("enabled_without_credentials" if settings.research_enabled else "disabled")
        ),
        "tts": "ready" if settings.tts_ready else f"unavailable:{settings.tts_provider}",
        "service_auth": "configured" if settings.service_api_key else "missing",
        "timeouts": {
            "request": settings.request_timeout_seconds,
            "llm": settings.llm_timeout_seconds,
            "llm_synthesis": settings.llm_synthesis_timeout_seconds,
        },
        "notes": [
            "Configured does not mean a live provider call was verified.",
            "SERVICE_API_KEY must match generation-service AVA_AGENT_SERVICE_KEY.",
        ],
    }
