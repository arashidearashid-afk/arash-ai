import unittest
import numpy as np
from PIL import Image

from predict_segmentation import preprocess_image, decode_logits


class SegmentationInferenceTests(unittest.TestCase):
    def test_preprocess_returns_normalized_nchw_tensor(self):
        tensor = preprocess_image(Image.new("RGB", (80, 40), (255, 0, 0)))
        self.assertEqual(tensor.shape, (1, 3, 512, 512))
        self.assertEqual(tensor.dtype, np.float32)
        self.assertTrue(np.isfinite(tensor).all())

    def test_decode_logits_restores_original_dimensions_and_class_ids(self):
        logits = np.zeros((1, 6, 16, 16), dtype=np.float32)
        logits[:, 2, :, :] = 4.0
        mask, confidence = decode_logits(logits, 6, (91, 53))
        self.assertEqual(mask.size, (91, 53))
        self.assertEqual(np.unique(np.asarray(mask)).tolist(), [2])
        self.assertGreater(confidence, 0.5)

    def test_decode_logits_rejects_wrong_class_shape(self):
        with self.assertRaisesRegex(ValueError, "Unexpected model output shape"):
            decode_logits(np.zeros((1, 5, 8, 8)), 6, (20, 20))


if __name__ == "__main__":
    unittest.main()
