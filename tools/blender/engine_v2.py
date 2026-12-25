# ARASH ANIMATION ENGINE — honest production-readiness audit.
# Presence of bones/objects/actions is NOT proof of professional character quality.
# This audit deliberately keeps procedural prototype characters out of production_ready.
import bpy
import json
import os
from datetime import datetime, timezone

RENDER_PROFILES = {
    "preview": {"width": 480, "height": 854, "fps": 12, "engine": "BLENDER_EEVEE_NEXT", "samples": 16},
    "hd": {"width": 1280, "height": 720, "fps": 24, "engine": "BLENDER_EEVEE_NEXT", "samples": 32},
    "fhd": {"width": 1920, "height": 1080, "fps": 24, "engine": "BLENDER_EEVEE_NEXT", "samples": 64},
    "4k": {"width": 3840, "height": 2160, "fps": 24, "engine": "BLENDER_EEVEE_NEXT", "samples": 96},
}

def configure_render_profile(scene, profile_name="preview"):
    if profile_name not in RENDER_PROFILES:
        raise ValueError("Unknown ARASH render profile: " + str(profile_name))
    profile = RENDER_PROFILES[profile_name]
    scene.render.engine = profile["engine"]
    scene.render.resolution_x = profile["width"]
    scene.render.resolution_y = profile["height"]
    scene.render.resolution_percentage = 100
    scene.render.fps = profile["fps"]
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = profile["samples"]
    return dict(profile)

def audit_character():
    rig = bpy.data.objects.get("ARASH_CHARACTER_RIG")
    bones = list(rig.data.bones) if rig and rig.type == "ARMATURE" else []
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    deform_meshes = []
    weighted_meshes = []
    for obj in meshes:
        if rig and any(m.type == "ARMATURE" and m.object == rig for m in obj.modifiers):
            deform_meshes.append(obj.name)
        if len(obj.vertex_groups):
            weighted_meshes.append(obj.name)

    bone_names = [b.name.lower() for b in bones]
    face_tokens = ("face", "jaw", "eye", "brow", "mouth", "lip", "cheek")
    finger_tokens = ("thumb", "index", "middle", "ring", "pinky", "finger", "digit")
    face_bones = [n for n in bone_names if any(t in n for t in face_tokens)]
    finger_bones = [n for n in bone_names if any(t in n for t in finger_tokens)]

    ik_constraints = []
    if rig:
        for pb in rig.pose.bones:
            for c in pb.constraints:
                if c.type == "IK":
                    ik_constraints.append(pb.name + ":" + c.name)

    actions = sorted({a.name for a in bpy.data.actions})
    nla_tracks = [t.name for t in rig.animation_data.nla_tracks] if rig and rig.animation_data else []
    unified = bpy.data.objects.get("ARASH_BODY_UNIFIED_SKIN")
    shape_key_objects = []
    for obj in meshes:
        if obj.data.shape_keys and len(obj.data.shape_keys.key_blocks) > 1:
            shape_key_objects.append({"object": obj.name, "keys": [k.name for k in obj.data.shape_keys.key_blocks[1:]]})

    # These are explicit evidence flags. They must be set only by real validation
    # scripts/artists after successful topology and pose-deformation tests.
    topology_validated = bool(rig and rig.get("arash_topology_validated", False))
    deformation_tests_passed = bool(rig and rig.get("arash_deformation_tests_passed", False))
    facial_expression_tests_passed = bool(rig and rig.get("arash_facial_expression_tests_passed", False))
    hand_articulation_tests_passed = bool(rig and rig.get("arash_hand_articulation_tests_passed", False))
    cinematic_review_passed = bool(rig and rig.get("arash_cinematic_review_passed", False))

    required_face_hair_assets_present = bool(rig and rig.get("arash_required_face_hair_assets_present", False))
    checks = {
        "armature_present": bool(rig),
        "required_eyes_brows_lashes_hair_assets_present": required_face_hair_assets_present,
        "weighted_deforming_mesh_exists": bool(deform_meshes and weighted_meshes),
        "facial_controls_exist": len(face_bones) >= 8,
        "finger_controls_exist": len(finger_bones) >= 10,
        "ik_constraints_exist": len(ik_constraints) >= 4,
        "motion_actions_exist": len(actions) >= 3,
        "unified_body_mesh_exists": bool(unified and unified.type == "MESH"),
        "production_topology_artist_validated": topology_validated,
        "pose_deformation_tests_passed": deformation_tests_passed,
        "facial_expression_tests_passed": facial_expression_tests_passed,
        "hand_articulation_tests_passed": hand_articulation_tests_passed,
        "cinematic_visual_review_passed": cinematic_review_passed,
    }
    blockers = [name for name, passed in checks.items() if not passed]
    # No automatic production approval from object counts. An artist-reviewed
    # evidence gate is mandatory even when all structural checks exist.
    production_ready = all(checks.values())

    return {
        "engine": "ARASH ANIMATION ENGINE",
        "engine_version": "0.3.0-honest-quality-gate",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "production_ready" if production_ready else "prototype",
        "production_ready": production_ready,
        "checks": checks,
        "production_blockers": blockers,
        "character": {
            "rig": rig.name if rig else None,
            "bone_count": len(bones),
            "face_control_bones": face_bones,
            "finger_control_bones": finger_bones,
            "mesh_count": len(meshes),
            "weighted_deforming_meshes": deform_meshes,
            "vertex_group_meshes": weighted_meshes,
            "unified_body_vertices": len(unified.data.vertices) if unified and unified.type == "MESH" else 0,
            "facial_shape_key_objects": shape_key_objects,
            "ik_constraints": ik_constraints,
            "actions": actions,
            "nla_tracks": nla_tracks,
            "material_count": len(bpy.data.materials),
            "loaded_asset_types": rig.get("arash_loaded_asset_types", "") if rig else "",
            "required_face_hair_assets_present": required_face_hair_assets_present,
        },
        "render_profiles": RENDER_PROFILES,
        "required_next_stages": [
            "replace procedural blob/ellipsoid construction with artist-quality sculpted or licensed base mesh",
            "retopology and clean edge flow for shoulders, elbows, hips, knees, face and hands",
            "continuous weighted skin with corrective deformation tests",
            "facial blendshapes for blink, smile, frown, phonemes and jaw opening",
            "separate articulated finger segments and hand pose library",
            "groomed layered hair and tailored clothing with folds and thickness",
            "motion capture or animator-authored body mechanics and foot contact",
            "lighting, camera, environment and cinematic visual review",
        ],
        "note": "A successful Blender render or the presence of rig controls does not mean the character is professional. Production status requires explicit test evidence and visual approval.",
    }

def main():
    report = audit_character()
    path = os.path.abspath("ARASH_ENGINE_REPORT.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    print("ARASH_ENGINE_STATUS=" + report["status"])
    print("ARASH_ENGINE_PRODUCTION_READY=" + str(report["production_ready"]))
    print("ARASH_ENGINE_BLOCKERS=" + ",".join(report["production_blockers"]))
    print("ARASH_ENGINE_REPORT=" + path)

if __name__ == "__main__":
    main()
