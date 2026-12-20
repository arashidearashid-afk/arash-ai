#!/usr/bin/env python3
"""ARASH ANIMATION — render a reusable rigged starter character with a basic action.

Run:
  ARASH_ANIMATION_SPEC='{"action":"walk","durationSeconds":5,"aspectRatio":"16:9","quality":"hd"}' \
    blender --background --python tools/blender/render_prompt_animation.py

Actions: idle, walk, run, climb, dance, talk, swim.
This is a procedural stylized mannequin prototype, not a text-to-3D human generator.
"""
import json
import math
import os
import runpy
import shutil
import subprocess
from mathutils import Vector
import bpy

raw = os.environ.get("ARASH_ANIMATION_SPEC", "{}")
spec = json.loads(raw)
action_name = str(spec.get("action", "idle")).lower()
if action_name not in {"idle", "walk", "run", "jump", "climb", "dance", "talk", "swim", "fight"}:
    raise ValueError("Unsupported action: " + action_name)

duration = max(2, min(30, int(spec.get("durationSeconds", 5))))
ratio = str(spec.get("aspectRatio", "16:9"))
quality = str(spec.get("quality", "hd")).lower()
dimensions = {
    "16:9": (1280, 720), "9:16": (720, 1280),
    "1:1": (900, 900), "4:3": (1200, 900)
}
profiles = {"480p": 480, "hd": 720, "fhd": 1080, "4k": 2160}
if ratio not in dimensions:
    raise ValueError("Unsupported aspectRatio: " + ratio)
if quality not in profiles:
    raise ValueError("Unsupported quality: " + quality)

# Reuse the repository's existing procedural character and editable rig.
script_dir = os.path.dirname(os.path.abspath(__file__))
# Forward the same character appearance to the shared Blender character builder.
os.environ["ARASH_CHARACTER_SPEC"] = json.dumps({
    "name": spec.get("characterName", spec.get("name", "ARASH_CHARACTER")),
    "skinColor": spec.get("skinColor", "#B87952"),
    "hairColor": spec.get("hairColor", "#202535"),
    "outfitColor": spec.get("outfitColor", "#263B59"),
    "eyeColor": spec.get("eyeColor", "#18202C"),
    "accentColor": spec.get("accentColor", "#12A6D8"),
    "hairStyle": spec.get("hairStyle", "short"),
    "expression": spec.get("expression", "neutral")
})
runpy.run_path(os.path.join(script_dir, "create_character.py"))
rig = bpy.data.objects.get("ARASH_CHARACTER_RIG")
if rig is None or rig.type != "ARMATURE":
    raise RuntimeError("Starter character rig was not created")

scene = bpy.context.scene
fps = 24
scene.render.fps = fps
scene.frame_start = 1
scene.frame_end = duration * fps
base_w, base_h = dimensions[ratio]
long_edge = profiles[quality]
scale = long_edge / max(base_w, base_h)
scene.render.resolution_x = max(256, int(base_w * scale))
scene.render.resolution_y = max(256, int(base_h * scale))
scene.render.resolution_percentage = 100
engine_items = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
available_engines = {item.identifier for item in engine_items}
scene.render.engine = next(
    (candidate for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "BLENDER_WORKBENCH", "CYCLES")
     if candidate in available_engines),
    None
)
if scene.render.engine is None:
    raise RuntimeError("No supported Blender render engine is available")
output_video = os.path.abspath("ARASH_ANIMATION_" + action_name + ".mp4")
frames_dir = os.path.abspath("ARASH_ANIMATION_" + action_name + "_frames")
os.makedirs(frames_dir, exist_ok=True)
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = os.path.join(frames_dir, "frame_")

# Replace idle keys with a deterministic action on the starter armature.
rig.animation_data_clear()
# Swimming is a prone action: rotate the complete rig as one unit and lift
# its origin so the body remains above the ground plane and inside the camera.
if action_name == "swim":
    rig.rotation_mode = "XYZ"
    rig.location = (0, 0, 1.05)
    rig.rotation_euler = (0, math.pi / 2, 0)
