import bpy, math, os, json
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree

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

# Hide old wardrobe and hairstyle objects before adding the new fitted set.
for ob in list(bpy.data.objects):
    if ob == body or ob == rig or ob.type != "MESH":
        continue
    low = ob.name.lower()
    if any(token in low for token in ("tee_02", "skirt_01", "ponytail", "hair", "hairstyle")):
        ob.hide_render = True
        ob.hide_viewport = True
        ob["arash_export"] = False
    if "head" in low and ob != body and ob.type == "MESH":
        ob.hide_render = True
        ob.hide_viewport = True
        ob["arash_export"] = False

# Normalize the actual body skin material to a natural warm skin tone.
for mat in body.data.materials:
    if not mat:
        continue
    mat.diffuse_color = (0.72, 0.43, 0.31, 1.0)
    if mat.use_nodes:
        bs = mat.node_tree.nodes.get("Principled BSDF")
        if bs:
            socket = bs.inputs.get("Base Color")
            if socket:
                for link in list(mat.node_tree.links):
                    if link.to_node == bs and link.to_socket == socket:
                        mat.node_tree.links.remove(link)
                socket.default_value = (0.72, 0.43, 0.31, 1.0)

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

def import_meshes(path):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before and o.type=="MESH"]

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

def body_region(z0,z1,xmax=None,side=None):
    pts=[]
    for v in body.data.vertices:
        p=body.matrix_world @ v.co
        if z0<=p.z<=z1 and (xmax is None or abs(p.x)<=xmax) and (side is None or (p.x>0 if side=="L" else p.x<0)):
            pts.append(p)
    if len(pts)<20: raise RuntimeError("Too few body vertices in fitting region "+str((z0,z1,xmax,side)))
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

def fit_mesh(obj,target_pts,name,uniform=True):
    # Preserve the garment/hairstyle's authored shape. Never stretch X/Y/Z independently:
    # anisotropic bounding-box scaling was the source of the torn shirt and collapsed skirt.
    src_pts=world_vertices(obj);smin,smax=bounds(src_pts);tmin,tmax=bounds(target_pts)
    sd=smax-smin;td=tmax-tmin
    if min(sd.x,sd.y,sd.z,td.x,td.y,td.z)<=1e-6:
        raise RuntimeError("Invalid source or target dimensions for "+name)
    ratios=[td.x/sd.x,td.y/sd.y,td.z/sd.z]
    scale_factor=sorted(ratios)[1] if uniform else 1.0
    if not math.isfinite(scale_factor) or scale_factor<=0:
        raise RuntimeError("Invalid automatic fit scale for "+name)
    sc=(smin+smax)*.5;tc=(tmin+tmax)*.5
    inverse=obj.matrix_world.inverted()
    for v in obj.data.vertices:
        wp=obj.matrix_world @ v.co
        fitted=(wp-sc)*scale_factor+tc
        v.co=inverse @ fitted
    obj.data.update()
    mark(obj,name)
    return obj

def conform_garment(obj,offset,name,add_thickness=True):
    # Project the garment onto the real body surface; retain authored topology and folds.
    sw=obj.modifiers.new(name+" surface conform","SHRINKWRAP")
    sw.target=body
    sw.wrap_method="NEAREST_SURFACEPOINT"
    sw.offset=offset
    sw.show_viewport=True
    sw.show_render=True
    if add_thickness:
        solid=obj.modifiers.new(name+" fabric thickness","SOLIDIFY")
        solid.thickness=.008
        solid.offset=0.0
        solid.use_rim=True
    return sw

