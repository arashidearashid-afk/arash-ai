# ARASH + Ara 3D Gen + General 3D Learning Roadmap

## Scope and safety
This integration is experimental and stays on the feature branch. It does not change the production website, Worker, or main branch.

Ara 3D Gen is a human-character pipeline, not a universal generator for mountains, trees, cars, aircraft, animals, or complete landscapes. Its public project documents rigged human characters, clothing/appearance, animation, vehicles/props, Blender/Unity/Unreal/Godot workflows, and an MIT-licensed codebase with CC0 character data. Verify each upstream release and bundled asset licence before commercial redistribution.

## Division of responsibility
- Ara adapter: generate/import human characters and use its supported animation/rigging/export features.
- ARASH measurement + anatomical fitting: measure body/regions and fit compatible hair, clothing, footwear and accessories.
- ARASH QA: validate geometry, scale, orientation, collisions, missing textures, rig/weights and review renders. A CI pass is not proof of visual quality.
- ARASH learning loop: learn only from reviewed, explicitly approved examples. Failed or unreviewed outputs are not positive labels.
- Specialist asset generators: separate models/adapters for single objects, animals/vehicles and full environments. Do not treat Ara as a universal scene model.
- Blender: assembly, retargeting, rendering and export.

## Data-to-learning pipeline
1. Upload only assets the contributor owns or has permission to use.
2. Store metadata in the catalog manifest; keep large binary assets in Git LFS or external object storage rather than normal Git history.
3. Record category, source, licence, attribution, format, units, scale, orientation, topology, textures, rig and review status.
4. Normalize assets (units, axis, origin, scale, mesh checks) and create preview renders.
5. Human reviewer approves/rejects the asset and labels defects. Never automatically treat an imported model as ground truth.
6. Use approved examples to train category-specific models or fit policies. A JSON catalogue is retrieval/training data preparation, not model training by itself.
7. Evaluate on held-out examples before enabling a model. Keep model version, dataset version, metrics and rollback path.
8. Generate a new asset from a prompt using an appropriate pretrained generator; run ARASH QA and fitting; save the reviewed correction as a new example.

## Category roadmap
- Human characters: Ara 3D Gen / MakeHuman-compatible assets; rigging and animation.
- Individual objects (trees, rocks, cars, bicycles, aircraft, furniture): image-to-3D or text-to-3D specialist model; then Blender cleanup.
- Animals: category-appropriate 3D generator plus rig/retargeting; Ara's human rig is not assumed to fit animals.
- Environments (mountains, beaches, forests, cities): scene/world generation model; check whether output is mesh, Gaussian splats, NeRF or video, because these are not interchangeable.
- Weather/sky/water: procedural Blender systems or specialized environment models.

## Compute and zero-budget policy
GitHub Actions CPU runners can run metadata validation, unit tests, Blender scripts that fit within runner limits, and small procedural tasks. They are not a free unlimited GPU-training service. Heavy inference/fine-tuning requires a compatible GPU somewhere. Begin with pretrained models and small curated datasets; do not promise full foundation-model training without compute.

## Acceptance tests before claiming integration
- Build one Ara human character and export GLB/FBX where supported.
- Import the exported asset into Blender and validate armature, skin weights, scale, materials and animation.
- Run ARASH fitting and QA on at least one approved hair/clothing/shoe set.
- Demonstrate one object-generation adapter separately (not a human character).
- Demonstrate one environment adapter separately and identify its output representation.
- Publish reports and preview images as workflow artifacts; keep production gate closed if visual QA fails.

## Current implementation status
This document defines the integration plan only. It does not claim that Ara has already been installed, invoked by ARASH, or passed end-to-end tests. The existing fit learner remains a conservative correction-policy learner and is not a general text-to-3D neural model.
