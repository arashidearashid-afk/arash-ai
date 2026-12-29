# ARASH ↔ Animato motion bridge

Animato is an MIT-licensed, self-hosted text-to-animation tool for rigged FBX/glTF models. It inspects the armature, builds a detailed prompt, and uses an LLM to write a Blender Python animation script. Baking/export is performed by headless Blender. It does not train a new ARASH foundation model.

Upstream: https://github.com/otdnnc/Animato

## What this integration does

ARASH rigged GLB
  -> private Animato /api/upload
  -> Animato /api/prompt (skeleton + axes + units + motion request)
  -> ARASH_ANIMATO/<model>.animato-motion-request.json
  -> human reviews AI-generated Blender code
  -> run only in a trusted, isolated local Blender environment

The bridge keeps an untouched source backup and writes the generated motion prompt as JSON. It supports .glb, .gltf, and .fbx.

## Install and run Animato privately

Follow the upstream README prerequisites (Python 3.13, uv, Node.js 20+ for the UI). Clone and start it on a trusted machine:

    git clone https://github.com/otdnnc/Animato.git
    cd Animato
    uv sync
    uv run fastapi run main.py

Do not publish this server to the public internet. Animato's /api/run and /api/chat execute arbitrary Blender Python returned by an AI. This bridge intentionally does not call either endpoint and does not execute generated code.

## Connect an ARASH character

    python tools/blender/animato_bridge.py \
      --base-url http://127.0.0.1:8000 \
      --model tools/blender/assets/ara3d/ARASH_ARA3D_FEMALE.glb \
      --motion "Walk naturally, then stop and wave with the right hand." \
      --output tools/blender/ARASH_ANIMATO

Repeat with ARASH_ARA3D_MALE.glb for the male character.

## Cost, learning, and limitations

- The bridge itself is free and uses standard Python only.
- Animato's automatic AI route requires a provider API key; its manual route lets the user copy the generated prompt into a free chat AI and paste back a script.
- A free API tier is provider-dependent and can change. No API key, billing, or paid service is configured by this integration.
- Animato is a motion authoring assistant for already-rigged characters; it does not create realistic bodies, hair, clothes, or train itself from every repository file.
- ARASH can retain approved prompts, scripts, motion clips, and QA outcomes as a reusable library. This is retrieval/reuse, not foundation-model training.
- Generated Python must be reviewed before execution. Never run untrusted generated scripts in a public Worker, Pages site, or a GitHub runner with secrets.
