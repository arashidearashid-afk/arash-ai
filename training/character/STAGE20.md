# Stage 20 — Bake lip-sync curves into the 3D character

## Purpose
Turn Stage 19's 30 fps, 25-channel viseme curves into actual Blender shape-key
keyframes on the persisted Stage 13 character and export an animated GLB.

## Validation
- Confirm the source GLB contains all 25 expected facial shape keys.
- Keyframe each shape-key value for every Stage 19 frame.
- Export GLB with morph-target animation.
- Parse the exported GLB and verify animation channels target morph weights.
- Persist the animated GLB and machine-readable reports.

## Scope and limits
This is deterministic animation baking and structural export validation, not
neural training. It proves that the data pipeline can produce an animated GLB
with morph-weight channels. It does not prove that the facial deformations look
natural, that speech boundaries are accurate for human recordings, or that the
character is production-ready. The current source speech is synthetic Persian
TTS and the sample character is the existing procedural blendshape prototype.
