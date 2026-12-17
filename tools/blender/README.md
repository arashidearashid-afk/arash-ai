# ARASH ANIMATION — Blender starter

## Create the first editable 3D character
Requires Blender 4.x. On a computer or cloud machine with Blender installed:

```bash
blender --background --python tools/blender/create_character.py
```

The script creates a stylized modular humanoid, a 16-bone starter armature, a looping idle action, a portrait camera and lights, then saves `ARASH_CHARACTER_RIG.blend` in Blender's working directory.

This is a starter rig for pipeline development. The body parts are bone-parented modules; it is not production-quality skin weighting, facial rigging, or motion capture. Next upgrades: joined deform mesh with automatic weights, IK controls, facial shape keys, walk/run/talk/dance actions, GLB export and render queue integration.
