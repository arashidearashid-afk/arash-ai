# ARASH Character Anatomy & Animation Foundation

This stage builds and validates real, rigged 3D human characters from a pinned,
open-source generator and CC0 MakeHuman source assets. It is a geometry/rigging
foundation, **not a neural model checkpoint**. Do not describe these assets as
proof that ARASH has learned a generative neural model.

## Pinned source and rights

- Generator: https://github.com/TuriaArt/3d-gen-TU
- Pinned source commit: `3d78dcad462feeeb64db7fe667a7c34105a10a45`
- Generator code: MIT.
- MakeHuman body, morph targets, skeleton and system assets: CC0 1.0.
- Source licence notice: `scripts/ASSETS_LICENSE.txt` in the pinned generator.
- Source assets are downloaded at workflow time; they are not copied into ARASH
  production or the main branch.

## Real character construction curriculum

1. **Face anatomy:** head and face silhouette; eye sockets and eye meshes;
   iris/eye colour; brows and lashes; nose, lips, mouth, ears, cheeks and chin
   using the source morph targets and detail sliders.
2. **Body anatomy:** neck, torso, shoulders, arms, hands, fingers, pelvis, legs
   and feet; macro body proportions and body-shape targets.
3. **Appearance:** hair, skin, clothing pieces, shoes and accessories; fitted
   proxy meshes must follow the changed body without obvious intersections.
4. **Rigging:** skeleton hierarchy, bind pose, skin weights, facial jaw/eye
   bones, A/T pose conversion and deformation checks.
5. **Animation:** idle, walk, run, turn, jump, emote and hand poses; export and
   re-import checks must verify that the skinned mesh deforms and animation
   channels survive export.

## What the pinned source actually provides

The upstream documentation describes a 13,378-quad base mesh, 935 morph
targets, 219 detail sliders, photo-based skin textures, separate eye/brow/lash,
hair, clothing and shoe assets, and 25/65/163-bone rig options. It also provides
GLB/FBX/OBJ export and an animation evaluator. These are authored geometry and
procedural controls, not a trained model that invents arbitrary new anatomy.

## Validation workflow

The manual GitHub Actions workflow downloads the pinned source and CC0 data,
builds its asset packs, runs the upstream character/export self-tests, runs the
GLB runtime animation check, and uploads generated sample exports plus a
provenance report. It runs on CPU and does not call paid APIs.

Passing this workflow proves the pinned generator can construct and export the
tested characters. It does **not** prove ARASH runtime integration, photo-to-3D,
text-to-3D, neural facial generation, clothing simulation, or production-quality
results for arbitrary user prompts. Those require separate adapters, datasets,
held-out tests and approval before integration.


## ARASH integration contract

The isolated ARASH branch also contains `src/animation/character-pipeline.js`.
It validates a character assembly request, enumerates face/body/hair/clothing/
shoe/rig components, records the pinned source and export requirements, and
exposes capability boundaries. `src/core/brain.js` routes character-building
and animation prompts to the animation workspace; `src/animation/engine.js`
attaches the assembly contract to every animation plan.

This is orchestration and validation, not neural mesh generation. The generated
sample GLB is persisted by the character workflow only after successful export
and structural validation. The workflow's persistence step runs only for pushes
to the isolated feature branch; it never deploys to the website or Worker.


## Stage 8 — Real 3D geometry and topology QA

The character export workflow now runs a separate geometry inspection against
the actual generated GLB. It decodes vertex positions, triangle indices,
JOINTS_0 and WEIGHTS_0; checks finite coordinates, index ranges, degenerate
triangles, boundary/non-manifold edge counts and normalized skin weights; and
reports morph-target count plus name-based head/face, torso, arms, hands,
fingers, legs and feet bone coverage.

Run locally with:

\`python -m pip install numpy\`
\`python -m unittest -v training/character/test_geometry_validator.py\`
\`python training/character/validate_character_geometry.py --input path/to/character.glb --output geometry-qa.json\`

The report is committed beside the validated character asset only after the
pinned generator export and geometry checks succeed. This is static mesh QA,
not a neural model training run, Blender deformation simulation, or human
visual approval. Bone-name matches do not prove correct anatomical placement.
The next substage must test posed deformation and hand/finger articulation.
