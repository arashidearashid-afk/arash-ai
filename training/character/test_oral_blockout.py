import tempfile, unittest
from pathlib import Path
from build_oral_blockout import build_glb
from validate_oral_glb import validate

class OralBlockoutTests(unittest.TestCase):
    def test_exports_separable_oral_anatomy_glb(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"mouth.glb"
            report=build_glb(p)
            self.assertTrue(p.exists())
            self.assertGreater(report["mesh_count"],20)
            result=validate(p)
            self.assertEqual(result["status"],"passed")
            self.assertEqual(result["separate_upper_teeth"],8)
            self.assertEqual(result["separate_lower_teeth"],8)
    def test_required_components_present(self):
        from build_oral_blockout import create_parts
        names={p["name"] for p in create_parts()}
        for name in ("upper_lip","lower_lip","tongue","upper_gum","lower_gum","jaw_chin","oral_cavity"):
            self.assertIn(name,names)
if __name__=="__main__": unittest.main()
