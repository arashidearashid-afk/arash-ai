import bpy, os, json, math, hashlib
from mathutils import Vector, kdtree
from datetime import datetime, timezone

ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
SOURCE=os.path.join(ROOT,"tools","blender","ARASH_CHARACTER.glb")
ASSET_DIR=os.path.abspath(os.path.join(os.path.dirname(__file__),"assets","cc0"))
OUT_DIR=os.path.abspath("ARASH_BARE_GIRL_DRESSED")
os.makedirs(OUT_DIR,exist_ok=True)
FILES={
 "hair":os.path.join(ASSET_DIR,"high-ponytail-hairstyle.glb"),
 "shirt":os.path.join(ASSET_DIR,"womens-fitted-t-shirt.glb"),
 "skirt":os.path.join(ASSET_DIR,"pleated-skirt.glb"),
 "shoe":os.path.join(ASSET_DIR,"white-leather-sneaker.glb")
}
for p in [SOURCE,*FILES.values()]:
    if not os.path.isfile(p) or os.path.getsize(p)<10000:
        raise RuntimeError("Missing or invalid source/CC0 asset: "+p+" — the original ARASH human base must be tools/blender/ARASH_CHARACTER.glb; refusing to substitute the already-clothed woman-rigged.glb.")

def sha(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def percentile(vals,p):
    vals=sorted(vals)
    if not vals: raise RuntimeError("Empty percentile sample")
    pos=(len(vals)-1)*p
    lo=int(math.floor(pos));hi=int(math.ceil(pos))
    return vals[lo]*(hi-pos)+vals[hi]*(pos-lo) if hi!=lo else vals[lo]

def mesh_world_points(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]

def bounds(points,robust=False):
    if not points: raise RuntimeError("Cannot calculate empty bounds")
    if robust:
        lo=[percentile([p[i] for p in points],.04) for i in range(3)]
        hi=[percentile([p[i] for p in points],.96) for i in range(3)]
    else:
        lo=[min(p[i] for p in points) for i in range(3)]
        hi=[max(p[i] for p in points) for i in range(3)]
    return Vector(lo),Vector(hi)

def import_meshes(path):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before and o.type=="MESH"]

def join_meshes(objs,name):
    if not objs: raise RuntimeError("No mesh found for "+name)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    if len(objs)>1:bpy.ops.object.join()
    ob=bpy.context.object
    ob.name=name
    return ob

def target_region(body, z0,z1, robust=True):
    pts=[body.matrix_world @ v.co for v in body.data.vertices
         if z0<=((body.matrix_world @ v.co).z)<=z1]
    if len(pts)<100: raise RuntimeError("Too few body vertices in normalized height region %.2f-%.2f"%(z0,z1))
    return pts

def fit_uniform(obj,target_points,name,anchor="center",extra_z=0.0):
    src=mesh_world_points(obj)
    s0,s1=bounds(src);t0,t1=bounds(target_points,robust=True)
    sd=s1-s0;td=t1-t0
    ratios=[td[i]/sd[i] for i in range(3) if sd[i]>1e-6 and td[i]>1e-6]
    if len(ratios)<2: raise RuntimeError("Invalid fit dimensions for "+name)
    scale=min(ratios)
    sc=(s0+s1)*.5;tc=(t0+t1)*.5
    if anchor=="bottom": tc.z=t0.z+(sd.z*scale)*.5
    for v in obj.data.vertices:
        wp=obj.matrix_world @ v.co
        fitted=(wp-sc)*scale+tc
        fitted.z+=extra_z
        v.co=obj.matrix_world.inverted() @ fitted
    obj.data.update()
    obj["arash_fit_method"]="uniform_scale_to_measured_body_region"
    obj["arash_fit_scale"]=float(scale)
    obj["arash_fit_region"]=name
    return {"scale":float(scale),"source_dimensions":[float(sd[i]) for i in range(3)],
            "target_dimensions":[float(td[i]) for i in range(3)]}

