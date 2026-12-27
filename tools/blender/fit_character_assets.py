#!/usr/bin/env python3
"""Fit modular character assets to a humanoid body using measured body bounds.

Expected asset files in --assets-dir:
  hair.glb, eyes.glb, brows.glb, shirt.glb, skirt.glb, shoe_l.glb, shoe_r.glb
The body must be an existing upright Z-up humanoid GLB/GLTF/FBX/OBJ.
This tool aligns and scales supplied 3D assets; it does not invent hair/clothing
geometry from a photograph. It writes a fit report and refuses a ready status
when required assets are missing or bounds checks fail.
"""
import argparse, json, os, sys
import bpy
from mathutils import Vector

REQUIRED = ("hair", "eyes", "brows", "shirt", "skirt", "shoe_l", "shoe_r")

def args():
    av = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--body", required=True)
    p.add_argument("--assets-dir", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--report", default="character-fit-report.json")
    return p.parse_args(av)

def import_file(path):
    ext = os.path.splitext(path)[1].lower()
    before = set(bpy.context.scene.objects)
    if ext in (".glb", ".gltf"): bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx": bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        if hasattr(bpy.ops.wm, "obj_import"): bpy.ops.wm.obj_import(filepath=path)
        else: bpy.ops.import_scene.obj(filepath=path)
    else: raise RuntimeError("Unsupported asset format: "+ext)
    return [o for o in bpy.context.scene.objects if o not in before and o.type=="MESH"]

def bounds(objects):
    pts=[o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    if not pts: raise RuntimeError("Cannot measure empty mesh collection")
    lo=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)))
    hi=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
    return lo,hi

def zone(key, lo, hi):
    w=hi.x-lo.x; d=hi.y-lo.y; h=hi.z-lo.z; cx=(lo.x+hi.x)/2; cy=(lo.y+hi.y)/2
    # Character convention: upright Z-up, front faces toward -Y.
    zones={
      "hair":  (cx-w*.24, cx+w*.24, cy-d*.30, cy+d*.30, lo.z+h*.83, hi.z+h*.025),
      "eyes":  (cx-w*.19, cx+w*.19, lo.y-d*.10, lo.y+d*.16, lo.z+h*.865, lo.z+h*.925),
      "brows": (cx-w*.20, cx+w*.20, lo.y-d*.10, lo.y+d*.16, lo.z+h*.925, lo.z+h*.955),
      "shirt": (cx-w*.27, cx+w*.27, cy-d*.25, cy+d*.25, lo.z+h*.56, lo.z+h*.84),
      "skirt": (cx-w*.28, cx+w*.28, cy-d*.27, cy+d*.27, lo.z+h*.39, lo.z+h*.58),
      "shoe_l":(cx+w*.02, cx+w*.20, lo.y-d*.58, lo.y+d*.08, lo.z, lo.z+h*.09),
      "shoe_r":(cx-w*.20, cx-w*.02, lo.y-d*.58, lo.y+d*.08, lo.z, lo.z+h*.09),
    }
    a,b,c,d,e,f=zones[key]
    return Vector((a,c,e)), Vector((b,d,f))

def fit_objects(objects, target_lo, target_hi):
    src_lo,src_hi=bounds(objects)
    src_size=src_hi-src_lo; dst_size=target_hi-target_lo
    if min(src_size) <= 1e-6: raise RuntimeError("Asset has a zero-sized dimension")
    # Uniform scaling preserves the asset's shape; never squash a shoe or hairstyle.
    scale=min(dst_size.x/src_size.x,dst_size.y/src_size.y,dst_size.z/src_size.z)
    if scale <= 0: raise RuntimeError("Invalid target dimensions")
    src_center=(src_lo+src_hi)*.5; dst_center=(target_lo+target_hi)*.5
    for obj in objects:
        obj.location = dst_center + (obj.location-src_center)*scale
        obj.scale = obj.scale*scale
    bpy.context.view_layer.update()
    got_lo,got_hi=bounds(objects)
    # The fitted asset must stay inside the intended fitting envelope (1% tolerance).
    tol=max(dst_size)*.01
    ok=all(got_lo[i]>=target_lo[i]-tol and got_hi[i]<=target_hi[i]+tol for i in range(3))
    return {"scale":round(scale,5),"targetMin":list(target_lo),"targetMax":list(target_hi),
            "fittedMin":list(got_lo),"fittedMax":list(got_hi),"boundsInsideEnvelope":ok}

def main():
    a=args()
    body_path=os.path.abspath(a.body)
    if not os.path.isfile(body_path): raise RuntimeError("Body model not found: "+body_path)
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    body=import_file(body_path)
    if not body: raise RuntimeError("Body file contains no mesh")
    body_lo,body_hi=bounds(body)
    if body_hi.z-body_lo.z <= 1e-5: raise RuntimeError("Body must be upright and have measurable height")
    report={"body":os.path.basename(body_path),"requiredAssets":list(REQUIRED),"assets":{},"missing":[]}
    for key in REQUIRED:
        path=os.path.join(os.path.abspath(a.assets_dir),key+".glb")
        if not os.path.isfile(path):
            report["missing"].append(key); continue
        objects=import_file(path)
        if not objects:
            report["assets"][key]={"passed":False,"error":"File contained no mesh"}; continue
        try:
            result=fit_objects(objects,*zone(key,body_lo,body_hi))
            result["meshCount"]=len(objects); result["passed"]=result["boundsInsideEnvelope"]
            report["assets"][key]=result
        except Exception as exc:
            report["assets"][key]={"passed":False,"error":str(exc)}
    failed=[k for k,v in report["assets"].items() if not v.get("passed")]
    report["failed"]=failed
    report["ready"]=not report["missing"] and not failed and len(report["assets"])==len(REQUIRED)
    report["qualityGate"]="passed" if report["ready"] else "blocked"
    # Export an assembled preview even on failure for diagnosis, but never label it ready.
    os.makedirs(os.path.dirname(os.path.abspath(a.output)),exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(a.output),export_format="GLB",use_selection=True)
    report_path=os.path.abspath(a.report)
    with open(report_path,"w",encoding="utf-8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
    print("ARASH_CHARACTER_FIT="+json.dumps(report,ensure_ascii=False))
    if not report["ready"]:
        raise RuntimeError("Character fit quality gate blocked. Missing: "+",".join(report["missing"])+" Failed: "+",".join(failed))

if __name__=="__main__": main()
