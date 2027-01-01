# Stage 12 — Reusable facial-rig control specification

This stage defines a character-neutral facial rig contract with 18 named bone roles, 13 normalized animator controls, bilateral eye aim/blink controls, brow controls, mouth-corner controls, jaw hinge limits and the 15 Stage 10 viseme channels.

Run:
```bash
cd training/character
python -m unittest -v test_face_rig.py
python build_face_rig.py --output /tmp/arash-face-rig/face-rig-spec.json --report /tmp/arash-face-rig/validation.json
```

The workflow validates and permanently commits the rig specification and report to `models/character/face-rig/` on the isolated feature branch.

**Important boundary:** this is deterministic rig metadata, not neural training and not yet a Blender armature skinned to a character. The upstream character foundation has a 66-joint rig, but its exact facial bone names/rest pose and mesh skin weights must be mapped and checked before binding. Corrective blendshapes, eyelid deformation, facial sculpting and visual QA remain later work. CPU-only; no paid service/GPU; no website or Worker changes.
