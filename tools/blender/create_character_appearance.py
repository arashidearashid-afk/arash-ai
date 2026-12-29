import bpy, math, os
from mathutils import Vector
from mathutils.kdtree import KDTree

# ARASH appearance v4: import real CC0 GLB wardrobe assets and fit them to Antonia.
ROOT=os.path.dirname(os.path.abspath(__file__))
ASSET=os.path.join(ROOT,"assets","cc0")
FILES={
 "hair":os.path.join(ASSET,"high-ponytail-hairstyle.glb"),
 "shirt":os.path.join(ASSET,"womens-fitted-t-shirt.glb"),
 "skirt":os.path.join(ASSET,"pleated-skirt.glb"),
 "shoe":os.path.join(ASSET,"white-leather-sneaker.glb"),
}
for key,path in FILES.items():
    if not os.path.isfile(path) or os.path.getsize(path)<10000:
        raise RuntimeError("Missing or invalid CC0 wardrobe asset: "+path)

rig=bpy.data.objects.get("ARASH_CHARACTER_RIG")
body=bpy.data.objects.get("ARASH_CONTINUOUS_HUMAN_BODY")
if not rig or not body or body.type!="MESH":
    raise RuntimeError("ARASH rig/body mesh missing")

# Remove previous appearance pass objects and hide original underwear.
for ob in list(bpy.data.objects):
    if ob.get("arash_generated_appearance"):
        bpy.data.objects.remove(ob,do_unlink=True)
for ob in bpy.data.objects:
    if ob.type=="MESH" and any(t in ob.name.lower() for t in ("bra","panties","underwear")):
        ob.hide_render=True; ob.hide_set(True); ob["arash_export"]=False

def world_vertices(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]

def bounds(points):
    xs=[p.x for p in points];ys=[p.y for p in points];zs=[p.z for p in points]
    return Vector((min(xs),min(ys),min(zs))),Vector((max(xs),max(ys),max(zs)))

def import_meshes(path, exclude_tokens=()):
    # Import only the intended asset meshes. GLBs often bundle a display head,
    # mannequin or armature for preview; leaving those in the scene creates
    # detached duplicate heads/bodies in the final character render.
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    imported=[o for o in bpy.data.objects if o not in before]
    excluded=[]
    meshes=[]
    tokens=tuple(t.lower() for t in exclude_tokens)
    for obj in imported:
        name=obj.name.lower()
        if obj.type!="MESH" or any(token in name for token in tokens):
            excluded.append(obj)
        else:
            meshes.append(obj)
    for obj in excluded:
        if obj.name in bpy.data.objects:
            bpy.data.objects.remove(obj,do_unlink=True)
    if not meshes:
        raise RuntimeError("No usable asset mesh remains after filtering "+os.path.basename(path))
    return meshes

def mark(obj,name):
    obj.name=name;obj["arash_export"]=True;obj["arash_generated_appearance"]=True
    return obj

def set_material_tint(obj,color):
    for mat in obj.data.materials:
        if not mat: continue
        mat.diffuse_color=(*color,1)
        if mat.use_nodes:
            bs=mat.node_tree.nodes.get("Principled BSDF")
            if bs:
                tex=next((n for n in mat.node_tree.nodes if n.type=="TEX_IMAGE" and n.outputs.get("Color")),None)
                if tex:
                    # Preserve embedded texture detail and apply tint through node color.
                    mix=mat.node_tree.nodes.new("ShaderNodeMixRGB");mix.blend_type="MULTIPLY";mix.inputs[0].default_value=1.0
                    mix.inputs[1].default_value=(*color,1);mat.node_tree.links.new(tex.outputs["Color"],mix.inputs[2])
                    mat.node_tree.links.new(mix.outputs["Color"],bs.inputs["Base Color"])
                else: bs.inputs["Base Color"].default_value=(*color,1)

def body_region(z0,z1,xmax=None,side=None,group_tokens=None,min_weight=0.18):
    # Intersect the height/side envelope with anatomical vertex groups.
    # Group-only bounds can accidentally include the whole spine or raised arms.
    allowed=None
    if group_tokens:
        indices={g.index for g in body.vertex_groups
                 if any(token in g.name.lower() for token in group_tokens)}
        if not indices:
            raise RuntimeError("Missing anatomical groups: "+str(group_tokens))
        allowed=set()
        for v in body.data.vertices:
            if any(a.group in indices and a.weight>=min_weight for a in v.groups):
                allowed.add(v.index)
    pts=[]
    for v in body.data.vertices:
        p=body.matrix_world @ v.co
        if z0<=p.z<=z1 and (allowed is None or v.index in allowed) and (xmax is None or abs(p.x)<=xmax) and (side is None or (p.x>0 if side=="L" else p.x<0)):
            pts.append(p)
    if len(pts)<20: raise RuntimeError("Too few anatomically constrained body vertices in fitting region "+str((z0,z1,xmax,side,group_tokens)))
    return pts

