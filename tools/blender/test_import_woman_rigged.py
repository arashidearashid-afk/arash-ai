import bpy
import json
import math
import os
import subprocess
import sys
from mathutils import Vector

def arg_after_double_dash():
    argv = sys.argv
    return argv[argv.index("--") + 1:] if "--" in argv else []

args = arg_after_double_dash()
model_path = os.path.abspath(args[0] if args else "../../gallery/woman-rigged.glb")
out_dir = os.path.abspath(args[1] if len(args) > 1 else "WOMAN_RIGGED_TEST")
os.makedirs(out_dir, exist_ok=True)

if not os.path.isfile(model_path):
    raise FileNotFoundError("GLB model not found: " + model_path)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=model_path)

armatures = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not meshes:
    raise RuntimeError("GLB import completed but no mesh object was created.")
if not armatures:
    raise RuntimeError("GLB import completed but no armature/rig was found.")

arm = max(armatures, key=lambda o: len(o.data.bones))
actions = list(bpy.data.actions)
walk = next((a for a in actions if "walk" in a.name.lower()), None)
run = next((a for a in actions if "run" in a.name.lower()), None)
if walk is None and not actions:
    raise RuntimeError("The model has a rig but Blender did not import any animation actions.")

# Select the actual imported walk clip when available; otherwise use the first imported action.
chosen = walk or actions[0]
if arm.animation_data is None:
    arm.animation_data_create()
arm.animation_data.action = chosen

# Compute world-space bounds from the imported skinned mesh.
depsgraph = bpy.context.evaluated_depsgraph_get()
points = []
for obj in meshes:
    evaluated = obj.evaluated_get(depsgraph)
    for corner in evaluated.bound_box:
        points.append(evaluated.matrix_world @ Vector(corner))
if not points:
    raise RuntimeError("Could not calculate the imported character bounds.")
mins = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
maxs = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
center = (mins + maxs) * 0.5
width = max(maxs.x - mins.x, 0.5)
height = max(maxs.z - mins.z, 0.5)

# Add a neutral studio setup without altering the source model or its materials.
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 720
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
if scene.world is None:\n    scene.world = bpy.data.worlds.new("ARASH_Test_World")\nscene.world.color = (0.025, 0.025, 0.04)

camera_data = bpy.data.cameras.new("ARASH_Woman_Test_Camera")
camera = bpy.data.objects.new("ARASH_Woman_Test_Camera", camera_data)
scene.collection.objects.link(camera)
camera.location = (center.x, mins.y - max(width, height) * 2.8, center.z)
direction = Vector((center.x, center.y, center.z)) - camera.location
camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = max(width * 1.55, height * 1.55 * (scene.render.resolution_x / scene.render.resolution_y))
scene.camera = camera

def area_light(name, location, energy, size, target):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj

area_light("ARASH_Key", (center.x - 3.0, mins.y - 4.0, maxs.z + 2.0), 950, 5.0, center)
area_light("ARASH_Fill", (center.x + 3.0, center.y - 2.0, center.z + 0.5), 650, 4.0, center)
area_light("ARASH_Rim", (center.x, maxs.y + 3.0, maxs.z), 1100, 3.0, center)

# Keep the imported animation intact; render a short section of the real walk clip.
start = max(0, int(chosen.frame_range[0]))
end = max(start + 24, int(chosen.frame_range[1]))
end = min(end, start + 96)
scene.frame_start = start
scene.frame_end = end
scene.render.image_settings.file_format = "PNG"
scene.frame_set(start)
scene.render.filepath = os.path.join(out_dir, "woman-rigged-front.png")
bpy.ops.render.render(write_still=True)

frames_dir = os.path.join(out_dir, "frames")
os.makedirs(frames_dir, exist_ok=True)
scene.render.filepath = os.path.join(frames_dir, "frame_")
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
bpy.ops.render.render(animation=True)

mp4_path = os.path.join(out_dir, "woman-rigged-walk-test.mp4")
subprocess.run([
    "ffmpeg", "-y", "-framerate", "24", "-i", os.path.join(frames_dir, "frame_%04d.png"),
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4_path
], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

report = {
    "success": True,
    "source": os.path.relpath(model_path),
    "mesh_count": len(meshes),
    "armature_count": len(armatures),
    "bone_count": len(arm.data.bones),
    "actions": [{"name": a.name, "frame_start": float(a.frame_range[0]), "frame_end": float(a.frame_range[1])} for a in actions],
    "selected_action": chosen.name,
    "walk_action_found": walk is not None,
    "run_action_found": run is not None,
    "render_frames": end - start + 1,
    "render_size": "720x960",
    "mp4": os.path.basename(mp4_path)
}
with open(os.path.join(out_dir, "import-report.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("ARASH_WOMAN_RIGGED_IMPORT_REPORT=" + json.dumps(report, ensure_ascii=False))
