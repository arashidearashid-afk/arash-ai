"""ARASH anatomical fitting v2: use tight anatomy regions and bounded transforms.

This pass deliberately rejects ambiguous measurements rather than stretching an
asset across unrelated anatomy (e.g. shoulders included in a head envelope).
"""
import bpy, json, os, re, sys
from mathutils import Vector
from mathutils.kdtree import KDTree
# Blender's --python script execution does not reliably add the script folder
# to sys.path. Resolve sibling modules explicitly for reproducible CI runs.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from arash_learning_engine import load_json, predict

LEARNED_MODEL = load_json(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ARASH_FIT_POLICY_MODEL.json"), {"policies": {}})

BODY_NAME = "ARASH_CONTINUOUS_HUMAN_BODY"
RIG_NAME = "ARASH_CHARACTER_RIG"
body = bpy.data.objects.get(BODY_NAME)
rig = bpy.data.objects.get(RIG_NAME)
if not body or body.type != "MESH" or not rig:
    raise RuntimeError("ARASH anatomical fit requires the character body and rig")

def bounds(points):
    if not points: raise RuntimeError("Empty anatomical target region")
    return (Vector(tuple(min(p[i] for p in points) for i in range(3))),
            Vector(tuple(max(p[i] for p in points) for i in range(3))))

def world_body_vertices():
    return [body.matrix_world @ v.co for v in body.data.vertices]

def points_for_groups(tokens, side=None):
    indices = {g.index for g in body.vertex_groups
               if any(t in g.name.lower() for t in tokens)}
    points = []
    if not indices: return points
    for v in body.data.vertices:
        if not any(a.group in indices and a.weight >= 0.18 for a in v.groups):
            continue
        p = body.matrix_world @ v.co
        if side and ((p.x >= 0) != (side == "L")): continue
        points.append(p)
    return points

def height_band(low, high, side=None, center_width=None):
    pts = world_body_vertices()
    lo, hi = bounds(pts); h = hi.z-lo.z
    selected = [p for p in pts if lo.z+h*low <= p.z <= lo.z+h*high]
    if center_width is not None:
        cx = (lo.x+hi.x)*0.5
        selected = [p for p in selected if abs(p.x-cx) <= center_width]
    if side:
        cx = (lo.x+hi.x)*0.5
        selected = [p for p in selected if ((p.x >= cx) == (side == "L"))]
    return selected

def region(tokens, fallback, side=None, min_count=24, center_width=None):
    # A vertex group may span the whole spine/arm chain. Intersect it with a
    # normalized anatomical height band and central/side envelope before sizing.
    all_pts = world_body_vertices()
    lo, hi = bounds(all_pts); h = hi.z-lo.z
    cx = (lo.x+hi.x)*0.5
    low_z, high_z = lo.z+h*fallback[0], lo.z+h*fallback[1]
    indices = {g.index for g in body.vertex_groups
               if any(t in g.name.lower() for t in tokens)}
    if indices:
        pts=[]
        for v in body.data.vertices:
            if not any(a.group in indices and a.weight >= 0.18 for a in v.groups):
                continue
            p=body.matrix_world @ v.co
            if not low_z <= p.z <= high_z: continue
            if center_width is not None and abs(p.x-cx)>center_width: continue
            if side and ((p.x>=cx)!=(side=="L")): continue
            pts.append(p)
        source="vertex_groups_intersect_height_band:"+",".join(tokens)
    else:
        pts=height_band(*fallback,side=side,center_width=center_width)
        source="height_band_fallback"
    if len(pts)<min_count:
        raise RuntimeError("Anatomical group/band intersection too sparse: "+str((tokens,fallback,side,len(pts))))
    return pts, source

def mesh_points(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]

def transfer_skin_weights(obj):
    # Transfer weights only AFTER the authoritative anatomical transform.
    src = world_body_vertices()
    tree = KDTree(len(src))
    for i, p in enumerate(src):
        tree.insert(p, i)
    tree.balance()
    groups = {g.name: obj.vertex_groups.get(g.name) or obj.vertex_groups.new(name=g.name)
              for g in body.vertex_groups}
    for i, vertex in enumerate(obj.data.vertices):
        p = obj.matrix_world @ vertex.co
        _co, index, _distance = tree.find(p)
        for assignment in body.data.vertices[index].groups:
            name = body.vertex_groups[assignment.group].name
            if name in groups and assignment.weight > 0.0:
                groups[name].add([i], assignment.weight, "REPLACE")
    arm = next((m for m in obj.modifiers if m.type == "ARMATURE"), None)
    if not arm:
        arm = obj.modifiers.new("ARASH anatomical skin", "ARMATURE")
    arm.object = rig

def fit_asset(obj, target, label, padding=(1.04,1.04,1.04), max_axis_ratio=8.0):
    if obj.type != "MESH" or not obj.data.vertices:
        raise RuntimeError("Cannot fit empty/non-mesh asset: "+obj.name)
    smin,smax = bounds(mesh_points(obj)); tmin,tmax = bounds(target)
    sd=smax-smin; td=tmax-tmin
    if min(sd) <= 1e-5 or min(td) <= 1e-5:
        raise RuntimeError("Degenerate bounds for "+obj.name)
    factors = Vector(tuple((td[i]*padding[i])/sd[i] for i in range(3)))
    correction, learning_source = predict(LEARNED_MODEL, label)
    factors = Vector(tuple(factors[i] * correction[i] for i in range(3)))
    # Imported hair GLBs are frequently authored at a much larger scene scale
    # than the metric character. The previous universal 0.03 lower bound
    # rejected valid head fits (the ponytail measured ~0.018-0.084 per axis),
    # leaving the unscaled hairstyle surrounding the entire character.
    # Permit a smaller bounded scale for hair only; garments and shoes retain
    # the stricter threshold so bad source assets are still rejected.
    min_axis_scale = 0.005 if "PONYTAIL" in label.upper() or "HAIR" in label.upper() else 0.03
    if any(not min_axis_scale <= f <= 12.0 for f in factors):
        raise RuntimeError("Unsafe scale for "+obj.name+": "+str(tuple(factors)))
    # Extreme axis mismatch is a strong signal that the source is rotated or
    # the anatomical region is wrong. Never silently flatten/stretch it.
    positive = [float(f) for f in factors]
    anisotropy = max(positive)/min(positive)
    if anisotropy > min(max_axis_ratio, 1.65):
        raise RuntimeError("Ambiguous axis mapping for "+obj.name+
                           "; refusing destructive fit, scale="+str(tuple(round(x,4) for x in factors)))
    sc=(smin+smax)*0.5; tc=(tmin+tmax)*0.5
    inv=obj.matrix_world.inverted()
    for v in obj.data.vertices:
        wp=obj.matrix_world @ v.co
        q=Vector(tuple((wp[i]-sc[i])*factors[i]+tc[i] for i in range(3)))
        v.co=inv @ q
    obj.data.update()
    obj["arash_anatomical_fit"]="tight_weighted_region_v2"
    obj["arash_fit_region"]=label
    obj["arash_fit_scale_xyz"]=tuple(round(float(x),5) for x in factors)
    obj["arash_fit_review_required"]=True
    return {"object":obj.name,"region":label,
            "scale_xyz":[round(float(x),5) for x in factors],
            "anisotropy":round(anisotropy,4),
            "target_dimensions":[round(float(x),5) for x in (tmax-tmin)],
            "learning_source":learning_source,"learned_correction_xyz":correction}

specs = [
    ("ARASH_CC0_HIGH_PONYTAIL", ["head"], (0.865,0.985), None, (1.05,1.08,1.06), 1.65),
    ("ARASH_CC0_WOMENS_FITTED_TOP", ["spine","chest"], (0.57,0.81), None, (1.06,1.08,1.02), 1.65),
    ("ARASH_CC0_PLEATED_SKIRT", ["pelvis","hips"], (0.39,0.57), None, (1.08,1.08,1.04), 1.65),
]
report={"engine":"ARASH Anatomical Auto-Fit + Learning","version":"2.1.0",
        "status":"completed_with_review_required","production_ready":False,
        "fits":[],"warnings":[],"rejected":[]}
for name,tokens,band,side,padding,limit in specs:
    obj=bpy.data.objects.get(name)
    if not obj:
        report["warnings"].append("Missing expected asset: "+name); continue
    width={"ARASH_CC0_HIGH_PONYTAIL":0.18,"ARASH_CC0_WOMENS_FITTED_TOP":0.38,"ARASH_CC0_PLEATED_SKIRT":0.34}.get(name)
    pts,source=region(tokens,band,side,center_width=width)
    try:
        if obj.get("arash_pre_fitted",False):
            dims=bounds(mesh_points(obj))
            item={"object":obj.name,"region":name,"scale_xyz":[1.0,1.0,1.0],
                  "anisotropy":1.0,"target_dimensions":[round(float(x),5) for x in (dims[1]-dims[0])],
                  "learning_source":"pre_fitted_in_character_appearance_stage",
                  "learned_correction_xyz":[1.0,1.0,1.0],"measurement_source":source}
        else:
            item=fit_asset(obj,pts,name,padding,limit)
            transfer_skin_weights(obj)
            item["measurement_source"]=source
        report["fits"].append(item)
    except Exception as exc:
        report["rejected"].append({"object":name,"reason":str(exc)})

for side in ("L","R"):
    name="ARASH_CC0_WHITE_SNEAKER_"+side
    obj=bpy.data.objects.get(name)
    if not obj:
        report["warnings"].append("Missing expected shoe: "+side); continue
    pts,source=region(["foot","toe"],(0.0,0.16),side,center_width=0.22)
    try:
        item=fit_asset(obj,pts,"foot_"+side,(1.06,1.08,1.06),5.0); transfer_skin_weights(obj)
        item["measurement_source"]=source; report["fits"].append(item)
    except Exception as exc:
        report["rejected"].append({"object":name,"reason":str(exc)})

hair=bpy.data.objects.get("ARASH_CC0_HIGH_PONYTAIL")
head_bone=next((b for b in rig.data.bones if b.use_deform and "head" in b.name.lower()),None)
if hair and head_bone:
    group=hair.vertex_groups.get(head_bone.name) or hair.vertex_groups.new(name=head_bone.name)
    group.add(list(range(len(hair.data.vertices))),1.0,"REPLACE")
    arm=next((m for m in hair.modifiers if m.type=="ARMATURE"),None)
    if not arm: arm=hair.modifiers.new("ARASH head follow","ARMATURE")
    arm.object=rig
else:
    report["warnings"].append("Hair head-bone attachment could not be verified")

for name in ["ARASH_CC0_HIGH_PONYTAIL","ARASH_CC0_WOMENS_FITTED_TOP",
             "ARASH_CC0_PLEATED_SKIRT","ARASH_CC0_WHITE_SNEAKER_L",
             "ARASH_CC0_WHITE_SNEAKER_R"]:
    obj=bpy.data.objects.get(name)
    if obj:
        lo,hi=bounds(mesh_points(obj))
        report.setdefault("measured_assets",[]).append({
            "name":name,"dimensions_xyz":[round(float(x),5) for x in (hi-lo)],
            "vertex_count":len(obj.data.vertices),
            "armature_bound":any(m.type=="ARMATURE" and m.object==rig for m in obj.modifiers)})
if report["rejected"]:
    report["status"]="blocked_ambiguous_measurements"
    report["warnings"].append("Rejected fits were not forcibly stretched; correct source orientation or anatomical group mapping.")
report["warnings"].append("Surface conformity and collision-free deformation still require pose QA.")
rig["arash_anatomical_autofit_version"]="2.0.0"
rig["arash_anatomical_autofit_completed"]=not bool(report["rejected"])
rig["arash_anatomical_autofit_report"]="ARASH_ANATOMICAL_FIT_REPORT.json"
with open("ARASH_ANATOMICAL_FIT_REPORT.json","w",encoding="utf-8") as f:
    json.dump(report,f,ensure_ascii=False,indent=2)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH_ANATOMICAL_AUTOFIT="+json.dumps(report,ensure_ascii=False))
