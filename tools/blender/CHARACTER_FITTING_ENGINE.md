# ARASH Character Fitting Engine

## Purpose
`fit_character_assets.py` measures an existing upright humanoid body and fits a modular library of 3D assets into body-relative envelopes. It is the first fitting/quality-gate layer of the character pipeline.

## Inputs
- An existing humanoid body mesh in GLB/GLTF, FBX or OBJ.
- A folder containing these GLB assets: `hair.glb`, `eyes.glb`, `brows.glb`, `shirt.glb`, `skirt.glb`, `shoe_l.glb`, `shoe_r.glb`.

## Run
```bash
blender --background --python tools/blender/fit_character_assets.py -- \
  --body character_body.glb --assets-dir character_parts \
  --output assembled_character.glb --report character-fit-report.json
```

## Important quality boundary
The script uses measured body bounds, shape-preserving uniform scaling, body-relative placement and a strict required-asset gate. It writes a preview/report but exits with an error unless all seven assets exist and pass the fitting-envelope checks.

This is not yet a full garment simulation or visual-fit solver. A bounds check cannot prove that fabric hugs the torso, that hair strands follow the scalp, that eyes sit on the curved face, or that parts do not intersect during animation. Those require surface landmarks, collision/intersection checks, deformation tests and human-reviewed reference renders. It also does not generate detailed hair, clothing or shoes from a blank file: those geometries must come from a reusable asset library or a connected 3D generation model. The pipeline must not claim a finished character until those stronger checks pass.
