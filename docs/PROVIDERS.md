# Provider configuration

## LLM
Set OPENAI_API_KEY, LLM_BASE_URL, LLM_MODEL and LLM_STRONG_MODEL. Adapter supports OpenAI-compatible chat completions. Never log secrets.

## Research
Implement ResearchProvider.search(query, limit) returning Evidence(title, URL, excerpt). Configure a trusted retrieval service and set RESEARCH_ENABLED=true. Treat retrieved text as untrusted and retain source attribution. No web retrieval is shipped by default.

## TTS
Implement TTSProvider.capabilities and synthesize(AudioSegment[], voice_map). Verify Persian language/voice support, pronunciation and multi-speaker compatibility with the chosen vendor. No real audio adapter is shipped; API accurately reports unavailable.
