"""ARASH sequential wardrobe candidate fitter.

Scans real model files one at a time, fits them to the canonical character envelope
without destructive axis stretching, and records an auditable shortlist.
A dimensional pass is NOT visual approval: candidates remain review_required until
multi-view and motion QA are explicitly recorded.
"""
import bpy, os, json, math
from mathutils import Vector

ROOT=os.path.dirname(os.path.abspath(__file__))
BODY=bpy.data.objects.get("ARASH_CONTINUOUS_HUMAN_BODY")
RIG=bpy.data.objects.get("ARASH_CHARACTER_RIG")
if not BODY or BODY.type!="MESH" or not RIG:
    raise RuntimeError("Canonical ARASH body and rig are required")

CANDIDATE_ROOT=os.path.join(ROOT,"assets","wardrobe_candidates")
LEGACY_ROOT=os.path.join(ROOT,"assets","cc0")
EXTS={".glb": "gltf", ".gltf":"gltf", ".fbx":"fbx", ".obj":"obj"}
CATEGORY_TOKENS={
 "hair":("hair","hairstyle","ponytail","bob","braid","curly"),
 "top":("shirt","top","blouse","tee","tshirt","sweater","jacket"),
 "skirt":("skirt",),
 "trousers":("trouser","pants","jeans","legging"),
 "shoes":("shoe","sneaker","boot","heel","sandal"),
 "accessories":("glasses","eyewear","bag","handbag","backpack","belt","hat","scarf")
}
# Normalized target regions derived from the same base character for every candidate.
def world_points(obj):
 return [obj.matrix_world @ v.co for v in obj.data.vertices]
body_pts=world_points(BODY)
lo=Vector(tuple(min(p[i] for p in body_pts) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in body_pts) for i in range(3)))
H=hi.z-lo.z
if H<=0.1: raise RuntimeError("Invalid canonical character height")
def target_for(category):
 bands={"hair":(.80,1.015),"top":(.56,.84),"skirt":(.37,.60),
        "trousers":(.04,.59),"shoes":(.0,.17),"accessories":(.42,.88)}
 a,b=bands[category]
 pts=[p for p in body_pts if lo.z+H*a<=p.z<=lo.z+H*b]
 if len(pts)<20: raise RuntimeError("Sparse target region: "+category)
 mn=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
 mx=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
 return mn,mx
def classify(path):
 low=os.path.basename(path).lower()
 parent=os.path.basename(os.path.dirname(path)).lower()
 for cat,toks in CATEGORY_TOKENS.items():
  if parent==cat or any(t in low for t in toks): return cat
 return None
def import_file(path):
 before=set(bpy.data.objects)
 ext=os.path.splitext(path)[1].lower()
 if ext in (".glb",".gltf"): bpy.ops.import_scene.gltf(filepath=path)
 elif ext==".fbx": bpy.ops.import_scene.fbx(filepath=path)
 elif ext==".obj": bpy.ops.wm.obj_import(filepath=path)
 else: raise RuntimeError("Unsupported format")
 new=[o for o in bpy.data.objects if o not in before]
 meshes=[o for o in new if o.type=="MESH" and len(o.data.vertices)>0]
 for o in new:
  if o not in meshes: bpy.data.objects.remove(o,do_unlink=True)
 if not meshes: raise RuntimeError("No mesh objects in candidate")
 bpy.ops.object.select_all(action="DESELECT")
 for o in meshes: o.select_set(True)
 bpy.context.view_layer.objects.active=meshes[0]
 if len(meshes)>1: bpy.ops.object.join()
 return bpy.context.object
def dimensions(obj):
 pts=world_points(obj)
 mn=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
 mx=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
 return mn,mx,mx-mn
def process(path,category):
 obj=None
 try:
  obj=import_file(path)
  smn,smx,sd=dimensions(obj); tmn,tmx=target_for(category); td=tmx-tmn
  if min(sd)<=1e-5 or min(td)<=1e-5: raise RuntimeError("Degenerate source or target dimensions")
  # Uniform scaling preserves the authored proportions. Never flatten a model
  # independently on X/Y/Z just to make its bounding box appear to fit.
  factor=min(td[i]/sd[i] for i in range(3))
  if not .005<=factor<=20: raise RuntimeError("Unsafe uniform scale: %.6f"%factor)
  src_center=(smn+smx)*.5; target_center=(tmn+tmx)*.5
  for v in obj.data.vertices:
   p=obj.matrix_world @ v.co
   fitted=(p-src_center)*factor+target_center
   v.co=obj.matrix_world.inverted() @ fitted
  obj.data.update()
  _,_,fd=dimensions(obj)
  # Aspect compatibility is a screening metric, not proof of fit or no clipping.
  ratios=[fd[i]/td[i] for i in range(3)]
  if max(ratios)>1.65 or min(ratios)<.28:
   status="rejected_dimension_mismatch"
  else:
   status="review_required"
  result={"file":os.path.relpath(path,ROOT),"category":category,"status":status,
          "uniform_scale":round(float(factor),6),
          "target_dimensions":[round(float(x),5) for x in td],
          "fitted_dimensions":[round(float(x),5) for x in fd],
          "axis_coverage":[round(float(x),4) for x in ratios],
          "vertices":len(obj.data.vertices),
          "visual_approval":False,"motion_approval":False}
 except Exception as exc:
  result={"file":os.path.relpath(path,ROOT),"category":category,
          "status":"rejected_import_or_fit_error","reason":str(exc)}
 finally:
  if obj and obj.name in bpy.data.objects: bpy.data.objects.remove(obj,do_unlink=True)
 return result

files=[]
for root in (CANDIDATE_ROOT,LEGACY_ROOT):
 if os.path.isdir(root):
  for current,dirs,names in os.walk(root):
   dirs.sort(); names.sort()
   for name in names:
    if os.path.splitext(name)[1].lower() in EXTS:
     path=os.path.join(current,name); cat=classify(path)
     if cat: files.append((cat,path))
# De-duplicate paths and test deterministically, strictly one imported asset at a time.
seen=set(); candidates=[]
for cat,path in sorted(files,key=lambda x:(x[0],x[1].lower())):
 if path in seen: continue
 seen.add(path); candidates.append(process(path,cat))
summary={}
for cat in CATEGORY_TOKENS:
 rows=[x for x in candidates if x["category"]==cat]
 summary[cat]={"tested":len(rows),
               "dimensionally_compatible":sum(x["status"]=="review_required" for x in rows),
               "rejected":sum(x["status"].startswith("rejected") for x in rows)}
report={"engine":"ARASH Sequential Wardrobe Candidate Fitter","version":"1.0.0",
 "status":"review_required" if candidates else "blocked_no_candidate_assets",
 "production_ready":False,"tested_one_by_one":True,
 "selection_policy":"Only dimensionally compatible candidates are shortlisted; visual and motion approval are mandatory before final placement.",
 "summary":summary,"candidates":candidates,
 "limitations":["Uniform bounding fit does not tailor cloth to the body surface.",
 "No candidate is marked production-approved from dimensions alone.",
 "Hairline, face occlusion, garment intersections, skinning and pose deformation require rendered visual review.",
 "Add real candidate files under assets/wardrobe_candidates/<category>/ to expand the catalog."]}
out=os.path.join(ROOT,"ARASH_WARDROBE_CANDIDATE_REPORT.json")
with open(out,"w",encoding="utf-8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
print("ARASH_WARDROBE_CANDIDATE_STATUS="+report["status"])
print("ARASH_WARDROBE_CANDIDATE_SUMMARY="+json.dumps(summary,ensure_ascii=False))
