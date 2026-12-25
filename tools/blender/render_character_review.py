# ARASH CHARACTER REVIEW — fast still-image validation before any cinematic render.
# Produces views for human approval; it does not claim production quality.
import bpy, os, math
from mathutils import Vector

scene = bpy.context.scene
rig = bpy.data.objects.get("ARASH_CHARACTER_RIG")
if rig is None:
    raise RuntimeError("ARASH_CHARACTER_RIG is missing")

camera = scene.camera
if camera is None:
    data = bpy.data.cameras.new("ARASH_REVIEW_CAMERA_DATA")
    camera = bpy.data.objects.new("ARASH_REVIEW_CAMERA", data)
    scene.collection.objects.link(camera)
scene.camera = camera
camera.data.type = "ORTHO"
camera.data.ortho_scale = 2.25
camera.data.lens = 55
camera.data.dof.use_dof = False

target = Vector((0.0, 0.0, 0.92))
views = [
    ("front", Vector((0.0, -6.0, 1.15)), target, 2.20),
    ("three_quarter", Vector((4.3, -4.8, 1.25)), target, 2.20),
    ("profile", Vector((6.0, 0.0, 1.15)), target, 2.20),
    ("back", Vector((0.0, 6.0, 1.15)), target, 2.20),
    ("face_closeup", Vector((0.0, -4.0, 1.55)), Vector((0.0, 0.0, 1.48)), 0.78),
]
out_dir = os.path.abspath("ARASH_CHARACTER_REVIEW")
os.makedirs(out_dir, exist_ok=True)
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 480
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.film_transparent = False
scene.eevee.taa_render_samples = 8
scene.view_settings.view_transform = "AgX"

def aim(obj, point):
    obj.rotation_euler = (point - obj.location).to_track_quat("-Z", "Y").to_euler()

for name, location, look_at, scale in views:
    camera.location = location
    aim(camera, look_at)
    camera.data.ortho_scale = scale
    scene.render.filepath = os.path.join(out_dir, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("ARASH_REVIEW_IMAGE=" + scene.render.filepath)

# Additional head-pose checks reveal scalp gaps and hair detachment.
head = next((p for p in rig.pose.bones if p.name.lower() in ("head", "head_joint", "head_end")), None)
if head:
    original = head.rotation_euler.copy()
    for name, rotation in (
        ("head_down", (math.radians(22), 0.0, 0.0)),
        ("head_turn_left", (0.0, 0.0, math.radians(24))),
        ("head_turn_right", (0.0, 0.0, math.radians(-24))),
    ):
        head.rotation_euler = original
        head.rotation_euler.rotate_axis("X", rotation[0])
        head.rotation_euler.rotate_axis("Z", rotation[2])
        bpy.context.view_layer.update()
        camera.location = Vector((0.0, -4.0, 1.55))
        aim(camera, Vector((0.0, 0.0, 1.48)))
        camera.data.ortho_scale = 0.92
        scene.render.filepath = os.path.join(out_dir, name + ".png")
        bpy.ops.render.render(write_still=True)
        print("ARASH_REVIEW_IMAGE=" + scene.render.filepath)
    head.rotation_euler = original
    bpy.context.view_layer.update()

print("ARASH_CHARACTER_REVIEW_DIR=" + out_dir)
