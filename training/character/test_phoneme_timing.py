import unittest
from phoneme_timing import build_phoneme_timing

def fake_g2p(word, language):
    return {"سلام":["s","a","l","a","m"],"hello":["h","ə","l","oʊ"]}[word]

class Stage17Tests(unittest.TestCase):
    def test_persian_word_is_converted_and_timing_marked_estimated(self):
        source={"schema":"arash.neural-forced-alignment.v1","model":"test","language":"fa",
          "tokens":[{"token":"س","start":0.0,"end":0.1},{"token":"ل","start":0.1,"end":0.2},
                    {"token":"ا","start":0.2,"end":0.3},{"token":"م","start":0.3,"end":0.5}]}
        result=build_phoneme_timing(source,lambda w,l:["s","a","l","a","m"])
        self.assertEqual(len(result["phonemes"]),5)
        self.assertTrue(result["timing_is_estimated"])
        self.assertFalse(result["acoustic_phoneme_boundaries_validated"])
        self.assertEqual(result["stage14_input"]["language"],"fa")
    def test_word_boundary_groups_tokens(self):
        source={"language":"en","tokens":[{"token":"h","start":0,"end":.1},
          {"token":"i","start":.1,"end":.2},{"token":"|","start":.2,"end":.22},
          {"token":"y","start":.22,"end":.3},{"token":"o","start":.3,"end":.4}]}
        result=build_phoneme_timing(source,lambda w,l:[w+"1",w+"2"])
        self.assertEqual([w["word"] for w in result["words"]],["hi","yo"])
        self.assertAlmostEqual(result["phonemes"][0]["end"],.1)
    def test_rejects_missing_tokens(self):
        with self.assertRaises(ValueError):
            build_phoneme_timing({"language":"fa","tokens":[]},fake_g2p)

if __name__=="__main__": unittest.main()
