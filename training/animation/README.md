# ARASH Animation Learning — Stage 1

This is the first **real, measurable animation-learning pipeline**. It learns short-term humanoid pose motion from licensed motion-capture or animator-authored sequences.

It is not a text-to-video model, a character generator, or a professional animation renderer. The first model is a small GRU that predicts the next pose frame from recent pose frames. It is intentionally CPU-compatible and trains from scratch.

## Dataset contract

Create this layout:

```
training/animation/dataset/
  manifest.json
  sequences/
    walk_001.npz
    run_001.npz
```

Each NPZ must contain a float array named `poses` with shape `[frames, joints, 3]`, finite values, and at least 2 frames. Values are joint positions in meters in a documented coordinate system. All sequences in one dataset must use the same ordered skeleton.

Example manifest:

```json
{
  "schema_version": 1,
  "skeleton": {
    "name": "arash_humanoid_v1",
    "coordinate_system": "right_handed_y_up_meters",
    "joint_names": ["root", "hip_l", "hip_r", "spine", "head"],
    "root_index": 0
  },
  "dataset": {
    "name": "Example licensed motion set",
    "source_url": "https://example.org/dataset",
    "license_spdx": "CC-BY-4.0",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "attribution": "Author and dataset citation",
    "rights_confirmed": true
  },
  "sequences": [
    {
      "id": "walk_001",
      "file": "sequences/walk_001.npz",
      "fps": 24,
      "split": "train"
    },
    {
      "id": "walk_002",
      "file": "sequences/walk_002.npz",
      "fps": 24,
      "split": "evaluation"
    }
  ]
}
```

The example URL is a placeholder, not an approved dataset. Replace it with the real source and accurate license information. Do not mark rights as confirmed unless the source license and attribution have been checked.

Allowed licenses for this first pipeline: `CC0-1.0`, `CC-BY-4.0`, and `CC-BY-SA-4.0`. Research-only, non-commercial, unknown, or unverified datasets are rejected. Never remove attribution requirements.

## Validate locally

```bash
python training/animation/validate_motion_dataset.py --dataset training/animation/dataset
```

## Train on free CPU GitHub Actions

1. Add a verified, appropriately licensed dataset under `training/animation/dataset/`.
2. Open Actions → **ARASH Free Animation Learning** → Run workflow.
3. Choose 1–30 epochs. The workflow uses CPU PyTorch and does not call paid APIs.
4. Download the `arash-animation-motion-model` artifact to inspect the checkpoint and metrics.

The workflow is manual-only. It does not alter the website, Worker, or deployment.

## What the metric means

The reported validation MAE is the mean absolute error of the predicted next-frame joint coordinates in the dataset's coordinate units. It is a basic learning signal, not proof of natural foot contact, good acting, identity consistency, facial animation, or production quality.

## Next stages

- Retarget learned motion to the Blender character rig and test foot sliding/contact.
- Add 2D layered character rigs and frame-consistency evaluation.
- Add facial blendshape/phoneme sequences and lip-sync.
- Add style-specific character design and scene composition.
- Only after those stages should ARASH claim end-to-end 2D/3D animation generation.
