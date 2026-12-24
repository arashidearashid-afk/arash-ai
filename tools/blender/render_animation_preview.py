# ARASH ANIMATION — render a real five-second 3D preview.
# Render PNG frames with Blender, then encode a standards-compliant MP4 with system FFmpeg.
# Run after create_character.py and create_motion_library.py.
# This is a procedural starter-character animation, not a finished AI-generated cartoon.
import bpy
import glob
import os
import shutil
import subprocess
import tempfile
from mathutils import Vector

RIG_NAME = "ARASH_CHARACTER_RIG"
rig = bpy.data.objects.get(RIG_NAME)
if rig is None or rig.type != "ARMATURE":
    raise RuntimeError("ARASH_CHARACTER_RIG not found; build the character first.")

walk = bpy.data.actions.get("ARASH_WALK_LOOP")
if walk is None:
    raise RuntimeError("ARASH_WALK_LOOP missing; create the motion library first.")

scene = bpy.context.scene
# Blender 4.2 uses EEVEE_NEXT. Keep the CPU-friendly preview profile.
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 720
scene.render.resolution_y = 1280
scene.render.resolution_percentage = 60
scene.render.fps = 12
scene.frame_start = 1
scene.frame_end = 60
if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
    scene.eevee.taa_render_samples = 8

# Assign the walk action directly so the preview always uses the intended motion.
rig.animation_data_create()
rig.animation_data.action = walk
for track in rig.animation_data.nla_tracks:
    track.mute = True

# Studio floor and world.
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

camera = scene.camera
if camera is None:
    bpy.ops.object.camera_add(location=(3.6, -6.5, 2.7))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0, 0, 1.15)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 3.1
    scene.camera = camera

scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.use_file_extension = True

output = os.path.abspath("ARASH_ANIMATION_PREVIEW.mp4")
frames_dir = tempfile.mkdtemp(prefix="arash_preview_frames_")
try:
    scene.render.filepath = os.path.join(frames_dir, "frame_")
    bpy.ops.render.render(animation=True)

    frames = sorted(glob.glob(os.path.join(frames_dir, "frame_*.png")))
    if len(frames) != 60:
        raise RuntimeError("Expected 60 rendered PNG frames, found " + str(len(frames)))

    # Encode outside Blender to avoid Blender's bundled FFmpeg muxer issues on CI.
    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-framerate", "12", "-start_number", "1",
        "-i", os.path.join(frames_dir, "frame_%04d.png"),
        "-frames:v", "60", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        output,
    ]
    subprocess.run(command, check=True)

    if not os.path.isfile(output) or os.path.getsize(output) < 5000:
        raise RuntimeError("FFmpeg did not produce a valid MP4 preview.")

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", output],
        check=True, capture_output=True, text=True,
    )
    duration = float(probe.stdout.strip())
    if duration < 4.9 or duration > 5.2:
        raise RuntimeError("Unexpected MP4 duration: " + str(duration))

    print("ARASH_ANIMATION_MP4=" + output)
    print("ARASH_ANIMATION_BYTES=" + str(os.path.getsize(output)))
    print("ARASH_ANIMATION_DURATION=" + str(duration))
finally:
    shutil.rmtree(frames_dir, ignore_errors=True)
