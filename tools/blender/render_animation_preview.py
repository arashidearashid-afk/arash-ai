# ARASH ANIMATION — cinematic Blender preview.
# 5 seconds, 24 fps, 720x1280. Lightweight render preview.
import bpy, glob, math, os, shutil, subprocess, tempfile
from mathutils import Vector

rig = bpy.data.objects.get("ARASH_CHARACTER_RIG")
walk = bpy.data.actions.get("ARASH_WALK_LOOP")
if rig is None or rig.type != "ARMATURE" or walk is None:
    raise RuntimeError("Character rig and ARASH_WALK_LOOP are required")

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x, scene.render.resolution_y = 480, 854
scene.render.resolution_percentage = 100
scene.render.fps = 12
scene.frame_start, scene.frame_end = 1, 48
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"

# The old preview played a 25-frame NLA strip, then held the final pose.
# Assign the looping action directly so its Cycles modifiers run throughout.
rig.animation_data_create()
for track in rig.animation_data.nla_tracks:
    track.mute = True
rig.animation_data.action = walk

def mat(name, color, rough=0.8):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = rough
    return m

# Remove only environment objects from an earlier run.
for obj in list(scene.objects):
    if obj.name.startswith("ARASH_CINEMA_"):
        bpy.data.objects.remove(obj, do_unlink=True)

grass = mat("ARASH_CINEMA_GRASS", (0.055,0.22,0.075))
earth = mat("ARASH_CINEMA_PATH", (0.32,0.23,0.14))
wood = mat("ARASH_CINEMA_BARK", (0.16,0.075,0.035))
leaf1 = mat("ARASH_CINEMA_LEAF_A", (0.07,0.27,0.10))
leaf2 = mat("ARASH_CINEMA_LEAF_B", (0.15,0.38,0.14))
flower1 = mat("ARASH_CINEMA_FLOWER_A", (0.95,0.52,0.12))
flower2 = mat("ARASH_CINEMA_FLOWER_B", (0.88,0.20,0.34))

bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-0.06))
ground = bpy.context.object
ground.name = "ARASH_CINEMA_GROUND"
ground.data.materials.append(grass)

bpy.ops.mesh.primitive_plane_add(size=1, location=(0,-1.7,-0.045))
path = bpy.context.object
path.name = "ARASH_CINEMA_PATH"
path.dimensions = (1.45,18,0.02)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
path.data.materials.append(earth)

def tree(x, y, h, foliage):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.09, depth=h,
                                        location=(x,y,h/2-0.05))
    trunk = bpy.context.object
    trunk.name = "ARASH_CINEMA_TREE_TRUNK"
    trunk.data.materials.append(wood)
    for k, r in enumerate((0.42,0.34,0.27)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1,
            location=(x+(k-1)*0.12,y,h*0.68+k*0.24))
        crown = bpy.context.object
        crown.name = "ARASH_CINEMA_TREE_CROWN"
        crown.scale = (r,r,r*1.12)
        crown.data.materials.append(foliage if k%2==0 else leaf2)

for item in [(-2.3,1.2,2.8,leaf1),(2.35,1.8,3.0,leaf2),
             (-2.8,-1.4,2.5,leaf2),(2.8,-1.0,2.6,leaf1),
             (-1.9,3.7,3.2,leaf2),(2.0,4.0,3.0,leaf1)]:
    tree(*item)

for i in range(18):
    x = -1.55 + (i%9)*0.39
    y = -2.6 - (i//9)*0.48
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8,
        radius=0.075, location=(x,y,0.045))
    flower = bpy.context.object
    flower.name = "ARASH_CINEMA_FLOWER"
    flower.scale = (1,1,0.45)
    flower.data.materials.append(flower1 if i%2==0 else flower2)

world = scene.world or bpy.data.worlds.new("ARASH_CINEMA_WORLD")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.20,0.34,0.52,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55

target = bpy.data.objects.new("ARASH_CINEMA_TARGET", None)
scene.collection.objects.link(target)
target.location = (0,0,1.18)

camera = scene.camera
if camera is None:
    data = bpy.data.cameras.new("ARASH_CINEMA_CAMERA_DATA")
    camera = bpy.data.objects.new("ARASH_CINEMA_CAMERA", data)
    scene.collection.objects.link(camera)
camera.name = "ARASH_CINEMA_CAMERA"
camera.data.type = "ORTHO"
camera.data.ortho_scale = 2.15
track = camera.constraints.get("ARASH_CINEMA_TRACK") or camera.constraints.new("TRACK_TO")
track.name = "ARASH_CINEMA_TRACK"
track.target = target
track.track_axis, track.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
scene.camera = camera
for frame, x, y in ((1,2.65,-6.8),(60,1.95,-7.0),(120,2.65,-6.8)):
    camera.location = (x,y,2.35)
    camera.keyframe_insert(data_path="location", frame=frame, group="cinematic_camera")

def area(name, loc, energy, color, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.color, data.shape, data.size = energy, color, "DISK", size
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector((0,0,1.2))-obj.location).to_track_quat("-Z","Y").to_euler()

area("ARASH_CINEMA_KEY",(-3.5,-4.5,5),950,(1.0,0.82,0.66),4)
area("ARASH_CINEMA_RIM",(2.8,2.2,4),1250,(0.62,0.78,1.0),3)
area("ARASH_CINEMA_FILL",(3.5,-3,2.6),500,(1.0,0.92,0.78),3.5)

camera.data.dof.use_dof = True
camera.data.dof.focus_object = target
camera.data.dof.aperture_fstop = 8.0

output = os.path.abspath("ARASH_ANIMATION_PREVIEW.mp4")
frames_dir = os.path.abspath("ARASH_RENDER_FRAMES")
os.makedirs(frames_dir, exist_ok=True)
scene.eevee.taa_render_samples = 8
try:
    # Fixed world-space IK targets fight the in-place walk cycle and can twist legs.\n    # Mute them for this diagnostic preview; production animation must animate IK targets.\n    for pose_bone in rig.pose.bones:\n        for constraint in pose_bone.constraints:\n            if constraint.type == "IK" and constraint.name.startswith("ARASH_IK_"):\n                constraint.mute = True\n    scene.render.filepath = os.path.join(frames_dir,"frame_")
    bpy.ops.render.render(animation=True)
    frames = sorted(glob.glob(os.path.join(frames_dir,"frame_*.png")))
    if len(frames) != 48:
        raise RuntimeError("Expected 48 frames, got " + str(len(frames)))
    subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error",
        "-framerate","12","-start_number","1","-i",
        os.path.join(frames_dir,"frame_%04d.png"),"-frames:v","48",
        "-c:v","libx264","-preset","ultrafast","-crf","20",
        "-pix_fmt","yuv420p","-movflags","+faststart",output],check=True)
    probe = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
        "-of","default=noprint_wrappers=1:nokey=1",output],
        check=True,capture_output=True,text=True)
    duration = float(probe.stdout.strip())
    if not 3.95 <= duration <= 4.05:
        raise RuntimeError("Unexpected duration: " + str(duration))
    print("ARASH_ANIMATION_MP4="+output)
    print("ARASH_ANIMATION_DURATION="+str(duration))
    print("ARASH_RENDERED_FRAMES="+str(len(frames)))
    print("ARASH_RENDER_RESOLUTION=480x854")
finally:
    print("ARASH_RENDER_FRAMES_DIR="+frames_dir)
