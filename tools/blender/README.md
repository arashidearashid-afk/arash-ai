# ARASH ANIMATION — Blender starter

## 1) Create the editable 3D character
Requires Blender 4.x. On a computer or cloud machine with Blender installed:

```bash
blender --background --python tools/blender/create_character.py
```

Creates a stylized modular humanoid, a 16-bone starter armature, an idle action, a portrait camera and lights, then saves `ARASH_CHARACTER_RIG.blend`.

## 2) Add the motion library
Run from the same project directory:

```bash
blender --background ARASH_CHARACTER_RIG.blend --python tools/blender/create_motion_library.py
```

Adds reusable keyframed actions: `ARASH_WALK_LOOP`, `ARASH_RUN_LOOP`, `ARASH_TALK_LOOP` and `ARASH_DANCE_LOOP`, while retaining the existing idle action. The script returns the rig to idle before saving.

## Current limitations
This is a procedural starter asset. Body parts are bone-parented modules, not a joined deform mesh with production skin weights. The motion library is hand-keyframed starter motion, not motion capture; IK controls, facial shape keys, GLB export, automated rendering and connection to the live ARASH website are not implemented yet.

The GitHub Actions core test workflow checks JavaScript project logic; it does not install Blender or validate the generated `.blend` file. Blender must be run on a computer or cloud machine. A mobile browser/Redmi Note 13 Pro 4G cannot perform this heavy 3D rendering locally.
