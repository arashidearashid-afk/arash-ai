import importlib.util
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).parents[1] / "tools" / "blender" / "animato_bridge.py"
spec = importlib.util.spec_from_file_location("animato_bridge", MODULE)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)

class AnimatoBridgeTests(unittest.TestCase):
    def test_rejects_missing_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                bridge.prepare("http://127.0.0.1:8000", Path(tmp) / "missing.glb", "walk", Path(tmp) / "out")
    def test_rejects_unsupported_extension(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = Path(tmp) / "model.obj"
            model.write_bytes(b"x" * 2048)
            with self.assertRaises(ValueError):
                bridge.prepare("http://127.0.0.1:8000", model, "walk", Path(tmp) / "out")
    def test_rejects_too_small_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = Path(tmp) / "model.glb"
            model.write_bytes(b"tiny")
            with self.assertRaises(ValueError):
                bridge.prepare("http://127.0.0.1:8000", model, "walk", Path(tmp) / "out")

if __name__ == "__main__":
    unittest.main()
