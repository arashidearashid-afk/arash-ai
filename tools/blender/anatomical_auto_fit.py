"""ARASH anatomical auto-fit pass for Blender 4.2+.

Uses the actual character's deform-bone weights to locate head, torso, pelvis,
feet and leg regions. Fits imported meshes to those measured envelopes, keeps
the armature binding, and writes a transparent fit report. This is a geometric
placement pass, not an artistic-quality guarantee.
"""
import bpy, json, os, re
from mathutils import Vector

BODY_NAME = "ARASH_CONTINUOUS_HUMAN_BODY"
RIG_NAME = "ARASH_CHARACTER_RIG"
body = bpy.data.objects.get(BODY_NAME)
rig = bpy.data.objects.get(RIG_NAME)
if not body or body.type != "MESH" or not rig:
    raise RuntimeError("ARASH anatomical fit requires the character body and rig")

def world_bounds(points):
    if not points:
        raise RuntimeError("Empty anatomical target region")
    return (Vector(tuple(min(p[i] for p in points) for i in range(3))),
            Vector(tuple(max(p[i] for p in points) for i in range(3))))

def body_points_for_groups(patterns, side=None):
    matched = {g.index for g in body.vertex_groups
               if any(re.search(p, g.name, re.I) for p in patterns)}
    pts = []
    if matched:
        for v in body.data.vertices:
            if not any(a.group in matched and a.weight >= 0.12 for a in v.groups):
                continue
            p = body.matrix_world @ v.co
            if side and ((p.x >= 0) != (side == "L")):
                continue
            pts.append(p)
    return pts

def fallback_band(low, high, side=None):
    allp = [body.matrix_world @ v.co for v in body.data.vertices]
    bmin, bmax = world_bounds(allp)
    h = bmax.z - bmin.z
    pts = [p for p in allp if bmin.z+h*low <= p.z <= bmin.z+h*high]
    if side:
        pts = [p for p in pts if ((p.x >= 0) == (side == "L"))]
    if len(pts) < 30:
        raise RuntimeError("Anatomical fallback band is sparse: "+str((low,high,side)))
    return pts

def target_region(patterns, fallback, side=None):
    pts = body_points_for_groups(patterns, side)
    return pts if len(pts) >= 30 else fallback_band(*fallback, side=side)

def mesh_world_vertices(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]

def fit_to_region(obj, pts, label, expansion=(1.04,1.04,1.04)):
    if obj.type != "MESH" or not obj.data.vertices:
        raise RuntimeError("Cannot fit non-mesh or empty asset: "+obj.name)
    smin,smax = world_bounds(mesh_world_vertices(obj))
    tmin,tmax = world_bounds(pts)
    sd=smax-smin; td=tmax-tmin
    if min(sd) <= 1e-6 or min(td) <= 1e-6:
        raise RuntimeError("Degenerate source or target bounds: "+obj.name)
    # Axis-wise scaling is intentionally recorded: imported assets have differing
    # authoring axes/units. It places each garment inside its measured body zone.
    factors=Vector(tuple((td[i]*expansion[i])/sd[i] for i in range(3)))
    if any(not 0.05 <= f <= 20.0 for f in factors):
        raise RuntimeError("Unsafe scale factor for "+obj.name+": "+str(tuple(factors)))
    sc=(smin+smax)*0.5
    tc=(tmin+tmax)*0.5
    inv=obj.matrix_world.inverted()
    for v in obj.data.vertices:
        wp=obj.matrix_world @ v.co
        fitted=Vector(tuple((wp[i]-sc[i])*factors[i]+tc[i] for i in range(3)))
        v.co=inv @ fitted
    obj.data.update()
    obj["arash_anatomical_fit"]="weighted_body_envelope"
    obj["arash_fit_region"]=label
    obj["arash_fit_scale_xyz"]=tuple(round(x,5) for x in factors)
    obj["arash_fit_review_required"]=True
    return {"object":obj.name,"region":label,
            "scale_xyz":[round(x,5) for x in factors],
            "target_dimensions":[round(x,5) for x in (tmax-tmin)]}

specs = [
 ("ARASH_CC0_HIGH_PONYTAIL", [r"^head$","head.*deform"], (0.79,1.0), None, (1.10,1.10,1.10)),
 ("ARASH_CC0_WOMENS_FITTED_TOP", [r"spine","chest","upper.?arm"], (0.53,0.84), None, (1.08,1.08,1.04)),
 ("ARASH_CC0_PLEATED_SKIRT", [r"pelvis","hips","thigh"], (0.39,0.62), None, (1.08,1.08,1.05)),
]
report={"engine":"ARASH Anatomical Auto-Fit","version":"1.0.0",
        "status":"completed_with_review_required","production_ready":False,
        "fits":[],"warnings":[]}
for name,patterns,band,side,expansion in specs:
    obj=bpy.data.objects.get(name)
    if not obj:
        report["warnings"].append("Missing expected asset: "+name)
        continue
    pts=target_region(patterns,band,side)
    report["fits"].append(fit_to_region(obj,pts,name,expansion))

shoe_name="ARASH_CC0_WHITE_SNEAKER"
for side in ("L","R"):
    obj=bpy.data.objects.get(shoe_name+"_"+side)
    if not obj:
        report["warnings"].append("Missing expected shoe: "+side)
        continue
    pts=target_region([r"foot","toe"],(0.0,0.17),side)
    report["fits"].append(fit_to_region(obj,pts,"foot_"+side,(1.08,1.10,1.08)))

# Attach hair to the real head deform bone and ensure it has a usable armature modifier.
hair=bpy.data.objects.get("ARASH_CC0_HIGH_PONYTAIL")
head_bone=next((b for b in rig.data.bones if b.use_deform and "head" in b.name.lower()),None)
if hair and head_bone:
    group=hair.vertex_groups.get(head_bone.name) or hair.vertex_groups.new(name=head_bone.name)
    group.add(list(range(len(hair.data.vertices))),1.0,"REPLACE")
    arm=next((m for m in hair.modifiers if m.type=="ARMATURE"),None)
    if not arm:
        arm=hair.modifiers.new("ARASH head follow","ARMATURE")
    arm.object=rig
else:
    report["warnings"].append("Hair head-bone attachment could not be verified")

for obj in [bpy.data.objects.get(n) for n in
            ["ARASH_CC0_HIGH_PONYTAIL","ARASH_CC0_WOMENS_FITTED_TOP",
             "ARASH_CC0_PLEATED_SKIRT","ARASH_CC0_WHITE_SNEAKER_L",
             "ARASH_CC0_WHITE_SNEAKER_R"]]:
    if obj:
        dims=world_bounds(mesh_world_vertices(obj))
        report.setdefault("measured_assets",[]).append({
            "name":obj.name,"dimensions_xyz":[round(x,5) for x in (dims[1]-dims[0])],
            "armature_bound":any(m.type=="ARMATURE" and m.object==rig for m in obj.modifiers),
            "vertex_count":len(obj.data.vertices)})
report["warnings"].append("Bounding-envelope fit does not prove zero intersections or natural deformation; pose review remains mandatory.")
rig["arash_anatomical_autofit_completed"]=True
rig["arash_anatomical_autofit_report"]="ARASH_ANATOMICAL_FIT_REPORT.json"
with open("ARASH_ANATOMICAL_FIT_REPORT.json","w",encoding="utf-8") as f:
    json.dump(report,f,ensure_ascii=False,indent=2)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH_ANATOMICAL_AUTOFIT="+json.dumps(report,ensure_ascii=False))
