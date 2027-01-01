# Stage 18 — Phoneme-level acoustic CTC alignment

## Goal
Replace Stage 17's equal-duration subdivision with acoustic frame alignment of
an expected eSpeak NG IPA phoneme sequence to 16 kHz speech audio.

## Pipeline
1. eSpeak NG / phonemizer converts the verified transcript to IPA phones.
2. A pretrained multilingual phoneme CTC model produces frame-level phone scores.
3. CTC Viterbi aligns the expected phone IDs to those acoustic frames.
4. The output contains per-phone start/end seconds and can be passed to Stage 14
   after phone-symbol normalization is checked.

Default checkpoint: `facebook/wav2vec2-lv-60-espeak-cv-ft`.

## Critical validation boundary
This is a genuine phoneme-level acoustic inference path, unlike Stage 17's
equal subdivision. However, successful code execution does not prove that the
checkpoint covers Persian, that eSpeak's Persian phone symbols match its
vocabulary, or that timestamps are accurate. The script explicitly rejects
unmapped phones rather than silently substituting them. No fine-tuning occurs.
Real Persian and English recordings with manually annotated phone boundaries
are still required to validate coverage and boundary error before production.
Do not label unvalidated output as professionally accurate.

## Run
```bash
sudo apt-get install espeak-ng
python -m pip install torch transformers soundfile librosa phonemizer
python training/character/phoneme_acoustic_alignment.py --audio sample.wav --transcript "سلام آرش" --language fa --output aligned-fa.json
python training/character/phoneme_acoustic_alignment.py --audio sample.wav --transcript "Hello Arash" --language en --output aligned-en.json
```

## CI scope
CI validates the CTC Viterbi algorithm on synthetic logits only. It does not
download the large checkpoint or claim real-audio accuracy.
