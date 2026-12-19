#!/usr/bin/env python3
"""ARASH MOVIE — render a multi-scene procedural 3D animatic to MP4.

This is an executable storyboard renderer, not a photorealistic text-to-video model.
It builds simple reusable mannequin characters, location cues, basic action blocking,
camera framing and a single H.264 timeline from an ARASH MOVIE project JSON.

Run:
  ARASH_MOVIE_SPEC='{"story":"مردی در جنگل راه می‌رود. سپس به شهر می‌رسد.","durationSeconds":10,"quality":"480p","aspectRatio":"16:9"}' \
    blender --background --python tools/blender/render_movie_project.py
"""
import json
import math
import os
import re
import shutil
import subprocess
import bpy
from mathutils import Vector

raw = os.environ.get("ARASH_MOVIE_SPEC", "{}")
spec = json.loads(raw)
story = str(spec.get("story") or spec.get("prompt") or "").strip()
if not story:
    raise ValueError("ARASH_MOVIE_SPEC.story is required")

def split_story(text):
    text = re.sub(r"\s*(?:سپس|بعد از آن|بعدش|و بعد)\s*", ". ", text)
    return [p.strip(" ،,:؛") for p in re.split(r"[.!؟?؛;\n]+", text) if p.strip(" ،,:؛")]

beats = split_story(story)[:12]
if not beats:
    raise ValueError("No scenes found in story")
duration = max(len(beats) * 2, min(120, int(spec.get("durationSeconds", len(beats) * 5))))
fps = int(spec.get("fps", 24))
if fps not in (24, 25, 30):
    raise ValueError("fps must be 24, 25 or 30")
ratio = str(spec.get("aspectRatio", "16:9"))
sizes = {"16:9": (16, 9), "9:16": (9, 16), "1:1": (1, 1), "4:3": (4, 3)}
if ratio not in sizes:
    raise ValueError("Unsupported aspectRatio")
quality = str(spec.get("quality", "480p")).lower()
long_edge = {"480p": 480, "hd": 720, "fhd": 1080, "4k": 2160}.get(quality)
if not long_edge:
    raise ValueError("Unsupported quality")
wratio, hratio = sizes[ratio]
if wratio >= hratio:
    width, height = long_edge, int(long_edge * hratio / wratio)
else:
    height, width = long_edge, int(long_edge * wratio / hratio)

# Clean scene and configure render.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = duration * fps
scene.render.fps = fps
scene.render.resolution_x = width
scene.render.resolution_y = height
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
output_video = os.path.abspath("ARASH_MOVIE_preview.mp4")
frames_dir = os.path.abspath("ARASH_MOVIE_preview_frames")
os.makedirs(frames_dir, exist_ok=True)
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = os.path.join(frames_dir, "frame_")
scene.render.image_settings.color_mode = "RGB"
scene.world.color = (0.025, 0.035, 0.07)

def material(name, color, metallic=0.0, roughness=0.55):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

MAT_FLOOR = material("ARASH | stage", (0.025, 0.045, 0.085))
MAT_SKIN = material("ARASH | character", (0.72, 0.43, 0.27))
MAT_CLOTH = material("ARASH | costume", (0.035, 0.28, 0.52), 0.15)
MAT_ACCENT = material("ARASH | neon detail", (0.02, 0.62, 0.95), 0.35)
MAT_WATER = material("ARASH | flood water", (0.015, 0.18, 0.42), 0.25)
MAT_GREEN = material("ARASH | forest", (0.035, 0.22, 0.10))
MAT_BUILDING = material("ARASH | city", (0.12, 0.17, 0.25), 0.2)
MAT_SAND = material("ARASH | mountain", (0.24, 0.20, 0.15))

def key_visibility(obj, start, end):
    for frame, hidden in ((1, True), (max(1, start - 1), True), (start, False),
                          (end, False), (min(scene.frame_end, end + 1), True)):
        obj.hide_render = hidden
        obj.keyframe_insert(data_path="hide_render", frame=frame)
    if obj.animation_data and obj.animation_data.action:
        action_data = obj.animation_data.action
        if hasattr(action_data, "fcurves"):
            for curve in action_data.fcurves:
                for point in curve.keyframe_points:
                    point.interpolation = "CONSTANT"

def mesh_object(name, location, scale, mat, start, end, kind="cube"):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=location)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=scale[0], radius2=0, depth=scale[2]*2, location=location)
    elif kind == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=scale[0], depth=scale[2]*2, location=location)
    else:
        bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    key_visibility(obj, start, end)
    return obj

def actor(scene_index, actor_index, start, end, action):
    root = bpy.data.objects.new("ARASH_ACTOR_ROOT_%d_%d" % (scene_index, actor_index), None)
    bpy.context.collection.objects.link(root)
    root.location = (-1.0, 0, 0)
    # Build a readable stylized human from connected primitive body parts.
    parts = [
        mesh_object("Body", (0,0,1.15), (0.62,0.34,0.82), MAT_CLOTH, start, end, "sphere"),
        mesh_object("Head", (0,0,1.82), (0.42,0.38,0.48), MAT_SKIN, start, end, "sphere"),
        mesh_object("Arm_L", (0.43,0,1.22), (0.18,0.18,0.78), MAT_CLOTH, start, end, "cylinder"),
        mesh_object("Arm_R", (-0.43,0,1.22), (0.18,0.18,0.78), MAT_CLOTH, start, end, "cylinder"),
        mesh_object("Leg_L", (0.18,0,0.43), (0.22,0.24,0.78), MAT_CLOTH, start, end, "cylinder"),
        mesh_object("Leg_R", (-0.18,0,0.43), (0.22,0.24,0.78), MAT_CLOTH, start, end, "cylinder"),
    ]
    for part in parts:
        # Keep each piece grouped to the animated root while preserving its local placement.
        world = part.matrix_world.copy()
        part.parent = root
        part.matrix_world = world
    key_visibility(root, start, end)
    root.keyframe_insert(data_path="location", frame=start)
    root.location.x = -1.0
    root.keyframe_insert(data_path="location", frame=start)
    root.location.x = 1.0 if action in ("walk", "run", "travel", "arrival", "rescue") else 0.15
    root.keyframe_insert(data_path="location", frame=end)
    if action == "fight":
        root.rotation_euler.z = -0.22
        root.keyframe_insert(data_path="rotation_euler", frame=start)
        root.rotation_euler.z = 0.22
        root.keyframe_insert(data_path="rotation_euler", frame=end)
    return root

