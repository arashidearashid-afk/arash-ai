# ARASH ANIMATION — Blender starter pipeline

Requires Blender 4.x with the glTF 2.0 exporter enabled. Run these scripts from the repository root on a computer or cloud machine with Blender installed.

## 1) Create the editable character

```bash
blender --background --python tools/blender/create_character.py
```

Creates the modular humanoid, 16-bone starter armature, idle action, portrait camera and lights. Saves `ARASH_CHARACTER_RIG.blend`.

## 2) Add hand and foot IK controls

```bash
blender --background ARASH_CHARACTER_RIG.blend --python tools/blender/setup_ik_controls.py
```

Adds four non-deforming control bones and two-bone IK constraints for both hands and both feet. This is a basic IK foundation; pole-vector controls and custom animator widgets are not included yet.

## 3) Add the motion library

```bash
blender --background ARASH_CHARACTER_RIG.blend --python tools/blender/create_motion_library.py
```

Adds hand-keyframed actions: `ARASH_WALK_LOOP`, `ARASH_RUN_LOOP`, `ARASH_TALK_LOOP` and `ARASH_DANCE_LOOP`, retaining the idle action. This is starter animation, not motion capture.

## 4) Export a GLB character

```bash
blender --background ARASH_CHARACTER_RIG.blend --python tools/blender/export_glb.py
```

Exports the selected character meshes and armature to `ARASH_CHARACTER.glb`, including the currently active action. To package multiple clips in one GLB, arrange them as NLA tracks before export.

## Current limitations

This is a procedural starter asset. Body parts are bone-parented modules, not a joined deform mesh with production skin weights. The IK setup has no pole-vector controls. The motion clips are hand-keyframed. No facial shape keys, automated render queue, cloud rendering service or live website integration has been implemented yet.

The GitHub Actions core tests validate JavaScript project logic; they do not install Blender or verify the generated `.blend`/ `.glb` assets. Blender must actually run on a computer or cloud machine. A mobile browser/Redmi Note 13 Pro 4G cannot perform this heavy 3D rendering locally.
