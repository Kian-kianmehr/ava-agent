from datetime import datetime,timezone
from app.audio.provider import UnavailableTTS
from app.core.config import settings
from app.evaluation.quality import evaluate
from app.providers.llm import OpenAICompatibleProvider
from app.providers.research import DisabledResearchProvider
from app.schemas import PodcastRequest,PodcastResult,Evidence
class PodcastPipeline:
 def __init__(self,llm=None,research=None): self.llm=llm or OpenAICompatibleProvider(); self.research=research or DisabledResearchProvider()
 async def run(self,job_id:str,request:PodcastRequest,progress):
  await progress("understanding_request",8,"در حال تحلیل درخواست")
  brief=await self.llm.complete(f"هدف، مخاطب و پرسش‌های کلیدی را مشخص کن: موضوع {request.topic}؛ قالب {request.format}؛ مخاطب {request.audience}",task="simple")
  evidence=[]
  if request.source_text: evidence.append(Evidence(title="متن ارائه‌شده توسط کاربر",excerpt=request.source_text[:settings.max_source_chars]))
  await progress("researching",18,"برنامه‌ریزی و جمع‌آوری شواهد")
  if request.research and settings.research_enabled:
   questions=await self.llm.complete(f"پرسش‌های تحقیق درباره این موضوع: {brief}",task="simple")
   for q in questions.splitlines()[:5]: evidence.extend(await self.research.search(q,limit=3))
  context="\n".join(f"[{i+1}] {e.title}: {e.excerpt}" for i,e in enumerate(evidence))
  await progress("outlining",30,"طراحی ساختار اپیزود")
  outline_text=await self.llm.complete(f"ساختار روایی پادکست فارسی {request.duration_minutes} دقیقه‌ای بساز. موضوع: {brief}\nشواهد: {context}",task="synthesis")
  outline=[line.strip("- •") for line in outline_text.splitlines() if line.strip()]
  await progress("generating_script",45,"نگارش متن مناسب شنیدن")
  script=await self.llm.complete(f"متن کامل پادکست فارسی {request.duration_minutes} دقیقه‌ای، طبیعی، دقیق، شنیدنی، با hook، انتقال نرم و پایان معنادار بنویس. قالب:{request.format} مخاطب:{request.audience} لحن:{request.tone}\nموضوع:{brief}\nساختار:{outline_text}\nشواهد:{context}\nمتن منبع:{(request.source_text or '')[:settings.max_source_chars]}",task="synthesis")
  script=" ".join(script.split()[:settings.max_script_words]); await progress("evaluating",70,"ارزیابی کیفیت")
  report=evaluate(script,request.duration_minutes,len(evidence))
  for iteration in range(settings.max_revisions):
   actionable=[f.instruction for f in report.findings if f.instruction]
   if not actionable: break
   await progress("revising",75+iteration*5,f"بازبینی هدفمند {iteration+1}")
   revised=await self.llm.complete(f"فقط ضعف‌ها را اصلاح کن و بخش‌های خوب را حفظ کن. ضعف‌ها:{actionable}\nمتن:{script}",task="editorial")
   new_report=evaluate(revised,request.duration_minutes,len(evidence))
   if new_report.score<report.score: break
   script,report=revised,new_report
  await progress("preparing_audio",92,"بررسی قابلیت تولید صوت")
  audio_status="unavailable"; tts=UnavailableTTS()
  if request.generate_audio and (await tts.capabilities()).available: audio_status="pending"
  await progress("completed",100,"متن آماده شد؛ وضعیت صوت مشخص است")
  return PodcastResult(job_id=job_id,title=request.topic,script=script,outline=outline,evidence=evidence,quality=report,audio_status=audio_status,metadata={"format":request.format,"duration_requested_minutes":request.duration_minutes,"research_enabled":settings.research_enabled,"revision_budget":settings.max_revisions},completed_at=datetime.now(timezone.utc))
