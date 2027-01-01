#!/usr/bin/env python3
"""Create a review-only learning candidate from Blender + Game Development Studio reports.

This never approves an example, uploads data, or trains model weights.
"""
import json
import os
from pathlib import Path

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

structure = read_json("ARASH_CHARACTER_STRUCTURE.json")
inspection = read_json("game-development-studio-report/inspect.json")
validation = read_json("game-development-studio-report/validate.json")
memory = read_json("tools/learning/character_quality_memory.json")

inspect_data = inspection.get("data", {})
validate_data = validation.get("data", {})
candidate = {
    "schema": "arash.learning.asset-feedback-candidate.v1",
    "source": {
        "workflow": "ARASH free character + asset-learning pipeline",
        "workflow_run_id": os.environ.get("GITHUB_RUN_ID", ""),
        "commit_sha": os.environ.get("GITHUB_SHA", ""),
        "asset_path": "tools/blender/ARASH_CHARACTER.glb",
        "source_license": "MPFB GPL; MakeHuman system assets CC0",
    },
    "toolchain": {
        "blender": "4.2 LTS",
        "game_development_studio": "1.5.1",
        "character_base": "MPFB2 / MakeHuman",
        "paid_generation_providers_used": False,
    },
    "structure": structure,
    "asset_inspection": {
        "mesh_count": inspect_data.get("meshCount"),
        "vertex_count": inspect_data.get("vertexCount"),
        "triangle_count": inspect_data.get("triangleCount"),
        "material_count": inspect_data.get("materialCount"),
        "texture_count": inspect_data.get("textureCount"),
        "animation_count": inspect_data.get("animationCount"),
        "has_skin": inspect_data.get("hasSkin"),
        "has_uvs": inspect_data.get("hasUVs"),
        "warnings": inspect_data.get("warnings", []),
    },
    "validation": {
        "passed": validate_data.get("passed", False),
        "error_count": validate_data.get("errorCount"),
        "warning_count": validate_data.get("warningCount"),
        "checks_run": validate_data.get("checksRun"),
        "summary": validate_data.get("summary", {}),
        "failures": validate_data.get("failures", []),
    },
    "quality_memory_policy": {
        "schema": memory.get("schema"),
        "rejected_methods_count": len(memory.get("rejected_methods", [])),
        "acceptance_gates": memory.get("acceptance_gates", {}),
    },
    "visual_review": {
        "status": "pending-human-review",
        "human_approval_required": True,
        "approved": False,
        "notes": [],
    },
    "learning": {
        "record_status": "candidate-only",
        "owner_approved": False,
        "neural_training_eligible": False,
        "neural_training_executed": False,
        "reason": "A structural report and a valid GLB are not proof of artistic quality. A human must review the turntable and face renders and approve explicit corrections before this candidate can enter the training dataset.",
    },
}

Path("character-feedback-candidate.json").write_text(
    json.dumps(candidate, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(json.dumps({
    "candidate": "character-feedback-candidate.json",
    "gds_validation_passed": candidate["validation"]["passed"],
    "visual_review": candidate["visual_review"]["status"],
    "owner_approved": candidate["learning"]["owner_approved"],
    "neural_training": candidate["learning"]["neural_training_executed"],
}, ensure_ascii=False))
