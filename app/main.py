import logging
import structlog
from fastapi import FastAPI
from app.api.routes import router
from app.core.config import settings
logging.basicConfig(level=settings.log_level)
structlog.configure(processors=[structlog.processors.TimeStamper(fmt="iso"),structlog.processors.JSONRenderer()])
app=FastAPI(title=settings.app_name,version="0.1.0",description="Independent Persian AI podcast production engine")
app.include_router(router)
@app.get("/health")
async def health(): return {"status":"ok","service":"ava-agent","version":"0.1.0"}
