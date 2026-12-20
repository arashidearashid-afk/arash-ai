#!/usr/bin/env python3
"""Fail-fast validation for the generated ARASH Blender character asset."""
import bpy

rig = bpy.data.objects.get("ARASH_CHARACTER_RIG")
if rig is None or rig.type != "ARMATURE":
    raise RuntimeError("Missing ARASH_CHARACTER_RIG armature")

required_bones = {
    "root", "spine", "neck", "head",
    "upper_arm.L", "forearm.L", "hand.L",
    "upper_arm.R", "forearm.R", "hand.R",
    "thigh.L", "shin.L", "foot.L",
    "thigh.R", "shin.R", "foot.R",
}
actual_bones = {bone.name for bone in rig.data.bones}
missing_bones = required_bones - actual_bones
if missing_bones:
    raise RuntimeError("Missing rig bones: " + ", ".join(sorted(missing_bones)))

required_parts = {
    "Torso", "Head", "EyeWhite_L", "EyeWhite_R",
    "Hair_Cap", "Hair_Fringe", "Mouth",
    "UpperArm_L", "UpperArm_R", "Forearm_L", "Forearm_R",
    "Palm_L", "Palm_R", "Thigh_L", "Thigh_R",
    "Shin_L", "Shin_R", "Foot_L", "Foot_R",
    "Outfit_Jacket_Front", "Outfit_Collar",
}
actual_parts = set(bpy.data.objects.keys())
missing_parts = required_parts - actual_parts
if missing_parts:
    raise RuntimeError("Missing character parts: " + ", ".join(sorted(missing_parts)))

for key in ("arash_character_name", "arash_expression", "arash_hair_style"):
    if not rig.get(key):
        raise RuntimeError("Missing character metadata: " + key)

if not rig.animation_data or (not rig.animation_data.action and not rig.animation_data.nla_tracks):
    raise RuntimeError("Character has no animation action or NLA tracks")

print("ARASH_CHARACTER_VALIDATION=passed")
print("ARASH_BONES=" + str(len(actual_bones)))
print("ARASH_MESH_PARTS=" + str(len(required_parts)))
print("ARASH_NAME=" + str(rig.get("arash_character_name")))
print("ARASH_EXPRESSION=" + str(rig.get("arash_expression")))
print("ARASH_HAIR_STYLE=" + str(rig.get("arash_hair_style")))