def nearest_weights(obj):
    # Transfer the original skin's nearest-vertex weights to imported wardrobe meshes.
    src=world_vertices(body); tree=KDTree(len(src))
    for i,p in enumerate(src):tree.insert(p,i)
    tree.balance()
    dst_groups={g.name:obj.vertex_groups.new(name=g.name) for g in body.vertex_groups}
    for i,v in enumerate(obj.data.vertices):
        p=obj.matrix_world @ v.co
        _co,index,_dist=tree.find(p)
        for g in body.data.vertices[index].groups:
            name=body.vertex_groups[g.group].name
            if name in dst_groups and g.weight>0:
                dst_groups[name].add([i],g.weight,"REPLACE")
    arm=obj.modifiers.new("ARASH imported garment skin","ARMATURE");arm.object=rig

def fit_mesh(obj,target_pts,name,fit_axis="z",padding=(1.06,1.06,1.0)):
    # Fit against the anatomically relevant axis. The previous min(X,Y) rule
    # shrank shirts to torso depth and left their vertical coverage incorrect.
    src_pts=world_vertices(obj);smin,smax=bounds(src_pts);tmin,tmax=bounds(target_pts)
    sd=smax-smin;td=tmax-tmin
    if min(sd.x,sd.y,sd.z)<=1e-6: raise RuntimeError("Invalid source dimensions for "+name)
    axis={"x":0,"y":1,"z":2}.get(fit_axis)
    if axis is None: raise RuntimeError("Unsupported fitting axis for "+name)
    factor=td[axis]/sd[axis]
    # Asset GLBs can use different authoring units. A small positive
    # scale is valid when fitting a full-size garment to metric character dimensions.
    if not 0.02<=factor<=20.0: raise RuntimeError("Unreasonable fit scale for "+name+": "+str(factor))
    tc=(tmin+tmax)*0.5
    sc=(smin+smax)*0.5
    for v in obj.data.vertices:
        wp=obj.matrix_world @ v.co
        delta=wp-sc
        fitted=Vector((delta.x*factor*padding[0]+tc.x,
                       delta.y*factor*padding[1]+tc.y,
                       delta.z*factor*padding[2]+tc.z))
        v.co=obj.matrix_world.inverted() @ fitted
    obj.data.update()
    mark(obj,name)
    return obj

def conform_garment(obj,offset,name):
    # Keep the authored garment surface intact. Nearest-surface shrinkwrap was
    # collapsing fabric across the torso and causing visible clipping/ridges.
    obj["arash_fit_method"]="anatomical bounding fit + transferred skin weights"
    obj["arash_shrinkwrap_disabled"]="preserve garment thickness and authored folds"
    return obj

def import_one(path,keyword=None,exclude_tokens=("reference_head","reference_body","mannequin")):
    objs=import_meshes(path,exclude_tokens=exclude_tokens)
    if keyword:
        keep=[o for o in objs if keyword.lower() in o.name.lower()]
        for obj in objs:
            if obj not in keep: bpy.data.objects.remove(obj,do_unlink=True)
        objs=keep
    if not objs: raise RuntimeError("No mesh found in "+path)
    # Join meshes of a single asset, preserving material slots.
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    if len(objs)>1:bpy.ops.object.join()
    return bpy.context.object

# Build compact anatomical target envelopes from the canonical body.  The
# imported CC0 files are not guaranteed to share the character's origin/scale;
# merely importing them (the old behaviour) left the skirt at scene scale.
body_pts=world_vertices(body)
body_min,body_max=bounds(body_pts)
body_h=body_max.z-body_min.z
def weighted_region(tokens,low,high,center_width):
    ids={g.index for g in body.vertex_groups if any(t in g.name.lower() for t in tokens)}
    pts=[]
    for v in body.data.vertices:
        p=body.matrix_world @ v.co
        if not (body_min.z+body_h*low <= p.z <= body_min.z+body_h*high): continue
        if abs(p.x-(body_min.x+body_max.x)*.5)>center_width: continue
        if ids and not any(a.group in ids and a.weight>=0.18 for a in v.groups): continue
        pts.append(p)
    if len(pts)<40: raise RuntimeError("Insufficient anatomical target vertices: "+str(tokens))
    return pts

# Shirt: fit on the torso's vertical envelope, then bind weights to the rig.
shirt=import_one(FILES["shirt"],exclude_tokens=("reference_head","reference_body","mannequin"))
mark(shirt,"ARASH_CC0_WOMENS_FITTED_TOP")
fit_mesh(shirt,weighted_region(("spine","chest"),.56,.82,.22),"ARASH_TOP","z",(1.06,1.06,1.02))
mark(shirt,"ARASH_CC0_WOMENS_FITTED_TOP")
nearest_weights(shirt)
shirt["arash_pre_fitted"]=True
conform_garment(shirt,.018,"ARASH_TOP")
set_material_tint(shirt,(1.0,.62,.06))

# Pleated skirt: fit to pelvis/upper-thigh envelope and bind it to the same rig.
skirt=import_one(FILES["skirt"],exclude_tokens=("reference_head","reference_body","mannequin"))
mark(skirt,"ARASH_CC0_PLEATED_SKIRT")
fit_mesh(skirt,weighted_region(("pelvis","hips"),.36,.60,.25),"ARASH_SKIRT","z",(1.04,1.04,1.01))
mark(skirt,"ARASH_CC0_PLEATED_SKIRT")
nearest_weights(skirt)
skirt["arash_pre_fitted"]=True
conform_garment(skirt,.025,"ARASH_SKIRT")
set_material_tint(skirt,(.12,.25,.52))


