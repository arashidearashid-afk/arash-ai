# Stage 16 — Neural CTC forced alignment

## Goal
Align a supplied, verified Persian or English transcript to audio using pretrained
wav2vec2 CTC acoustic models. This provides time spans for model tokens/characters,
which is a necessary intermediate step toward phoneme timing and lip synchronization.

## Models
- Persian: jonatasgrosman/wav2vec2-large-xlsr-53-persian
- English: facebook/wav2vec2-base-960h

Models are downloaded at inference time; no weights are committed. CPU is the default.
The transcript must be supplied and should be checked against the audio.

## What this stage does
- Loads audio and converts stereo to mono.
- Resamples non-16 kHz audio when librosa is installed.
- Runs neural CTC acoustic inference.
- Uses CTC Viterbi decoding to align transcript token IDs to acoustic frames.
- Exports start/end timestamps in JSON.

## Limits
This is forced alignment, not speech recognition. It assumes the transcript is correct.
The output spans are tokenizer units/characters, not phonemes. It is not yet safe to
feed directly to Stage 14. Persian orthography, diacritics, tokenization, and the
selected checkpoint vocabulary need real-audio validation. CI tests the alignment
algorithm with synthetic logits and does not download or evaluate pretrained weights.
No fine-tuning is performed.

## Example
```bash
python training/character/neural_forced_alignment.py --audio sample.wav --transcript "سلام آرش" --language fa --output aligned-fa.json
python training/character/neural_forced_alignment.py --audio sample.wav --transcript "Hello Arash" --language en --output aligned-en.json
```
