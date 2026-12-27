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


## Procedural geometry generation (new starter stage)

The unified runner can now generate a stylized starter body and seven separate 3D component meshes inside Blender, then feed them through the same fit/rig/validation path:

```bash
python3 tools/blender/run_character_engine.py \
  --blender blender --generate \
  --name ARASH_GIRL \
  --hair-style ponytail \
  --hair-color "#E8B94F" \
  --shirt-color "#F5F2EA" \
  --skirt-color "#3977B8" \
  --shoe-color "#E88CA7" \
  --output-dir arash_character_output
```

The geometry generator creates a stylized body silhouette, head, ears, arms, hands/fingers, legs/feet, hair cap/locks/ponytail, eyes/irises/pupils/highlights, brows, shirt, flared skirt and shoes as Blender mesh/curve geometry. The output is a reusable GLB/BLEND rig pipeline input.

**Quality boundary:** this is a procedural starter character, not a high-detail sculpt, not a photorealistic character and not a text-to-3D neural model. The first implementation uses smooth parametric surfaces and rounded forms. It needs visual render review, improved topology/surface fitting, clothing collision checks and motion deformation tests before being described as professional or production-ready. It does not infer a person's exact identity or body shape from a photo.


## Run from a phone through GitHub Actions

The Blender workflow has a manual `workflow_dispatch` form with a character name, hairstyle and color fields. From the repository's **Actions** tab, choose **ARASH Blender character engine checks v2**, tap **Run workflow**, set the options and start the run. When it completes, download the `arash-character-engine-ci` artifact; it contains the generated GLB/BLEND files and JSON reports.

This is a manual cloud-run path, not yet a button connected to the public ARASH website. A website-triggered job needs a secure server-side dispatch bridge and artifact delivery route; a GitHub token must never be embedded in browser JavaScript.
