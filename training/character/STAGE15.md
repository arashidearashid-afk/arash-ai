# Stage 15 — Neural speech recognition foundation

## Goal
Add a real pretrained neural audio-recognition component for Persian and English.
The adapter uses the open-source `openai/whisper-small` checkpoint through
Hugging Face Transformers and runs on CPU by default.

## What is implemented
- Input validation and a stable JSON output contract.
- Explicit Persian (`fa`) and English (`en`) transcription settings.
- Optional segment/chunk timestamps returned by Whisper.
- Dependency isolation: the repository's unit tests do not download model weights.
- A command-line inference entry point for an actual WAV/audio file.

## Important limits
This stage uses pretrained neural inference; it does not train or fine-tune Whisper.
Whisper segment timestamps are not phoneme timestamps. The output cannot be passed
directly to Stage 14. A later G2P + forced-alignment stage must create accurate,
timestamped phonemes first. Do not describe this stage as completed neural
fine-tuning or as finished lip-sync.

## Run real inference
Install `torch` and `transformers`, then run:
```bash
python training/character/neural_speech_recognition.py --audio sample.wav --language fa --output asr-fa.json
python training/character/neural_speech_recognition.py --audio sample.wav --language en --output asr-en.json
```
The first run downloads the public pretrained checkpoint and therefore needs
network access and sufficient disk/RAM. CPU inference may be slow.

## Validation
The CI tests validate the adapter contract using a mocked recognizer. They do not
download weights and do not prove real-world transcription accuracy. Accuracy
must be measured later on licensed, held-out Persian and English audio with
human-verified transcripts.
