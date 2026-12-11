# Ava Agent

Independent Persian podcast production engine. It is designed to separate research, writing, review, and audio production rather than rely on one prompt to produce a finished episode.

## Accuracy-oriented workflow
- Analyze the request and audience, then create an outline before writing.
- Pass numbered source excerpts into writing prompts and ask the model to cite them in-script.
- Instruct the writer not to invent citations, quotes, statistics, dates, studies, or facts; mark uncertainty and source conflicts.
- Run a structured claim audit against only the supplied evidence. Each extracted claim is labeled supported, unsupported, contradicted, or uncertain with evidence IDs and rationale.
- Validate audit JSON and reject references to nonexistent evidence IDs.
- Feed audit findings into bounded revisions and re-audit the revised script.
- Return the audit, source list, quality findings, and explicit limitations alongside the script.

**Important:** this is evidence-constrained AI review, not independent fact verification. An LLM can miss claims, misunderstand a source, or incorrectly label a claim. A "supported" verdict is not a guarantee of truth. Real source retrieval, source credibility checks, corroboration, and benchmarked human review remain necessary for high-stakes factual content.

## Implemented
- FastAPI + Pydantic v2, OpenAPI and job status/progress/cancel/result endpoints.
- Pipeline: request understanding, optional research interface, outline, Persian script, heuristic QA, evidence-aware claim audit and bounded targeted revision.
- OpenAI-compatible provider with simple/strong task-based model routing, timeouts and transient retries.
- SQLite persistence for job requests, progress, final results and terminal states. Jobs survive service restarts.
- On startup, previously active jobs are marked failed with an explicit interruption message; automatic resume/checkpointing is not implemented.
- Research and TTS protocols; truthful unavailable states instead of fabricated sources/audio.
- Source/script limits, concurrency control, structured logging and offline tests.

## Run
Python 3.12+: `pip install -e '.[dev]'`, `cp .env.example .env`, `uvicorn app.main:app --reload`. Docs at `/docs`.
Docker: `docker build -t ava-agent . && docker run --env-file .env -p 8000:8000 -v ava-agent-data:/app/data ava-agent`.

## API
- `POST /v1/jobs` submit production request
- `GET /v1/jobs/{id}` status; `POST /v1/jobs/{id}/cancel` cancellation
- `GET /v1/jobs/{id}/result`, `/script`, `/audio`
- `GET /v1/capabilities`, `/v1/providers`, `/health`

## Configuration
See `.env.example`. `DATABASE_PATH` defaults to `data/ava-agent.sqlite3`; mount persistent storage at that path in production. Without OPENAI_API_KEY, production jobs fail explicitly. Live research is off by default; implement a ResearchProvider and enable it. TTS currently exposes a provider contract and returns unavailable; an actual vendor adapter is required.

## Limitations
SQLite is durable for a single service instance, not a distributed queue or multi-worker coordination system. Active jobs are marked interrupted after restart and are not resumed. No built-in live web search or guaranteed Persian TTS. Heuristics and model-based claim review do not certify truth. No user authentication: put behind an authenticated gateway and rate limits. High accuracy requires credible sources, independent corroboration, and benchmark evidence—not assumptions.

## Development
`pytest` and `ruff check .`. See docs/ARCHITECTURE.md and docs/PROVIDERS.md.
