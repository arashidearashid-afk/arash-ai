import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from train_rig_mapping import role_for, vectorize, build_examples, BoneRoleNet
import torch

class RigMappingTests(unittest.TestCase):
    def test_common_bone_roles(self):
        self.assertEqual(role_for("mixamorig:Hips"),"root")
        self.assertEqual(role_for("LeftForeArm"),"forearm")
        self.assertEqual(role_for("RightFoot"),"foot")
        self.assertEqual(role_for("Head"),"head")
    def test_name_vector_and_model(self):
        self.assertEqual(vectorize("upper_arm.L").shape,(512,))
        model=BoneRoleNet(6)
        self.assertEqual(tuple(model(torch.zeros(3,512)).shape),(3,6))
    def test_examples_require_named_rig(self):
        examples=build_examples(["Hips","Spine","Neck","Head","LeftArm","LeftForeArm","LeftHand","LeftUpLeg","LeftLeg","LeftFoot"])
        self.assertGreaterEqual(len(examples),20)

if __name__=="__main__": unittest.main()
