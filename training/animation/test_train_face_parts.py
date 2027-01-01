import unittest
import numpy as np
import torch
from train_face_parts import CLASSES, TinySegmenter, sample

class FacePartsTests(unittest.TestCase):
    def test_sample_labels_and_shape(self):
        x,y=sample(123)
        self.assertEqual(x.shape,(1,64,64))
        self.assertEqual(y.shape,(64,64))
        self.assertTrue(set(np.unique(y)).issubset(set(range(len(CLASSES)))))
        self.assertGreater(len(np.unique(y)),5)
    def test_model_output_shape(self):
        model=TinySegmenter()
        out=model(torch.zeros(2,1,64,64))
        self.assertEqual(tuple(out.shape),(2,len(CLASSES),64,64))
if __name__=="__main__": unittest.main()
