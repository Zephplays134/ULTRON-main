"""Regression tests for the thread-safe TTS player wrapper."""
import sys
import types
import unittest
from unittest.mock import Mock, patch

# The player wrapper is tested without a physical audio device or PortAudio.
_audio_stub = types.ModuleType("sounddevice")
_audio_stub.stop = Mock()
_audio_stub.play = Mock()
_audio_stub.wait = Mock()
with patch.dict(sys.modules, {"sounddevice": _audio_stub}):
    from core import tts as tts_module

TTSPlayer = tts_module.TTSPlayer


class FakeEngine:
    def __init__(self, error=None):
        self.error = error
        self.spoken = []
        self.stopped = False

    def speak(self, text):
        self.spoken.append(text)
        if self.error:
            raise self.error

    def stop(self):
        self.stopped = True


class TTSPlayerTests(unittest.TestCase):
    def test_callbacks_run_and_playing_state_resets(self):
        engine = FakeEngine()
        player = TTSPlayer(engine)
        started = Mock()
        done = Mock()

        player.speak("hello", on_start=started, on_done=done)

        self.assertEqual(engine.spoken, ["hello"])
        started.assert_called_once_with()
        done.assert_called_once_with()
        self.assertFalse(player.is_playing)

    def test_callback_failure_does_not_prevent_speech_or_cleanup(self):
        engine = FakeEngine()
        player = TTSPlayer(engine)
        done = Mock(side_effect=RuntimeError("UI callback failed"))

        player.speak("still speak", on_start=lambda: (_ for _ in ()).throw(RuntimeError("start failed")),
                     on_done=done)

        self.assertEqual(engine.spoken, ["still speak"])
        done.assert_called_once_with()
        self.assertFalse(player.is_playing)

    def test_engine_failure_still_clears_playing_and_calls_done(self):
        engine = FakeEngine(RuntimeError("audio engine failed"))
        player = TTSPlayer(engine)
        done = Mock()

        player.speak("test", on_done=done)

        done.assert_called_once_with()
        self.assertFalse(player.is_playing)

    def test_stop_always_resets_state(self):
        engine = FakeEngine()
        player = TTSPlayer(engine)
        player._playing = True

        with patch.object(tts_module.sd, "stop") as stop_audio:
            player.stop()

        self.assertTrue(engine.stopped)
        stop_audio.assert_called_once_with()
        self.assertFalse(player.is_playing)


if __name__ == "__main__":
    unittest.main()