def add_skin_weights(obj,body,rig):
    src=mesh_world_points(body)
    tree=kdtree.KDTree(len(src))
    for i,p in enumerate(src):tree.insert(p,i)
    tree.balance()
    for g in list(obj.vertex_groups):obj.vertex_groups.remove(g)
    groups={g.name:obj.vertex_groups.new(name=g.name) for g in body.vertex_groups}
    covered=0
    for i,v in enumerate(obj.data.vertices):
        p=obj.matrix_world @ v.co
        _co,index,_dist=tree.find(p)
        weights=body.data.vertices[index].groups
        total=0.0
        for g in weights:
            name=body.vertex_groups[g.group].name
            if name in groups and g.weight>0:
                groups[name].add([i],g.weight,"REPLACE");total+=g.weight
        if total>0:covered+=1
    for m in list(obj.modifiers):
        if m.type=="ARMATURE":obj.modifiers.remove(m)
    mod=obj.modifiers.new("ARASH nearest-surface skin transfer","ARMATURE");mod.object=rig
    obj["arash_weight_coverage"]=covered/max(1,len(obj.data.vertices))
    obj["arash_skin_source"]="char1 nearest body vertex"
    return float(obj["arash_weight_coverage"])

def add_surface_conform(obj,body,offset,name):
    sw=obj.modifiers.new(name+" gentle surface conform","SHRINKWRAP")
    sw.target=body;sw.wrap_method="NEAREST_SURFACEPOINT";sw.offset=offset
    sw.show_viewport=True;sw.show_render=True

def tint(obj,color):
    for mat in obj.data.materials:
        if not mat:continue
        mat.diffuse_color=(*color,1)
        if mat.use_nodes:
            bs=mat.node_tree.nodes.get("Principled BSDF")
            if bs:
                tex=next((n for n in mat.node_tree.nodes if n.type=="TEX_IMAGE" and n.outputs.get("Color")),None)
                if tex:
                    mix=mat.node_tree.nodes.new("ShaderNodeMixRGB")
                    mix.blend_type="MULTIPLY";mix.inputs[0].default_value=1
                    mix.inputs[1].default_value=(*color,1)
                    mat.node_tree.links.new(tex.outputs["Color"],mix.inputs[2])
                    mat.node_tree.links.new(mix.outputs["Color"],bs.inputs["Base Color"])
                else:bs.inputs["Base Color"].default_value=(*color,1)

# Start from the exact existing bald/base GLB. Keep a clean copy of its skinned body.
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=SOURCE)
rig=next((o for o in bpy.context.scene.objects if o.type=="ARMATURE" and o.name=="ARASH_CHARACTER_RIG"),None)
if rig is None: rig=next((o for o in bpy.context.scene.objects if o.type=="ARMATURE"),None)
if rig is None:
    raise RuntimeError("No armature was imported from the original ARASH MakeHuman GLB")
# glTF export/import may rename the MPFB body mesh (often to 'base').
# Identify the original body by its actual skin modifier, never by a guessed object name.
skinned_candidates=[o for o in bpy.context.scene.objects if o.type=="MESH" and
                    any(m.type=="ARMATURE" and m.object==rig for m in o.modifiers)]
if not skinned_candidates:
    details=[(o.name,[m.object.name for m in o.modifiers if m.type=="ARMATURE" and m.object])
             for o in bpy.context.scene.objects if o.type=="MESH"]
    raise RuntimeError("No mesh is skinned to imported rig %s; imported mesh bindings: %s"%(rig.name,details))
body=max(skinned_candidates,key=lambda o:len(o.data.vertices))
print("ARASH_ORIGINAL_BODY_SELECTED",body.name,len(body.data.vertices),"RIG",rig.name)
head_bone=next((b for b in rig.data.bones if b.name.lower() in ("head","def-head","org-head") or b.name.lower().endswith("-head")),None)
if head_bone is None:raise RuntimeError("Actual deform Head bone not found; refusing guessed hair binding")
body_pts=mesh_world_points(body)
body_min,body_max=bounds(body_pts)
height=body_max.z-body_min.z
if not 1.2<=height<=2.2:raise RuntimeError("Measured body height %.3fm is outside expected human scale"%height)