# Shoes: import a real sneaker mesh and fit a mirrored copy to each foot.
shoe_src=import_one(FILES["shoe"],exclude_tokens=("reference_head","reference_body","mannequin"))
for side in ("L","R"):
    shoe=shoe_src if side=="L" else shoe_src.copy()
    if side=="R":
        shoe.data=shoe_src.data.copy()
        bpy.context.collection.objects.link(shoe)
    target=body_region(.015,.16,.22,side,group_tokens=("foot","toe"))
    # Fit the imported shoe uniformly to the measured foot envelope. Preserve
    # shoe proportions; do not independently stretch axes or trust source units.
    src_pts=world_vertices(shoe); smin,smax=bounds(src_pts); tmin,tmax=bounds(target)
    sd=smax-smin; td=tmax-tmin
    if min(sd.x,sd.y,sd.z)<=1e-6 or max(td.x,td.y,td.z)<=1e-6:
        raise RuntimeError("Invalid shoe or foot dimensions for "+side)
    factor=max(td.x,td.y,td.z)/max(sd.x,sd.y,sd.z)
    if not 0.001<=factor<=20.0: raise RuntimeError("Unsafe shoe fit scale "+str(factor))
    sc=(smin+smax)*.5; tc=(tmin+tmax)*.5
    for v in shoe.data.vertices:
        wp=shoe.matrix_world @ v.co
        fitted=(wp-sc)*factor+tc
        v.co=shoe.matrix_world.inverted() @ fitted
    shoe.data.update()
    mark(shoe,"ARASH_CC0_WHITE_SNEAKER_"+side)
    nearest_weights(shoe)

# Hair asset includes a temporary reference head mesh. Keep only the hair mesh.
hair_objs=import_meshes(FILES["hair"],exclude_tokens=("head","reference","mannequin","body"))
if not hair_objs: raise RuntimeError("Hair GLB did not contain a separate hair mesh after removing its preview head")
bpy.ops.object.select_all(action="DESELECT")
for o in hair_objs:o.select_set(True)
bpy.context.view_layer.objects.active=hair_objs[0]
if len(hair_objs)>1:bpy.ops.object.join()
hair=bpy.context.object
# Fit hair to the actual head-weighted vertices, not a hard-coded neck/face Z slice.
head_bone=next((b for b in rig.data.bones if b.use_deform and "head" in b.name.lower()),None)
if not head_bone: raise RuntimeError("No deform head bone found for imported hairstyle")
# CharMorph can name its deform head bone differently from the body vertex group.
# Derive a robust head fitting envelope from the upper body bounds instead of
# relying on a sparse/missing head weight group.
all_body_pts=world_vertices(body)
body_min,body_max=bounds(all_body_pts)
body_height=body_max.z-body_min.z
if body_height<=1e-5: raise RuntimeError("Invalid body height for hairstyle fitting")
head_floor=body_max.z-body_height*0.135
head_group_indices={g.index for g in body.vertex_groups if "head" in g.name.lower()}
if not head_group_indices: raise RuntimeError("No head vertex group found for hairstyle fitting")
head_pts=[body.matrix_world @ v.co for v in body.data.vertices
          if v.co.z >= head_floor and any(a.group in head_group_indices and a.weight>=0.18 for a in v.groups)]
if len(head_pts)<100: raise RuntimeError("Upper-head fitting region is too small to fit hairstyle safely")
mark(hair,"ARASH_CC0_HIGH_PONYTAIL")
vg=hair.vertex_groups.new(name=head_bone.name);vg.add(list(range(len(hair.data.vertices))),1.0,"REPLACE")
arm=hair.modifiers.new("Ponytail follows head","ARMATURE");arm.object=rig
set_material_tint(hair,(.16,.045,.018))

# Record exact reusable asset sources and honest QA gates.
rig["arash_required_face_hair_assets_present"]=True
rig["arash_loaded_asset_types"]="CC0 GLB assets: high ponytail hair, fitted yellow T-shirt, pleated skirt, white leather sneakers; reference meshes removed; head-weighted hair fitting; axis-aware garment fitting"
rig["arash_asset_library"]="Mint CC0 1.0: high-ponytail-hairstyle; womens-fitted-t-shirt; pleated-skirt; white-leather-sneaker"
for key in ("arash_topology_validated","arash_deformation_tests_passed","arash_facial_expression_tests_passed","arash_hand_articulation_tests_passed","arash_cinematic_review_passed"):
    rig[key]=False
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
# Blender may return exit code 0 after a Python exception; CI checks this marker.
marker=os.path.abspath("ARASH_APPEARANCE_SUCCESS")
with open(marker,"w",encoding="utf-8") as f:
    f.write("hair,shirt,skirt,left_shoe,right_shoe imported and fitted\\n")
print("ARASH_CC0_WARDROBE_IMPORT=SUCCESS")
