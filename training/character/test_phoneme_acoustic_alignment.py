import unittest
import torch
from phoneme_acoustic_alignment import ctc_viterbi_align

class TestPhonemeAcousticAlignment(unittest.TestCase):
    def test_aligns_two_phones_and_blank(self):
        # states: blank, phone 1, blank, phone 2, blank
        ids=[1,2]; blank=0
        labels=[0,1,1,0,2,2,0]
        scores=torch.full((len(labels),3),-20.0)
        for t,label in enumerate(labels): scores[t,label]=0.0
        spans=ctc_viterbi_align(scores,ids,blank)
        self.assertEqual(spans,[(1,3),(4,6)])
    def test_repeated_phone_requires_blank(self):
        ids=[1,1]; blank=0
        labels=[0,1,0,1,0]
        scores=torch.full((len(labels),2),-15.0)
        for t,label in enumerate(labels): scores[t,label]=0.0
        self.assertEqual(ctc_viterbi_align(scores,ids,blank),[(1,2),(3,4)])
    def test_rejects_too_short_audio(self):
        with self.assertRaises(ValueError):
            ctc_viterbi_align(torch.zeros((1,3)),[1,2],0)

if __name__=="__main__": unittest.main()
