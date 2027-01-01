# Stage 17 — Grapheme-to-phoneme and phoneme timing bridge

This stage addresses the Stage 16 limitation by converting aligned transcript words
to phoneme sequences using eSpeak NG through the open-source phonemizer package.
It exports the Stage 14 input schema in Persian and English.

**Important accuracy boundary:** Stage 16 currently produces token/character timestamps.
Stage 17 estimates phoneme intervals by evenly subdividing each word interval. These
are useful for a first lip-sync integration test but are NOT acoustic phoneme boundaries
and must not be described as precise neural phoneme alignment. The output sets
`timing_is_estimated=true` and `acoustic_phoneme_boundaries_validated=false`.

A future improvement requires a validated phoneme-level acoustic aligner and real
Persian/English audio evaluation. No training or fine-tuning occurs in this stage.

## Run
```bash
sudo apt-get install espeak-ng
python -m pip install phonemizer
python training/character/phoneme_timing.py --input stage16-alignment.json --output stage17-phonemes.json
```

## CI
The Stage 17 workflow runs unit tests and eSpeak NG smoke checks for both supported languages.
