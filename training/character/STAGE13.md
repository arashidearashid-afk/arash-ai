# Stage 13 — Facial blendshape prototype on a real rigged character

The workflow installs Blender on a CPU runner, imports the persisted Ara 3D Gen sample character, finds vertices weighted to the Head group, builds conservative spatial masks and creates 25 shape keys. It exports a new GLB and independently parses its morph-target payload.

Shape set: jaw open; bilateral smile/frown; pucker, wide, funnel and close; bilateral brow raise/down; blink and eye-wide; cheek raise; six starter visemes (A/E/O/U/F/M).

**Evidence boundary:** deterministic procedural geometry, not neural training and not hand-sculpted production animation. Masks are spatial heuristics using the sample's Head skin weights and source Y-up / face -Z convention. Workflow fails closed if it cannot find the Head group or minimum face regions. Passing structural validation proves morph targets survived export, not that expressions look anatomically correct. Human visual review, corrective shapes, eyelid contact, per-character calibration and audio-driven lip-sync remain necessary.

CPU-only; no paid API/GPU; no main-branch, website or Worker changes. Outputs persist only on the isolated training branch.
