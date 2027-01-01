import unittest
import numpy as np
import torch
from train_body_parts import CLASSES, BodyPartSegmenter, make_sample

class BodyPartsTests(unittest.TestCase):
    def test_synthetic_sample_shape_and_labels(self):
        x, mask = make_sample(1234)
        self.assertEqual(x.shape, (1,64,64))
        self.assertEqual(mask.shape, (64,64))
        self.assertTrue(np.isfinite(x).all())
        self.assertTrue(set(np.unique(mask)).issubset(set(range(len(CLASSES)))))
        self.assertGreater(len(np.unique(mask)), 5)

    def test_model_output_shape(self):
        model=BodyPartSegmenter()
        out=model(torch.zeros(2,1,64,64))
        self.assertEqual(tuple(out.shape),(2,len(CLASSES),64,64))

if __name__=="__main__": unittest.main()
