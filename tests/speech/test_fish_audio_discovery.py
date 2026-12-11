"""Fish Audio must remain the only route when selected."""
from unittest.mock import MagicMock, patch

from openjarvis.core.config import SpeechConfig


def test_fish_audio_is_default_tts_route_and_voice():
    config = SpeechConfig()
    assert config.tts_backend == "fish_audio"
    assert config.voice_id == "2e2b0c66b3ae4c0dbcdbe4f4949c6ef2"


def test_fish_audio_selection_never_falls_back_to_other_tts_provider():
    from openjarvis.speech._tts_discovery import get_tts_backend
    from openjarvis.core.registry import TTSRegistry

    unavailable = MagicMock()
    unavailable.health.return_value = False
    with (
        patch.object(TTSRegistry, "contains", return_value=True) as contains,
        patch.object(TTSRegistry, "get", return_value=lambda: unavailable),
    ):
        assert get_tts_backend("fish_audio") is None

    contains.assert_called_once_with("fish_audio")
