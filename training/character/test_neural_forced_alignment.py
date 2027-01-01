import unittest
import torch
from neural_forced_alignment import ctc_viterbi_align

class Stage16Tests(unittest.TestCase):
    def test_aligns_tokens_and_repeated_tokens(self):
        # blank=0, a=1, b=2; best path: blank, a, blank, a, b, blank
        ids = [0, 1, 0, 1, 2, 0]
        logits = torch.full((6, 3), -8.0)
        for frame, token in enumerate(ids):
            logits[frame, token] = 0.0
        spans = ctc_viterbi_align(torch.log_softmax(logits, -1), [1, 1, 2], 0)
        self.assertEqual(spans, [(1, 2), (3, 4), (4, 5)])

    def test_rejects_empty_transcript(self):
        with self.assertRaises(ValueError):
            ctc_viterbi_align(torch.zeros((4, 3)), [], 0)

    def test_rejects_audio_too_short(self):
        with self.assertRaises(ValueError):
            ctc_viterbi_align(torch.zeros((2, 3)), [1, 2, 1], 0)

if __name__ == "__main__":
    unittest.main()
