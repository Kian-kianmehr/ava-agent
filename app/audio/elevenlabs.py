from pathlib import Path
from uuid import uuid4

import httpx

from app.audio.provider import AudioArtifact, AudioSegment, VoiceCapabilities
from app.core.config import settings


class ElevenLabsTTS:
    """Generate a single continuous podcast narration with the ElevenLabs API."""

    async def capabilities(self) -> VoiceCapabilities:
        return VoiceCapabilities(
            available=bool(settings.elevenlabs_api_key and settings.elevenlabs_voice_id),
            languages=["multilingual"],
            supports_multiple_speakers=False,
        )

    async def synthesize(
        self, segments: list[AudioSegment], *, voice_map: dict[str, str]
    ) -> AudioArtifact:
        if not settings.elevenlabs_api_key:
            raise RuntimeError("ElevenLabs TTS is enabled but ELEVENLABS_API_KEY is missing.")
        if not segments:
            raise ValueError("Audio generation requires at least one script segment.")
        voice_id = voice_map.get(segments[0].speaker) or settings.elevenlabs_voice_id
        if not voice_id:
            raise RuntimeError("ELEVENLABS_VOICE_ID is required for audio generation.")
        text = "\n\n".join(segment.text.strip() for segment in segments if segment.text.strip())
        if not text:
            raise ValueError("Audio generation received an empty script.")

        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        payload = {
            "text": text,
            "model_id": settings.elevenlabs_model,
            "voice_settings": {
                "stability": 0.48,
                "similarity_boost": 0.72,
                "style": 0.15,
                "use_speaker_boost": True,
            },
        }
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
            response = await client.post(
                url,
                params={"output_format": "mp3_44100_128"},
                json=payload,
                headers={"xi-api-key": settings.elevenlabs_api_key},
            )
            response.raise_for_status()
            audio = response.content

        if not audio or not audio.startswith(b"ID3") and not audio.startswith(b"\xff\xfb"):
            raise RuntimeError("ElevenLabs returned an empty or invalid MP3 audio payload.")

        output_dir = Path(settings.audio_storage_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{uuid4()}.mp3"
        output_path.write_bytes(audio)
        return AudioArtifact(path=str(output_path), duration_seconds=0)
