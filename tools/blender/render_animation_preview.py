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


# Replace the old primitive mannequin with a readable stylized cartoon girl.
# Keep the existing rig and motion action; all visible parts are bone-parented.
for obj in list(bpy.data.objects):
    if obj.type in {"MESH", "CURVE"}:
        bpy.data.objects.remove(obj, do_unlink=True)

def arash_mat(name, color, roughness=0.42, metallic=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat

SKIN = arash_mat("ARASH_GIRL_SKIN", (0.92, 0.62, 0.48))
HAIR = arash_mat("ARASH_GIRL_DARK_HAIR", (0.12, 0.035, 0.055), 0.3)
HAIR_HI = arash_mat("ARASH_GIRL_HAIR_HIGHLIGHT", (0.38, 0.075, 0.12), 0.3)
DRESS = arash_mat("ARASH_GIRL_VIOLET_DRESS", (0.28, 0.10, 0.62), 0.32)
TRIM = arash_mat("ARASH_GIRL_GOLD_TRIM", (1.0, 0.62, 0.12), 0.25, 0.35)
WHITE = arash_mat("ARASH_GIRL_EYE_WHITE", (1.0, 0.96, 0.9), 0.2)
IRIS = arash_mat("ARASH_GIRL_IRIS", (0.12, 0.48, 0.72), 0.2)
BLACK = arash_mat("ARASH_GIRL_PUPIL", (0.012, 0.018, 0.035), 0.15)
BLUSH = arash_mat("ARASH_GIRL_BLUSH", (0.95, 0.28, 0.32), 0.45)
SHOE = arash_mat("ARASH_GIRL_SHOES", (0.12, 0.06, 0.22), 0.25)

def girl_sphere(name, loc, scale, mat, bone, segments=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=20, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    # Preserve the part's world transform relative to the actual pose-bone matrix.
    # Using only rig.matrix_world here drops the bone rest offset and scatters body parts.
    world_matrix = ob.matrix_world.copy()
    ob.parent = rig
    ob.parent_type = "BONE"
    ob.parent_bone = bone
    bone_matrix = rig.matrix_world @ rig.pose.bones[bone].matrix
    ob.matrix_parent_inverse = bone_matrix.inverted()
    ob.matrix_world = world_matrix
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob

def girl_capsule(name, a, b, radius, mat, bone):
    mid = (Vector(a) + Vector(b)) * 0.5
    delta = Vector(b) - Vector(a)
    ob = girl_sphere(name, mid, (radius, radius, delta.length * 0.5 + radius * 0.25), mat, bone)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = delta.to_track_quat("Z", "Y")
    return ob

# Head and facial features: character faces toward camera (-Y).
girl_sphere("Girl_Face", (0, 0, 2.03), (0.255, 0.225, 0.30), SKIN, "head")
girl_sphere("Girl_Hair_Cap", (0, 0.025, 2.22), (0.27, 0.235, 0.19), HAIR, "head")
girl_sphere("Girl_Hair_Back", (0, 0.12, 2.02), (0.275, 0.17, 0.34), HAIR, "head")
girl_sphere("Girl_Bang_Left", (0.115, -0.17, 2.245), (0.13, 0.075, 0.105), HAIR_HI, "head")
girl_sphere("Girl_Bang_Right", (-0.095, -0.17, 2.25), (0.13, 0.075, 0.10), HAIR, "head")
for side, sx in (("L", 1), ("R", -1)):
    girl_sphere("Girl_Pigtail_"+side, (sx*0.255, 0.075, 2.08), (0.12, 0.13, 0.22), HAIR, "head")
    girl_sphere("Girl_EyeWhite_"+side, (sx*0.095, -0.205, 2.075), (0.060, 0.035, 0.078), WHITE, "head")
    girl_sphere("Girl_Iris_"+side, (sx*0.095, -0.237, 2.073), (0.034, 0.018, 0.049), IRIS, "head")
    girl_sphere("Girl_Pupil_"+side, (sx*0.095, -0.251, 2.073), (0.017, 0.012, 0.030), BLACK, "head")
    girl_sphere("Girl_EyeSpark_"+side, (sx*0.085, -0.263, 2.095), (0.009, 0.007, 0.012), WHITE, "head", 16)
    girl_sphere("Girl_Cheek_"+side, (sx*0.16, -0.194, 1.99), (0.052, 0.018, 0.025), BLUSH, "head", 20)
girl_sphere("Girl_Nose", (0, -0.226, 2.015), (0.026, 0.025, 0.035), SKIN, "head", 20)
girl_sphere("Girl_Smile", (0, -0.218, 1.955), (0.052, 0.012, 0.012), BLUSH, "head", 20)
# Small gold hair ornaments.
for sx in (-1, 1):
    girl_sphere("Girl_Hair_Clip_"+str(sx), (sx*0.225, -0.10, 2.19), (0.035, 0.025, 0.055), TRIM, "head", 20)

# Purple fitted bodice and flared skirt.
girl_sphere("Girl_Neck", (0, 0, 1.76), (0.09, 0.09, 0.13), SKIN, "neck")
girl_sphere("Girl_Bodice", (0, 0, 1.40), (0.27, 0.19, 0.32), DRESS, "spine")
bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.39, radius2=0.22, depth=0.48, location=(0, 0, 1.08))
skirt = bpy.context.object
skirt.name = "Girl_Flared_Skirt"
skirt.data.materials.append(DRESS)
skirt_world = skirt.matrix_world.copy()
skirt.parent = rig
skirt.parent_type = "BONE"
skirt.parent_bone = "root"
skirt.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones["root"].matrix).inverted()
skirt.matrix_world = skirt_world
bevel = skirt.modifiers.new("Soft skirt edges", "BEVEL")
bevel.width = 0.035
bevel.segments = 3
girl_sphere("Girl_Waist_Belt", (0, -0.005, 1.25), (0.275, 0.198, 0.045), TRIM, "spine")

