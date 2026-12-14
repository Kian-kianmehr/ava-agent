from datetime import datetime, timezone

from app.audio.provider import AudioSegment, UnavailableTTS
from app.audio.elevenlabs import ElevenLabsTTS
from app.core.config import settings
from app.evaluation.fact_audit import parse_fact_audit
from app.evaluation.quality import evaluate
from app.providers.llm import OpenAICompatibleProvider
from app.providers.research import DisabledResearchProvider, TavilyResearchProvider
from app.schemas import Evidence, FactAudit, Finding, PodcastRequest, PodcastResult


class PodcastPipeline:
    def __init__(self, llm=None, research=None):
        self.llm = llm or OpenAICompatibleProvider()
        self.research = research or (\n            TavilyResearchProvider()\n            if settings.research_enabled and settings.tavily_api_key\n            else DisabledResearchProvider()\n        )

    async def run(self, job_id: str, request: PodcastRequest, progress):
        await progress("understanding_request", 8, "در حال تحلیل درخواست")
        brief = await self.llm.complete(
            f"هدف، مخاطب و پرسش‌های کلیدی را مشخص کن: موضوع {request.topic}؛ "
            f"قالب {request.format}؛ مخاطب {request.audience}",
            task="simple",
        )
        evidence = []
        if request.source_text:
            evidence.append(
                Evidence(
                    title="متن ارائه‌شده توسط کاربر",
                    excerpt=request.source_text[: settings.max_source_chars],
                )
            )

        await progress("researching", 18, "برنامه‌ریزی و جمع‌آوری شواهد")
        if request.research and settings.research_enabled:
            questions = await self.llm.complete(
                f"پرسش‌های تحقیق درباره این موضوع: {brief}", task="simple"
            )
            for query in questions.splitlines()[:5]:
                evidence.extend(await self.research.search(query, limit=3))

        context = "\n".join(
            f"[{index + 1}] {item.title}: {item.excerpt}"
            for index, item in enumerate(evidence)
        )
        await progress("outlining", 30, "طراحی ساختار اپیزود")
        outline_text = await self.llm.complete(
            f"ساختار روایی پادکست فارسی {request.duration_minutes} دقیقه‌ای بساز. "
            f"موضوع: {brief}\nشواهد موجود (با شناسه): {context}",
            task="synthesis",
        )
        outline = [line.strip("- •") for line in outline_text.splitlines() if line.strip()]

        await progress("generating_script", 45, "نگارش متن مناسب شنیدن")
        script = await self.llm.complete(
            f"متن کامل پادکست فارسی {request.duration_minutes} دقیقه‌ای، طبیعی، دقیق، "
            "شنیدنی، با hook، انتقال نرم و پایان معنادار بنویس. "
            "واقعیت‌های قابل بررسی را فقط در صورت پشتیبانی شواهد بیان کن. "
            "از اطلاعات، آمار، نقل‌قول و منابع ساختگی استفاده نکن. "
            "اگر شواهد کافی نیست، محدودیت یا عدم قطعیت را طبیعی و روشن بیان کن. "
            "ارجاع‌های شواهد را با [1] و [2] در متن درج کن و هیچ شناسه‌ای نساز. "
            f"قالب:{request.format} مخاطب:{request.audience} لحن:{request.tone}\n"
            f"موضوع:{brief}\nساختار:{outline_text}\nشواهد:{context}\n"
            f"متن منبع:{(request.source_text or '')[: settings.max_source_chars]}",
            task="synthesis",
            system=(
                "You are a meticulous Persian podcast researcher and writer. "
                "Never invent citations, quotations, statistics, studies, dates, or source details. "
                "Distinguish facts, interpretations, hypotheses, and uncertainty. "
                "When sources conflict, describe the disagreement rather than silently choosing."
            ),
        )
        script = " ".join(script.split()[: settings.max_script_words])
        await progress("evaluating", 70, "ارزیابی کیفیت و ممیزی ادعاها")
        report = evaluate(script, request.duration_minutes, len(evidence))

        audit = FactAudit(
            status="insufficient_evidence" if not evidence else "not_run",
            limitations=(
                ["No independent source material was available for claim-level review."]
                if not evidence
                else ["Claim-level audit has not completed."]
            ),
        )
        if evidence:
            audit_prompt = (
                "Audit the factual claims in this Persian podcast script against ONLY the "
                "provided evidence. Do not use outside knowledge. Return valid JSON only, "
                "matching this schema: {"
                '"status":"completed","claims":[{"claim":"...","verdict":"supported|unsupported|'
                'contradicted|uncertain","evidence_ids":[1],"rationale":"..."}],'
                '"limitations":["..."]}. Evidence IDs are 1-based. Do not mark a claim supported '
                "unless the cited excerpt directly supports it. A lack of evidence is not proof "
                "of falsehood. Include consequential factual claims, numerical claims, dates, "
                "attributions, and quotes. Script:\n"
                f"{script}\nEvidence:\n{context}"
            )
            raw_audit = await self.llm.complete(
                audit_prompt,
                task="editorial",
                system=(
                    "You are a skeptical evidence auditor. Be conservative. Evidence is the only "
                    "allowed basis for verdicts. Never fabricate evidence IDs. Output JSON only."
                ),
            )
            audit = parse_fact_audit(raw_audit, len(evidence))
            for claim in audit.claims:
                if claim.verdict in {"unsupported", "contradicted", "uncertain"}:
                    severity = "error" if claim.verdict == "contradicted" else "warning"
                    report.findings.append(
                        Finding(
                            criterion="claim_audit",
                            severity=severity,
                            message=f"{claim.verdict}: {claim.claim} — {claim.rationale}",
                            instruction=(
                                "Remove, qualify, or rewrite this claim using only supplied "
                                "evidence; do not invent a source."
                            ),
                        )
                    )
            if audit.status != "completed":
                report.findings.append(
                    Finding(
                        criterion="audit_integrity",
                        severity="warning",
                        message="Claim audit did not complete with a valid structured result.",
                        instruction="Review factual claims conservatively and state evidence limits.",
                    )
                )
            report.passed = not any(item.severity == "error" for item in report.findings)
            report.score = max(
                0,
                100 - sum(20 if item.severity == "error" else 8 for item in report.findings),
            )

        for iteration in range(settings.max_revisions):
            actionable = [item.instruction for item in report.findings if item.instruction]
            if not actionable:
                break
            await progress("revising", 75 + iteration * 5, f"بازبینی هدفمند {iteration + 1}")
            revised = await self.llm.complete(
                f"فقط ضعف‌ها را اصلاح کن و بخش‌های خوب را حفظ کن. "
                f"از ادعای بدون سند و منبع ساختگی اجتناب کن. ضعف‌ها:{actionable}\nمتن:{script}",
                task="editorial",
            )
            new_report = evaluate(revised, request.duration_minutes, len(evidence))
            if new_report.score < report.score:
                break
            script, report = revised, new_report
            if evidence:
                revised_audit_raw = await self.llm.complete(
                    "Audit the revised script against ONLY the numbered evidence. Return JSON "
                    "with status and claims (claim, verdict, evidence_ids, rationale). Verdict "
                    "must be supported, unsupported, contradicted, or uncertain. IDs are 1-based. "
                    "Do not infer support from outside knowledge. Script:\n"
                    f"{script}\nEvidence:\n{context}",
                    task="editorial",
                    system="Be a skeptical evidence auditor. Output valid JSON only.",
                )
                audit = parse_fact_audit(revised_audit_raw, len(evidence))
                for claim in audit.claims:
                    if claim.verdict in {"unsupported", "contradicted", "uncertain"}:
                        report.findings.append(
                            Finding(
                                criterion="claim_audit",
                                severity="error" if claim.verdict == "contradicted" else "warning",
                                message=f"{claim.verdict}: {claim.claim} — {claim.rationale}",
                                instruction=(
                                    "Remove, qualify, or rewrite this claim using only supplied "
                                    "evidence; do not invent a source."
                                ),
                            )
                        )
                report.passed = not any(item.severity == "error" for item in report.findings)
                report.score = max(
                    0,
                    100 - sum(
                        20 if item.severity == "error" else 8 for item in report.findings
                    ),
                )

        await progress("preparing_audio", 92, "آماده‌سازی تولید صوت")
        audio_status = "unavailable"
        audio_url = None
        audio_path = None
        if request.generate_audio:
            if settings.tts_provider == "elevenlabs":
                tts = ElevenLabsTTS()
                capabilities = await tts.capabilities()
                if not capabilities.available:
                    raise RuntimeError(
                        "ElevenLabs TTS is selected but ELEVENLABS_API_KEY or "
                        "ELEVENLABS_VOICE_ID is missing."
                    )
                await progress("generating_audio", 95, "در حال تولید فایل صوتی اپیزود")
                artifact = await tts.synthesize(
                    [AudioSegment(speaker="host", text=script, index=0)],
                    voice_map={"host": settings.elevenlabs_voice_id},
                )
                audio_status = "available"
                audio_path = artifact.path
                audio_url = f"/v1/jobs/{job_id}/audio"
            else:
                tts = UnavailableTTS()
                if not (await tts.capabilities()).available:
                    raise RuntimeError(
                        "Audio was requested but no TTS provider is configured. "
                        "Set TTS_PROVIDER=elevenlabs and provide ElevenLabs credentials."
                    )
        await progress("completed", 100, "تولید متن و ممیزی اولیه کامل شد")
        return PodcastResult(
            job_id=job_id,
            title=request.topic,
            script=script,
            outline=outline,
            evidence=evidence,
            quality=report,
            fact_audit=audit,
            audio_status=audio_status,
            audio_url=audio_url,
            metadata={
                "audio_path": audio_path,
                "audio_duration_seconds": None,
                "format": request.format,
                "duration_requested_minutes": request.duration_minutes,
                "research_enabled": settings.research_enabled,
                "revision_budget": settings.max_revisions,
                "fact_audit_method": "LLM evidence comparison; not independent fact verification",
            },
            completed_at=datetime.now(timezone.utc),
        )
