# ARASH organic base body: unified voxel-remeshed surface with armature weights.
# Blender 4.2. A concrete prototype upgrade; clothing/hair/face details remain separate.
import bpy, math, os
from mathutils import Vector

rig=bpy.data.objects.get("ARASH_CHARACTER_RIG")
if rig is None or rig.type!="ARMATURE":
    raise RuntimeError("ARASH_CHARACTER_RIG missing")

# Remove only the old disconnected skin/body primitives. Keep clothes, hair and face details.
remove_prefixes=("ARASH_NECK","ARASH_HEAD","ARASH_EAR","ARASH_FOREARM_",
                 "ARASH_LOWER_LEG_","ARASH_PALM_")
for ob in list(bpy.data.objects):
    if ob.name=="ARASH_BODY_TORSO" or ob.name.startswith(remove_prefixes):
        bpy.data.objects.remove(ob,do_unlink=True)

skin=bpy.data.materials.get("ARASH V2 | warm peach skin")
if skin is None:
    skin=bpy.data.materials.new("ARASH V2 | warm peach skin")
    skin.diffuse_color=(0.72,0.39,0.27,1)

parts=[]
def blob(name,loc,scale):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=loc)
    ob=bpy.context.object; ob.name=name; ob.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    parts.append(ob)

def limb(name,a,b,r1,r2):
    a=Vector(a); b=Vector(b); axis=b-a
    steps=max(3,int(axis.length/0.055))
    for i in range(steps+1):
        t=i/steps; p=a.lerp(b,t); rad=r1*(1-t)+r2*t
        blob(name+"_"+str(i),p,(rad,rad*0.88,rad))

# Organic torso and pelvis, neck and head volumes. Voxel remesh fuses overlaps.
blob("skin_pelvis",(0,0,0.94),(0.235,0.155,0.19))
blob("skin_waist",(0,0,1.15),(0.235,0.155,0.22))
blob("skin_ribcage",(0,0,1.39),(0.295,0.18,0.255))
blob("skin_shoulder_bridge",(0,0,1.54),(0.32,0.16,0.13))
limb("skin_neck",(0,0,1.53),(0,0,1.83),0.095,0.085)
blob("skin_head",(0,-0.005,2.035),(0.245,0.205,0.292))
for s in (-1,1):
    # Arms follow the existing horizontal neutral rig; smooth taper at elbow/wrist.
    limb("skin_upper_arm_"+str(s),(s*0.25,0,1.53),(s*0.49,0,1.50),0.092,0.070)
    limb("skin_forearm_"+str(s),(s*0.49,0,1.50),(s*0.82,-0.005,1.32),0.069,0.046)
    blob("skin_hand_"+str(s),(s*0.865,-0.01,1.30),(0.062,0.043,0.055))
    # Legs under the jeans and lower legs; feet are covered by sneakers.
    limb("skin_thigh_"+str(s),(s*0.15,0,0.91),(s*0.17,0,0.55),0.115,0.092)
    limb("skin_shin_"+str(s),(s*0.17,0,0.55),(s*0.18,0,0.18),0.082,0.060)

# Join source volumes, then voxel-remesh to one continuous organic surface.
bpy.ops.object.select_all(action="DESELECT")
for ob in parts: ob.select_set(True)
bpy.context.view_layer.objects.active=parts[0]
bpy.ops.object.join()
body=bpy.context.object; body.name="ARASH_BODY_UNIFIED_SKIN"
body.data.materials.clear(); body.data.materials.append(skin)
rem=body.modifiers.new("Fuse organic anatomy","REMESH")
rem.mode="VOXEL"
rem.voxel_size=0.018
rem.use_smooth_shade=True
bpy.context.view_layer.objects.active=body
bpy.ops.object.modifier_apply(modifier=rem.name)
sm=body.modifiers.new("Anatomy surface smoothing","SMOOTH")
sm.factor=1.15; sm.iterations=5
bpy.ops.object.modifier_apply(modifier=sm.name)
for poly in body.data.polygons: poly.use_smooth=True

# Weighted skinning: each vertex is smoothly blended between its two nearest
# deform-bone segments. This is a functional base weighting pass, to be refined
# with shoulder/hip corrective shapes after deformation tests.
segments=[
 ("root",(0,0,0.05),(0,0,0.95)),
 ("spine",(0,0,0.95),(0,0,1.65)),
 ("neck",(0,0,1.65),(0,0,1.82)),
 ("head",(0,0,1.82),(0,0,2.25)),
 ("upper_arm.L",(0,0,1.55),(0.48,0,1.55)),
 ("forearm.L",(0.48,0,1.55),(0.86,0,1.55)),
 ("hand.L",(0.86,0,1.55),(1.02,0,1.55)),
 ("upper_arm.R",(0,0,1.55),(-0.48,0,1.55)),
 ("forearm.R",(-0.48,0,1.55),(-0.86,0,1.55)),
 ("hand.R",(-0.86,0,1.55),(-1.02,0,1.55)),
 ("thigh.L",(0.16,0,0.95),(0.18,0,0.52)),
 ("shin.L",(0.18,0,0.52),(0.18,0,0.12)),
 ("thigh.R",(-0.16,0,0.95),(-0.18,0,0.52)),
 ("shin.R",(-0.18,0,0.52),(-0.18,0,0.12)),
]
groups={n:body.vertex_groups.new(name=n) for n,_,_ in segments}
def segdist(p,a,b):
    ab=b-a
    t=max(0.0,min(1.0,(p-a).dot(ab)/(ab.length_squared or 1.0)))
    return (p-(a+t*ab)).length
prepared=[(n,Vector(a),Vector(b)) for n,a,b in segments]
for v in body.data.vertices:
    p=body.matrix_world @ v.co
    ranked=sorted((segdist(p,a,b),n) for n,a,b in prepared)[:2]
    d0,n0=ranked[0]; d1,n1=ranked[1]
    # Inverse-distance blend, with a small floor to avoid singular weights.
    w0=1.0/max(d0,0.025); w1=1.0/max(d1,0.025); total=w0+w1
    groups[n0].add([v.index],w0/total,"REPLACE")
    groups[n1].add([v.index],w1/total,"REPLACE")
arm=body.modifiers.new("ARASH deform rig","ARMATURE")
arm.object=rig
arm.use_deform_preserve_volume=True
body.parent=rig
body["arash_mesh_type"]="single_voxel_remeshed_skin"
body["arash_skinning"]="two-nearest-bone blended weights"
body["arash_quality_status"]="prototype_requires_pose_validation"
rig["arash_unified_skin_mesh"]=True
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True); bpy.context.view_layer.objects.active=body
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH_UNIFIED_SKIN_VERTICES="+str(len(body.data.vertices)))
print("ARASH_WEIGHTED_SKIN_BONES="+str(len(groups)))
print("ARASH_UNIFIED_SKIN_BUILD=SUCCESS")
