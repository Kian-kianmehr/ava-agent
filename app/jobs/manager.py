import asyncio
from datetime import datetime,timezone
from uuid import uuid4
from app.core.config import settings
from app.orchestration.pipeline import PodcastPipeline
from app.schemas import JobState,JobStatus,PodcastRequest,PodcastResult
class Job:
 def __init__(self,request):
  now=datetime.now(timezone.utc); self.id=str(uuid4()); self.request=request
  self.status=JobStatus(job_id=self.id,state=JobState.queued,progress=0,message="در صف تولید",created_at=now,updated_at=now); self.result:PodcastResult|None=None; self.task=None
class JobManager:
 def __init__(self): self.jobs={}; self.semaphore=asyncio.Semaphore(settings.max_job_concurrency); self.pipeline=PodcastPipeline()
 def create(self,request):
  job=Job(request); self.jobs[job.id]=job; job.task=asyncio.create_task(self._run(job)); return job
 async def _run(self,job):
  async with self.semaphore:
   async def progress(state,value,message):
    job.status.state=JobState(state); job.status.progress=value; job.status.message=message; job.status.updated_at=datetime.now(timezone.utc)
   try: job.result=await self.pipeline.run(job.id,job.request,progress); job.status.state=JobState.completed
   except asyncio.CancelledError: job.status.state=JobState.cancelled; job.status.message="تولید لغو شد"; raise
   except Exception as exc: job.status.state=JobState.failed; job.status.error=str(exc); job.status.message="تولید با خطا متوقف شد"
   finally: job.status.updated_at=datetime.now(timezone.utc)
 def get(self,job_id): return self.jobs.get(job_id)
 def cancel(self,job):
  if job.task and not job.task.done(): job.task.cancel()
manager=JobManager()