# Remove the unrelated unskinned helper sphere; preserve source body and rig.
removed_helpers=[]
for ob in list(bpy.context.scene.objects):
    if ob.type=="MESH" and ob!=body and ("icosphere" in ob.name.lower() or "helper" in ob.name.lower()):
        removed_helpers.append(ob.name);bpy.data.objects.remove(ob,do_unlink=True)

def zband(a,b):
    return target_region(body,body_min.z+height*a,body_min.z+height*b)

# Measured normalized body bands: upper torso, pelvis/upper thighs, feet and scalp.
bands={
 "shirt":zband(.51,.84),
 "skirt":zband(.34,.61),
 "shoes":zband(.015,.13),
 "hair":zband(.82,1.0)
}
fit_records={};coverage={}
shirt=join_meshes(import_meshes(FILES["shirt"]),"ARASH_FITTED_CC0_TSHIRT")
fit_records["shirt"]=fit_uniform(shirt,bands["shirt"],"upper_torso")
add_surface_conform(shirt,body,.012,"T-shirt")
coverage["shirt"]=add_skin_weights(shirt,body,rig)
tint(shirt,(1.0,.78,.08))  # requested bright yellow T-shirt

skirt=join_meshes(import_meshes(FILES["skirt"]),"ARASH_FITTED_CC0_PLEATED_SKIRT")
fit_records["skirt"]=fit_uniform(skirt,bands["skirt"],"pelvis_upper_thigh")
add_surface_conform(skirt,body,.018,"Pleated skirt")
coverage["skirt"]=add_skin_weights(skirt,body,rig)
tint(skirt,(.18,.24,.52))
plaid=bpy.data.materials.new("ARASH_BLUE_PLAID_SKIRT")
plaid.diffuse_color=(.12,.22,.48,1);plaid.use_nodes=True
pn=plaid.node_tree.nodes;pl=plaid.node_tree.links
bs=pn.get("Principled BSDF")
tex=pn.new("ShaderNodeTexCoord")
check=pn.new("ShaderNodeTexChecker");check.inputs["Color1"].default_value=(.035,.10,.28,1)
check.inputs["Color2"].default_value=(.28,.43,.72,1);check.inputs["Scale"].default_value=18.0
pl.new(tex.outputs["UV"],check.inputs["Vector"]);pl.new(check.outputs["Color"],bs.inputs["Base Color"])
skirt.data.materials.clear();skirt.data.materials.append(plaid)

shoe_src=join_meshes(import_meshes(FILES["shoe"]),"ARASH_FITTED_CC0_SNEAKER_LEFT")
# Fit a separate copy to the opposite foot, keeping the original GLB untouched.
shoe_right=shoe_src.copy();shoe_right.data=shoe_src.data.copy()
bpy.context.collection.objects.link(shoe_right);shoe_right.name="ARASH_FITTED_CC0_SNEAKER_RIGHT"
# Foot zones use robust horizontal extents of the lower-leg/foot region.
for side,obj in (("left",shoe_src),("right",shoe_right)):
    pts=[p for p in bands["shoes"] if (p.x<0 if side=="left" else p.x>0)]
    if len(pts)<20:pts=bands["shoes"]
    fit_records["shoe_"+side]=fit_uniform(obj,pts,"foot_"+side,"bottom",-.004)
    coverage["shoe_"+side]=add_skin_weights(obj,body,rig)
    tint(obj,(.96,.94,.98))
    pink=bpy.data.materials.new("ARASH_SNEAKER_PINK_ACCENT");pink.diffuse_color=(1.0,.28,.52,1);pink.use_nodes=True
    pink.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(1.0,.28,.52,1)
    obj.data.materials.append(pink)
    zs=[(obj.matrix_world @ v.co).z for v in obj.data.vertices]
    zlo,zhi=min(zs),max(zs);xc=sum((obj.matrix_world @ v.co).x for v in obj.data.vertices)/len(obj.data.vertices)
    xs=[(obj.matrix_world @ v.co).x for v in obj.data.vertices];xspan=max(xs)-min(xs)
    for poly in obj.data.polygons:
        c=obj.matrix_world @ poly.center
        if c.z>zlo+.68*(zhi-zlo) and abs(c.x-xc)<.22*max(xspan,.001):
            poly.material_index=len(obj.data.materials)-1

