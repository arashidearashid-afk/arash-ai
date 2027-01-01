# Stage 11 — Editable 3D oral anatomy blockout

Stage 11 creates a standards-compliant glTF 2.0 binary asset (GLB) using only Python's standard library. The asset contains independently named meshes for the oral cavity, upper/lower lips, upper/lower gums, tongue, jaw/chin and 16 separate teeth (8 upper, 8 lower). A structural validator checks the GLB header/chunks, component inventory, mesh separation and accessors.

Run:
\`\`\`bash
python training/character/build_oral_blockout.py --output /tmp/arash-mouth.glb --report /tmp/arash-mouth-report.json
python training/character/validate_oral_glb.py /tmp/arash-mouth.glb
python -m unittest discover -s training/character -p 'test_oral_blockout.py'
\`\`\`

This is a procedural low-poly geometric blockout, not a neural model and not production dental anatomy. It has no UVs, textures, rig, skinning, blendshapes, jaw/teeth animation or audio link. Blender import, visual inspection, anatomical refinement, retopology and character-specific facial rigging remain required. No paid service or GPU is used.
