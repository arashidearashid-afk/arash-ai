# Stage 9 — Oral anatomy learning baseline

A CPU PyTorch baseline for 2D semantic segmentation of synthetic mouth-region illustrations.

Classes: background, outer lips, oral cavity, upper teeth, lower teeth, tongue, gums, jaw/chin.

The generated dataset is local and CC0. The checkpoint is a small segmentation baseline, not a 3D oral-geometry generator or speech/lip-sync model. Held-out synthetic scores measure only this synthetic task.

Still required for a production character pipeline:
- create/validate 3D oral meshes and topology (separate upper/lower teeth, gums, tongue, jaw);
- add compatible mouth/jaw/tongue bones and facial shape keys;
- build the 15-viseme speech set and coarticulation;
- align phonemes to audio and retarget visemes to the character's blendshapes;
- test speech, expressions, jaw motion and deformation in Blender/GLB with visual QA;
- validate real-image/generalization data with clear licenses before claiming real-world recognition.
