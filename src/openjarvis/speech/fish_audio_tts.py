"""Fish Audio text-to-speech backend.

Charles is pinned to the explicitly free S3 Pro endpoint. This backend never
changes model IDs and never retries with another provider or a paid model.
Requires FISH_AUDIO_API_KEY.
"""
from __future__ import annotations

import os
from typing import List

import httpx

from openjarvis.core.registry import TTSRegistry
from openjarvis.speech.tts import TTSBackend, TTSResult

_API_BASE = "https://api.fish.audio"
_FREE_MODEL = "s3-pro-free"
_DEFAULT_VOICE_ID = "2e2b0c66b3ae4c0dbcdbe4f4949c6ef2"


def _api_key(value: str) -> str:
    key = value.strip()
    if not key:
        raise RuntimeError("FISH_AUDIO_API_KEY not set")
    if any(not 33 <= ord(char) <= 126 for char in key):
        raise ValueError("Fish Audio API key contains unsupported characters")
    return key


def _synthesize(
    api_key: str,
    text: str,
    voice_id: str,
    *,
    output_format: str = "mp3",
    speed: float = 1.0,
) -> bytes:
    """Request audio from Fish Audio using only the pinned free model."""
    try:
        response = httpx.post(
            f"{_API_BASE}/v1/tts",
            headers={
                "Authorization": f"Bearer {_api_key(api_key)}",
                "model": _FREE_MODEL,
                "Content-Type": "application/json",
            },
            json={
                "text": text,
                "reference_id": voice_id,
                "format": output_format,
                "normalize": True,
                "prosody": {"speed": speed},
            },
            timeout=120.0,
        )
        response.raise_for_status()
        return response.content
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status in (402, 403, 429):
            raise RuntimeError(
                f"Fish Audio free model unavailable or quota-limited (HTTP {status}); "
                "Charles will not use a paid model or another TTS provider."
            ) from None
        raise RuntimeError(f"Fish Audio request failed (HTTP {status})") from None
    except httpx.RequestError as exc:
        raise RuntimeError(
            f"Fish Audio connection failed ({type(exc).__name__}); no TTS fallback was attempted."
        ) from None


@TTSRegistry.register("fish_audio")
class FishAudioTTSBackend(TTSBackend):
    """Fish Audio TTS pinned to the user's free model and preferred voice."""

    backend_id = "fish_audio"

    def __init__(
        self, *, api_key: str = "", model: str = _FREE_MODEL,
        voice_id: str = _DEFAULT_VOICE_ID,
    ) -> None:
        # Reject paid or unknown model overrides rather than silently accepting them.
        if model != _FREE_MODEL:
            raise ValueError("Charles is locked to the free Fish Audio model s3-pro-free")
        self._api_key = api_key or os.environ.get("FISH_AUDIO_API_KEY", "")
        self._model = _FREE_MODEL
        self._voice_id = voice_id or os.environ.get(
            "FISH_AUDIO_VOICE_ID", _DEFAULT_VOICE_ID
        )

    def synthesize(
        self,
        text: str,
        *,
        voice_id: str = "",
        speed: float = 1.0,
        output_format: str = "mp3",
    ) -> TTSResult:
        if not self._api_key:
            raise RuntimeError("FISH_AUDIO_API_KEY not set")
        if not text or not text.strip():
            raise ValueError("Text to synthesize cannot be empty")
        fmt = output_format if output_format in {"mp3", "wav", "opus"} else "mp3"
        selected_voice = voice_id or self._voice_id
        audio = _synthesize(
            self._api_key, text, selected_voice, output_format=fmt, speed=speed
        )
        return TTSResult(
            audio=audio,
            format=fmt,
            voice_id=selected_voice,
            sample_rate=24000,
            metadata={"backend": self.backend_id, "model": self._model},
        )

    def available_voices(self) -> List[str]:
        return [self._voice_id] if self._api_key else []

    def health(self) -> bool:
        return bool(self._api_key.strip())


__all__ = ["FishAudioTTSBackend"]
