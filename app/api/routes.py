from pathlib import Path

from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.responses import FileResponse
from hmac import compare_digest


def require_service_key(authorization: str = Header(default=""), x_service_key: str = Header(default="")):
    configured = settings.service_api_key
    supplied = x_service_key or authorization.removeprefix("Bearer ")
    if configured and not compare_digest(supplied, configured):
        raise HTTPException(401, "Invalid service credentials")
    if settings.environment == "production" and not configured:
        raise HTTPException(503, "Agent service API key is not configured")

from app.core.config import settings
from app.jobs.manager import manager
from app.schemas import JobStatus, PodcastRequest, PodcastResult

router = APIRouter(prefix="/v1", dependencies=[Depends(require_service_key)])


@router.post("/jobs", response_model=JobStatus, status_code=status.HTTP_202_ACCEPTED)
async def create_job(request: PodcastRequest):
    return manager.create(request).status


@router.get("/jobs/{job_id}", response_model=JobStatus)
def get_job(job_id: str):
    job = manager.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job.status


@router.get("/jobs/{job_id}/result", response_model=PodcastResult)
def get_result(job_id: str):
    job = manager.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if not job.result:
        raise HTTPException(409, f"Result unavailable in state {job.status.state}")
    return job.result


@router.get("/jobs/{job_id}/script")
def get_script(job_id: str):
    result = get_result(job_id)
    return {
        "job_id": result.job_id,
        "title": result.title,
        "script": result.script,
        "evidence": result.evidence,
        "quality": result.quality,
    }


@router.get("/jobs/{job_id}/audio")
def get_audio(job_id: str):
    result = get_result(job_id)
    if result.audio_status != "available" or not result.audio_url:
        raise HTTPException(409, f"Audio is {result.audio_status}; no audio file is ready.")
    audio_path = Path(str(result.metadata.get("audio_path") or ""))
    if not audio_path.is_file():
        raise HTTPException(410, "The generated audio file is no longer available.")
    return FileResponse(
        path=audio_path,
        media_type="audio/mpeg",
        filename=f"ava-podcast-{job_id}.mp3",
    )


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str):
    job = manager.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    manager.cancel(job)
    return {"job_id": job_id, "status": "cancellation_requested"}


@router.get("/capabilities")
def capabilities():
    return {
        "pipeline": True,
        "script_generation": True,
        "evaluation": True,
        "targeted_revision": True,
        "research": settings.research_enabled,
        "audio": settings.tts_provider == "elevenlabs" and bool(settings.elevenlabs_api_key and settings.elevenlabs_voice_id),
        "durable_jobs": True,
        "storage": "sqlite",
        "auth": False,
    }


@router.get("/providers")
def providers():
    return {
        "llm": "openai-compatible" if settings.openai_api_key else "unconfigured",
        "research": "configured" if settings.research_enabled else "disabled",
        "tts": settings.tts_provider,
    }
