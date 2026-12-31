import json, tempfile, unittest
from pathlib import Path
from PIL import Image
import numpy as np
from validate_vision_dataset import validate

class VisionDatasetTests(unittest.TestCase):
    def make_dataset(self, root, count=20):
        (root/"images").mkdir(); (root/"masks").mkdir()
        (root/"classes.json").write_text(json.dumps({"background":0,"subject":1}),encoding="utf-8")
        for i in range(count):
            Image.fromarray(np.zeros((16,16,3),dtype=np.uint8)).save(root/"images"/f"{i:03}.png")
            mask=np.zeros((16,16),dtype=np.uint8); mask[3:12,3:12]=1
            Image.fromarray(mask).save(root/"masks"/f"{i:03}.png")
    def test_valid_dataset(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); self.make_dataset(root)
            result=validate(root)
            self.assertTrue(result["valid"])
            self.assertEqual(result["image_pairs"],20)
            self.assertEqual(result["images_containing_each_class"]["subject"],20)
    def test_missing_mask_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); self.make_dataset(root)
            (root/"masks"/"000.png").unlink()
            with self.assertRaisesRegex(ValueError,"mismatch"): validate(root)
    def test_non_contiguous_class_ids_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); self.make_dataset(root)
            (root/"classes.json").write_text(json.dumps({"background":0,"subject":3}),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"contiguous"): validate(root)

if __name__ == "__main__": unittest.main()
