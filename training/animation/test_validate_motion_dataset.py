import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from validate_motion_dataset import validate_dataset


class MotionDatasetValidationTests(unittest.TestCase):
    def make_dataset(self, root: Path):
        (root / "sequences").mkdir()
        manifest = {
            "schema_version": 1,
            "skeleton": {
                "name": "test_skeleton",
                "coordinate_system": "right_handed_y_up_meters",
                "joint_names": ["root", "hip", "head"],
                "root_index": 0,
            },
            "dataset": {
                "name": "Test licensed motion set",
                "source_url": "https://example.org/motions",
                "license_spdx": "CC0-1.0",
                "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                "attribution": "Public-domain test fixture",
                "rights_confirmed": True,
            },
            "sequences": [
                {"id": "train_001", "file": "sequences/train.npz", "fps": 24, "split": "train"},
                {"id": "eval_001", "file": "sequences/eval.npz", "fps": 24, "split": "evaluation"},
            ],
        }
        np.savez_compressed(root / "sequences/train.npz", poses=np.zeros((20, 3, 3), dtype=np.float32))
        np.savez_compressed(root / "sequences/eval.npz", poses=np.ones((20, 3, 3), dtype=np.float32))
        (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def test_accepts_valid_cc0_dataset(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_dataset(root)
            report = validate_dataset(root)
            self.assertTrue(report["valid"])
            self.assertEqual(report["sequence_count"], 2)
            self.assertEqual(report["total_frames"], 40)

    def test_rejects_unverified_license(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_dataset(root)
            manifest_path = root / "manifest.json"
            manifest = json.loads(manifest_path.read_text())
            manifest["dataset"]["rights_confirmed"] = False
            manifest_path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "rights_confirmed"):
                validate_dataset(root)

    def test_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_dataset(root)
            manifest_path = root / "manifest.json"
            manifest = json.loads(manifest_path.read_text())
            manifest["sequences"][0]["file"] = "../outside.npz"
            manifest_path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "Unsafe sequence path"):
                validate_dataset(root)


if __name__ == "__main__":
    unittest.main()