def location_cues(location, start, end, index):
    # Shared ground is visible throughout; location-specific props are timed to each beat.
    if location == "water" or any(x in location for x in ("سیل", "آب", "دریا", "رودخانه")):
        for i in range(5):
            mesh_object("Water_%d_%d" % (index,i), (-2+i, 1.0, 0.10), (0.95,0.55,0.12), MAT_WATER, start, end)
    elif location == "forest" or any(x in location for x in ("جنگل", "درخت")):
        for i in range(5):
            x = -2 + i
            mesh_object("TreeTrunk_%d_%d" % (index,i), (x,1.0,0.8), (0.18,0.18,1.6), MAT_SAND, start, end, "cylinder")
            mesh_object("TreeTop_%d_%d" % (index,i), (x,1.0,1.9), (0.72,0.72,1.25), MAT_GREEN, start, end, "cone")
    elif location == "mountain" or any(x in location for x in ("کوه", "کوهستان")):
        for i in range(3):
            mesh_object("Mountain_%d_%d" % (index,i), (-1.5+i*1.5,1.4,1.0), (1.7,1.2,2.0), MAT_SAND, start, end, "cone")
    elif location == "airport-or-flight" or any(x in location for x in ("هواپیما", "فرودگاه", "آمریکا")):
        mesh_object("AircraftBody_%d" % index, (1.1,1.0,1.9), (2.5,0.48,0.48), MAT_ACCENT, start, end, "cylinder")
        mesh_object("AircraftWing_%d" % index, (1.1,1.0,1.8), (0.85,2.0,0.10), MAT_CLOTH, start, end)
    elif location == "city" or any(x in location for x in ("شهر", "خیابان", "ساختمان")):
        for i in range(4):
            mesh_object("Building_%d_%d" % (index,i), (-2+i*1.3,1.5,1.0), (0.85,0.8,2.0+(i%2)*1.2), MAT_BUILDING, start, end)

# Stage floor.
bpy.ops.mesh.primitive_plane_add(size=30, location=(0,0,-0.06))
floor = bpy.context.object
floor.name = "ARASH_MOVIE_STAGE"
floor.data.materials.append(MAT_FLOOR)

# Camera and studio lighting.
bpy.ops.object.camera_add(location=(4.8,-9.5,4.0))
camera = bpy.context.object
camera.name = "ARASH_MOVIE_CAMERA"
camera.rotation_euler = (Vector((0,0,1.1)) - camera.location).to_track_quat("-Z","Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = 7.0 if wratio >= hratio else 8.5
scene.camera = camera
bpy.ops.object.light_add(type="AREA", location=(1,-5,7))
key = bpy.context.object
key.data.energy = 1500
key.data.shape = "DISK"
key.data.size = 5
bpy.ops.object.light_add(type="AREA", location=(-4,2,4))
fill = bpy.context.object
fill.data.energy = 900
fill.data.color = (0.12,0.45,1.0)
fill.data.size = 4

seconds_per_scene = duration / len(beats)
manifest = []
for index, beat in enumerate(beats):
    start = int(index * seconds_per_scene * fps) + 1
    end = int((index + 1) * seconds_per_scene * fps)
    lower = beat.lower()
    action = "fight" if any(w in lower for w in ("جنگ", "مبارزه", "می‌جنگد", "fight")) else "rescue" if any(w in lower for w in ("نجات", "سیل", "rescue", "flood")) else "travel" if any(w in lower for w in ("هواپیما", "پرواز", "سفر", "travel")) else "walk" if any(w in lower for w in ("قدم", "راه می‌رود", "می‌دود", "walk", "run")) else "idle"
    location = "water" if any(w in lower for w in ("سیل", "آب", "دریا", "رودخانه")) else "forest" if any(w in lower for w in ("جنگل", "درخت")) else "mountain" if any(w in lower for w in ("کوه", "کوهستان")) else "airport-or-flight" if any(w in lower for w in ("هواپیما", "فرودگاه", "آمریکا")) else "city" if any(w in lower for w in ("شهر", "خیابان", "ساختمان")) else "unspecified"
    actor(index+1, 1, start, end, action)
    location_cues(location, start, end, index+1)
    manifest.append({"scene": index+1, "startFrame": start, "endFrame": end, "action": action, "location": location, "description": beat})

scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_MOVIE_preview.blend"))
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
    raise RuntimeError("FFmpeg did not produce the movie MP4")
print("ARASH_MOVIE_MP4=" + output_video)
print("ARASH_MOVIE_BLEND=" + os.path.abspath("ARASH_MOVIE_preview.blend"))
print("ARASH_MOVIE_SCENES=" + json.dumps(manifest, ensure_ascii=False))
print("ARASH_MOVIE_RESOLUTION=%dx%d" % (width, height))