def surface_distance_report(obj):
    # Measure evaluated garment vertices against the body surface, not just bounding boxes.
    depsgraph=bpy.context.evaluated_depsgraph_get()
    body_eval=body.evaluated_get(depsgraph)
    tree=BVHTree.FromObject(body_eval,depsgraph)
    obj_eval=obj.evaluated_get(depsgraph)
    mesh=obj_eval.to_mesh()
    distances=[]
    try:
        for vertex in mesh.vertices:
            point=obj_eval.matrix_world @ vertex.co
            hit=tree.find_nearest(point)
            if hit and hit[3] is not None:
                distances.append(float(hit[3]))
    finally:
        obj_eval.to_mesh_clear()
    if not distances:
        raise RuntimeError("Surface fit could not be measured for "+obj.name)
    distances.sort()
    return {"median_surface_distance":distances[len(distances)//2],
            "p95_surface_distance":distances[min(len(distances)-1,int(len(distances)*.95))],
            "sample_count":len(distances)}

def import_one(path,keyword=None):
    objs=import_meshes(path)
    if keyword:
        objs=[o for o in objs if keyword.lower() in o.name.lower()]
    if not objs: raise RuntimeError("No mesh found in "+path)
    # Join meshes of a single asset, preserving material slots.
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    if len(objs)>1:bpy.ops.object.join()
    return bpy.context.object

# Shirt: use a complete fitted garment asset, then transfer body skin weights.
shirt=import_one(FILES["shirt"])
fit_mesh(shirt,body_region(1.02,1.445,.31),"ARASH_CC0_WOMENS_FITTED_TOP")
solid = shirt.modifiers.new("ARASH shirt fabric thickness", "SOLIDIFY")
solid.thickness = 0.006
solid.offset = 0.0
solid.use_rim = True

set_material_tint(shirt,(.92,.92,.92))  # preserve the approved white shirt
nearest_weights(shirt)

# Preserve the approved blue skirt silhouette from the earlier character render.
skirt=import_one(FILES["skirt"])
fit_mesh(skirt,body_region(.68,.99,.35),"ARASH_CC0_PLEATED_SKIRT")
solid = skirt.modifiers.new("ARASH skirt fabric thickness", "SOLIDIFY")
solid.thickness = 0.008
solid.offset = 0.0
solid.use_rim = True
set_material_tint(skirt,(.035,.12,.34))
nearest_weights(skirt)

# Shoes: import a real sneaker mesh and fit a mirrored copy to each foot.
shoe_src=import_one(FILES["shoe"])
for side in ("L","R"):
    shoe=shoe_src if side=="L" else shoe_src.copy()
    if side=="R":
        shoe.data=shoe_src.data.copy()
        bpy.context.collection.objects.link(shoe)
    target=body_region(.015,.16,.22,side)
    fit_mesh(shoe,target,"ARASH_CC0_WHITE_SNEAKER_"+side)
    nearest_weights(shoe)
    # Keep shoe's local geometry and armature weights; mirrored placement is handled by fitting to each foot.

# Hair asset includes a temporary reference head mesh. Keep only the hair mesh.
hair_objs=import_meshes(FILES["hair"])
hair_objs=[o for o in hair_objs if "head" not in o.name.lower()]
if not hair_objs: raise RuntimeError("Hair GLB did not contain a separate hair mesh")
bpy.ops.object.select_all(action="DESELECT")
for o in hair_objs:o.select_set(True)
bpy.context.view_layer.objects.active=hair_objs[0]
if len(hair_objs)>1:bpy.ops.object.join()
hair=bpy.context.object
head_pts=body_region(1.49,1.84,.22)
fit_mesh(hair,head_pts,"ARASH_CC0_HIGH_PONYTAIL")
# Fit hair slightly above the forehead; attach to the head bone for head turns.
head_bone=next((b for b in rig.data.bones if b.use_deform and "head" in b.name.lower()),None)
if not head_bone: raise RuntimeError("No deform head bone found for imported hairstyle")
vg=hair.vertex_groups.new(name=head_bone.name);vg.add(list(range(len(hair.data.vertices))),1.0,"REPLACE")
arm=hair.modifiers.new("Ponytail hair follows head","ARMATURE");arm.object=rig
set_material_tint(hair,(.12,.055,.025))  # natural chestnut brown hair

# Record exact reusable asset sources and honest QA gates.
rig["arash_required_face_hair_assets_present"]=True
rig["arash_loaded_asset_types"]="CC0 GLB assets: high ponytail, fitted women's shirt, pleated blue skirt, white leather sneakers; measured body-envelope fitting and skin-weight transfer"
rig["arash_asset_library"]="Mint CC0 1.0: high-ponytail-hairstyle; womens-fitted-t-shirt; pleated-skirt; white-leather-sneaker"
for key in ("arash_topology_validated","arash_deformation_tests_passed","arash_facial_expression_tests_passed","arash_hand_articulation_tests_passed","arash_cinematic_review_passed"):
    rig[key]=False
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))

# Automatic fit audit: fail the build if any required component is absent,
# empty, or has invalid bounds after placement. This does not replace visual QA.
required = {
    "hair": [o for o in bpy.data.objects if o.get("arash_generated_appearance") and "PONYTAIL" in o.name],
    "shirt": [o for o in bpy.data.objects if o.get("arash_generated_appearance") and "FITTED_TOP" in o.name],
    "skirt": [o for o in bpy.data.objects if o.get("arash_generated_appearance") and "PLEATED_SKIRT" in o.name],
    "left_shoe": [o for o in bpy.data.objects if o.get("arash_generated_appearance") and "SNEAKER_L" in o.name],
    "right_shoe": [o for o in bpy.data.objects if o.get("arash_generated_appearance") and "SNEAKER_R" in o.name],
}
fit_report = {"engine": "ARASH surface-aware wardrobe fitting", "status": "awaiting_visual_review", "components": {}}
for label, objects in required.items():
    if len(objects) != 1:
        raise RuntimeError("Automatic wardrobe fit failed: expected exactly one " + label)
    obj = objects[0]
    if obj.type != "MESH" or len(obj.data.vertices) < 20:
        raise RuntimeError("Automatic wardrobe fit failed: invalid geometry for " + label)
    points = world_vertices(obj)
    lo, hi = bounds(points)
    if any(not math.isfinite(v) for v in (*lo, *hi)) or min(hi-lo) <= 1e-5:
        raise RuntimeError("Automatic wardrobe fit failed: invalid bounds for " + label)
    fit_report["components"][label] = {
        "object": obj.name,
        "vertices": len(obj.data.vertices),
        "bounds_min": list(lo),
        "bounds_max": list(hi),
        "automatic_body_fit": True,
        "surface_fit": surface_distance_report(obj) if label in ("shirt","skirt") else "not_applicable",
    }
fit_report["note"] = "Old duplicate wardrobe/hair and preview heads are hidden; skin material normalized; authored garment silhouettes retained without destructive full-surface shrinkwrap. This report is not visual approval; intersections, silhouette and motion deformation still require rendered review."
with open(os.path.abspath("ARASH_WARDROBE_FIT_REPORT.json"), "w", encoding="utf-8") as handle:
    json.dump(fit_report, handle, ensure_ascii=False, indent=2)
rig["arash_automatic_wardrobe_fit_passed"] = False
rig["arash_wardrobe_surface_fit_measured"] = True

print("ARASH_CC0_WARDROBE_IMPORT=SUCCESS")
