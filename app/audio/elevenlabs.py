import asyncio
import subprocess
from pathlib import Path
from uuid import uuid4

import httpx

from app.audio.provider import AudioArtifact, AudioSegment, VoiceCapabilities
from app.core.config import settings


class ElevenLabsTTS:
    """Generate a continuous narration and assemble chunked MP3 for long episodes."""

    max_chars_per_request = 4500

    async def capabilities(self) -> VoiceCapabilities:
        return VoiceCapabilities(
            available=bool(settings.elevenlabs_api_key and settings.elevenlabs_voice_id),
            languages=["multilingual"],
            supports_multiple_speakers=False,
        )

    def _split_text(self, text: str) -> list[str]:
        chunks: list[str] = []
        current = ""
        paragraphs = [part.strip() for part in text.splitlines() if part.strip()]
        for paragraph in paragraphs or [text.strip()]:
            while len(paragraph) > self.max_chars_per_request:
                split_at = paragraph.rfind(" ", 0, self.max_chars_per_request)
                if split_at < self.max_chars_per_request // 2:
                    split_at = self.max_chars_per_request
                piece, paragraph = paragraph[:split_at].strip(), paragraph[split_at:].strip()
                if current:
                    chunks.append(current)
                    current = ""
                chunks.append(piece)
            if not paragraph:
                continue
            candidate = f"{current}\n\n{paragraph}".strip() if current else paragraph
            if len(candidate) > self.max_chars_per_request:
                chunks.append(current)
                current = paragraph
            else:
                current = candidate
        if current:
            chunks.append(current)
        return chunks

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

        output_dir = Path(settings.audio_storage_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        artifact_id = uuid4().hex
        chunks = self._split_text(text)
        chunk_paths: list[Path] = []
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
            for index, chunk in enumerate(chunks):
                response = await client.post(
                    f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
                    params={"output_format": "mp3_44100_128"},
                    json={
                        "text": chunk,
                        "model_id": settings.elevenlabs_model,
                        "voice_settings": {
                            "stability": 0.48,
                            "similarity_boost": 0.72,
                            "style": 0.15,
                            "use_speaker_boost": True,
                        },
                    },
                    headers={"xi-api-key": settings.elevenlabs_api_key},
                )
                response.raise_for_status()
                audio = response.content
                if not audio or not audio.startswith(b"ID3") and not audio.startswith(b"\xff\xfb"):
                    raise RuntimeError(
                        f"ElevenLabs returned an empty or invalid MP3 payload for chunk {index + 1}."
                    )
                chunk_path = output_dir / f"{artifact_id}-{index:04d}.mp3"
                chunk_path.write_bytes(audio)
                chunk_paths.append(chunk_path)

        output_path = output_dir / f"{artifact_id}.mp3"
        if len(chunk_paths) == 1:
            chunk_paths[0].replace(output_path)
        else:
            concat_file = output_dir / f"{artifact_id}.txt"
            concat_file.write_text(
                "".join(f"file '{path.name}'\\n" for path in chunk_paths),
                encoding="utf-8",
            )
            try:
                await asyncio.to_thread(
                    subprocess.run,
                    [
                        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                        "-f", "concat", "-safe", "0", "-i", str(concat_file),
                        "-c", "copy", str(output_path),
                    ],
                    check=True,
                    capture_output=True,
                    cwd=output_dir,
                )
            except FileNotFoundError as exc:
                raise RuntimeError(
                    "Long-script audio needs ffmpeg to join MP3 chunks. "
                    "The production Docker image includes ffmpeg."
                ) from exc
            finally:
                concat_file.unlink(missing_ok=True)
                for path in chunk_paths:
                    path.unlink(missing_ok=True)

        return AudioArtifact(path=str(output_path), duration_seconds=0)
