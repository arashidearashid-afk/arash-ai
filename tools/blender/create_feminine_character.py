# ARASH feminine stylized character pass.
# Replaces the placeholder mannequin meshes with a detailed, fully clothed cartoon girl.
# Keeps the existing ARASH_CHARACTER_RIG and its animation actions.
import bpy, math, os
from mathutils import Vector

rig = bpy.data.objects.get("ARASH_CHARACTER_RIG")
if rig is None or rig.type != "ARMATURE":
    raise RuntimeError("ARASH_CHARACTER_RIG is required")

# Remove only the previous visible body meshes; preserve armature, actions, camera and lights.
for obj in list(bpy.data.objects):
    if obj.type == "MESH" and obj.name not in {"ARASH_PREVIEW_GROUND"}:
        bpy.data.objects.remove(obj, do_unlink=True)

def mat(name, color, rough=0.48, metallic=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metallic
    return m

skin = mat("ARASH_GIRL_WARM_SKIN", (0.72,0.43,0.29))
hair = mat("ARASH_GIRL_DARK_CHESTNUT_HAIR", (0.095,0.027,0.018), 0.3)
shirt = mat("ARASH_GIRL_YELLOW_TSHIRT", (0.98,0.66,0.08))
skirt = mat("ARASH_GIRL_BLUE_DENIM", (0.035,0.12,0.34))
white = mat("ARASH_GIRL_SNEAKERS", (0.88,0.9,0.92))
iris = mat("ARASH_GIRL_HAZEL_EYES", (0.22,0.095,0.025), 0.24)
black = mat("ARASH_GIRL_PUPILS", (0.012,0.008,0.006), 0.2)
pink = mat("ARASH_GIRL_CHEEKS", (0.85,0.22,0.2))
gold = mat("ARASH_GIRL_EARRINGS", (0.95,0.58,0.08), 0.25, 0.65)

def uv(name, loc, scale, material, bone="spine", seg=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    # Keep the part in its authored world position when attaching to a pose bone.
    world_matrix=o.matrix_world.copy()
    o.parent=rig; o.parent_type="BONE"; o.parent_bone=bone
    bone_matrix=rig.matrix_world @ rig.pose.bones[bone].matrix
    o.matrix_parent_inverse=bone_matrix.inverted()
    o.matrix_world=world_matrix
    for p in o.data.polygons: p.use_smooth=True
    return o

def capsule(name,a,b,r,material,bone="spine",r2=None):
    a,b=Vector(a),Vector(b); d=b-a
    o=uv(name,(a+b)/2,(r,r if r2 is None else r2,d.length/2+r*0.25),material,bone)
    o.rotation_mode="QUATERNION"; o.rotation_quaternion=d.to_track_quat("Z","Y")
    return o

# Body silhouette and clothing.
uv("Girl torso",(0,0,1.34),(0.31,0.205,0.39),shirt,"spine")
uv("Girl waist",(0,0,1.02),(0.245,0.18,0.19),shirt,"root")
uv("Denim waist",(0,0,0.94),(0.285,0.205,0.17),skirt,"root")
uv("Girl neck",(0,0,1.75),(0.105,0.105,0.14),skin,"neck")
uv("Girl face",(0,-0.005,2.04),(0.255,0.22,0.30),skin,"head")
# Hair cap, long side locks and rear volume.
uv("Hair crown",(0,0.035,2.235),(0.265,0.235,0.17),hair,"head")
uv("Hair back",(0,0.15,2.02),(0.265,0.14,0.34),hair,"head")
for s in (-1,1):
    capsule("Long hair lock "+str(s),(s*0.205,0.025,2.18),(s*0.23,0.07,1.72),0.075,hair,"head")
    for j in range(5):
        z=2.22-j*0.105
        x=s*(0.20+0.025*math.sin(j*1.3))
        uv("Hair curl %s %s"%(s,j),(x,0.005,z),(0.105,0.12,0.095),hair,"head",24,16)
    uv("Ear "+str(s),(s*0.245,-0.01,2.01),(0.055,0.045,0.075),skin,"head",20,12)
    uv("Gold earring "+str(s),(s*0.255,-0.055,1.94),(0.025,0.018,0.035),gold,"head",16,10)
    uv("Eye white "+str(s),(s*0.092,-0.207,2.075),(0.073,0.030,0.092),white,"head")
    uv("Iris "+str(s),(s*0.092,-0.238,2.072),(0.039,0.018,0.052),iris,"head",24,16)
    uv("Pupil "+str(s),(s*0.092,-0.254,2.072),(0.020,0.011,0.034),black,"head",20,12)
    uv("Cheek "+str(s),(s*0.155,-0.192,1.985),(0.045,0.012,0.022),pink,"head",20,12)
# Fringe over forehead.
for i,x in enumerate((-0.16,-0.08,0,0.08,0.16)):
    uv("Bangs "+str(i),(x,-0.185,2.245-abs(x)*0.22),(0.075,0.065,0.105),hair,"head",24,16)
# Nose and friendly curved smile represented by a small warm detail.
uv("Nose",(0,-0.226,2.015),(0.028,0.035,0.035),skin,"head",20,12)
capsule("Smile",( -0.065,-0.219,1.955),(0.065,-0.219,1.955),0.012,pink,"head")
# Anime facial finish: layered brows, catchlights, eyelids, nose and shaped smile.
for s in (-1,1):
    uv("Eye catchlight "+str(s),(s*0.078,-0.269,2.105),(0.014,0.008,0.018),white,"head",16,10)
    capsule("Upper eyelid "+str(s),(s*0.025,-0.245,2.145),(s*0.16,-0.235,2.135),0.012,hair,"head")
    capsule("Anime eyebrow "+str(s),(s*0.035,-0.205,2.205),(s*0.155,-0.195,2.195),0.018,hair,"head")
    uv("Soft cheek "+str(s),(s*0.16,-0.207,1.985),(0.052,0.012,0.025),pink,"head",24,16)
uv("Nose bridge",(0,-0.226,2.035),(0.022,0.027,0.055),skin,"head",24,16)
uv("Nose tip",(0,-0.25,2.005),(0.030,0.022,0.022),skin,"head",24,16)
capsule("Lower lip",(-0.035,-0.232,1.945),(0.035,-0.232,1.945),0.012,pink,"head")
# Blue denim trouser legs replace the skirt silhouette with articulated forms.
for s in (-1,1):
    capsule("Denim upper leg "+str(s),(s*0.15,0,0.93),(s*0.18,0,0.53),0.145,skirt,"thigh.L" if s>0 else "thigh.R")
    capsule("Denim lower leg "+str(s),(s*0.18,0,0.53),(s*0.18,0,0.19),0.105,skirt,"shin.L" if s>0 else "shin.R")
# T-shirt hem and sleeve seams add readable garment structure.
for s in (-1,1):
    capsule("Tshirt sleeve seam "+str(s),(s*0.24,-0.01,1.56),(s*0.36,-0.01,1.55),0.012,gold,"spine")
# Arms, hands and five visible fingers per hand.
for s in (-1,1):
    capsule("Upper sleeve "+str(s),(s*0.25,0,1.57),(s*0.48,0,1.52),0.12,shirt,"upper_arm.L" if s>0 else "upper_arm.R")
    capsule("Forearm "+str(s),(s*0.48,0,1.52),(s*0.83,-0.015,1.32),0.075,skin,"forearm.L" if s>0 else "forearm.R")
    uv("Palm "+str(s),(s*0.87,-0.02,1.28),(0.085,0.055,0.075),skin,"hand.L" if s>0 else "hand.R")
    for j in range(5):
        x=s*(0.82+j*0.027)
        capsule("Finger %s %s"%(s,j),(x,-0.035,1.26),(x+s*0.012,-0.04,1.19-(j%2)*0.025),0.014,skin,"hand.L" if s>0 else "hand.R")
# Legs, socks and shoes.
for s in (-1,1):
    # Skin is visible only at the ankle; denim forms the full trouser silhouette.
    uv("Sock "+str(s),(s*0.18,-0.005,0.16),(0.105,0.11,0.12),white,"shin.L" if s>0 else "shin.R")
    uv("Sneaker "+str(s),(s*0.18,-0.105,0.075),(0.14,0.25,0.085),white,"foot.L" if s>0 else "foot.R")
    uv("Pink sneaker star "+str(s),(s*0.18,-0.235,0.09),(0.035,0.012,0.035),pink,"foot.L" if s>0 else "foot.R",16,10)
# Soft studio materials and camera framing remain compatible with existing render setup.
scene=bpy.context.scene
scene.render.resolution_x=720; scene.render.resolution_y=1280; scene.render.resolution_percentage=100
scene.view_settings.view_transform="Standard"
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH_FEMININE_CARTOON_CHARACTER_CREATED=1")
