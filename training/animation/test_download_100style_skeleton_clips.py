import unittest

from download_100style_skeleton_clips import list_paths, select_paths


class Select100StyleClipsTests(unittest.TestCase):
    def test_filters_only_source_skeleton_glbs(self):
        payload = [
            {"path": "skeleton/Walk_FW/Walk_FW_skeleton.glb"},
            {"path": "objects/Walk_FW/Walk_FW.glb"},
            {"path": "skeleton/readme.txt"},
        ]
        self.assertEqual(
            list_paths(payload),
            ["skeleton/Walk_FW/Walk_FW_skeleton.glb"],
        )

    def test_selects_bounded_clips_across_movement_groups(self):
        paths = [
            f"skeleton/Style{i}_{movement}/Style{i}_{movement}_skeleton.glb"
            for movement in ("FW", "BW", "ID")
            for i in range(8)
        ]
        selected = select_paths(paths, per_movement=2)
        self.assertEqual(len(selected), 6)
        self.assertEqual(
            {p.rsplit("_", 2)[-2] for p in selected},
            {"FW", "BW", "ID"},
        )

    def test_rejects_empty_or_unrecognized_listing(self):
        with self.assertRaises(ValueError):
            select_paths(["objects/Walk_FW/Walk_FW.glb"])


if __name__ == "__main__":
    unittest.main()