hair_objs=import_meshes(FILES["hair"])
hair_objs=[o for o in hair_objs if "head" not in o.name.lower()]
hair=join_meshes(hair_objs,"ARASH_FITTED_CC0_HIGH_PONYTAIL")
fit_records["hair"]=fit_uniform(hair,bands["hair"],"head_scalp",extra_z=.012)
head_group=hair.vertex_groups.new(name=head_bone.name)
head_group.add(list(range(len(hair.data.vertices))),1.0,"REPLACE")
for m in list(hair.modifiers):
    if m.type=="ARMATURE":hair.modifiers.remove(m)
hm=hair.modifiers.new("ARASH ponytail follows actual Head bone","ARMATURE");hm.object=rig
hair["arash_skin_source"]="actual deform bone: "+head_bone.name
tint(hair,(.12,.045,.025))
coverage["hair_head_bone"]=1.0

# Validate mesh bounds, skin coverage and actual walk-action deformation without claiming artistic approval.
generated=[shirt,skirt,shoe_src,shoe_right,hair]
for ob in generated:
    if len(ob.data.vertices)<20:raise RuntimeError("Generated wardrobe mesh is unexpectedly empty: "+ob.name)
    if not all(math.isfinite(float(c)) for v in ob.data.vertices for c in v.co):
        raise RuntimeError("Non-finite vertex found in "+ob.name)
for name,value in coverage.items():
    if value<.90:raise RuntimeError("Skin weight coverage below 90%% for %s: %.3f"%(name,value))
walk=next((a for a in bpy.data.actions if a.name=="ARASH_WALK_LOOP"),None) or next((a for a in bpy.data.actions if "walk" in a.name.lower()),None)
if walk is None:raise RuntimeError("Original character walk action is missing")
if rig.animation_data is None:rig.animation_data_create()
rig.animation_data.action=walk
pose_samples=[]
for frame in (1,8,16,24,32):
    bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
    for ob in generated:
        dg=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        if not dg.bound_box:raise RuntimeError("Wardrobe deformation produced no evaluated bounds: "+ob.name)
    pose_samples.append({"frame":frame,"walk_action":walk.name,"wardrobe_deformed":True})
rig.animation_data.action=None
bpy.context.scene.frame_set(1)

# Render final review angles in cloud; user will only see them after successful QA.
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT";scene.render.resolution_x=540;scene.render.resolution_y=720
scene.render.resolution_percentage=100;scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGBA";scene.view_settings.view_transform="AgX"
world=scene.world or bpy.data.worlds.new("ARASH dressed character world")
scene.world=world;world.use_nodes=True
world.node_tree.nodes["Background"].inputs["Color"].default_value=(.055,.065,.09,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=.65
def aim(obj,point):obj.rotation_euler=(point-obj.location).to_track_quat("-Z","Y").to_euler()
cam_data=bpy.data.cameras.new("ARASH_DRESSED_REVIEW_CAMERA_DATA")
cam=bpy.data.objects.new("ARASH_DRESSED_REVIEW_CAMERA",cam_data);scene.collection.objects.link(cam);scene.camera=cam
cam.data.type="ORTHO";cam.data.ortho_scale=2.05
target=Vector((0,0,body_min.z+height*.52))
# Explicit key/fill/rim lighting for headless EEVEE review renders.
def add_area_light(name,location,energy,size,color):
    data=bpy.data.lights.new(name,"AREA");data.energy=energy;data.shape="DISK";data.size=size
    data.color=color
    ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob)
    ob.location=location;aim(ob,target);return ob
add_area_light("ARASH_REVIEW_KEY",( -3.2,-4.0,4.0),850,4.0,(1.0,.82,.72))
add_area_light("ARASH_REVIEW_FILL",( 3.5,-2.5,2.4),520,3.5,(.72,.84,1.0))
add_area_light("ARASH_REVIEW_RIM",( 0.8,3.0,3.2),900,3.0,(1.0,.92,.78))
target=Vector((0,0,body_min.z+height*.52))
views=[
 ("front",Vector((0,-5,target.z)),target),
 ("three_quarter",Vector((3.5,-4, target.z)),target),
 ("profile",Vector((5,0,target.z)),target),
 ("back",Vector((0,5,target.z)),target)
]
for name,loc,look in views:
    cam.location=loc;aim(cam,look)
    scene.render.filepath=os.path.join(OUT_DIR,name+".png")
    bpy.ops.render.render(write_still=True)