else:
    rig.rotation_mode = "XYZ"
    rig.location = (0, 0, 0)
    rig.rotation_euler = (0, 0, 0)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="POSE")
for pb in rig.pose.bones:
    pb.rotation_mode = "XYZ"

def key_pose(frame, values):
    for bone_name, rotation in values.items():
        pb = rig.pose.bones.get(bone_name)
        if pb is None:
            continue
        pb.rotation_euler = rotation
        pb.keyframe_insert(data_path="rotation_euler", frame=frame, group=bone_name)

cycle = fps
frames = [1, cycle // 2, cycle, cycle + cycle // 2, cycle * 2]
for pb in rig.pose.bones:
    pb.rotation_euler = (0, 0, 0)
    pb.keyframe_insert(data_path="rotation_euler", frame=1, group=pb.name)

if action_name in {"walk", "run"}:
    amplitude = 0.48 if action_name == "walk" else 0.78
    arm_amp = 0.34 if action_name == "walk" else 0.58
    for frame, phase in zip(frames, [0, math.pi/2, math.pi, 3*math.pi/2, 2*math.pi]):
        key_pose(frame, {
            "thigh.L": (amplitude * math.sin(phase), 0, 0),
            "thigh.R": (-amplitude * math.sin(phase), 0, 0),
            "shin.L": (max(0, -math.sin(phase)) * amplitude, 0, 0),
            "shin.R": (max(0, math.sin(phase)) * amplitude, 0, 0),
            "upper_arm.L": (-arm_amp * math.sin(phase), 0, 0),
            "upper_arm.R": (arm_amp * math.sin(phase), 0, 0),
            "spine": (0, 0, 0.035 * math.sin(phase * 2))
        })
elif action_name == "swim":
    # Procedural freestyle arm strokes and flutter kicks.
    for frame, phase in zip(frames, [0, math.pi/2, math.pi, 3*math.pi/2, 2*math.pi]):
        key_pose(frame, {
            "upper_arm.L": (-1.05 * math.sin(phase), 0, 0.18),
            "upper_arm.R": (1.05 * math.sin(phase), 0, -0.18),
            "forearm.L": (-0.55 * max(0, math.cos(phase)), 0, 0),
            "forearm.R": (-0.55 * max(0, -math.cos(phase)), 0, 0),
            "thigh.L": (0.32 * math.sin(phase * 2), 0, 0),
            "thigh.R": (-0.32 * math.sin(phase * 2), 0, 0),
            "shin.L": (0.22 * math.sin(phase * 2 + 0.5), 0, 0),
            "shin.R": (-0.22 * math.sin(phase * 2 + 0.5), 0, 0),
            "spine": (0, 0.08 * math.sin(phase), 0)
        })
elif action_name == "jump":
    # Repeated crouch, take-off, airborne and landing poses.
    for frame, amount in zip(frames, [0, 1, 0, 1, 0]):
        airborne = math.sin(amount * math.pi / 2)
        key_pose(frame, {
            "thigh.L": (-0.42 * amount, 0, 0),
            "thigh.R": (-0.42 * amount, 0, 0),
            "shin.L": (0.55 * amount, 0, 0),
            "shin.R": (0.55 * amount, 0, 0),
            "upper_arm.L": (-0.8 * amount, 0, 0),
            "upper_arm.R": (-0.8 * amount, 0, 0),
            "spine": (0.12 * amount, 0, 0),
            "root": (0, 0, 0)
        })
elif action_name == "fight":
    # Stylized guard stance with alternating punches and torso turns.
    for frame, phase in zip(frames, [0, math.pi/2, math.pi, 3*math.pi/2, 2*math.pi]):
        punch = math.sin(phase)
        key_pose(frame, {
            "upper_arm.L": (-0.55 + 0.8 * max(0, punch), 0, 0.12),
            "upper_arm.R": (-0.55 + 0.8 * max(0, -punch), 0, -0.12),
            "forearm.L": (-0.65 + 0.55 * max(0, punch), 0, 0),
            "forearm.R": (-0.65 + 0.55 * max(0, -punch), 0, 0),
            "thigh.L": (0.12 * punch, 0, 0),
            "thigh.R": (-0.12 * punch, 0, 0),
            "spine": (0, 0, 0.12 * punch),
            "head": (0, 0, -0.08 * punch)
        })
elif action_name == "climb":
    for frame, amount in zip(frames, [0, 0.5, 1, 0.5, 0]):
        key_pose(frame, {
            "upper_arm.L": (-0.9 + amount * 0.25, 0, 0),
            "upper_arm.R": (-0.9 - amount * 0.25, 0, 0),
            "forearm.L": (-0.65, 0, 0), "forearm.R": (-0.65, 0, 0),
            "thigh.L": (0.65 * amount, 0, 0),
            "thigh.R": (-0.65 * amount, 0, 0),
            "spine": (0.12 * amount, 0, 0)
        })
elif action_name == "dance":
    for frame, phase in zip(frames, [0, math.pi/2, math.pi, 3*math.pi/2, 2*math.pi]):
        key_pose(frame, {
            "upper_arm.L": (0, 0, 1.0 * math.sin(phase)),
            "upper_arm.R": (0, 0, -1.0 * math.sin(phase)),
            "spine": (0, 0, 0.22 * math.sin(phase)),
            "head": (0, 0, 0.12 * math.cos(phase))
        })
elif action_name == "talk":
    for frame, amount in zip(frames, [0, 1, -0.5, 1, 0]):
        key_pose(frame, {
            "head": (0.04 * amount, 0, 0.08 * amount),
            "upper_arm.L": (0.1 * amount, 0, 0.25 * amount),
            "forearm.L": (-0.2 * amount, 0, 0)
        })
else:
    for frame, amount in zip(frames, [0, 1, 0, -1, 0]):
        key_pose(frame, {"spine": (0, 0.035 * amount, 0),
                         "head": (0, 0.02 * amount, 0)})

bpy.ops.object.mode_set(mode="OBJECT")
if rig.animation_data and rig.animation_data.action:
    rig.animation_data.action.name = "ARASH_" + action_name.upper() + "_LOOP"
    action = rig.animation_data.action
    if hasattr(action, "fcurves"):
        for curve in action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = "BEZIER"
                point.handle_left_type = "AUTO"
                point.handle_right_type = "AUTO"

# Keep a visible ground plane and frame the existing mannequin.
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.02))
ground = bpy.context.object
ground.name = "ARASH_ANIMATION_GROUND"
mat = bpy.data.materials.new("ARASH | Midnight blue")
mat.diffuse_color = (0.025, 0.045, 0.09, 1)
ground.data.materials.append(mat)

camera = bpy.data.objects.get("ARASH_PORTRAIT_CAMERA")
if camera:
    scene.camera = camera
else:
    bpy.ops.object.camera_add(location=(3.6, -6.5, 2.7))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0, 0, 1.15)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 4.6
    scene.camera = camera

blend_path = os.path.abspath("ARASH_ANIMATION_" + action_name + ".blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
bpy.ops.render.render(animation=True)
ffmpeg = shutil.which("ffmpeg")
if not ffmpeg:
    raise RuntimeError("FFmpeg executable is required to encode the rendered PNG frames")
subprocess.run([
    ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
    "-framerate", str(fps), "-i", os.path.join(frames_dir, "frame_%04d.png"),
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
    output_video
], check=True)
if not os.path.isfile(output_video) or os.path.getsize(output_video) == 0:
    raise RuntimeError("FFmpeg did not produce the animation MP4")
print("ARASH_ANIMATION_BLEND=" + blend_path)
print("ARASH_ANIMATION_MP4=" + output_video)
print("ARASH_ANIMATION_ACTION=" + action_name)
print("ARASH_ANIMATION_RESOLUTION=%dx%d" % (scene.render.resolution_x, scene.render.resolution_y))
