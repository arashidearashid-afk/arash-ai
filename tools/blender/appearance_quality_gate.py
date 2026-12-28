# ARASH appearance diagnostics: measurable fit report, never a fake quality pass.
import bpy, json, os, statistics
from mathutils.bvhtree import BVHTree

BODY_NAME = "ARASH_CONTINUOUS_HUMAN_BODY"
ASSET_NAMES = {
    "hair": "ARASH_CC0_HIGH_PONYTAIL",
    "top": "ARASH_CC0_WOMENS_FITTED_TOP",
    "skirt": "ARASH_CC0_PLEATED_SKIRT",
    "left_shoe": "ARASH_CC0_WHITE_SNEAKER_L",
    "right_shoe": "ARASH_CC0_WHITE_SNEAKER_R",
}

def world_dims(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    if not pts:
        return [0.0, 0.0, 0.0]
    return [round(max(p[i] for p in pts) - min(p[i] for p in pts), 5) for i in range(3)]

def mesh_distance_report(asset, body_bvh, depsgraph):
    eval_asset = asset.evaluated_get(depsgraph)
    mesh = eval_asset.to_mesh()
    try:
        if len(mesh.vertices) == 0:
            return {"vertices": 0, "error": "empty mesh"}
        distances = []
        sample_step = max(1, len(mesh.vertices) // 2500)
        for i in range(0, len(mesh.vertices), sample_step):
            p = eval_asset.matrix_world @ mesh.vertices[i].co
            hit = body_bvh.find_nearest(p)
            if hit and hit[3] is not None:
                distances.append(float(hit[3]))
        if not distances:
            return {"vertices": len(mesh.vertices), "error": "nearest-surface query returned no samples"}
        ordered = sorted(distances)
        return {
            "vertices": len(mesh.vertices),
            "sample_count": len(distances),
            "nearest_body_distance_min": round(ordered[0], 5),
            "nearest_body_distance_median": round(statistics.median(ordered), 5),
            "nearest_body_distance_p95": round(ordered[min(len(ordered)-1, int(len(ordered)*.95))], 5),
            "dimensions": world_dims(asset),
            "armature_modifiers": sum(1 for m in asset.modifiers if m.type == "ARMATURE"),
            "vertex_groups": len(asset.vertex_groups),
        }
    finally:
        eval_asset.to_mesh_clear()

body = bpy.data.objects.get(BODY_NAME)
if not body or body.type != "MESH":
    raise RuntimeError("Cannot run appearance QA: body mesh is missing")
depsgraph = bpy.context.evaluated_depsgraph_get()
body_bvh = BVHTree.FromObject(body, depsgraph, epsilon=0.0)
assets = {}
for key, name in ASSET_NAMES.items():
    obj = bpy.data.objects.get(name)
    if not obj or obj.type != "MESH":
        assets[key] = {"present": False, "name": name}
        continue
    assets[key] = {"present": True, "name": obj.name, **mesh_distance_report(obj, body_bvh, depsgraph)}

required_present = all(v.get("present") for v in assets.values())
rig = bpy.data.objects.get("ARASH_CHARACTER_RIG")
checks = {
    "body_mesh_present": True,
    "all_five_appearance_meshes_present": required_present,
    "all_appearance_meshes_have_vertices": all(v.get("vertices", 0) > 0 for v in assets.values()),
    "all_appearance_meshes_have_armature_modifiers": all(v.get("armature_modifiers", 0) > 0 for v in assets.values()),
    "head_pose_review_images_exist": all(os.path.isfile(os.path.join("ARASH_CHARACTER_REVIEW", n + ".png")) for n in ("head_down", "head_turn_left", "head_turn_right")),
    "human_visual_approval_recorded": bool(rig and rig.get("arash_cinematic_review_passed", False)),
}
report = {
    "engine": "ARASH Appearance Fit Diagnostics",
    "version": "1.0.0",
    "status": "review_required" if all(checks.values()) else "blocked",
    "production_ready": False,
    "checks": checks,
    "assets": assets,
    "limitations": [
        "Nearest-surface distance is diagnostic only; it does not prove that clothing is outside the body or free of intersections.",
        "A Blender mesh and armature modifier do not prove good topology, weights, hair grooming, or natural deformation.",
        "Human visual review of neutral and extreme poses is still required.",
    ],
}
out = os.path.abspath("ARASH_APPEARANCE_QA.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("ARASH_APPEARANCE_QA_STATUS=" + report["status"])
print("ARASH_APPEARANCE_QA_REPORT=" + out)
