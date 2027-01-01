import unittest
import numpy as np
from train_body_biomechanics import derive_features, BiomechanicsGRU
import torch

class BodyBiomechanicsTests(unittest.TestCase):
    def test_root_relative_features_and_targets_are_finite(self):
        frames, joints = 12, 5
        poses = np.zeros((frames, joints, 3), dtype=np.float32)
        for frame in range(frames):
            poses[frame, :, 0] = frame * 0.1
            poses[frame, 1:, 1] = np.arange(1, joints) * 0.2
        x, y = derive_features(poses, 0)
        self.assertEqual(x.shape[0], frames - 1)
        self.assertEqual(y.shape[0], frames - 1)
        self.assertTrue(np.isfinite(x).all())
        self.assertTrue(np.isfinite(y).all())
        np.testing.assert_allclose(x[0, 6:6 + joints * 3].reshape(joints, 3)[0], 0.0)

    def test_model_output_shape(self):
        model = BiomechanicsGRU(feature_count=48, target_count=18)
        output = model(torch.zeros(4, 8, 48))
        self.assertEqual(tuple(output.shape), (4, 18))

    def test_rejects_too_short_or_wrong_pose_array(self):
        with self.assertRaises(ValueError):
            derive_features(np.zeros((2, 4, 3), dtype=np.float32), 0)
        with self.assertRaises(ValueError):
            derive_features(np.zeros((5, 4, 2), dtype=np.float32), 0)

if __name__ == "__main__":
    unittest.main()
