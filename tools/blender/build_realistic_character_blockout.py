# ARASH AI — Stage 1 unified realistic-stylized character blockout
# Builds one continuous organic body surface from a metaball field and renders a multi-view design sheet.
# This is a sculptable base mesh, not a finished production character or final rig.
import bpy, math, os
from mathutils import Vector

OUT = os.path.abspath("ARASH_CHARACTER_BLOCKOUT")
os.makedirs(OUT, exist_ok=True)
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    pass

def material(name, color, roughness=0.55, metallic=0.0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1); p.inputs["Roughness"].default_value=roughness
    p.inputs["Metallic"].default_value=metallic
    return m

skin=material("Skin | warm neutral blockout",(0.58,0.31,0.22))
shirt=material("Top | warm yellow",(0.95,0.62,0.08))
denim=material("Jeans | blue denim",(0.035,0.12,0.34))
hair=material("Hair | dark chestnut",(0.055,0.018,0.012),0.32)
white=material("Sneakers | ivory",(0.88,0.86,0.81))
pink=material("Sneaker accents | muted rose",(0.82,0.18,0.28))
eye=material("Eyes | deep hazel",(0.12,0.045,0.014),0.22)

# One implicit surface: torso, pelvis, neck, head, arms, hands, legs and feet fuse into a single mesh.
mb=bpy.data.metaballs.new("ARASH unified anatomy field"); mb.resolution=0.055; mb.render_resolution=0.035; mb.threshold=0.62
obj=bpy.data.objects.new("ARASH unified body blockout",mb); bpy.context.collection.objects.link(obj)
def blob(co, radius, stiffness=2.0):
    e=mb.elements.new(); e.co=co; e.radius=radius; e.stiffness=stiffness
# Core silhouette, height ~2.85 units.
for co,r in [
 ((0,0,1.36),0.43),((0,0,1.62),0.34),((0,0,1.04),0.34),
 ((0,0,1.88),0.15),((0,0,2.18),0.31),((0,0,2.37),0.25),
 ((-0.29,0,1.53),0.20),((0.29,0,1.53),0.20),
 ((-0.39,0,1.34),0.16),((0.39,0,1.34),0.16),
 ((-0.48,-0.005,1.17),0.13),((0.48,-0.005,1.17),0.13),
 ((-0.53,-0.005,1.04),0.105),((0.53,-0.005,1.04),0.105),
 ((-0.17,0,0.83),0.19),((0.17,0,0.83),0.19),
 ((-0.18,0,0.56),0.145),((0.18,0,0.56),0.145),
 ((-0.18,0,0.28),0.105),((0.18,0,0.28),0.105),
 ((-0.18,-0.06,0.12),0.12),((0.18,-0.06,0.12),0.12),
]:
    blob(co,r)
bpy.context.view_layer.objects.active=obj
bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True)
bpy.ops.object.convert(target="MESH")
body=bpy.context.object; body.name="ARASH_BODY_CONTINUOUS_BLOCKOUT"
body.data.materials.append(skin)
for p in body.data.polygons: p.use_smooth=True
# Voxel remesh closes small gaps and yields a continuous sculptable surface.
rem=body.modifiers.new("Unified sculpt surface","REMESH"); rem.mode="VOXEL"; rem.voxel_size=0.035
bpy.context.view_layer.objects.active=body; bpy.ops.object.modifier_apply(modifier=rem.name)
sm=body.modifiers.new("Surface relaxation","SMOOTH"); sm.factor=1.15; sm.iterations=4
bpy.ops.object.modifier_apply(modifier=sm.name)

