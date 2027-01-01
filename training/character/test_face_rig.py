import unittest
from build_face_rig import build_spec, validate

class FaceRigTests(unittest.TestCase):
    def test_spec_validates(self):
        report=validate(build_spec())
        self.assertEqual(report["status"],"passed")
        self.assertEqual(report["viseme_channel_count"],15)
    def test_eye_and_jaw_controls_exist(self):
        spec=build_spec()
        names={c["name"] for c in spec["controls"]}
        self.assertTrue({"jaw_open","eye_look_x","eye_look_y","blink_L","blink_R"} <= names)
    def test_missing_bone_is_rejected(self):
        spec=build_spec()
        spec["controls"][0]["drives"]=["missing_bone"]
        with self.assertRaises(AssertionError): validate(spec)
    def test_invalid_range_is_rejected(self):
        spec=build_spec()
        spec["controls"][0]["min"]=2
        with self.assertRaises(AssertionError): validate(spec)

if __name__=="__main__": unittest.main()
