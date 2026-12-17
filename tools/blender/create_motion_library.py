# ARASH ANIMATION — procedural motion library for the starter character.
# Run after create_character.py:
# blender --background ARASH_CHARACTER_RIG.blend --python tools/blender/create_motion_library.py
#
# Produces reusable actions: ARASH_IDLE_LOOP, ARASH_WALK_LOOP,
# ARASH_RUN_LOOP, ARASH_TALK_LOOP and ARASH_DANCE_LOOP.
# This is a keyframed starter library, not motion capture or production IK.

import bpy
import math
import os

RIG_NAME = "ARASH_CHARACTER_RIG"
rig = bpy.data.objects.get(RIG_NAME)
if rig is None or rig.type != "ARMATURE":
    raise RuntimeError("ARASH_CHARACTER_RIG not found. Run create_character.py first.")

if rig.animation_data is None:
    rig.animation_data_create()

def set_pose(bone_name, frame, x=0.0, y=0.0, z=0.0):
    bone = rig.pose.bones.get(bone_name)
    if bone is None:
        return
    bone.rotation_mode = "XYZ"
    bone.rotation_euler = (x, y, z)
    bone.keyframe_insert(data_path="rotation_euler", frame=frame, group=bone_name)

def build_action(name, frame_values, pose_builder):
    action = bpy.data.actions.new(name)
    rig.animation_data.action = action
    for frame, phase in frame_values:
        pose_builder(frame, phase)
    # Smooth interpolation and loop the motion beyond its keyed range.
    for curve in action.fcurves:
        for key in curve.keyframe_points:
            key.interpolation = "BEZIER"
            key.handle_left_type = "AUTO"
            key.handle_right_type = "AUTO"
        curve.modifiers.new(type="CYCLES")
    action["arash_motion"] = name.replace("ARASH_", "").replace("_LOOP", "").lower()
    action["loop"] = True
    return action

def walk_pose(frame, phase):
    swing = math.sin(phase)
    lift = max(0.0, math.cos(phase))
    set_pose("thigh.L", frame, y=0.34 * swing)
    set_pose("thigh.R", frame, y=-0.34 * swing)
    set_pose("shin.L", frame, y=-0.18 * lift)
    set_pose("shin.R", frame, y=-0.18 * max(0.0, -math.cos(phase)))
    set_pose("upper_arm.L", frame, y=-0.24 * swing)
    set_pose("upper_arm.R", frame, y=0.24 * swing)
    set_pose("spine", frame, y=0.035 * math.sin(phase * 2))
    set_pose("head", frame, y=-0.025 * math.sin(phase * 2))

def run_pose(frame, phase):
    swing = math.sin(phase)
    lift = max(0.0, math.cos(phase))
    set_pose("thigh.L", frame, y=0.62 * swing)
    set_pose("thigh.R", frame, y=-0.62 * swing)
    set_pose("shin.L", frame, y=-0.48 * lift)
    set_pose("shin.R", frame, y=-0.48 * max(0.0, -math.cos(phase)))
    set_pose("upper_arm.L", frame, y=-0.52 * swing)
    set_pose("upper_arm.R", frame, y=0.52 * swing)
    set_pose("spine", frame, y=0.10)
    set_pose("head", frame, y=-0.04)

def talk_pose(frame, phase):
    beat = math.sin(phase)
    set_pose("head", frame, x=0.035 * beat, y=0.025 * math.sin(phase * 0.5))
    set_pose("spine", frame, x=0.015 * beat)
    set_pose("upper_arm.L", frame, y=0.10 + 0.12 * max(0.0, beat))
    set_pose("forearm.L", frame, y=-0.18 * max(0.0, beat))
    set_pose("upper_arm.R", frame, y=-0.05 + 0.06 * beat)

def dance_pose(frame, phase):
    beat = math.sin(phase)
    beat2 = math.sin(phase * 2)
    set_pose("spine", frame, x=0.12 * beat, y=0.12 * beat2)
    set_pose("head", frame, x=-0.08 * beat2, y=-0.05 * beat)
    set_pose("upper_arm.L", frame, y=0.75 + 0.22 * beat)
    set_pose("forearm.L", frame, y=-0.45 + 0.25 * beat2)
    set_pose("upper_arm.R", frame, y=-0.75 - 0.22 * beat)
    set_pose("forearm.R", frame, y=0.45 - 0.25 * beat2)
    set_pose("thigh.L", frame, y=0.28 * beat)
    set_pose("thigh.R", frame, y=-0.28 * beat)
    set_pose("shin.L", frame, y=-0.12 * max(0.0, beat))
    set_pose("shin.R", frame, y=-0.12 * max(0.0, -beat))

def phases(frame_count):
    return [(frame, (frame - 1) / (frame_count - 1) * 2 * math.pi)
            for frame in range(1, frame_count + 1, 6)] + [(frame_count, 2 * math.pi)]

# Keep the idle action already authored by create_character.py.
idle = bpy.data.actions.get("ARASH_IDLE_LOOP")
walk = build_action("ARASH_WALK_LOOP", phases(25), walk_pose)
run = build_action("ARASH_RUN_LOOP", phases(19), run_pose)
talk = build_action("ARASH_TALK_LOOP", phases(49), talk_pose)
dance = build_action("ARASH_DANCE_LOOP", phases(49), dance_pose)

# Put every action on its own NLA track. The glTF exporter can then emit
# each track as a separately selectable animation clip.
animation_data = rig.animation_data
animation_data.action = None
for old_track in list(animation_data.nla_tracks):
    animation_data.nla_tracks.remove(old_track)

motion_actions = [
    idle,
    bpy.data.actions.get("ARASH_WALK_LOOP"),
    bpy.data.actions.get("ARASH_RUN_LOOP"),
    bpy.data.actions.get("ARASH_TALK_LOOP"),
    bpy.data.actions.get("ARASH_DANCE_LOOP"),
]
for action in motion_actions:
    if action is None:
        raise RuntimeError("Missing expected ARASH animation action.")
    track = animation_data.nla_tracks.new()
    track.name = action.name
    strip = track.strips.new(action.name, 1, action)
    strip.name = action.name
    strip.blend_type = "REPLACE"
    strip.extrapolation = "NOTHING"
    track.mute = False

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 49
scene.render.fps = 24
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH motion library created and arranged as five separate NLA tracks.")
