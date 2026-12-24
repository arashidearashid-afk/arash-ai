# ARASH ANIMATION ENGINE — facial and finger control rig upgrade.
# Adds animator controls to the existing Blender armature and binds facial/finger
# detail objects to the corresponding controls while preserving their world pose.
# This is a practical rigging milestone, not a weighted-skin or studio-quality claim.

import bpy
import os

RIG_NAME = "ARASH_CHARACTER_RIG"
rig = bpy.data.objects.get(RIG_NAME)
if rig is None or rig.type != "ARMATURE":
    raise RuntimeError("ARASH_CHARACTER_RIG is required")

# Build reusable control bones. Deform is disabled intentionally: these are
# animator controls for rigid facial/finger details, not a substitute for skinning.
face_bones = {
    "face_jaw": ((0.0, 0.0, 1.91), (0.0, 0.0, 2.00), "head"),
    "face_eye.L": ((0.092, -0.02, 2.075), (0.092, -0.02, 2.145), "head"),
    "face_eye.R": ((-0.092, -0.02, 2.075), (-0.092, -0.02, 2.145), "head"),
    "face_brow.L": ((0.092, 0.0, 2.17), (0.092, 0.0, 2.22), "head"),
    "face_brow.R": ((-0.092, 0.0, 2.17), (-0.092, 0.0, 2.22), "head"),
    "face_cheek.L": ((0.15, 0.0, 1.985), (0.15, 0.0, 2.025), "head"),
    "face_cheek.R": ((-0.15, 0.0, 1.985), (-0.15, 0.0, 2.025), "head"),
    "face_mouth": ((0.0, 0.0, 1.93), (0.0, 0.0, 1.98), "face_jaw"),
}

finger_names = ("thumb", "index", "middle", "ring", "pinky")
finger_bones = {}
for side, sign in (("L", 1.0), ("R", -1.0)):
    hand_parent = "hand." + side
    for index, finger in enumerate(finger_names):
        x = sign * (0.87 + (index - 2) * 0.022)
        z_tip = 1.225 - (0.012 if index in (0, 4) else 0.0)
        name = "finger_" + finger + "." + side
        finger_bones[name] = ((x, -0.02, 1.28), (x, -0.035, z_tip), hand_parent)

all_bones = {}
all_bones.update(face_bones)
all_bones.update(finger_bones)

bpy.context.view_layer.objects.active = rig
if rig.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.mode_set(mode="EDIT")
for name, (head, tail, parent_name) in all_bones.items():
    bone = rig.data.edit_bones.get(name) or rig.data.edit_bones.new(name)
    bone.head = head
    bone.tail = tail
    bone.use_connect = False
    bone.use_deform = False
    parent = rig.data.edit_bones.get(parent_name)
    if parent is None:
        raise RuntimeError("Missing parent bone " + parent_name + " for " + name)
    bone.parent = parent
bpy.ops.object.mode_set(mode="OBJECT")

# Preserve the exact world-space placement when assigning bone parenting.
def bind_to_bone(obj, bone_name):
    if obj is None or obj.type not in {"MESH", "CURVE"}:
        return
    world = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones[bone_name].matrix).inverted()
    obj.matrix_world = world

# Bind each eye assembly to its own eye control.
for obj in list(bpy.data.objects):
    name = obj.name.upper()
    if name.startswith(("ARASH_EYE_WHITE", "ARASH_IRIS", "ARASH_PUPIL", "ARASH_EYE_GLINT")):
        x = obj.matrix_world.translation.x
        bind_to_bone(obj, "face_eye.L" if x >= 0 else "face_eye.R")
    elif name.startswith("ARASH_LOWER_LIP"):
        bind_to_bone(obj, "face_mouth")
    elif name.startswith("ARASH_FINGER_L_"):
        suffix = name.rsplit("_", 1)[-1]
        idx = int(suffix.split(".")[0])
        bind_to_bone(obj, "finger_" + finger_names[idx] + ".L")
    elif name.startswith("ARASH_FINGER_R_"):
        suffix = name.rsplit("_", 1)[-1]
        idx = int(suffix.split(".")[0])
        bind_to_bone(obj, "finger_" + finger_names[idx] + ".R")

# Mark controls for downstream UI/animation scripts.
for name in all_bones:
    pb = rig.pose.bones[name]
    pb.rotation_mode = "XYZ"
    pb["arash_control"] = "facial" if name.startswith("face_") else "finger"
    pb["arash_rig_version"] = "0.3.0"

rig["arash_rig_version"] = "0.3.0"
rig["arash_rig_features"] = "facial_controls,finger_controls,eye_object_binding"
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH_FACE_CONTROLS=" + str(len(face_bones)))
print("ARASH_FINGER_CONTROLS=" + str(len(finger_bones)))
print("ARASH_RIG_UPGRADE=0.3.0")
