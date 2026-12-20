# ARASH ANIMATION — add basic hand and foot IK targets to the starter rig.
# Run after create_character.py:
# blender --background ARASH_CHARACTER_RIG.blend --python tools/blender/setup_ik_controls.py
#
# Creates four animator control bones and 4 two-bone IK constraints.
# This is a basic IK foundation; pole-vector controls and polished animator
# widgets are future upgrades.

import bpy
import os

RIG_NAME = "ARASH_CHARACTER_RIG"
rig = bpy.data.objects.get(RIG_NAME)
if rig is None or rig.type != "ARMATURE":
    raise RuntimeError("ARASH_CHARACTER_RIG not found. Run create_character.py first.")

control_bones = {
    "hand_ik.L": ((0.94, 0.0, 1.55), (0.94, 0.0, 1.72)),
    "hand_ik.R": ((-0.94, 0.0, 1.55), (-0.94, 0.0, 1.72)),
    "foot_ik.L": ((0.18, -0.11, 0.08), (0.18, -0.28, 0.08)),
    "foot_ik.R": ((-0.18, -0.11, 0.08), (-0.18, -0.28, 0.08)),
}

bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
for name, (head, tail) in control_bones.items():
    existing = rig.data.edit_bones.get(name)
    if existing:
        bone = existing
        bone.head, bone.tail = head, tail
    else:
        bone = rig.data.edit_bones.new(name)
        bone.head, bone.tail = head, tail
    bone.use_deform = False
    bone.use_connect = False
bpy.ops.object.mode_set(mode="POSE")

def add_ik(chain_bone, target_bone, chain_count):
    pose_bone = rig.pose.bones.get(chain_bone)
    if pose_bone is None:
        raise RuntimeError("Missing chain bone: " + chain_bone)
    # Replace only this tool's previous constraint, making the script repeatable.
    for old in list(pose_bone.constraints):
        if old.name.startswith("ARASH_IK_"):
            pose_bone.constraints.remove(old)
    constraint = pose_bone.constraints.new(type="IK")
    constraint.name = "ARASH_IK_" + chain_bone
    constraint.target = rig
    constraint.subtarget = target_bone
    constraint.chain_count = chain_count
    constraint.use_stretch = False
    constraint.iterations = 64
    return constraint

add_ik("forearm.L", "hand_ik.L", 2)
add_ik("forearm.R", "hand_ik.R", 2)
add_ik("shin.L", "foot_ik.L", 2)
add_ik("shin.R", "foot_ik.R", 2)

# Keep the new controls visually distinguishable in the armature viewport.
for name in control_bones:
    pb = rig.pose.bones[name]
    pb.rotation_mode = "XYZ"
    pb["arash_control"] = "IK target"

bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH basic IK targets created for both hands and both feet.")
