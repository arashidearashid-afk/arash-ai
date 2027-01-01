# ARASH Animation Learning — Stage 1

This is the first **real, measurable animation-learning pipeline**. It learns short-term humanoid pose motion from a verified CC0 animation pack.

The first model is a small GRU trained from scratch on CPU. It predicts the next 3D joint-position frame from the previous 4 frames. It is not text-to-video, a character generator, or a professional animation renderer.

## Free source dataset

The workflow downloads **KinemIQ Free Game Animations (CC0)** from Hugging Face. The dataset card identifies 35 humanoid animations, one humanoid skeleton, and CC0-1.0 licensing. The archive is 2.22 MB and its SHA-256 is pinned in the workflow. The source says the animations originate from Quaternius Universal Animation Library (CC0-1.0), retargeted and exported by KinemIQ.

- Dataset: https://huggingface.co/datasets/Kinemiq/free-game-animations
- Direct GLB archive: https://huggingface.co/datasets/Kinemiq/free-game-animations/resolve/main/KinemIQ_Free_Animations_CC0_GLB.zip
- License: https://creativecommons.org/publicdomain/zero/1.0/

The workflow does not use paid APIs, paid model providers, private tokens, or a paid GPU. It uses Blender for import/sampling and CPU PyTorch on a GitHub-hosted runner. GitHub Actions usage remains subject to the account/repository's available free minutes and limits.

## Pipeline

1. Download the public CC0 GLB archive and verify its pinned SHA-256.
2. Use Blender in background mode to sample each animation into JSON 3D joint-position sequences. Blender's embedded Python does not need NumPy.
3. Use the runner's normal Python environment to pack those sequences into NPZ.
4. Validate the generated manifest, skeleton consistency, sequence files, splits, and CC0 provenance.
5. Train a small GRU motion predictor from scratch on CPU.
6. Upload the checkpoint and validation metrics as a 30-day workflow artifact.

The workflow does not modify the website, Worker, or deployment.

## Run training

Open Actions → **ARASH Free Animation Learning** → Run workflow. Select 1–30 epochs. The default is 5.

## Local dataset format

The Blender converter first writes temporary JSON files under `raw_sequences/`. The host-Python packer then writes:

```
training/animation/dataset/
  manifest.json
  raw_sequences/       # intermediate Blender exports
  sequences/
    <clip>.npz
```

Each NPZ contains a float array named `poses` with shape `[frames, joints, 3]`. The manifest records the ordered skeleton, coordinate system, source URL, SPDX license, attribution, frame rate, and train/evaluation split.

To convert an already extracted directory of GLB files locally:

```bash
blender --background --python training/animation/convert_glb_animations.py -- \\
  --input-dir /path/to/extracted/glb/files \\
  --output-dir training/animation/dataset
python -m pip install numpy
python training/animation/pack_motion_sequences.py --dataset training/animation/dataset
python training/animation/validate_motion_dataset.py --dataset training/animation/dataset
```

## What the metric means

Validation MAE is the mean absolute error of predicted next-frame joint coordinates in the dataset coordinate units. It is only a basic learning metric. It does not prove natural foot contact, expressive acting, retargeting quality, identity consistency, facial animation, or production readiness.

## Next stages

- Retarget learned motion to the ARASH Blender rig and test foot sliding/contact.
- Add 2D layered character rigs and frame-consistency evaluation.
- Add facial blendshape/phoneme sequences and lip-sync.
- Add style-specific character design and scene composition.
- Only after those stages should ARASH claim end-to-end 2D/3D animation generation.

## Stage 2: diverse locomotion learning (100STYLE)

A second pipeline samples a bounded, stratified subset from the public 100STYLE GLB dataset. It uses the dataset's source-skeleton clips rather than the separate preview/mesh files, so Blender can sample the original joint animation without importing a character mesh.

- Source: https://huggingface.co/datasets/codepawl/100style-glb
- License: CC BY 4.0. The training manifest records attribution to Ian Mason and the 100STYLE paper, plus CodePawl's GLB packaging.
- Coverage: up to six clips from each available movement group (forward/backward walk, forward/backward run, sidestep walk/run, idle and transitions), bounded to keep free CPU CI practical.
- Output: a separate 23-joint-or-source-skeleton pose dataset and GRU checkpoint; it does not overwrite the first CC0 experiment.
- Workflow: **ARASH 100STYLE Motion Learning** runs automatically on relevant pull-request changes. It downloads clips, converts them with Blender, validates provenance and pose arrays, trains on CPU, and uploads a 30-day artifact.

