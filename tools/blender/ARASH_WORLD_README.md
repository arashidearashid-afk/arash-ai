# ARASH WORLD — first procedural scene milestone

This folder now contains a prompt-to-scene planner and a Blender 4.x procedural environment builder.

## Planner
`src/animation/scene-builder.js` converts supported Persian/English keywords into a validated scene recipe (environment, weather, subject type, action, and output dimensions).

## Blender environment
`tools/blender/build_prompt_scene.py` creates a basic editable mountain/forest/coast/open-land environment, simple weather particles, camera and lighting. It requires Blender 4.x on a computer or server; it does not run inside GitHub Pages or a mobile browser.

Example:
```bash
ARASH_SCENE_SPEC='{"scene":{"environment":"mountain","weather":"snow"},"renderTarget":{"width":1280,"height":720}}' blender --background --python tools/blender/build_prompt_scene.py
```

## Honest capability boundary
This milestone is not a finished text-to-video system. It does not yet create detailed rigged human/animal assets, infer arbitrary stories, animate a character climbing, generate dialogue/lip sync, or export a finished film. The existing `create_character.py` remains a stylized starter mannequin/rig. Actual rendering needs Blender and compute resources on a worker machine.
