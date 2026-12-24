# ARASH ANIMATION ENGINE v2 — modular quality audit and render profiles.
# This is an honest preflight layer: it reports missing production features instead
# of labelling a successful file export as a professional animation engine.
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
    """Apply a named render profile. Production profiles are opt-in, not default."""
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
    bone_names = [bone.name.lower() for bone in bones]
    meshes = [obj for obj in bpy.data.objects if obj.type == "MESH"]
    armature_meshes = []
    weighted_meshes = []
    for obj in meshes:
        if any(mod.type == "ARMATURE" and mod.object == rig for mod in obj.modifiers):
            armature_meshes.append(obj.name)
        if len(obj.vertex_groups) > 0:
            weighted_meshes.append(obj.name)

    face_tokens = ("face", "jaw", "eye", "brow", "mouth", "lip", "cheek")
    finger_tokens = ("thumb", "index", "middle", "ring", "pinky", "finger", "digit")
    face_bones = [name for name in bone_names if any(token in name for token in face_tokens)]
    finger_bones = [name for name in bone_names if any(token in name for token in finger_tokens)]

    ik_constraints = []
    if rig:
        for pose_bone in rig.pose.bones:
            for constraint in pose_bone.constraints:
                if constraint.type == "IK":
                    ik_constraints.append(pose_bone.name + ":" + constraint.name)

    action_names = sorted({action.name for action in bpy.data.actions})
    nla_tracks = []
    if rig and rig.animation_data:
        nla_tracks = [track.name for track in rig.animation_data.nla_tracks]

    checks = {
        "armature_present": bool(rig),
        "deforming_skinned_mesh": len(armature_meshes) > 0 and len(weighted_meshes) > 0,
        "facial_rig": len(face_bones) >= 8,
        "finger_rig": len(finger_bones) >= 10,
        "ik_controls": len(ik_constraints) >= 4,
        "motion_library": len(action_names) >= 3,
        "character_meshes_present": len(meshes) >= 8,
    }
    missing = [name for name, passed in checks.items() if not passed]
    production_ready = len(missing) == 0

    return {
        "engine": "ARASH ANIMATION ENGINE",
        "engine_version": "0.2.0-audit-foundation",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "production_ready" if production_ready else "prototype",
        "checks": checks,
        "missing_requirements": missing,
        "character": {
            "rig": rig.name if rig else None,
            "bone_count": len(bones),
            "face_bones": face_bones,
            "finger_bones": finger_bones,
            "mesh_count": len(meshes),
            "armature_deformed_meshes": armature_meshes,
            "vertex_weighted_meshes": weighted_meshes,
            "ik_constraints": ik_constraints,
            "actions": action_names,
            "nla_tracks": nla_tracks,
            "material_count": len(bpy.data.materials),
        },
        "render_profiles": RENDER_PROFILES,
        "next_modules": [
            "character_topology_and_skinning",
            "facial_expression_rig",
            "finger_and_hand_rig",
            "motion_capture_retargeting",
            "scene_and_camera_director",
            "dialogue_and_lip_sync",
            "cinematic_render_manager",
        ],
    }

def main():
    report = audit_character()
    output_path = os.path.abspath("ARASH_ENGINE_REPORT.json")
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    print("ARASH_ENGINE_STATUS=" + report["status"])
    print("ARASH_ENGINE_MISSING=" + ",".join(report["missing_requirements"]))
    print("ARASH_ENGINE_REPORT=" + output_path)

if __name__ == "__main__":
    main()
