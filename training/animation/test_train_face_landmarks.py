import tempfile, unittest
from pathlib import Path
from train_face_landmarks import sample, LandmarkNet
import torch

class FaceLandmarkTests(unittest.TestCase):
    def test_sample_shapes_and_bounds(self):
        image, target = sample(42)
        self.assertEqual(image.shape,(1,64,64))
        self.assertEqual(target.shape,(16,))
        self.assertTrue((target>=0).all() and (target<=1).all())
    def test_model_output(self):
        model=LandmarkNet()
        out=model(torch.zeros(2,1,64,64))
        self.assertEqual(tuple(out.shape),(2,16))
        self.assertTrue(torch.isfinite(out).all())

if __name__=="__main__": unittest.main()