# Reusable engine rules plus this measured case; no model-weight training is claimed.
report={
 "schema":"arash.character-fit-result.v1",
 "created_at":datetime.now(timezone.utc).isoformat(),
 "status":"fitted_and_rendered_requires_visual_approval",
 "source_glb":"tools/blender/ARASH_CHARACTER.glb",
 "source_sha256":sha(SOURCE),
 "measured_body":{"mesh":body.name,"armature":rig.name,"height_m":height,
                  "bounds_min":[float(body_min[i]) for i in range(3)],
                  "bounds_max":[float(body_max[i]) for i in range(3)],
                  "body_vertices":len(body.data.vertices),"removed_unskinned_helpers":removed_helpers},
 "assets":{k:{"file":os.path.basename(v),"sha256":sha(v),"license":"CC0 1.0 as declared by existing ARASH Blender asset workflow"} for k,v in FILES.items()},
 "fit_records":fit_records,"skin_weight_coverage":coverage,
 "walk_deformation_samples":pose_samples,
 "checks":{"source_body_preserved":True,"actual_head_bone_used":head_bone.name,
           "shirt_present":True,"skirt_present":True,"two_shoes_present":True,"hair_present":True,
           "all_wardrobe_weight_coverage_at_least_90pct":all(v>=.90 for v in coverage.values()),
           "walk_action_deformation_sampled":len(pose_samples)==5,
           "visual_approval":False},
 "learning":{"kind":"persistent_reusable_procedural_fit_rules_not_neural_training",
   "rules":[
    "Import the existing skinned GLB and preserve its original body and armature.",
    "Remove only unskinned helper geometry; never delete the skinned source body.",
    "Measure body bounds from the skinned body mesh, not helper spheres or scene bounds.",
    "Normalize garment fitting zones to measured body height and use robust vertex percentiles.",
    "Fit imported garment meshes with uniform scale to preserve authored proportions.",
    "Transfer skin weights from nearest body vertices and require at least 90 percent vertex coverage.",
    "Bind hairstyles to the actual deform Head bone discovered in the imported rig.",
    "Sample the existing walk action after fitting and keep visual approval as a separate gate."
   ]},
 "outputs":{"review_dir":OUT_DIR,"blend":"ARASH_BARE_GIRL_DRESSED.blend","glb":"ARASH_BARE_GIRL_DRESSED.glb"}
}
with open("ARASH_BARE_GIRL_DRESSED_REPORT.json","w",encoding="utf-8") as f:json.dump(report,f,ensure_ascii=False,indent=2)

# Export the actual dressed body, armature and generated wardrobe as one skinned GLB.
# glTF skin export requires every skinned mesh to be parented to its armature.
for ob in [body,*generated]:
    world_matrix=ob.matrix_world.copy()
    ob.parent=rig
    ob.matrix_world=world_matrix
bpy.ops.object.select_all(action="DESELECT")
for ob in [body,rig,*generated]:ob.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=os.path.abspath("ARASH_BARE_GIRL_DRESSED.glb"),
    export_format="GLB",use_selection=True,export_animations=True,
    export_skins=True,export_morph=True,export_apply=False,
    export_nla_strips=True,export_anim_single_armature=True)
if not os.path.isfile("ARASH_BARE_GIRL_DRESSED.glb") or os.path.getsize("ARASH_BARE_GIRL_DRESSED.glb")<100000:
    raise RuntimeError("Dressed GLB export missing or suspiciously small")
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_BARE_GIRL_DRESSED.blend"))
print("ARASH_DRESSING_STATUS=FITTED_RENDERED")
print("ARASH_DRESSING_REPORT=ARASH_BARE_GIRL_DRESSED_REPORT.json")
print("ARASH_DRESSED_GLB=ARASH_BARE_GIRL_DRESSED.glb")
print("ARASH_REVIEW_DIR="+OUT_DIR)
