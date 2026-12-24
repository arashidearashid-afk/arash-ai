# Render the actual ARASH reference character built by create_feminine_character.py.
# Do not delete or replace its meshes: the previous preview script did exactly that.
import bpy, glob, os, shutil, subprocess, tempfile
from mathutils import Vector

rig = bpy.data.objects.get("ARASH_CHARACTER_RIG")
if rig is None or rig.type != "ARMATURE":
    raise RuntimeError("ARASH_CHARACTER_RIG missing")
walk = bpy.data.actions.get("ARASH_WALK_LOOP")
if walk is None:
    raise RuntimeError("ARASH_WALK_LOOP missing")

# Preserve the detailed character meshes and select the intended motion.
rig.animation_data_create()
rig.animation_data.action = None
for track in rig.animation_data.nla_tracks:
    track.mute = (track.name != "ARASH_WALK_LOOP")

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 360
scene.render.resolution_y = 640
scene.render.resolution_percentage = 65
scene.render.fps = 12
scene.frame_start = 1
scene.frame_end = 60
if hasattr(scene, "eevee"):
    scene.eevee.taa_render_samples = 8
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"

# A soft spring-park look; all character geometry remains untouched.
ground = bpy.data.objects.get("ARASH_PREVIEW_GROUND")
if ground is None:
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-0.045))
    ground = bpy.context.object
    ground.name = "ARASH_PREVIEW_GROUND"
ground_mat = bpy.data.materials.get("ARASH_SPRING_GRASS") or bpy.data.materials.new("ARASH_SPRING_GRASS")
ground_mat.diffuse_color = (0.12,0.34,0.13,1)
ground_mat.use_nodes = True
ground_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12,0.34,0.13,1)
ground_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
ground.data.materials.clear()
ground.data.materials.append(ground_mat)

world = scene.world or bpy.data.worlds.new("ARASH_SPRING_WORLD")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.22,0.48,0.82,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.65

camera = scene.camera
if camera is None:
    bpy.ops.object.camera_add(location=(3.6,-6.5,2.7))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0,0,1.15))-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.camera = camera
camera.data.type = "ORTHO"
camera.data.ortho_scale = 3.15

# Add soft key/fill lights if the base scene has none.
if not any(o.type == "LIGHT" for o in scene.objects):
    bpy.ops.object.light_add(type="AREA", location=(2,-4,4))
    scene.objects.active = bpy.context.object
    bpy.context.object.data.energy = 900
    bpy.context.object.data.shape = "DISK"
    bpy.context.object.data.size = 4
    bpy.ops.object.light_add(type="AREA", location=(-3,1,2.5))
    bpy.context.object.data.energy = 700

output = os.path.abspath("ARASH_ANIMATION_PREVIEW.mp4")
frames_dir = tempfile.mkdtemp(prefix="arash_preview_frames_")
try:
    scene.render.filepath = os.path.join(frames_dir, "frame_")
    bpy.ops.render.render(animation=True)
    frames = sorted(glob.glob(os.path.join(frames_dir, "frame_*.png")))
    if len(frames) != 60:
        raise RuntimeError("Expected 60 rendered frames, got " + str(len(frames)))
    subprocess.run([
        "ffmpeg","-y","-hide_banner","-loglevel","error",
        "-framerate","12","-start_number","1",
        "-i",os.path.join(frames_dir,"frame_%04d.png"),
        "-frames:v","60","-c:v","libx264","-preset","veryfast",
        "-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",output
    ], check=True)
    probe=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
        "-of","default=noprint_wrappers=1:nokey=1",output],check=True,capture_output=True,text=True)
    duration=float(probe.stdout.strip())
    if not 4.9 <= duration <= 5.1:
        raise RuntimeError("Unexpected video duration: "+str(duration))
    print("ARASH_ANIMATION_MP4="+output)
    print("ARASH_ANIMATION_DURATION="+str(duration))
    print("ARASH_RENDERED_FRAMES="+str(len(frames)))
finally:
    shutil.rmtree(frames_dir,ignore_errors=True)
