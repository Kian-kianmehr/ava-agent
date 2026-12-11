from pathlib import Path

import pytest

from app.audio.elevenlabs import ElevenLabsTTS
from app.audio.provider import AudioSegment
from app.core.config import settings


@pytest.mark.asyncio
async def test_capabilities_require_key_and_voice(monkeypatch):
    monkeypatch.setattr(settings, "elevenlabs_api_key", "")
    monkeypatch.setattr(settings, "elevenlabs_voice_id", "voice")
    assert (await ElevenLabsTTS().capabilities()).available is False

    monkeypatch.setattr(settings, "elevenlabs_api_key", "test-key")
    monkeypatch.setattr(settings, "elevenlabs_voice_id", "")
    assert (await ElevenLabsTTS().capabilities()).available is False


@pytest.mark.asyncio
async def test_synthesize_saves_mp3_and_uses_configured_voice(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "elevenlabs_api_key", "test-key")
    monkeypatch.setattr(settings, "elevenlabs_voice_id", "voice-123")
    monkeypatch.setattr(settings, "elevenlabs_model", "eleven_multilingual_v2")
    monkeypatch.setattr(settings, "audio_storage_dir", str(tmp_path))

    class Response:
        content = b"ID3fake-mp3"

        def raise_for_status(self):
            return None

    class Client:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, *, params, json, headers):
            assert "voice-123" in url
            assert params["output_format"] == "mp3_44100_128"
            assert json["text"] == "متن پادکست"
            assert headers["xi-api-key"] == "test-key"
            return Response()

    monkeypatch.setattr("app.audio.elevenlabs.httpx.AsyncClient", Client)
    artifact = await ElevenLabsTTS().synthesize(
        [AudioSegment(speaker="host", text="متن پادکست", index=0)],
        voice_map={"host": "voice-123"},
    )

    path = Path(artifact.path)
    assert path.is_file()
    assert path.parent == tmp_path
    assert path.read_bytes().startswith(b"ID3")
    assert artifact.content_type == "audio/mpeg"


def test_long_script_is_split_without_losing_text():
    provider = ElevenLabsTTS()
    text = ("این یک بند طولانی است. " * 900) + "\n\n" + ("بند دوم. " * 900)
    chunks = provider._split_text(text)
    assert len(chunks) > 1
    assert all(0 < len(chunk) <= provider.max_chars_per_request for chunk in chunks)
    assert "".join(chunks).replace(" ", "").replace("\n", "") == text.replace(" ", "").replace("\n", "")
