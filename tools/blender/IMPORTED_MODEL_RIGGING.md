# ARASH imported-model rigging (Blender)

This worker rigs an **existing 3D humanoid mesh**. It does not convert a 2D photograph into a 3D mesh.

## Run locally or in a Blender-enabled worker

```bash
blender --background --python tools/blender/rig_imported_humanoid.py -- \\
  --input /path/to/character.glb --output-dir /path/to/output --name ARASH_CHARACTER
```

Supported inputs: GLB/GLTF, FBX and OBJ. Outputs: rigged GLB, editable BLEND and JSON report.

## What it does
- Imports the supplied mesh and measures its bounding box.
- Creates a proportional 18-bone humanoid armature.
- Runs Blender automatic bone-heat skin weighting and adds an Armature modifier.
- Fails if no mesh actually receives positive vertex weights.
- Exports GLB and saves the editable Blender scene.

## Important limitations
- Input must already be a usable, upright humanoid 3D mesh. A JPG/PNG cannot be passed to this rigging script.
- Proportional bone placement assumes a roughly upright character, Z-up, centered left/right, with the face toward -Y.
- Automatic weights may fail on non-manifold, disconnected, very thin or badly scaled topology. Successful weighting is not proof of good deformation; inspect a walk/run test and correct weights where needed.
- A separate image-to-3D provider or reconstruction model is still needed before a photograph can enter this worker. No paid provider or secret API key is assumed.
