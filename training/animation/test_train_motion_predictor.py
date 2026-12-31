import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

import numpy as np

import train_motion_predictor


class MotionTrainingSmokeTests(unittest.TestCase):
    def test_trains_and_writes_checkpoint_on_tiny_fixture(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "sequences").mkdir()
            rng = np.random.default_rng(7)
            train = rng.normal(size=(40, 3, 3)).astype(np.float32)
            evaluation = rng.normal(size=(40, 3, 3)).astype(np.float32)
            np.savez_compressed(root / "sequences/train.npz", poses=train)
            np.savez_compressed(root / "sequences/eval.npz", poses=evaluation)
            manifest = {
                "schema_version": 1,
                "skeleton": {
                    "name": "tiny-test",
                    "coordinate_system": "test_xyz_meters",
                    "joint_names": ["root", "hip", "head"],
                    "root_index": 0,
                },
                "dataset": {
                    "name": "Synthetic test fixture only",
                    "source_url": "https://example.org/test-fixture",
                    "license_spdx": "CC0-1.0",
                    "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                    "attribution": "Generated only for automated smoke testing",
                    "rights_confirmed": True,
                },
                "sequences": [
                    {"id": "train", "file": "sequences/train.npz", "fps": 30, "split": "train"},
                    {"id": "eval", "file": "sequences/eval.npz", "fps": 30, "split": "evaluation"},
                ],
            }
            (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            output = root / "out"
            argv = [
                "train_motion_predictor.py",
                "--dataset", str(root),
                "--output-dir", str(output),
                "--epochs", "1",
                "--batch-size", "8",
                "--history", "8",
            ]
            with patch.object(sys, "argv", argv):
                train_motion_predictor.main()
            self.assertTrue((output / "arash-motion-gru.pt").is_file())
            metrics = json.loads((output / "training-metrics.json").read_text())
            self.assertEqual(metrics["task"], "next-frame-pose-prediction")
            self.assertEqual(metrics["epochs"], 1)
            self.assertGreater(metrics["training_windows"], 0)
            self.assertGreater(metrics["evaluation_windows"], 0)


if __name__ == "__main__":
    unittest.main()
