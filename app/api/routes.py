from pathlib import Path
from hmac import compare_digest

from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.responses import FileResponse

from app.core.config import settings
from app.jobs.manager import manager
from app.schemas import JobStatus, PodcastRequest, PodcastResult


def require_service_key(
    authorization: str = Header(default=""),
    x_service_key: str = Header(default=""),
):
    configured = (settings.service_api_key or "").strip()
    supplied = (x_service_key or authorization.removeprefix("Bearer ") or "").strip()
    if not configured:
        if settings.environment == "production":
            raise HTTPException(
                503,
                "AGENT_AUTH_NOT_CONFIGURED: set SERVICE_API_KEY on ava-agent",
            )
        return
    if not supplied or not compare_digest(supplied, configured):
        raise HTTPException(
            401,
            "AGENT_AUTH_FAILED: X-Service-Key/Bearer does not match SERVICE_API_KEY",
        )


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
        "research": settings.research_ready,
        "audio": settings.tts_ready,
        "durable_jobs": True,
        "storage": "sqlite",
        "auth": bool(settings.service_api_key),
    }


@router.get("/providers")
def providers():
    return {
        "llm": "openai-compatible" if settings.openai_configured else "unconfigured",
        "research": "configured" if settings.research_ready else "disabled",
        "tts": settings.tts_provider,
    }
