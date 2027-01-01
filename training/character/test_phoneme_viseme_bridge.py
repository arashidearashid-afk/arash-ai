import unittest
from phoneme_viseme_bridge import build_curves, classify, SHAPES

class BridgeTests(unittest.TestCase):
    def test_english_arpabet(self):
        self.assertEqual(classify("AA"), "A")
        self.assertEqual(classify("M"), "M")
        out = build_curves({"language":"en","phonemes":[
            {"phoneme":"M","start":0.0,"end":0.1},
            {"phoneme":"AA","start":0.1,"end":0.3},
            {"phoneme":"F","start":0.3,"end":0.4}
        ]})
        self.assertEqual(out["schema"], "arash.viseme-curves.v1")
        self.assertEqual(out["fps"], 30)
        self.assertEqual(len(out["shape_key_names"]), 25)
        self.assertGreater(max(out["curves"]["viseme_A"]), 0)
        self.assertGreater(max(out["curves"]["viseme_M"]), 0)
        self.assertGreater(max(out["curves"]["viseme_F"]), 0)

    def test_persian_ipa(self):
        out = build_curves({"language":"fa","phonemes":[
            {"phoneme":"m","start":0.0,"end":0.08},
            {"phoneme":"ɑ","start":0.08,"end":0.22},
            {"phoneme":"u","start":0.22,"end":0.36},
            {"phoneme":"ʃ","start":0.36,"end":0.44}
        ]})
        self.assertGreater(max(out["curves"]["viseme_A"]), 0)
        self.assertGreater(max(out["curves"]["viseme_U"]), 0)

    def test_rejects_bad_timing_and_unknown_phone(self):
        with self.assertRaises(ValueError):
            build_curves({"language":"en","phonemes":[{"phoneme":"M","start":0.2,"end":0.1}]})
        with self.assertRaises(ValueError):
            build_curves({"language":"fa","phonemes":[{"phoneme":"???","start":0,"end":0.1}]})

    def test_shape_key_names_match_stage13_contract(self):
        self.assertTrue({"viseme_A","viseme_E","viseme_O","viseme_U","viseme_F","viseme_M","jawOpen","mouthClose"}.issubset(set(SHAPES)))

if __name__ == "__main__":
    unittest.main()
