# ARASH AI Character Engine

## One entry point

Use `tools/blender/run_character_engine.py` as the single command for the current character assembly pipeline. Internally it runs the fitting, rigging, skin-weight and validation stages in order, and stops if a stage fails.

```bash
python3 tools/blender/run_character_engine.py \
  --blender blender \
  --body character_body.glb \
  --assets-dir character_parts \
  --output-dir arash_character_output
```

The component folder currently requires seven GLB files: `hair.glb`, `eyes.glb`, `brows.glb`, `shirt.glb`, `skirt.glb`, `shoe_l.glb`, and `shoe_r.glb`.

## Pipeline

1. Import an existing upright humanoid body.
2. Fit each supplied component using body-relative bounds and world-space transforms.
3. Block the pipeline if a component is missing or fails the fitting-envelope gate.
4. Rig the assembled mesh with a proportional humanoid armature and automatic weights.
5. Reopen the saved Blender file and validate the armature, mesh modifier and positive weights.
6. Write a combined JSON report and GLB/BLEND outputs.

## Current limitations — important

This is a unified **orchestrator**, not yet a complete text/photo-to-3D generator. The seven component meshes and the body mesh must already exist as 3D files. It does not yet create detailed hair strands, eyes, brows, cloth, shoes or a complete body from a 2D photograph or prompt.

The fitting gate currently checks bounding envelopes, not surface landmarks, visual contact, self-intersections, garment collisions or motion deformation. Automatic weights are a starting point and need visual review in animation. The CI fixture is synthetic test geometry and is not a production character or proof of professional visual quality.

The engine must report these limitations and must not mark an actual character production-ready until real source meshes and stronger visual/deformation checks are available.
