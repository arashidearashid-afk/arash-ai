import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from neural_speech_recognition import transcribe

class FakeRecognizer:
    def __call__(self, path, generate_kwargs, return_timestamps):
        assert generate_kwargs["task"] == "transcribe"
        assert return_timestamps is True
        return {"text": " hello world ", "chunks": [
            {"text": " hello", "timestamp": [0.0, 0.6]},
            {"text": " world", "timestamp": [0.6, 1.2]},
        ]}

class Stage15Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.audio = Path(self.temp.name) / "sample.wav"
        self.audio.write_bytes(b"test-placeholder")

    def tearDown(self):
        self.temp.cleanup()

    @patch("neural_speech_recognition.pipeline", create=True)
    def test_bilingual_model_contract(self, _unused):
        with patch.dict("sys.modules", {"transformers": type("T", (), {"pipeline": lambda *a, **k: FakeRecognizer()})()}):
            result = transcribe(str(self.audio), "fa", "openai/whisper-small")
        self.assertEqual(result["schema"], "arash.neural-asr.v1")
        self.assertEqual(result["language"], "fa")
        self.assertEqual(result["text"], "hello world")
        self.assertFalse(result["phoneme_timestamps_available"])

    def test_rejects_unknown_language(self):
        with self.assertRaises(ValueError):
            transcribe(str(self.audio), "xx")

    def test_rejects_missing_audio(self):
        with self.assertRaises(FileNotFoundError):
            transcribe(str(self.audio) + ".missing", "en")

if __name__ == "__main__":
    unittest.main()
