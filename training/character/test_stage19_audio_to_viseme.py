import json
import unittest
from pathlib import Path
from phoneme_viseme_bridge import build_curves

class Stage19Tests(unittest.TestCase):
    def setUp(self):
        self.source = json.loads((Path(__file__).resolve().parents[2] / "models/character/phoneme-acoustic-alignment/REAL-AUDIO-SMOKE-FA.json").read_text(encoding="utf-8"))

    def test_stage18_output_is_consumable(self):
        out = build_curves(self.source, fps=30)
        self.assertEqual(out["schema"], "arash.viseme-curves.v1")
        self.assertEqual(out["language"], "fa")
        self.assertEqual(len(out["shape_key_names"]), 25)
        self.assertGreater(out["frame_count"], 1)
        self.assertEqual(len(out["curves"]), 25)
        for name in out["shape_key_names"]:
            self.assertEqual(len(out["curves"][name]), out["frame_count"])
            self.assertTrue(all(0.0 <= float(v) <= 1.0 for v in out["curves"][name]))
        self.assertGreater(max(out["curves"]["viseme_A"]), 0.0)
        self.assertGreater(max(out["curves"]["viseme_M"]), 0.0)

    def test_timestamps_are_monotonic_and_bounded(self):
        items=self.source["phonemes"]
        self.assertTrue(items)
        for item in items:
            self.assertGreater(item["end"], item["start"])
            self.assertGreaterEqual(item["start"], 0.0)
            self.assertLessEqual(item["end"], self.source["phonemes"][-1]["end"] + 1e-6)

if __name__ == "__main__":
    unittest.main()
