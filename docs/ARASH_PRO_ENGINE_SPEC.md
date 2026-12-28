# ARASH Professional Character & Animation Engine — build specification

## Product contract
A user describes a character or scene in natural language (or supplies a reference image). ARASH must produce a reusable, fully dressed, rigged character and then animate that same character in coherent scenes. A Blender file, a GLB import, a rig, or a successful still render is not by itself a finished animation engine.

## Runtime pipeline
1. **Request compiler** — normalize the prompt into a character bible, scene graph, actions, dialogue, style, camera and audio requirements. Preserve character identity across shots.
2. **Character asset generation** — create or retrieve a licensed production-grade base mesh; generate face, body proportions, hands, feet and topology. Reference-image reconstruction must preserve identity and proportions.
3. **Appearance fitting** — choose hairstyle, groom, brows, eyes, clothing and footwear. Fit to anatomical landmarks and surface distances; retain garment thickness/folds. Detect intersections, scalp gaps and floating parts. Retry with bounded corrections.
4. **Rigging** — humanoid skeleton, skin weights, corrective shapes, face blendshapes/phonemes, fingers, IK/FK and foot contact.
5. **Motion** — retarget authored/mocap motion, solve transitions, balance, contacts and secondary motion. Do not substitute sinusoidal bone rotations for a finished walk/run/dance.
6. **Scene assembly** — build environments, props, lighting, camera paths and continuity from the scene graph.
7. **Audio** — dialogue/voice, lip sync, ambience, Foley and music with timing aligned to shots.
8. **Render and delivery** — preview first, then selected quality/resolution; encode final video and provide project/assets.

## Non-negotiable quality gates
- Asset license and provenance recorded.
- Character silhouette, topology, materials and face reviewed.
- Neutral + extreme-pose deformation renders inspected.
- Hair/scalp coverage and cloth/body intersections checked in multiple poses.
- Hands, fingers, facial expressions and lip-sync checked.
- Foot contact, balance and motion continuity reviewed.
- Final multi-shot continuity and audio sync reviewed.
- Failed gates block the production-ready label and final delivery.

## Current honest baseline (2026-12-28)
The repository contains a CharMorph Antonia + Rigify base build, imported CC0 hair/clothing/shoe assets, a Blender render-review workflow and an audit script. The appearance fitter currently uses coarse bounding-box transforms and nearest-vertex weight transfer. These are prototype techniques; they cannot guarantee tailored clothing or natural hair placement. Starter actions are not animator-authored production motion. There is no configured text-to-3D model endpoint, no dedicated GPU service, and no confirmed zero-cost hosted model capable of delivering studio-quality assets. Do not claim those capabilities until a real endpoint and successful artifacts exist.

## Delivery plan
- Phase A: stabilize build and asset provenance; make every Blender failure fail CI; produce reproducible review artifacts.
- Phase B: replace bounding-box garment fitting with landmark/surface-aware fitting and collision/intersection QA; add neutral/extreme-pose render tests.
- Phase C: use a production-quality licensed base mesh and real groom/garment assets; add face blendshapes, corrective deformation and articulated hands.
- Phase D: retarget high-quality motion clips and validate foot contact and transitions.
- Phase E: connect a real text/image-to-3D generation endpoint and scene compiler; add multi-shot scene/audio orchestration.
- Phase F: optimize rendering tiers and deliver reusable character packages plus final video.

## Cost/compute constraint
The project must remain cloud-run and phone-operable. GitHub Actions can run Blender batch jobs but is not a permanent GPU inference service and its free minutes/storage are limited. Do not silently add paid APIs or pretend unavailable compute is free. External generation adapters must be disabled until credentials, pricing and a viable budget are explicitly configured.
