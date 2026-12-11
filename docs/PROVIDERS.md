# Provider configuration

## LLM
Set OPENAI_API_KEY, LLM_BASE_URL, LLM_MODEL and LLM_STRONG_MODEL. Adapter supports OpenAI-compatible chat completions. Never log secrets.

## Research
A Tavily adapter is included. Set TAVILY_API_KEY and RESEARCH_ENABLED=true. Search results are retained as source title, URL, and excerpt. Treat retrieved text as untrusted and verify sources; retrieval alone is not independent fact checking.

## TTS
An ElevenLabs adapter is included. Set TTS_PROVIDER=elevenlabs, ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID, and optionally ELEVENLABS_MODEL. It synthesizes the complete script as one continuous MP3 narration, stores the file under AUDIO_STORAGE_DIR, and serves it from the authenticated job audio endpoint. Multi-speaker segmentation and measured audio duration are not implemented. Test Persian pronunciation/voice suitability and confirm the selected ElevenLabs account supports the requested script length before production use.
