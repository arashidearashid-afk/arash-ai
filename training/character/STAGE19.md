# Stage 19 — Acoustic phonemes to facial viseme curves

## Purpose
Connect the persisted Stage 18 phoneme-level acoustic alignment output to the
existing Stage 14/13 viseme and facial shape-key contract.

## Pipeline
1. Read `models/character/phoneme-acoustic-alignment/REAL-AUDIO-SMOKE-FA.json`.
2. Validate ordered, positive-duration phoneme spans.
3. Convert phonemes to the 25 established facial shape-key curves at 30 fps.
4. Persist `models/character/visemes/STAGE19-VISEME-CURVES-FA.json`.
5. Test every curve length, finite range, expected schema and representative
   Persian visemes.

## Scope and limits
This is integration and deterministic curve generation, not neural training.
The source audio in the current smoke test is eSpeak NG synthetic Persian TTS.
Stage 18 timestamps are acoustic-model estimates, but their accuracy has not
been measured against human-annotated speech. The resulting curves are not yet
proof of natural-looking lip motion. Stage 20 tests baking these curves into
the existing 3D GLB character.
