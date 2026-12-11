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


def test_manager_marks_interrupted_jobs_failed_after_restart():
    from app.jobs.manager import JobManager

    database_path = Path(tempfile.mkdtemp()) / "jobs.sqlite3"
    store = JobStore(str(database_path))
    request = PodcastRequest(topic="An interrupted podcast")
    status = JobStatus(
        job_id="job-restart",
        state=JobState.generating_script,
        progress=45,
        message="generating",
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
    )
    store.save("job-restart", request, status)

    manager = JobManager(store=store, pipeline=object())
    restored = manager.get("job-restart")

    assert restored is not None
    assert restored.status.state == JobState.failed
    assert "stopped" in restored.status.error.lower()
    assert store.load_all()[0]["status"]["state"] == "failed"
