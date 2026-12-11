from datetime import datetime, timezone
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api import routes
from app.main import app
from app.schemas import Evidence, FactAudit, PodcastResult, QualityReport


def make_result(audio_path: str | None, status: str = "available") -> PodcastResult:
    return PodcastResult(
        job_id="job-123",
        title="آزمایش",
        script="متن",
        outline=[],
        evidence=[Evidence(title="source", excerpt="excerpt")],
        quality=QualityReport(score=90, passed=True, word_count=1, estimated_minutes=1),
        fact_audit=FactAudit(status="completed", claims=[], limitations=[]),
        audio_status=status,
        audio_url="/v1/jobs/job-123/audio" if audio_path else None,
        metadata={"audio_path": audio_path},
        completed_at=datetime.now(timezone.utc),
    )


def test_audio_endpoint_serves_mp3_file(monkeypatch, tmp_path):
    audio_file = tmp_path / "podcast.mp3"
    audio_file.write_bytes(b"ID3sample-mp3")
    monkeypatch.setattr(routes.manager, "get", lambda job_id: SimpleNamespace(result=make_result(str(audio_file))))

    response = TestClient(app).get("/v1/jobs/job-123/audio")

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/mpeg"
    assert response.content == b"ID3sample-mp3"
    assert "ava-podcast-job-123.mp3" in response.headers["content-disposition"]


def test_audio_endpoint_rejects_missing_audio(monkeypatch):
    monkeypatch.setattr(routes.manager, "get", lambda job_id: SimpleNamespace(result=make_result(None, "unavailable")))

    response = TestClient(app).get("/v1/jobs/job-123/audio")

    assert response.status_code == 409
