# ARASH ANIMATION — free CPU preview renderer (Blender background)
# Renders the existing rig's idle loop to a portrait H.264 MP4.
import bpy, os

rig = bpy.data.objects.get("ARASH_CHARACTER_RIG")
if rig is None:
    raise RuntimeError("ARASH_CHARACTER_RIG is missing.")

scene = bpy.context.scene
tracks = list(rig.animation_data.nla_tracks) if rig.animation_data else []
idle = next((t for t in tracks if t.name == "ARASH_IDLE_LOOP"), None)
if idle is None:
    raise RuntimeError("ARASH_IDLE_LOOP track is missing.")

# Solo the selected clip so different NLA actions never blend together.
for track in tracks:
    track.mute = (track != idle)

scene.frame_start = 1
scene.frame_end = 24
scene.render.fps = 24
scene.render.resolution_x = 360
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 8
scene.render.use_simplify = True
scene.render.simplify_subdivision = 0
scene.render.simplify_child_particles = 0
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
scene.render.ffmpeg.ffmpeg_preset = "GOOD"
scene.render.filepath = os.path.abspath("arash-idle-preview.mp4")
scene.render.image_settings.color_mode = "RGB"
scene.render.film_transparent = False
scene.render.use_file_extension = True
scene.camera = bpy.data.objects.get("ARASH_PORTRAIT_CAMERA")
if scene.camera is None:
    raise RuntimeError("Portrait camera is missing.")

# A lightweight CPU render avoids requiring a local GPU or paid video API.
bpy.ops.render.render(animation=True)
output = scene.render.filepath
# A short, low-resolution preview can be a valid MP4 below 10 KB.
if not os.path.isfile(output) or os.path.getsize(output) < 5000:
    raise RuntimeError("MP4 render did not produce a valid video.")
print("ARASH_PREVIEW_RENDERED=" + output)
print("ARASH_PREVIEW_BYTES=" + str(os.path.getsize(output)))
