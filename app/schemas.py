from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class JobState(StrEnum):
    queued = "queued"
    understanding_request = "understanding_request"
    researching = "researching"
    outlining = "outlining"
    generating_script = "generating_script"
    evaluating = "evaluating"
    revising = "revising"
    preparing_audio = "preparing_audio"
    generating_audio = "generating_audio"
    assembling = "assembling"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class PodcastRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=500)
    source_text: str | None = Field(default=None, max_length=100000)
    duration_minutes: int = Field(default=20, ge=3, le=120)
    format: str = "single_host"
    audience: str = "عموم مخاطبان"
    tone: str = "طبیعی، دقیق و شنیدنی"
    research: bool = True
    generate_audio: bool = False


class Evidence(BaseModel):
    title: str
    url: str | None = None
    excerpt: str
    source_type: str = "provided"


class Finding(BaseModel):
    criterion: str
    severity: str
    message: str
    instruction: str | None = None


class QualityReport(BaseModel):
    score: float = Field(ge=0, le=100)
    passed: bool
    findings: list[Finding] = Field(default_factory=list)
    word_count: int
    estimated_minutes: float


class AuditedClaim(BaseModel):
    claim: str
    verdict: str
    evidence_ids: list[int] = Field(default_factory=list)
    rationale: str = ""


class FactAudit(BaseModel):
    status: str
    claims: list[AuditedClaim] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class PodcastResult(BaseModel):
    job_id: str
    title: str
    script: str
    outline: list[str]
    evidence: list[Evidence]
    quality: QualityReport
    fact_audit: FactAudit | None = None
    audio_status: str = "unavailable"
    audio_url: str | None = None
    metadata: dict = Field(default_factory=dict)
    completed_at: datetime


class JobStatus(BaseModel):
    job_id: str
    state: JobState
    progress: int = Field(ge=0, le=100)
    message: str
    created_at: datetime
    updated_at: datetime
    error: str | None = None
