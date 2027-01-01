import unittest
from arash_visemes import build, load_phonemes, PHONE_TO_VISEME

class VisemeTests(unittest.TestCase):
    def test_core_mapping(self):
        self.assertEqual(PHONE_TO_VISEME["P"],"PP")
        self.assertEqual(PHONE_TO_VISEME["F"],"FF")
        self.assertEqual(PHONE_TO_VISEME["AA"],"aa")
        self.assertEqual(PHONE_TO_VISEME["UW"],"U")
    def test_curves_are_bounded_and_have_all_channels(self):
        r=build({"phonemes":[{"phoneme":"M","start":0,"end":0.12},{"phoneme":"AA","start":0.12,"end":0.30},{"phoneme":"F","start":0.30,"end":0.42}]})
        self.assertGreater(r["frame_count"],5)
        self.assertLessEqual(r["reduced_keyframe_count"],r["frame_count"])
        for f in r["frames"]:
            self.assertEqual(len(f["weights"]),15)
            self.assertTrue(all(0<=v<=1 for v in f["weights"].values()))
    def test_rejects_overlap_and_unknown_phone(self):
        with self.assertRaises(ValueError):
            load_phonemes({"phonemes":[{"phoneme":"P","start":0,"end":0.2},{"phoneme":"AA","start":0.1,"end":0.3}]})
        with self.assertRaises(ValueError):
            load_phonemes({"phonemes":[{"phoneme":"XYZ","start":0,"end":0.1}]})
if __name__=="__main__": unittest.main()
