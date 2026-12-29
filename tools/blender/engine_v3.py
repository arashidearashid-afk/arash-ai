# ARASH Character Engine v3 — measurable QA gate, not a quality simulator.
# Run with: blender --background ARASH_CHARACTER_RIG.blend --python engine_v3.py
import bpy, json, os, math
from datetime import datetime, timezone
from mathutils import Vector

REQUIRED_ASSETS = {
    "body": ("ARASH_CONTINUOUS_HUMAN_BODY",),
    "hair": ("ARASH_CC0_HIGH_PONYTAIL",),
    "top": ("ARASH_CC0_WOMENS_FITTED_TOP",),
    "skirt": ("ARASH_CC0_PLEATED_SKIRT",),
    "left_shoe": ("ARASH_CC0_WHITE_SNEAKER_L",),
    "right_shoe": ("ARASH_CC0_WHITE_SNEAKER_R",),
}
POSES = {
    "neutral": {},
    "head_turn_left": {"head": (0.0, 0.0, math.radians(25))},
    "head_turn_right": {"head": (0.0, 0.0, math.radians(-25))},
    "head_down": {"head": (math.radians(20), 0.0, 0.0)},
}

def mesh_metrics(obj):
    mesh = obj.data
    world = [obj.matrix_world @ v.co for v in mesh.vertices]
    if not world:
        return {"vertices": 0, "faces": 0, "dimensions": [0,0,0]}
    dims = [max(p[i] for p in world)-min(p[i] for p in world) for i in range(3)]
    edge_use = {}
    for poly in mesh.polygons:
        for key in poly.edge_keys:
            k = tuple(sorted(key)); edge_use[k] = edge_use.get(k, 0) + 1
    nonmanifold = sum(1 for n in edge_use.values() if n != 2)
    groups = len(obj.vertex_groups)
    armature_mods = [m for m in obj.modifiers if m.type == "ARMATURE"]
    return {
        "vertices": len(mesh.vertices), "faces": len(mesh.polygons),
        "dimensions": [round(x, 5) for x in dims],
        "nonmanifold_edges": nonmanifold,
        "vertex_groups": groups, "armature_modifiers": len(armature_mods),
        "materials": len(mesh.materials), "has_uv": bool(mesh.uv_layers),
        "has_shape_keys": bool(mesh.shape_keys and len(mesh.shape_keys.key_blocks)>1),
    }

def audit():
    rig = bpy.data.objects.get("ARASH_CHARACTER_RIG")
    assets = {}
    for kind, names in REQUIRED_ASSETS.items():
        obj = next((bpy.data.objects.get(n) for n in names if bpy.data.objects.get(n)), None)
        assets[kind] = {"present": bool(obj), "name": obj.name if obj else None}
        if obj and obj.type == "MESH":
            assets[kind]["metrics"] = mesh_metrics(obj)
    checks = {
        "rig_present": bool(rig and rig.type == "ARMATURE"),
        "all_required_character_assets_present": all(v["present"] for v in assets.values()),
        "body_has_real_mesh_density": bool(assets["body"].get("metrics",{}).get("vertices",0) >= 5000),
        "hair_is_separate_mesh": bool(assets["hair"].get("metrics",{}).get("vertices",0) >= 100),
        "clothes_are_separate_meshes": all(assets[k].get("metrics",{}).get("vertices",0) >= 100 for k in ("top","skirt")),
        "shoes_are_separate_meshes": all(assets[k].get("metrics",{}).get("vertices",0) >= 50 for k in ("left_shoe","right_shoe")),
    }
    deform_bones = [b.name for b in rig.data.bones if b.use_deform] if checks["rig_present"] else []
    checks["deform_skeleton_exists"] = len(deform_bones) >= 30
    checks["body_skin_weights_exist"] = bool(assets["body"].get("metrics",{}).get("vertex_groups",0) > 0)
    checks["hair_skinning_exists"] = bool(assets["hair"].get("metrics",{}).get("armature_modifiers",0) > 0)
    checks["garment_skinning_exists"] = all(assets[k].get("metrics",{}).get("armature_modifiers",0) > 0 for k in ("top","skirt"))
    checks["face_shape_keys_exist"] = bool(assets["body"].get("metrics",{}).get("has_shape_keys",False))
    # These are human/artist approval gates. The script never sets them automatically.
    checks["topology_artist_approved"] = bool(rig and rig.get("arash_topology_validated",False))
    checks["deformation_review_approved"] = bool(rig and rig.get("arash_deformation_tests_passed",False))
    checks["face_review_approved"] = bool(rig and rig.get("arash_facial_expression_tests_passed",False))
    checks["hand_review_approved"] = bool(rig and rig.get("arash_hand_articulation_tests_passed",False))
    checks["cinematic_review_approved"] = bool(rig and rig.get("arash_cinematic_review_passed",False))
    blockers = [k for k,v in checks.items() if not v]
    return {
        "engine": "ARASH Character & Animation Engine",
        "version": "0.4.0-v3-qa-foundation",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "production_ready" if not blockers else "prototype",
        "production_ready": not blockers,
        "checks": checks, "blockers": blockers,
        "rig": {"name": rig.name if rig else None, "bone_count": len(rig.data.bones) if rig else 0, "deform_bone_count": len(deform_bones)},
        "assets": assets,
        "limitations": [
            "Mesh counts and rig presence do not prove anatomical quality.",
            "Bounding-box fitting is only a coarse placement step, not body-aware garment tailoring.",
            "Automatic production approval is prohibited; deformation, face, hands and cinematic quality require visual evidence and review.",
            "Text-to-3D generation and cinematic motion generation require a real model/runtime endpoint; none is fabricated by this Blender audit."
        ]
    }

report = audit()
learning_path = os.path.abspath("ARASH_LEARNING_REPORT.json")
learning = {}
try:
    with open(learning_path, encoding="utf-8") as f:
        learning = json.load(f)
except (OSError, ValueError):
    learning = {"status": "not_run"}
report["learning"] = learning
report["character_generation_model"] = {
    "status": "not_implemented",
    "text_to_3d_training": False,
    "reason": "No licensed paired prompt-to-3D training dataset or pretrained model/runtime is configured. The fit learner is a separate small supervised policy and does not generate new human meshes."
}
out = os.path.abspath("ARASH_ENGINE_REPORT.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("ARASH_ENGINE_V3_STATUS=" + report["status"])
print("ARASH_ENGINE_V3_BLOCKERS=" + ",".join(report["blockers"]))
print("ARASH_ENGINE_V3_REPORT=" + out)
