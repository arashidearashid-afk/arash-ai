#!/usr/bin/env python3
"""Build and validate a reusable, character-neutral facial-rig specification.

This is deterministic rig metadata, not neural training and not a bound Blender rig.
"""
import argparse, json, copy
from pathlib import Path

BONES = {
    "head": "head", "jaw": "jaw", "eye.L": "eye.L", "eye.R": "eye.R",
    "lid_upper.L": "lid_upper.L", "lid_upper.R": "lid_upper.R",
    "lid_lower.L": "lid_lower.L", "lid_lower.R": "lid_lower.R",
    "brow_inner.L": "brow_inner.L", "brow_inner.R": "brow_inner.R",
    "brow_outer.L": "brow_outer.L", "brow_outer.R": "brow_outer.R",
    "lip_upper": "lip_upper", "lip_lower": "lip_lower",
    "mouth_corner.L": "mouth_corner.L", "mouth_corner.R": "mouth_corner.R",
    "cheek.L": "cheek.L", "cheek.R": "cheek.R",
}
CONTROLS = [
    {"name":"jaw_open","type":"scalar","min":0.0,"max":1.0,"drives":["jaw"],"channel":"rotation_x"},
    {"name":"jaw_forward","type":"scalar","min":-1.0,"max":1.0,"drives":["jaw"],"channel":"translation_y"},
    {"name":"eye_look_x","type":"scalar","min":-1.0,"max":1.0,"drives":["eye.L","eye.R"],"channel":"rotation_z"},
    {"name":"eye_look_y","type":"scalar","min":-1.0,"max":1.0,"drives":["eye.L","eye.R"],"channel":"rotation_x"},
    {"name":"blink_L","type":"scalar","min":0.0,"max":1.0,"drives":["lid_upper.L","lid_lower.L"],"channel":"rotation"},
    {"name":"blink_R","type":"scalar","min":0.0,"max":1.0,"drives":["lid_upper.R","lid_lower.R"],"channel":"rotation"},
    {"name":"brow_raise","type":"scalar","min":-1.0,"max":1.0,"drives":["brow_inner.L","brow_inner.R","brow_outer.L","brow_outer.R"],"channel":"translation_y"},
    {"name":"brow_furrow","type":"scalar","min":0.0,"max":1.0,"drives":["brow_inner.L","brow_inner.R"],"channel":"translation_x"},
    {"name":"smile","type":"scalar","min":0.0,"max":1.0,"drives":["mouth_corner.L","mouth_corner.R"],"channel":"translation"},
    {"name":"frown","type":"scalar","min":0.0,"max":1.0,"drives":["mouth_corner.L","mouth_corner.R"],"channel":"translation"},
    {"name":"mouth_wide","type":"scalar","min":0.0,"max":1.0,"drives":["lip_upper","lip_lower","mouth_corner.L","mouth_corner.R"],"channel":"translation"},
    {"name":"pucker","type":"scalar","min":0.0,"max":1.0,"drives":["lip_upper","lip_lower"],"channel":"translation"},
    {"name":"cheek_raise","type":"scalar","min":0.0,"max":1.0,"drives":["cheek.L","cheek.R"],"channel":"translation"},
]
VISEMES = ["sil","PP","FF","TH","DD","kk","CH","SS","nn","RR","aa","E","I","O","U"]

def build_spec():
    return {
      "schema":"arash.face-rig.v1",
      "stage":12,
      "rig_type":"character_neutral_facial_control_specification",
      "coordinate_convention":{"up_axis":"Y","forward_axis":"-Z","rotation_unit":"radians","normalized_controls":True},
      "required_bone_roles":copy.deepcopy(BONES),
      "controls":copy.deepcopy(CONTROLS),
      "viseme_channels":list(VISEMES),
      "constraints":[
        {"name":"jaw_hinge","bone":"jaw","kind":"limited_rotation","axis":"X","min":-0.12,"max":0.72},
        {"name":"eye_aim","bones":["eye.L","eye.R"],"kind":"paired_rotation","horizontal_limit":0.65,"vertical_limit":0.45},
        {"name":"blink_clamp","bones":["lid_upper.L","lid_upper.R","lid_lower.L","lid_lower.R"],"kind":"normalized_clamp","min":0.0,"max":1.0},
        {"name":"bilateral_symmetry","pairs":[["eye.L","eye.R"],["lid_upper.L","lid_upper.R"],["brow_inner.L","brow_inner.R"],["mouth_corner.L","mouth_corner.R"]],"kind":"mirror_default"}
      ],
      "viseme_retargeting":{"input_channels":list(VISEMES),"target_bones":["jaw","lip_upper","lip_lower","mouth_corner.L","mouth_corner.R"],"per_character_calibration_required":True},
      "validation":{"all_control_bones_declared":True,"control_ranges_valid":True,"required_roles_count":len(BONES),"control_count":len(CONTROLS)},
      "limitations":[
        "This is a reusable rig specification, not a Blender armature bound to a character mesh.",
        "Character-specific bone-name mapping, rest-pose calibration and skin weights are still required.",
        "No blendshape sculpting, eyelid surface deformation, corrective shapes or production deformation QA is included.",
        "Stage 10 viseme curves still need retargeting and audio phoneme timestamps."
      ]
    }

def validate(spec):
    assert spec["schema"] == "arash.face-rig.v1"
    roles=set(spec["required_bone_roles"].values())
    names=set()
    for c in spec["controls"]:
        assert c["name"] not in names, f"duplicate control: {c['name']}"
        names.add(c["name"])
        assert c["min"] <= c["max"], f"invalid range: {c['name']}"
        assert c["drives"], f"empty driver list: {c['name']}"
        missing=set(c["drives"])-roles
        assert not missing, f"undeclared bones: {sorted(missing)}"
    assert {"jaw_open","eye_look_x","eye_look_y","blink_L","blink_R","brow_raise","smile","frown","pucker"} <= names
    assert len(spec["viseme_channels"]) == 15
    assert len(roles) >= 16
    return {"status":"passed","schema":spec["schema"],"bone_role_count":len(roles),
            "control_count":len(spec["controls"]),"viseme_channel_count":len(spec["viseme_channels"]),
            "constraint_count":len(spec["constraints"]),"limitations":spec["limitations"]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",required=True); p.add_argument("--report",required=True)
    a=p.parse_args(); spec=build_spec(); report=validate(spec)
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    Path(a.report).parent.mkdir(parents=True,exist_ok=True)
    Path(a.output).write_text(json.dumps(spec,indent=2)+"\\n")
    Path(a.report).write_text(json.dumps(report,indent=2)+"\\n")
    print(json.dumps(report))
if __name__=="__main__": main()
