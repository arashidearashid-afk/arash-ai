# ARASH ANIMATION — render a real 5-second 3D motion preview to MP4.
# Run after create_character.py and create_motion_library.py.
# Output is a procedural starter character animation, not a finished AI-generated cartoon.
import bpy
import math
import os
from mathutils import Vector

RIG_NAME = "ARASH_CHARACTER_RIG"
rig = bpy.data.objects.get(RIG_NAME)
if rig is None or rig.type != "ARMATURE":
    raise RuntimeError("ARASH_CHARACTER_RIG not found; build the character first.")

walk = bpy.data.actions.get("ARASH_WALK_LOOP")
if walk is None:
    raise RuntimeError("ARASH_WALK_LOOP missing; create the motion library first.")

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "SceneEEVEE") else "BLENDER_EEVEE"
# GitHub-hosted runners are CPU-limited. Keep the preview genuinely animated,
# but use a preview render profile that finishes within the Actions time budget.
scene.render.resolution_x = 720
scene.render.resolution_y = 1280
scene.render.resolution_percentage = 60
scene.render.fps = 12
scene.frame_start = 1
scene.frame_end = 60
if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
    scene.eevee.taa_render_samples = 8
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
scene.render.ffmpeg.ffmpeg_preset = "GOOD"
scene.render.filepath = os.path.abspath("ARASH_ANIMATION_PREVIEW.mp4")

# Use the actual walk action and its cyclic F-curve modifiers for five seconds.
rig.animation_data_create()
rig.animation_data.action = walk
for track in rig.animation_data.nla_tracks:
    track.mute = True

# Add a simple studio floor and backdrop to ground the character.
floor_mat = bpy.data.materials.get("ARASH_PREVIEW_FLOOR")
if floor_mat is None:
    floor_mat = bpy.data.materials.new("ARASH_PREVIEW_FLOOR")
floor_mat.diffuse_color = (0.025, 0.035, 0.07, 1)
floor_mat.use_nodes = True
floor_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.025, 0.035, 0.07, 1)
floor_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.72

floor = bpy.data.objects.get("ARASH_PREVIEW_GROUND")
if floor is None:
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.035))
    floor = bpy.context.object
    floor.name = "ARASH_PREVIEW_GROUND"
    floor.data.materials.append(floor_mat)

world = scene.world
if world is None:
    world = bpy.data.worlds.new("ARASH_PREVIEW_WORLD")
    scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.008, 0.012, 0.035, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35

# Ensure a camera and useful portrait framing exist.
camera = scene.camera
if camera is None:
    bpy.ops.object.camera_add(location=(3.6, -6.5, 2.7))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0, 0, 1.15)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 3.1
    scene.camera = camera

# Keep render reproducible and CPU-friendly on GitHub Actions.
# 60 frames at 12 fps still produce a real five-second MP4, with substantially
# fewer pixels and temporal samples than the previous 120-frame render.
scene.render.image_settings.file_format = "FFMPEG"
scene.render.filepath = os.path.abspath("ARASH_ANIMATION_PREVIEW.mp4")
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"
bpy.ops.render.render(animation=True)

output = scene.render.filepath
if not os.path.isfile(output) or os.path.getsize(output) < 5000:
    raise RuntimeError("Blender did not produce a valid MP4 preview.")
print("ARASH_ANIMATION_MP4=" + output)
print("ARASH_ANIMATION_BYTES=" + str(os.path.getsize(output)))
