# Ava Agent

Independent FastAPI engine for researched, evaluated Persian podcasts. No coupling to Ava frontend, auth or database.

## Implemented
- FastAPI + Pydantic v2, OpenAPI and job status/progress/cancel/result endpoints.
- Pipeline: request understanding, optional research interface, outline, audio-first Persian script, deterministic QA and bounded targeted revision.
- OpenAI-compatible provider with simple/strong task-based model routing, timeouts and transient retries.
- Research and TTS protocols; truthful unavailable states instead of fabricated sources/audio.
- Source/script limits, concurrency control, structured logging and offline tests.

## Run
Python 3.12+: `pip install -e '.[dev]'`, `cp .env.example .env`, `uvicorn app.main:app --reload`. Docs at `/docs`.
Docker: `docker build -t ava-agent . && docker run --env-file .env -p 8000:8000 ava-agent`.

## API
- `POST /v1/jobs` submit production request
- `GET /v1/jobs/{id}` status; `POST /v1/jobs/{id}/cancel` cancellation
- `GET /v1/jobs/{id}/result`, `/script`, `/audio`
- `GET /v1/capabilities`, `/v1/providers`, `/health`

## Configuration
See `.env.example`. Without OPENAI_API_KEY, production jobs fail explicitly. Live research is off by default; implement a ResearchProvider and enable it. TTS currently exposes a provider contract and returns unavailable; an actual vendor adapter is required.

## Limitations
Job storage is process-local and lost on restart; no persistent checkpoints/distributed queue yet. No built-in live web search or guaranteed Persian TTS. Quality heuristics/model critique do not certify truth. No user authentication: put behind an authenticated gateway and rate limits. High accuracy requires benchmark evidence, not assumptions.

## Development
`pytest` and `ruff check .`. See docs/ARCHITECTURE.md and docs/PROVIDERS.md.
