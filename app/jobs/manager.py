import asyncio
import logging
from datetime import datetime, timezone
from uuid import uuid4

from app.core.config import settings
from app.jobs.store import JobStore
from app.orchestration.pipeline import PodcastPipeline
from app.schemas import JobState, JobStatus, PodcastRequest, PodcastResult


logger = logging.getLogger(__name__)


class Job:
    def __init__(
        self,
        request: PodcastRequest,
        job_id: str | None = None,
        status: JobStatus | None = None,
        result: PodcastResult | None = None,
    ):
        now = datetime.now(timezone.utc)
        self.id = job_id or str(uuid4())
        self.request = request
        self.status = status or JobStatus(
            job_id=self.id,
            state=JobState.queued,
            progress=0,
            message="در صف تولید",
            created_at=now,
            updated_at=now,
        )
        self.result = result
        self.task: asyncio.Task | None = None


class JobManager:
    def __init__(self, store: JobStore | None = None, pipeline=None):
        self.store = store or JobStore()
        self.jobs: dict[str, Job] = {}
        self.semaphore = asyncio.Semaphore(settings.max_job_concurrency)
        self.pipeline = pipeline or PodcastPipeline()
        self._restore_jobs()

    def _restore_jobs(self) -> None:
        for record in self.store.load_all():
            job = Job(
                request=PodcastRequest.model_validate(record["request"]),
                job_id=record["job_id"],
                status=JobStatus.model_validate(record["status"]),
                result=PodcastResult.model_validate(record["result"])
                if record["result"]
                else None,
            )
            if job.status.state not in {
                JobState.completed,
                JobState.failed,
                JobState.cancelled,
            }:
                job.status.state = JobState.failed
                job.status.message = "تولید به‌دلیل توقف سرویس ناتمام ماند"
                job.status.error = "Process stopped because the service restarted before the job completed."
                job.status.updated_at = datetime.now(timezone.utc)
                self.store.save(job.id, job.request, job.status, job.result)
            self.jobs[job.id] = job

    def create(self, request: PodcastRequest) -> Job:
        job = Job(request)
        self.jobs[job.id] = job
        self.store.save(job.id, job.request, job.status)
        job.task = asyncio.create_task(self._run(job))
        return job

    async def _run(self, job: Job) -> None:
        async with self.semaphore:
            async def progress(state: str, value: int, message: str) -> None:
                job.status.state = JobState(state)
                job.status.progress = value
                job.status.message = message
                job.status.updated_at = datetime.now(timezone.utc)
                self.store.save(job.id, job.request, job.status, job.result)

            try:
                job.result = await self.pipeline.run(job.id, job.request, progress)
                job.status.state = JobState.completed
                job.status.progress = 100
                job.status.message = "تولید کامل شد"
            except asyncio.CancelledError:
                job.status.state = JobState.cancelled
                job.status.message = "تولید لغو شد"
                raise
            except Exception as exc:
                logger.error(
                    "Agent job failed",
                    extra={
                        "job_id": job.id,
                        "error_type": type(exc).__name__,
                        "error": str(exc)[:400],
                    },
                )
                job.status.state = JobState.failed
                job.status.error = str(exc)
                job.status.message = "تولید با خطا متوقف شد"
            finally:
                job.status.updated_at = datetime.now(timezone.utc)
                self.store.save(job.id, job.request, job.status, job.result)

    def get(self, job_id: str) -> Job | None:
        return self.jobs.get(job_id)

    def cancel(self, job: Job) -> None:
        if job.task and not job.task.done():
            job.task.cancel()


manager = JobManager()
