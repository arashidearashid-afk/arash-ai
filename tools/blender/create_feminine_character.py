# ARASH ANIMATION ENGINE — unified stylized character v2
# Blender 4.2 | procedural loft meshes, layered hair, facial details, bone attachment.
# This replaces the old sphere/capsule mannequin pass. It is a stylized base mesh,
# not a claim of photorealism; inspect the rendered turntable before adding motion.
import bpy, math, os
from mathutils import Vector

rig = bpy.data.objects.get("ARASH_CHARACTER_RIG")
if rig is None or rig.type != "ARMATURE":
    raise RuntimeError("ARASH_CHARACTER_RIG is required")

for obj in list(bpy.data.objects):
    if obj.type == "MESH" and obj.name != "ARASH_PREVIEW_GROUND":
        bpy.data.objects.remove(obj, do_unlink=True)
    elif obj.type == "CURVE" and obj.name.startswith("ARASH_HAIR_"):
        bpy.data.objects.remove(obj, do_unlink=True)

def material(name, color, rough=0.42, metallic=0.0, subsurface=0.0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Roughness"].default_value=rough
    bs.inputs["Metallic"].default_value=metallic
    if "Subsurface Weight" in bs.inputs: bs.inputs["Subsurface Weight"].default_value=subsurface
    return m

skin=material("ARASH V2 | warm peach skin",(0.72,0.39,0.27),0.48,0,0.08)
hair=material("ARASH V2 | chestnut hair",(0.075,0.022,0.012),0.27)
hair_hi=material("ARASH V2 | hair highlights",(0.22,0.075,0.028),0.3)
shirt=material("ARASH V2 | golden yellow cotton",(0.98,0.57,0.055),0.72)
denim=material("ARASH V2 | indigo denim",(0.025,0.085,0.24),0.78)
white=material("ARASH V2 | sneaker ivory",(0.88,0.9,0.92),0.35)
pink=material("ARASH V2 | soft rose",(0.82,0.22,0.25),0.45)
eye_white=material("ARASH V2 | eye ivory",(0.96,0.94,0.88),0.22)
iris=material("ARASH V2 | warm brown iris",(0.24,0.09,0.025),0.22)
pupil=material("ARASH V2 | pupil",(0.008,0.006,0.008),0.12)
gold=material("ARASH V2 | warm gold",(0.82,0.43,0.055),0.25,0.65)

def attach(obj,bone):
    world=obj.matrix_world.copy()
    obj.parent=rig; obj.parent_type="BONE"; obj.parent_bone=bone
    obj.matrix_parent_inverse=(rig.matrix_world @ rig.pose.bones[bone].matrix).inverted()
    obj.matrix_world=world
    return obj

def loft(name, rings, mat, bone, sides=24):
    # Each ring: (center_x, center_y, center_z, radius_x, radius_y)
    verts=[]; faces=[]
    for cx,cy,cz,rx,ry in rings:
        for j in range(sides):
            a=2*math.pi*j/sides
            verts.append((cx+rx*math.cos(a),cy+ry*math.sin(a),cz))
    for k in range(len(rings)-1):
        for j in range(sides):
            a=k*sides+j; b=k*sides+(j+1)%sides
            faces.append((a,b,b+sides,a+sides))
    faces.append(tuple(range(sides-1,-1,-1)))
    start=(len(rings)-1)*sides
    faces.append(tuple(start+j for j in range(sides)))
    me=bpy.data.meshes.new(name+"_mesh"); me.from_pydata(verts,[],faces); me.materials.append(mat); me.update()
    ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth=True
    attach(ob,bone)
    bevel=ob.modifiers.new("Soft silhouette","SUBSURF"); bevel.levels=2; bevel.render_levels=2
    return ob

def ellipsoid(name,loc,scale,mat,bone,seg=40,rings=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=rings,location=loc)
    ob=bpy.context.object; ob.name=name; ob.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(mat)
    for p in ob.data.polygons:p.use_smooth=True
    return attach(ob,bone)

def strand(name, points, bevel, mat, bone="head"):
    cu=bpy.data.curves.new(name,"CURVE"); cu.dimensions="3D"; cu.resolution_u=16
    cu.bevel_depth=bevel; cu.bevel_resolution=4
    sp=cu.splines.new("BEZIER"); sp.bezier_points.add(len(points)-1)
    for bp,co in zip(sp.bezier_points,points):
        bp.co=co; bp.handle_left_type="AUTO"; bp.handle_right_type="AUTO"
    ob=bpy.data.objects.new(name,cu); bpy.context.collection.objects.link(ob); cu.materials.append(mat)
    attach(ob,bone); return ob

# Smooth torso and clothing silhouettes made from ring-based meshes.
loft("ARASH_BODY_TORSO",[
 (0,0,0.99,.22,.15),(0,0,1.08,.27,.17),(0,0,1.23,.31,.19),
 (0,0,1.40,.34,.20),(0,0,1.53,.29,.17),(0,0,1.62,.19,.14)],shirt,"spine",32)
loft("ARASH_NECK",[(0,0,1.62,.09,.085),(0,0,1.72,.085,.08),(0,0,1.82,.095,.09)],skin,"neck",24)
# Head: shaped oval, slightly tapered jaw.
ellipsoid("ARASH_HEAD",(0,-.015,2.035),(.255,.215,.305),skin,"head",48,32)
# Ears
for s in (-1,1):
    ellipsoid("ARASH_EAR",(s*.245,-.005,2.02),(.052,.045,.078),skin,"head")
# Eyes with layered iris, pupil and catchlights, placed on front (-Y).
for s in (-1,1):
    x=s*.092
    ellipsoid("ARASH_EYE_WHITE",(x,-.207,2.075),(.071,.027,.087),eye_white,"head")
    ellipsoid("ARASH_IRIS",(x,-.232,2.072),(.039,.016,.052),iris,"head",32,20)
    ellipsoid("ARASH_PUPIL",(x,-.246,2.072),(.019,.009,.032),pupil,"head",24,16)
    ellipsoid("ARASH_EYE_GLINT",(x-.012,-.255,2.095),(.009,.005,.012),eye_white,"head",16,12)
    strand("ARASH_BROW",[(x-.052,-.207,2.18),(x,-.222,2.195),(x+.052,-.207,2.18)],.009,hair)
    ellipsoid("ARASH_CHEEK",(s*.15,-.194,1.985),(.046,.012,.021),pink,"head",24,16)
# Nose bridge and tip; subtle lips.
ellipsoid("ARASH_NOSE_BRIDGE",(0,-.213,2.025),(.021,.026,.057),skin,"head")
ellipsoid("ARASH_NOSE_TIP",(0,-.239,1.997),(.027,.024,.021),skin,"head")
strand("ARASH_UPPER_LIP",[(-.045,-.218,1.94),(0,-.23,1.946),(.045,-.218,1.94)],.008,pink)
strand("ARASH_LOWER_LIP",[(-.03,-.219,1.932),(0,-.226,1.928),(.03,-.219,1.932)],.006,pink)

# Layered hair cap plus long, tapered flowing locks (curves rather than bead clusters).
ellipsoid("ARASH_HAIR_CROWN",(0,.035,2.235),(.272,.235,.19),hair,"head",48,32)
ellipsoid("ARASH_HAIR_BACK",(0,.135,2.02),(.268,.13,.34),hair,"head",40,28)
for s in (-1,1):
    strand("ARASH_HAIR_SIDE_"+str(s),[(s*.205,-.015,2.20),(s*.255,.005,2.02),(s*.245,.035,1.82),(s*.205,.04,1.66)],.067,hair)
    strand("ARASH_HAIR_GLOSS_"+str(s),[(s*.225,-.065,2.16),(s*.265,-.025,1.99),(s*.25,.005,1.82)],.012,hair_hi)
# Swept fringe locks across forehead.
for i,x in enumerate([-.19,-.12,-.045,.045,.12,.19]):
    strand("ARASH_HAIR_BANG_"+str(i),[(x*.72,-.16,2.34),(x,-.22,2.27),(x*1.08,-.225,2.16+abs(x)*.08)],.045,hair)

# Denim shorts/trouser base and shaped articulated legs.
loft("ARASH_DENIM_HIPS",[(0,0,.84,.255,.17),(0,0,.94,.27,.18),(0,0,1.02,.245,.16)],denim,"root",32)
for s in (-1,1):
    bone="thigh.L" if s>0 else "thigh.R"
    shin="shin.L" if s>0 else "shin.R"
    foot="foot.L" if s>0 else "foot.R"
    loft("ARASH_DENIM_THIGH_"+str(s),[(s*.145,0,.88,.13,.145),(s*.16,0,.73,.125,.13),(s*.17,0,.56,.105,.11)],denim,bone,24)
    loft("ARASH_LOWER_LEG_"+str(s),[(s*.17,0,.56,.105,.11),(s*.18,0,.39,.09,.095),(s*.18,0,.19,.075,.08)],skin,shin,24)
    ellipsoid("ARASH_SNEAKER_"+str(s),(s*.18,-.10,.085),(.125,.22,.075),white,foot)
    strand("ARASH_SHOE_LACE_"+str(s),[(s*.18-.05,-.27,.12),(s*.18,-.285,.13),(s*.18+.05,-.27,.12)],.009,gold,foot)

# Arms are shaped lofts, attached to the existing shoulder/forearm/hand bones.
for s in (-1,1):
    side="L" if s>0 else "R"
    arm="upper_arm."+side; fore="forearm."+side; hand="hand."+side
    loft("ARASH_SLEEVE_"+side,[(s*.25,0,1.55,.105,.12),(s*.38,0,1.54,.105,.115),(s*.49,0,1.51,.085,.09)],shirt,arm,24)
    loft("ARASH_FOREARM_"+side,[(s*.49,0,1.51,.072,.075),(s*.65,-.005,1.42,.065,.067),(s*.82,-.012,1.33,.052,.055)],skin,fore,24)
    ellipsoid("ARASH_PALM_"+side,(s*.87,-.015,1.30),(.065,.045,.075),skin,hand)
    for j in range(5):
        dx=(j-2)*.022
        strand("ARASH_FINGER_"+side+"_"+str(j),
          [(s*.87+dx,-.02,1.28),(s*.88+dx*1.2,-.035,1.225-(.012 if j in (0,4) else 0))],
          .012,skin,hand)

# T-shirt collar and subtle denim seams.
ellipsoid("ARASH_COLLAR",(0,-.155,1.59),(.12,.018,.045),gold,"spine",32,16)
for s in (-1,1):
    strand("ARASH_DENIM_SEAM_"+str(s),[(s*.13,-.145,.94),(s*.14,-.145,.82),(s*.15,-.14,.72)],.006,gold,"root")

scene=bpy.context.scene
scene.render.resolution_x=720; scene.render.resolution_y=1280; scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
# Save the rebuilt character asset for downstream IK/export/render steps.
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True); bpy.context.view_layer.objects.active=rig
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH_CHARACTER_V2_CREATED=1")
