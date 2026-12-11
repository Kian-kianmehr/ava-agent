import tempfile
from pathlib import Path

from app.jobs.store import JobStore
from app.schemas import JobState, JobStatus, PodcastRequest


def test_job_store_round_trip():
    database_path = Path(tempfile.mkdtemp()) / "jobs.sqlite3"
    store = JobStore(str(database_path))
    request = PodcastRequest(topic="A test podcast")
    status = JobStatus(
        job_id="job-1",
        state=JobState.queued,
        progress=0,
        message="queued",
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
    )
    store.save("job-1", request, status)
    restored = store.load_all()
    assert len(restored) == 1
    assert restored[0]["job_id"] == "job-1"
    assert restored[0]["request"]["topic"] == "A test podcast"
    assert restored[0]["status"]["state"] == "queued"


def test_job_store_updates_existing_job():
    database_path = Path(tempfile.mkdtemp()) / "jobs.sqlite3"
    store = JobStore(str(database_path))
    request = PodcastRequest(topic="A test podcast")
    status = JobStatus(
        job_id="job-2",
        state=JobState.queued,
        progress=0,
        message="queued",
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
    )
    store.save("job-2", request, status)
    status.state = JobState.completed
    status.progress = 100
    store.save("job-2", request, status)
    restored = store.load_all()
    assert len(restored) == 1
    assert restored[0]["status"]["state"] == "completed"
    assert restored[0]["status"]["progress"] == 100
