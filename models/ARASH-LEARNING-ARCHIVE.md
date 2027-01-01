# ARASH AI — Permanent Learning Archive

This index records the learning and animation foundation work preserved in this repository.
Canonical code, workflows, model artifacts, validation reports, and provenance remain in their
stage-specific paths below. Git history is the durable revision record.

## Preservation policy
- Keep development work on `feature/animation-learning-foundation`; do not modify `main`,
  publish the live site, deploy the Worker, or merge the PR without explicit authorization.
- Every completed stage should commit its source, outputs/checkpoints where applicable,
  validation report, and provenance.
- A green CI run proves only the checks stated in that stage's validation report.
  It does not automatically prove production quality, real-world accuracy, or professional output.
- Do not describe deterministic processing, synthetic tests, or pretrained inference as new
  neural training.
- Stage 20 output is not considered archived until the animated GLB and its reports are
  committed and verified in the repository.

## Stage index

| Stage | Scope | Preserved evidence / qualification |
|---|---|---|
| 1 | CC0 motion foundation | GRU experiment, training/evaluation evidence; small CPU experiment, not general professional motion generation. |
| 2 | 100STYLE biomechanics | GRU checkpoint and metrics; downloaded subset, not full upstream corpus. |
| 3 | Rig semantic bone-role mapping | Classifier and tests; limited labels, not skinning or IK. |
| 4 | Facial landmarks | Synthetic-data model and validation; not real-image validated. |
| 5 | Facial-part segmentation | Checkpoint and validation; synthetic training data. |
| 6 | Hair/clothing/shoes segmentation | Checkpoint and metrics; synthetic training data. |
| 7 | Body anatomy segmentation | Checkpoint and metrics; synthetic training data, weaker small-part performance. |
| 8 | 3D geometry/topology QA | GLB structural checks and reports. |
| 9 | Oral anatomy segmentation | Checkpoint and validation; synthetic training data. |
| 10 | Phoneme-to-viseme mapping | Deterministic mapping and tests; not neural training or speech recognition. |
| 11 | Procedural oral geometry | Generated oral geometry and reports; not a finished textured/rigged production mouth. |
| 12 | Facial rig specification | Rig contract and validation; specification, not by itself a Blender-connected production rig. |
| 13 | Facial blendshape prototype | 25 procedural shape keys on the character GLB and structural validation; not neural training or hand-sculpted production expressions. |
| 14 | Phoneme-viseme bridge | Persian/English timing-to-25-channel conversion and tests; deterministic. |
| 15 | Neural ASR foundation | Pretrained ASR foundation and validation; real-world accuracy/fine-tuning not established. |
| 16 | Neural forced alignment | Pretrained CTC alignment foundation and tests; synthetic tests, no broad human-speech validation. |
| 17 | Grapheme-to-phoneme timing bridge | eSpeak-based timing bridge; phoneme timing is estimated, not acoustically verified. |
| 18 | Acoustic phoneme alignment | Pretrained CTC acoustic alignment pipeline and synthetic Persian TTS smoke test; human-speech accuracy not established. |
| 19 | Acoustic-to-viseme curves | Successful integration; 25 facial curves at 30 fps from synthetic Persian eSpeak TTS. No human-speech or visual lip-sync quality validation. |
| 20 | Bake lip-sync curves into character GLB | Blender export and morph-weight animation validation. NumPy dependency fix committed; final run and persistent animated output still require successful verification. |

## Canonical artifact locations

- Character foundation: `models/character/foundation/`
- Facial rig contract: `models/character/face-rig/`
- Facial blendshape character: `models/character/facial-blendshapes/`
- Oral anatomy: `models/character/oral-anatomy/`
- Oral geometry: `models/character/oral-geometry/`
- Phoneme / viseme / timing: `models/character/visemes/`,
  `models/character/phoneme-timing/`, `models/character/phoneme-viseme-bridge/`
- Neural speech foundations and acoustic alignment:
  `models/character/neural-asr/`, `models/character/neural-alignment/`,
  `models/character/phoneme-acoustic-alignment/`

## Current Stage 20 execution

- Workflow run: https://github.com/arashidearashid-afk/arash-ai/actions/runs/53139263705
- NumPy dependency fix commit: `3190a797d6834f36008a75550e8ea8aafc3ea83f`
- At the time this archive index was written, the workflow was still in progress.
- Do not mark Stage 20 complete until the workflow succeeds and the animated GLB plus
  BUILD-REPORT, VALIDATION, and PROVENANCE files are confirmed in the repository.