This stage is still motion prediction, not text-to-animation or image generation. It improves motion diversity and gives the engine a stronger movement foundation before retargeting and character/style learning.


## Stage 3: biomechanics, rig semantics, and durable checkpoints

The 100STYLE workflow trains three separate experimental components on CPU:

1. **Motion predictor:** next-frame pose prediction from a temporal pose window.
2. **Body biomechanics predictor:** root motion plus root-relative joint position/velocity prediction. This is not a physics simulator and does not yet enforce contact, torque, or anatomical joint limits.
3. **Rig bone-role mapper:** classifies bone-name features into semantic roles (root, spine, head, arm, hand, leg, foot). This is not skin-weight generation, inverse kinematics, or arbitrary rig retargeting.

### Durable model vault

On a push to the dedicated learning branch, the workflow copies each trained checkpoint and its metrics into:

- `models/animation/100style/`
- `models/animation/biomechanics/`
- `models/animation/rigging/`

Before pushing the generated checkpoint commit, the workflow fetches and rebases onto the latest remote branch head to avoid the earlier non-fast-forward race. It uploads the training outputs as a workflow artifact even if persistence fails, so a failed vault write does not discard the run outputs.

Pull-request runs validate and train but intentionally do not write checkpoint files into the branch. The model vault is therefore considered updated only after a successful **push-triggered** run and verification of the committed checkpoint files. The dedicated learning-branch push workflow is the durable-save step; its generated commit must be checked before calling the models permanently stored.

### Evidence and limitations

A successful training job proves only that the experiment trained and produced its checkpoint. It does not prove the model is integrated into the ARASH website or Worker, nor that it can generate professional characters, meshes, facial animation, or finished films. Runtime integration and visual/retargeting evaluation are separate later stages. No paid provider or paid GPU is used by this workflow.


## Next character-learning curriculum (Stages 4–7)

These stages are separate from the completed experimental motion-learning stages.

4. **Face and facial parts:** build a licensed dataset and train/evaluate facial landmark and semantic-part models for eyes, eyelids, brows, nose, mouth, lips, teeth and ears. Landmark/part recognition does not itself generate a 3D face mesh; mesh construction and blendshape authoring need a separate geometry pipeline.
5. **Body and anatomy:** learn body/hand/foot segmentation, pose landmarks and proportion measurements from licensed data. These predictors do not generate a deformable 3D body by themselves.
6. **Hair, clothing and shoes:** train garment/part recognition and fit measurements, then use Blender geometry, patterns and material workflows for actual hair, clothing, skirt, trousers and shoe assets. Classification is not garment generation.
7. **Character assembly:** bind face, body, hair, clothing and shoes to a rig; validate skinning, facial blendshapes, deformation, collisions and motion. This stage must be split into independently testable tasks before runtime integration.

Every stage must record dataset source, SPDX license and attribution, split policy, metrics, held-out evaluation, artifacts and limitations. No paid generation service or paid GPU is part of this curriculum. Training remains isolated on this feature branch; no website, Worker, deployment or main-branch change is permitted.

## Stage 5: facial-part semantic segmentation (synthetic baseline)

The next CPU experiment trains a small pixel-wise classifier for seven facial
regions (face, hair, eyes, eyebrows, nose, mouth and ears) plus background.
The first dataset is generated procedurally and has explicit per-pixel labels.
It is useful for validating the segmentation architecture and training loop,
but it is **not** evidence of real-photo understanding. The held-out split is
generated from different seeds, not from an independent real-world collection.

Workflow: **ARASH Stage 5 Face Parts Learning**. It stores the checkpoint and
metrics as a 30-day artifact. The model is not integrated into the website,
Worker, or character generator. Next, replace synthetic-only evaluation with
a properly licensed, diverse, human-reviewed real-face segmentation dataset;
then separately study 3D facial topology, teeth geometry, eyelid/brow meshes,
blendshapes and lip-sync.
