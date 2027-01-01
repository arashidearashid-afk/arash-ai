import unittest
import numpy as np
import torch
from train_wearables import CLASSES, TinyWearableSegmenter, sample

class WearablesTests(unittest.TestCase):
    def test_synthetic_character_masks(self):
        image, mask = sample(321)
        self.assertEqual(image.shape,(1,64,64))
        self.assertEqual(mask.shape,(64,64))
        self.assertTrue(set(np.unique(mask)).issubset(set(range(len(CLASSES)))))
        self.assertGreaterEqual(len(np.unique(mask)),5)
    def test_model_shape(self):
        model=TinyWearableSegmenter()
        output=model(torch.zeros(2,1,64,64))
        self.assertEqual(tuple(output.shape),(2,len(CLASSES),64,64))

if __name__=="__main__":
    unittest.main()