def uv(name, loc, scale, mat, seg=40, rings=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    for f in o.data.polygons: f.use_smooth=True
    return o

# Facial landmarks: nose bridge/tip, ears, mouth, brows, irises and catchlights.
skin_hi=material("Skin | facial highlights",(0.68,0.39,0.29))
lip=material("Lips | muted rose",(0.48,0.12,0.13),0.4)
brow=material("Brows | chestnut",(0.075,0.025,0.016),0.42)
iris=material("Iris | warm hazel",(0.24,0.095,0.025),0.24)
pupil=material("Pupil",(0.012,0.008,0.006),0.15)
glint=material("Eye catchlight",(1.0,0.96,0.86),0.08)
for s in (-1,1):
    uv("Ear "+str(s),(s*0.285,-0.015,2.18),(0.065,0.075,0.105),skin)
    uv("Iris "+str(s),(s*0.115,-0.313,2.20),(0.025,0.012,0.038),iris,32,20)
    uv("Pupil "+str(s),(s*0.115,-0.324,2.20),(0.012,0.008,0.024),pupil,24,16)
    uv("Eye sparkle "+str(s),(s*0.105,-0.333,2.218),(0.008,0.006,0.010),glint,16,12)
    uv("Eyebrow "+str(s),(s*0.115,-0.286,2.285),(0.073,0.018,0.018),brow,32,16)
uv("Nose bridge",(0,-0.302,2.145),(0.035,0.045,0.075),skin_hi,32,20)
uv("Nose tip",(0,-0.335,2.105),(0.045,0.035,0.028),skin,32,20)
uv("Upper lip",(0,-0.316,2.045),(0.055,0.018,0.014),lip,32,16)
uv("Lower lip",(0,-0.315,2.028),(0.045,0.016,0.012),lip,32,16)

# Clothing silhouette shells are separate fitted blockout surfaces, to be refined after proportions approval.
uv("Yellow T-shirt blockout",(0,-0.006,1.43),(0.405,0.275,0.31),shirt)
uv("Blue jeans pelvis blockout",(0,0.004,0.99),(0.355,0.255,0.205),denim)
for s in (-1,1):
    uv("Denim leg "+str(s),(s*0.18,0.008,0.57),(0.155,0.205,0.43),denim)
    uv("Ivory sneaker "+str(s),(s*0.18,-0.075,0.105),(0.13,0.23,0.09),white)
    uv("Pink sneaker detail "+str(s),(s*0.18,-0.285,0.13),(0.035,0.012,0.025),pink)
# Head mass hair cap and side locks: large coherent forms, not spherical hair beads.
uv("Chestnut bob hair cap",(0,0.045,2.39),(0.325,0.285,0.245),hair)
uv("Chestnut bob rear mass",(0,0.19,2.18),(0.30,0.16,0.34),hair)
for s in (-1,1):
    uv("Bob side lock "+str(s),(s*0.265,0.045,2.16),(0.105,0.16,0.30),hair)
    # Integrated stylized eye placement for proportion checks.
    uv("Hazel eye "+str(s),(s*0.115,-0.285,2.20),(0.052,0.026,0.065),eye,32,20)

# Studio world and orthographic cameras for consistent turnaround views.
scene=bpy.context.scene; scene.render.engine="BLENDER_EEVEE_NEXT"
scene.render.resolution_x=720; scene.render.resolution_y=900; scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"; scene.view_settings.view_transform="Standard"
scene.render.film_transparent=False
world=bpy.data.worlds.new("ARASH neutral studio"); world.use_nodes=True
world.node_tree.nodes["Background"].inputs["Color"].default_value=(0.12,0.14,0.19,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.7; scene.world=world
def area(name, loc, power, size):
    bpy.ops.object.light_add(type="AREA", location=loc); l=bpy.context.object; l.name=name
    l.data.energy=power; l.data.shape="DISK"; l.data.size=size
    l.rotation_euler=(Vector((0,0,1.4))-l.location).to_track_quat("-Z","Y").to_euler()
area("Key softbox",(3,-4,5),850,4); area("Fill softbox",(-4,-2,2.8),550,3); area("Rim",(1,3,4),950,3)
bpy.ops.object.camera_add(location=(0,-7,1.45)); cam=bpy.context.object; scene.camera=cam
cam.data.type="ORTHO"; cam.data.ortho_scale=3.12
def aim(camera, target): camera.rotation_euler=(Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
views=[("front",(0,-7,1.45)),("three_quarter",(4,-6,1.55)),("side",(7,0,1.45)),("back",(0,7,1.45))]
for name,loc in views:
    cam.location=loc; aim(cam,(0,0,1.42))
    scene.render.filepath=os.path.join(OUT,name+".png")
    bpy.ops.render.render(write_still=True)
# Save editable base scene and the continuous body mesh.
cam.location=(0,-7,1.45); aim(cam,(0,0,1.42))
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_BLOCKOUT.blend"))
print("ARASH_STAGE1_BLOCKOUT=SUCCESS")
print("ARASH_STAGE1_VIEWS=4")
