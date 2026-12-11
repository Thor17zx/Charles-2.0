"""Tests for the pinned Fish Audio free TTS backend."""
from unittest.mock import MagicMock, patch

import httpx
import pytest

from openjarvis.speech.fish_audio_tts import (
    FishAudioTTSBackend,
    _DEFAULT_VOICE_ID,
    _FREE_MODEL,
    _synthesize,
)


def test_backend_is_pinned_to_preferred_free_model_and_voice():
    backend = FishAudioTTSBackend(api_key="test-key")
    assert backend._model == "s3-pro-free"
    assert backend._voice_id == _DEFAULT_VOICE_ID
    assert backend.health()


def test_paid_model_override_is_rejected():
    with pytest.raises(ValueError, match="locked to the free"):
        FishAudioTTSBackend(api_key="test-key", model="s3-pro")


def test_missing_api_key_is_not_healthy():
    backend = FishAudioTTSBackend(api_key="")
    with patch.dict("os.environ", {"FISH_AUDIO_API_KEY": ""}):
        backend._api_key = ""
        assert not backend.health()
        with pytest.raises(RuntimeError, match="FISH_AUDIO_API_KEY"):
            backend.synthesize("Hello")


@patch("openjarvis.speech.fish_audio_tts.httpx.post")
def test_synthesis_uses_exact_free_model_and_preferred_voice(mock_post):
    response = MagicMock()
    response.content = b"audio-bytes"
    mock_post.return_value = response

    result = FishAudioTTSBackend(api_key="test-key").synthesize("Hello Charles")

    assert result.audio == b"audio-bytes"
    assert result.voice_id == _DEFAULT_VOICE_ID
    assert result.metadata["model"] == _FREE_MODEL
    kwargs = mock_post.call_args.kwargs
    assert kwargs["headers"]["model"] == "s3-pro-free"
    assert kwargs["headers"]["Authorization"] == "Bearer test-key"
    assert kwargs["json"]["reference_id"] == _DEFAULT_VOICE_ID


@patch("openjarvis.speech.fish_audio_tts.httpx.post")
def test_quota_failure_is_reported_without_fallback(mock_post):
    response = MagicMock()
    response.status_code = 429
    response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "quota", request=MagicMock(), response=response
    )
    mock_post.return_value = response

    with pytest.raises(RuntimeError, match="will not use a paid model"):
        _synthesize("test-key", "Hello", _DEFAULT_VOICE_ID)
