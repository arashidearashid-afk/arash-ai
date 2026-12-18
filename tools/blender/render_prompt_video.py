# ARASH FREE PROMPT VIDEO RENDERER
# Creates a real, prompt-personalized kinetic-typography MP4 using Blender only.
# This is a free CPU template renderer, not an AI text-to-video diffusion model.
import bpy
import math
import os
import shutil
import subprocess
import textwrap

prompt = os.environ.get("ARASH_PROMPT", "A new story begins").strip()[:240]
duration = max(5, min(15, int(os.environ.get("ARASH_DURATION", "8"))))
ratio = os.environ.get("ARASH_RATIO", "16:9")
style = os.environ.get("ARASH_STYLE", "cinematic")
if not prompt:
    raise RuntimeError("ARASH_PROMPT is required")

if ratio == "9:16":
    width, height = 360, 640
elif ratio == "1:1":
    width, height = 480, 480
else:
    width, height = 640, 360

# Start from a clean scene: no external assets, APIs, or paid models.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.materials, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
    pass

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = width
scene.render.resolution_y = height
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = duration * scene.render.fps
# Blender 5 removed FFMPEG from ImageSettings.file_format. Render a PNG
# sequence, then let the installed FFmpeg executable encode the MP4.
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
frames_dir = os.path.abspath("arash-prompt-video-frames")
os.makedirs(frames_dir, exist_ok=True)
for filename in os.listdir(frames_dir):
    if filename.endswith(".png"):
        os.remove(os.path.join(frames_dir, filename))
scene.render.filepath = os.path.join(frames_dir, "frame_")
scene.world.color = (0.008, 0.004, 0.035)

# Emission materials keep rendering fast and deterministic on free CPU runners.
def emission(name, color, strength=1.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    shader = nodes.new("ShaderNodeEmission")
    shader.inputs["Color"].default_value = (*color, 1)
    shader.inputs["Strength"].default_value = strength
    mat.node_tree.links.new(shader.outputs[0], out.inputs["Surface"])
    return mat

bg = emission("Deep violet background", (0.012, 0.006, 0.055))
cyan = emission("ARASH cyan", (0.05, 0.72, 1.0), 1.8)
violet = emission("ARASH violet", (0.48, 0.12, 1.0), 1.4)
white = emission("ARASH white", (0.9, 0.88, 1.0), 1.2)

bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -1))
plane = bpy.context.object
plane.name = "ARASH background"
plane.data.materials.append(bg)

def add_text(name, body, size, material, y):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.size = size
    curve.extrude = 0.003
    obj = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(obj)
    obj.location = (0, y, 0)
    obj.data.materials.append(material)
    return obj

# Keep title readable by splitting user prompt into a few short lines.
max_chars = 25 if ratio == "9:16" else 38
lines = textwrap.wrap(prompt, width=max_chars)[:4] or ["A new story begins"]
title_body = "\n".join(lines)
title_size = 0.62 if ratio == "9:16" else 0.48
title = add_text("Prompt title", title_body, title_size, white, 0.15)
title.location.x = -0.12
title.scale = (0.92, 0.92, 0.92)
title.keyframe_insert(data_path="location", frame=1)
title.location.x = 0
title.scale = (1, 1, 1)
title.keyframe_insert(data_path="location", frame=18)
title.keyframe_insert(data_path="scale", frame=18)
title.location.x = 0.08
title.keyframe_insert(data_path="location", frame=scene.frame_end)

subtitle = add_text("Brand subtitle", "ARASH AI  •  FREE BLENDER RENDER", 0.19, cyan, -1.35 if ratio != "9:16" else -2.0)
subtitle.scale = (0.85, 0.85, 0.85)
subtitle.keyframe_insert(data_path="scale", frame=1)
subtitle.scale = (1, 1, 1)
subtitle.keyframe_insert(data_path="scale", frame=24)

# Animated accent lines add motion without requiring external footage.
for index, y in enumerate((2.1, -2.25)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, y, 0.1))
    bar = bpy.context.object
    bar.name = "Accent line " + str(index + 1)
    bar.dimensions = (4.8 if ratio == "16:9" else 2.3, 0.025, 0.025)
    bar.data.materials.append(cyan if index == 0 else violet)
    bar.keyframe_insert(data_path="location", frame=1)
    bar.location.x = 0.25
    bar.keyframe_insert(data_path="location", frame=scene.frame_end)

# Orthographic camera facing the flat graphic scene.
bpy.ops.object.camera_add(location=(0, 0, 20))
camera = bpy.context.object
camera.name = "ARASH render camera"
camera.data.type = "ORTHO"
camera.data.ortho_scale = 10.8 if ratio == "16:9" else (7.5 if ratio == "9:16" else 8.5)
scene.camera = camera

scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "Standard"
scene.render.film_transparent = False
scene.frame_set(1)
bpy.ops.render.render(animation=True)

output = os.path.abspath("arash-prompt-video.mp4")
ffmpeg = shutil.which("ffmpeg")
if not ffmpeg:
    raise RuntimeError("FFmpeg executable is required to encode the rendered PNG frames")
subprocess.run([
    ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
    "-framerate", str(scene.render.fps),
    "-i", os.path.join(frames_dir, "frame_%04d.png"),
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
    "-movflags", "+faststart", output
], check=True)

if not os.path.isfile(output) or os.path.getsize(output) < 5000:
    raise RuntimeError("MP4 render did not produce a valid video")
print("ARASH_PROMPT_VIDEO=" + output)
print("ARASH_PROMPT_VIDEO_BYTES=" + str(os.path.getsize(output)))
