# ARASH ANIMATION — Blender procedural character + starter rig
# Run with: blender --background --python tools/blender/create_character.py
# Tested design target: Blender 4.x. Creates a stylized mannequin, armature,
# bone-parented body parts, and a simple looping idle action. This is a
# procedural starter asset, not a photorealistic character generator.

import bpy
import math
import os
import json
from mathutils import Vector

# Optional user-driven appearance specification. Colors accept #RRGGBB.
try:
    CHARACTER_SPEC = json.loads(os.environ.get("ARASH_CHARACTER_SPEC", "{}"))
except (TypeError, ValueError):
    CHARACTER_SPEC = {}

def hex_color(value, fallback):
    raw = str(value or "").strip().lstrip("#")
    if len(raw) != 6:
        return fallback
    try:
        return tuple(int(raw[i:i+2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        return fallback

SKIN_COLOR = hex_color(CHARACTER_SPEC.get("skinColor"), (0.72, 0.48, 0.32))
HAIR_COLOR = hex_color(CHARACTER_SPEC.get("hairColor"), (0.025, 0.035, 0.055))
OUTFIT_COLOR = hex_color(CHARACTER_SPEC.get("outfitColor"), (0.055, 0.09, 0.15))
EYE_COLOR = hex_color(CHARACTER_SPEC.get("eyeColor"), (0.015, 0.025, 0.04))
ACCENT_COLOR = hex_color(CHARACTER_SPEC.get("accentColor"), (0.02, 0.65, 0.95))
EXPRESSION = str(CHARACTER_SPEC.get("expression", "neutral")).lower()
HAIR_STYLE = str(CHARACTER_SPEC.get("hairStyle", "short")).lower()
CHARACTER_NAME = str(CHARACTER_SPEC.get("name", "ARASH_CHARACTER"))[:60]

# Clean scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.armatures, bpy.data.actions):
    pass

def material(name, color, metallic=0.0, roughness=0.45):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

MAT_BODY = material("ARASH | Outfit", OUTFIT_COLOR, 0.12)
MAT_ACCENT = material("ARASH | Outfit Accent", ACCENT_COLOR, 0.25, 0.3)
MAT_FACE = material("ARASH | Face", SKIN_COLOR, 0.0)
MAT_EYE = material("ARASH | Eyes", EYE_COLOR, 0.1)
MAT_JOINT = material("ARASH | Joints", (0.18, 0.25, 0.32), 0.65)
MAT_HAIR = material("ARASH | Hair", HAIR_COLOR, 0.05, 0.32)
MAT_MOUTH = material("ARASH | Mouth", (0.18, 0.025, 0.035), 0.0, 0.5)
MAT_WHITE = material("ARASH | Eye White", (0.92, 0.95, 1.0), 0.0, 0.22)

# Armature in a neutral T-pose, Z-up.
arm_data = bpy.data.armatures.new("ARASH_RIG_DATA")
rig = bpy.data.objects.new("ARASH_CHARACTER_RIG", arm_data)
bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bones = [
    ("root", (0,0,0.05), (0,0,0.95), None),
    ("spine", (0,0,0.95), (0,0,1.65), "root"),
    ("neck", (0,0,1.65), (0,0,1.82), "spine"),
    ("head", (0,0,1.82), (0,0,2.25), "neck"),
    ("upper_arm.L", (0,0,1.55), (0.48,0,1.55), "spine"),
    ("forearm.L", (0.48,0,1.55), (0.86,0,1.55), "upper_arm.L"),
    ("hand.L", (0.86,0,1.55), (1.02,0,1.55), "forearm.L"),
    ("upper_arm.R", (0,0,1.55), (-0.48,0,1.55), "spine"),
    ("forearm.R", (-0.48,0,1.55), (-0.86,0,1.55), "upper_arm.R"),
    ("hand.R", (-0.86,0,1.55), (-1.02,0,1.55), "forearm.R"),
    ("thigh.L", (0.16,0,0.95), (0.18,0,0.52), "root"),
    ("shin.L", (0.18,0,0.52), (0.18,0,0.12), "thigh.L"),
    ("foot.L", (0.18,0,0.12), (0.18,-0.22,0.08), "shin.L"),
    ("thigh.R", (-0.16,0,0.95), (-0.18,0,0.52), "root"),
    ("shin.R", (-0.18,0,0.52), (-0.18,0,0.12), "thigh.R"),
    ("foot.R", (-0.18,0,0.12), (-0.18,-0.22,0.08), "shin.R"),
]
for name, head, tail, parent in bones:
    bone = arm_data.edit_bones.new(name)
    bone.head, bone.tail = head, tail
    if parent:
        bone.parent = arm_data.edit_bones[parent]
        bone.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")
rig["arash_character_name"] = CHARACTER_NAME
rig["arash_expression"] = EXPRESSION
rig["arash_hair_style"] = HAIR_STYLE
rig.show_in_front = True
rig.data.display_type = "OCTAHEDRAL"

def uv_part(name, location, scale, mat, bone_name, segments=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=12, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    # Bone-parent while preserving the part's exact world-space placement.
    # Without restoring matrix_world, Blender interprets the original world
    # coordinates as parent-local coordinates and limbs can jump away from joints.
    world_matrix = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = (rig.matrix_world @ rig.data.bones[bone_name].matrix_local).inverted()
    obj.matrix_world = world_matrix
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj

def capsule(name, a, b, radius, mat, bone_name):
    mid = (Vector(a) + Vector(b)) / 2
    vec = Vector(b) - Vector(a)
    obj = uv_part(name, mid, (radius, radius, vec.length/2 + radius*0.35), mat, bone_name)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = vec.to_track_quat("Z", "Y")
    return obj

# Torso, neck and head
uv_part("Torso", (0,0,1.32), (0.34,0.22,0.43), MAT_BODY, "spine")
uv_part("Chest_Core", (0,-0.205,1.43), (0.18,0.035,0.13), MAT_ACCENT, "spine")
uv_part("Neck", (0,0,1.72), (0.11,0.11,0.14), MAT_JOINT, "neck")
uv_part("Head", (0,0,2.02), (0.25,0.22,0.29), MAT_FACE, "head")
uv_part("Eye_L", (0.09,-0.195,2.07), (0.035,0.022,0.045), MAT_EYE, "head", 16)
uv_part("Eye_R", (-0.09,-0.195,2.07), (0.035,0.022,0.045), MAT_EYE, "head", 16)
uv_part("Visor", (0,-0.205,2.17), (0.19,0.025,0.045), MAT_ACCENT, "head")

# Complete stylized head: ears, hair cap/fringe, visible eye whites, brows,
# nose and mouth. These remain attached to the head bone during animation.
for side, sign in (("L",1),("R",-1)):
    uv_part("Ear_"+side, (sign*0.245,0,2.015), (0.075,0.075,0.105), MAT_FACE, "head", 20)
    uv_part("EyeWhite_"+side, (sign*0.09,-0.211,2.075), (0.045,0.018,0.052), MAT_WHITE, "head", 20)
    uv_part("Pupil_"+side, (sign*0.09,-0.231,2.075), (0.018,0.012,0.026), MAT_EYE, "head", 16)
    brow_z = 2.145 + (0.025 if EXPRESSION in ("surprised", "happy") else -0.018 if EXPRESSION in ("angry", "sad") else 0)
    brow_tilt = 0.035 if EXPRESSION == "angry" else -0.02 if EXPRESSION == "sad" else 0
    capsule("Eyebrow_"+side, (sign*0.045,-0.225,brow_z+brow_tilt), (sign*0.14,-0.225,brow_z-brow_tilt), 0.018, MAT_HAIR, "head")
uv_part("Hair_Cap", (0,0.015,2.245), (0.255,0.225,0.13), MAT_HAIR, "head", 24)
uv_part("Hair_Fringe", (0,-0.165,2.235), (0.19,0.07,0.075), MAT_HAIR, "head", 20)
if HAIR_STYLE in ("long", "ponytail"):
    for side, sign in (("L", 1), ("R", -1)):
        capsule("Long_Hair_" + side, (sign*0.19,0.015,2.20), (sign*0.22,0.04,1.72), 0.075, MAT_HAIR, "head")
if HAIR_STYLE in ("spiky", "anime"):
    for i in range(5):
        x = (i - 2) * 0.085
        capsule("Hair_Spike_%d" % i, (x,0.0,2.28), (x*1.12,-0.015,2.43 + (0.035 if i % 2 else 0)), 0.045, MAT_HAIR, "head")
uv_part("Nose", (0,-0.235,2.015), (0.045,0.055,0.065), MAT_FACE, "head", 16)
mouth_z = 1.955
mouth_lift = 0.035 if EXPRESSION in ("happy", "laughing") else -0.025 if EXPRESSION in ("sad", "crying") else 0
capsule("Mouth", (-0.065,-0.221,mouth_z-mouth_lift), (0.065,-0.221,mouth_z-mouth_lift), 0.012, MAT_MOUTH, "head")
# Add a distinct jacket front panel so clothing reads as clothing rather than a plain mannequin torso.
uv_part("Outfit_Jacket_Front", (0,-0.205,1.34), (0.285,0.045,0.34), MAT_BODY, "spine")
uv_part("Outfit_Collar", (0,-0.235,1.66), (0.12,0.035,0.075), MAT_ACCENT, "spine")

# Arms
for side, sign in (("L",1),("R",-1)):
    capsule("UpperArm_"+side, (sign*0.28,0,1.55), (sign*0.48,0,1.55), 0.105, MAT_BODY, "upper_arm."+side)
    uv_part("Elbow_"+side, (sign*0.48,0,1.55), (0.105,0.105,0.105), MAT_JOINT, "forearm."+side)
    capsule("Forearm_"+side, (sign*0.48,0,1.55), (sign*0.86,0,1.55), 0.075, MAT_BODY, "forearm."+side)
    # Shoulder cap and a clearly formed palm, thumb and four fingers.
    uv_part("Shoulder_"+side, (sign*0.29,0,1.55), (0.15,0.14,0.145), MAT_JOINT, "upper_arm."+side)
    uv_part("Palm_"+side, (sign*0.94,-0.005,1.55), (0.105,0.075,0.09), MAT_FACE, "hand."+side)
    for finger in range(4):
        z = 1.615 - finger*0.043
        start_x = sign*(0.99 + (finger-1.5)*0.004)
        end_x = sign*(1.105 + (finger-1.5)*0.009)
        capsule("Finger_%s_%d" % (side,finger+1), (start_x,-0.005,z), (end_x,-0.005,z-0.012), 0.018, MAT_FACE, "hand."+side)
    capsule("Thumb_"+side, (sign*0.93,-0.025,1.49), (sign*1.015,-0.03,1.455), 0.025, MAT_FACE, "hand."+side)

# Legs and feet
for side, sign in (("L",1),("R",-1)):
    capsule("Thigh_"+side, (sign*0.16,0,0.9), (sign*0.18,0,0.55), 0.14, MAT_BODY, "thigh."+side)
    uv_part("Knee_"+side, (sign*0.18,0,0.52), (0.12,0.12,0.12), MAT_JOINT, "shin."+side)
    capsule("Shin_"+side, (sign*0.18,0,0.5), (sign*0.18,0,0.12), 0.09, MAT_BODY, "shin."+side)
    uv_part("Foot_"+side, (sign*0.18,-0.11,0.08), (0.13,0.24,0.08), MAT_ACCENT, "foot."+side)
    # Hip joint and toe detail make the lower body read as complete limbs.
    uv_part("Hip_"+side, (sign*0.16,0,0.91), (0.16,0.17,0.16), MAT_JOINT, "thigh."+side)
    for toe in range(3):
        offset = (toe-1)*0.065
        uv_part("Toe_%s_%d" % (side,toe+1),
                (sign*0.18+offset,-0.305,0.085), (0.035,0.075,0.045),
                MAT_BODY, "foot."+side, 16)

# Simple looping idle action: spine sway and subtle head movement.
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="POSE")
for bone_name in ("spine", "head"):
    pb = rig.pose.bones[bone_name]
    pb.rotation_mode = "XYZ"
    for frame, angle in ((1,0.0),(12,0.035),(24,0.0),(36,-0.035),(48,0.0)):
        pb.rotation_euler[1] = angle if bone_name == "spine" else angle * 0.55
        pb.keyframe_insert(data_path="rotation_euler", frame=frame, group=bone_name)
bpy.ops.object.mode_set(mode="OBJECT")
action = rig.animation_data.action if rig.animation_data else None
if action:
    action.name = "ARASH_IDLE_LOOP"
    # Blender 4.x exposes Action.fcurves directly. Blender 5.x uses
    # layered actions; keyframes already use Bezier defaults, so keep the
    # generated action valid on both APIs without assuming legacy fcurves.
    if hasattr(action, "fcurves"):
        for fc in action.fcurves:
            for key in fc.keyframe_points:
                key.interpolation = "BEZIER"
                key.handle_left_type = "AUTO"
                key.handle_right_type = "AUTO"

scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 48
scene.render.fps = 24
scene.render.resolution_x, scene.render.resolution_y = 720, 1280
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.abspath("ARASH_CHARACTER_PREVIEW.png")

# Camera and lights for a ready-to-preview portrait render.
bpy.ops.object.camera_add(location=(3.6,-6.5,2.7))
camera = bpy.context.object
camera.name = "ARASH_PORTRAIT_CAMERA"
camera.rotation_euler = (Vector((0,0,1.15)) - camera.location).to_track_quat("-Z","Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = 4.6
scene.camera = camera
bpy.ops.object.light_add(type="AREA", location=(2,-4,4))
key = bpy.context.object
key.name = "ARASH_KEY_LIGHT"
key.data.energy = 850
key.data.shape = "DISK"
key.data.size = 4
bpy.ops.object.light_add(type="AREA", location=(-3,1,2.5))
fill = bpy.context.object
fill.name = "ARASH_RIM_LIGHT"
fill.data.energy = 1100
fill.data.color = (0.05,0.55,1.0)
fill.data.size = 3

# Select rig as the primary editable asset and save a reusable .blend.
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
# Produce a visible still as part of CI so character completeness is inspected,
# not inferred merely from successful armature creation.
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH_CHARACTER_SPEC=" + json.dumps({"name": CHARACTER_NAME, "expression": EXPRESSION, "hairStyle": HAIR_STYLE}, ensure_ascii=False))
print("ARASH stylized full-body character, configurable appearance, rig, idle action and preview created.")
