"""Regression tests for the Fish Audio route in the interactive voice pipeline."""

import os
from types import SimpleNamespace
from unittest.mock import patch

from openjarvis.core.config import SpeechConfig
from openjarvis.core.registry import TTSRegistry
from openjarvis.cli._voice_chat import VoiceSession


def _register_fish_audio_backend():
    # The autouse test fixture clears registries between tests. Importing the
    # module again won't rerun its registration decorator, so register it
    # explicitly after the fixture has cleared the registry.
    from openjarvis.speech.fish_audio_tts import FishAudioTTSBackend

    TTSRegistry.register_value("fish_audio", FishAudioTTSBackend)


def test_voice_session_routes_replies_to_fish_audio_with_wav_output():
    _register_fish_audio_backend()
    config = SimpleNamespace(speech=SpeechConfig())

    with patch.dict(os.environ, {"FISH_AUDIO_API_KEY": "test-key"}):
        session = VoiceSession(config)
        backend = session.get_tts_backend()

        assert backend is not None
        assert backend.backend_id == "fish_audio"
        assert backend._model == "s3-pro-free"

        kwargs = session.synth_kwargs_for(backend)
        assert kwargs == {
            "output_format": "wav",
            "speed": 1.0,
            "voice_id": "2e2b0c66b3ae4c0dbcdbe4f4949c6ef2",
        }


def test_voice_session_does_not_select_another_provider_when_fish_audio_is_unavailable():
    _register_fish_audio_backend()
    config = SimpleNamespace(speech=SpeechConfig())

    with patch.dict(os.environ, {"FISH_AUDIO_API_KEY": ""}):
        session = VoiceSession(config)
        assert session.get_tts_backend() is None
        assert session._tts_attempted == {"fish_audio"}