# Sleeves, articulated arms, hands.
for side, sx in (("L", 1), ("R", -1)):
    girl_sphere("Girl_Shoulder_"+side, (sx*0.29, 0, 1.56), (0.14, 0.15, 0.15), DRESS, "upper_arm."+side)
    girl_capsule("Girl_UpperArm_"+side, (sx*0.30,0,1.55), (sx*0.48,0,1.55), 0.085, SKIN, "upper_arm."+side)
    girl_sphere("Girl_Elbow_"+side, (sx*0.48,0,1.55), (0.078,0.078,0.078), SKIN, "forearm."+side)
    girl_capsule("Girl_Forearm_"+side, (sx*0.48,0,1.55), (sx*0.85,0,1.55), 0.065, SKIN, "forearm."+side)
    girl_sphere("Girl_Hand_"+side, (sx*0.92,-0.01,1.55), (0.085,0.065,0.075), SKIN, "hand."+side)

# Legs, socks and shoes.
for side, sx in (("L", 1), ("R", -1)):
    girl_capsule("Girl_Thigh_"+side, (sx*0.16,0,0.91), (sx*0.18,0,0.55), 0.105, SKIN, "thigh."+side)
    girl_sphere("Girl_Knee_"+side, (sx*0.18,0,0.52), (0.09,0.09,0.09), SKIN, "shin."+side)
    girl_capsule("Girl_Shin_"+side, (sx*0.18,0,0.50), (sx*0.18,0,0.13), 0.075, SKIN, "shin."+side)
    girl_sphere("Girl_Sock_"+side, (sx*0.18,-0.015,0.17), (0.082,0.085,0.12), WHITE, "foot."+side)
    girl_sphere("Girl_Shoe_"+side, (sx*0.18,-0.12,0.075), (0.12,0.22,0.075), SHOE, "foot."+side)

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
