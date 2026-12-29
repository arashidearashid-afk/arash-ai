# ARASH + Ara 3D Gen integration

Ara is the **human character / rig / motion provider**, not a universal generator for all 3D categories.

## Automated proof-of-integration workflow
`.github/workflows/ara3d-character-build.yml` runs Ara CLI on a GitHub-hosted runner, creates two seeded character samples with walk/run/idle clips, and validates each real GLB binary for meshes, skeleton skins and animation clips. It uploads the generated files and a machine-readable validation report as a workflow artifact.

Run it from GitHub Actions → **ARASH Ara 3D Gen character build** → Run workflow.

## How Ara joins existing ARASH systems
- Ara creates rigged human GLB/FBX characters and retargeted human motion.
- ARASH Blender systems import those outputs for geometry inspection, measurements, fit, skin-weight transfer, QA and rendering.
- The current anatomical fitter is built around the existing CharMorph/Antonia scene object names and anatomical groups. Ara exports are not yet plug-compatible with that scene; a dedicated import/normalization adapter is required before passing them to that fitter. Do not silently substitute one rig for another.
- The existing fit learner learns bounded scale corrections only from human-approved examples; the current dataset has zero approved examples and therefore has not learned any corrections.

## Other 3D categories
Ara's human rig is not the generator for trees, rocks, animals, cars, aircraft, bicycles or complete landscapes. These need separate model adapters and validation profiles. The category manifest is at `tools/assets/ARASH_3D_LEARNING_CATALOG.json`. Uploading files to GitHub only catalogues them; it does not train a neural model. Only rights-cleared examples may enter a training dataset.

## Limits
The Ara workflow proves that its CLI can create rigged animated human assets on CI without a dedicated GPU. It does not prove that the assets are commercially production-ready, that Ara is already integrated into the live ARASH site, or that all non-human categories can be generated. No production website, Worker or main-branch change is made here.
