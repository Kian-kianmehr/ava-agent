from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Ava Agent"
    environment: str = "development"
    log_level: str = "INFO"
    database_path: str = "data/ava-agent.sqlite3"
    service_api_key: str = ""
    tavily_api_key: str = ""
    elevenlabs_api_key: str = ""
    elevenlabs_voice_id: str = ""
    elevenlabs_model: str = "eleven_multilingual_v2"
    audio_storage_dir: str = "data/audio"

    openai_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_strong_model: str = "gpt-4o"

    research_enabled: bool = False
    tts_provider: str = "none"
    max_source_chars: int = 100000
    max_script_words: int = 6000
    max_revisions: int = 2
    max_job_concurrency: int = 3
    request_timeout_seconds: float = 180
    llm_timeout_seconds: float = 180
    llm_synthesis_timeout_seconds: float = 300

    @property
    def openai_configured(self) -> bool:
        return bool(self.openai_api_key and self.openai_api_key.strip())

    @property
    def research_ready(self) -> bool:
        return bool(self.research_enabled and self.tavily_api_key and self.tavily_api_key.strip())

    @property
    def tts_ready(self) -> bool:
        return (
            self.tts_provider == "elevenlabs"
            and bool(self.elevenlabs_api_key and self.elevenlabs_voice_id)
        )


settings = Settings()
