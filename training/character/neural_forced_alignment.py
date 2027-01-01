#!/usr/bin/env python3
"""Stage 16: CTC neural forced alignment for Persian and English speech.

Aligns a supplied, verified transcript to audio with pretrained wav2vec2 CTC
models. Output timestamps are token/character spans, NOT phoneme timestamps.
No weights are stored in the repository; models are downloaded at inference.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

MODELS = {
    "fa": "jonatasgrosman/wav2vec2-large-xlsr-53-persian",
    "en": "facebook/wav2vec2-base-960h",
}

def ctc_viterbi_align(log_probs, token_ids, blank_id: int):
    """Return (start_frame, end_frame) for each target token using CTC Viterbi."""
    import torch
    if log_probs.ndim != 2:
        raise ValueError("log_probs must have shape [frames, vocabulary]")
    if not token_ids:
        raise ValueError("transcript contains no alignable tokens")
    frames = int(log_probs.shape[0])
    if frames < len(token_ids):
        raise ValueError("audio is too short for the transcript")
    # Interleave blank states: blank, token, blank, token, ..., blank.
    states = [blank_id]
    for token in token_ids:
        states.extend([int(token), blank_id])
    s_count = len(states)
    neg_inf = torch.tensor(float("-inf"), device=log_probs.device)
    dp = torch.full((frames, s_count), float("-inf"), device=log_probs.device)
    back = torch.full((frames, s_count), -1, dtype=torch.int32, device=log_probs.device)
    dp[0, 0] = log_probs[0, blank_id]
    dp[0, 1] = log_probs[0, states[1]]
    for t in range(1, frames):
        for s, label in enumerate(states):
            candidates = [(dp[t-1, s], s)]
            if s > 0:
                candidates.append((dp[t-1, s-1], s-1))
            if s > 1 and label != blank_id and label != states[s-2]:
                candidates.append((dp[t-1, s-2], s-2))
            best_score, best_state = max(candidates, key=lambda x: float(x[0]))
            dp[t, s] = best_score + log_probs[t, label]
            back[t, s] = best_state
    end_state = s_count - 1
    if s_count > 1 and float(dp[-1, s_count-2]) > float(dp[-1, s_count-1]):
        end_state = s_count - 2
    if not torch.isfinite(dp[-1, end_state]):
        raise ValueError("transcript cannot be aligned to this audio")
    path = [end_state]
    for t in range(frames-1, 0, -1):
        prev = int(back[t, path[-1]])
        if prev < 0:
            raise ValueError("CTC alignment backtrace failed")
        path.append(prev)
    path.reverse()
    spans = []
    for i in range(len(token_ids)):
        state = 2*i + 1
        positions = [t for t, p in enumerate(path) if p == state]
        if not positions:
            raise ValueError(f"token {i} received no audio frames")
        spans.append((positions[0], positions[-1] + 1))
    return spans

def align_audio(audio_path: str, transcript: str, language: str,
                model_id: str | None = None, device: str = "cpu") -> dict[str, Any]:
    if language not in MODELS:
        raise ValueError("language must be 'fa' or 'en'")
    path = Path(audio_path)
    if not path.is_file():
        raise FileNotFoundError(str(path))
    if not transcript.strip():
        raise ValueError("transcript must not be empty")
    try:
        import torch
        import soundfile as sf
        from transformers import AutoProcessor, AutoModelForCTC
    except ImportError as exc:
        raise RuntimeError("Install optional dependencies: torch transformers soundfile") from exc
    selected_model = model_id or MODELS[language]
    audio, sample_rate = sf.read(str(path), dtype="float32")
    if getattr(audio, "ndim", 1) == 2:
        audio = audio.mean(axis=1)
    if sample_rate != 16000:
        try:
            import librosa
            audio = librosa.resample(audio, orig_sr=sample_rate, target_sr=16000)
        except ImportError as exc:
            raise RuntimeError("Audio must be 16 kHz or install librosa for resampling") from exc
        sample_rate = 16000
    processor = AutoProcessor.from_pretrained(selected_model)
    model = AutoModelForCTC.from_pretrained(selected_model).to(device).eval()
    inputs = processor(audio, sampling_rate=sample_rate, return_tensors="pt", padding=True)
    input_values = inputs.input_values.to(device)
    with torch.inference_mode():
        logits = model(input_values).logits[0]
        log_probs = torch.log_softmax(logits, dim=-1)
    encoded = processor.tokenizer(transcript, add_special_tokens=False).input_ids
    vocab = processor.tokenizer.get_vocab()
    unk_id = processor.tokenizer.unk_token_id
    if not encoded or (unk_id is not None and unk_id in encoded):
        raise ValueError("transcript contains characters unsupported by the selected model")
    blank_id = model.config.pad_token_id
    spans = ctc_viterbi_align(log_probs, encoded, blank_id)
    seconds_per_frame = float(audio.shape[0] / sample_rate / logits.shape[0])
    tokens = []
    for token_id, (start, end) in zip(encoded, spans):
        token = processor.tokenizer.convert_ids_to_tokens(int(token_id))
        tokens.append({"token": token, "start": round(start*seconds_per_frame, 4),
                       "end": round(end*seconds_per_frame, 4)})
    return {
        "schema": "arash.neural-forced-alignment.v1",
        "model": selected_model,
        "language": language,
        "transcript": transcript,
        "sample_rate": sample_rate,
        "tokens": tokens,
        "timestamp_unit": "character_or_token",
        "phoneme_timestamps_available": False,
        "next_stage": "grapheme_to_phoneme_conversion_and_phoneme_alignment",
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--audio", required=True)
    p.add_argument("--transcript", required=True)
    p.add_argument("--language", choices=sorted(MODELS), required=True)
    p.add_argument("--model")
    p.add_argument("--device", default="cpu")
    p.add_argument("--output", required=True)
    a = p.parse_args()
    result = align_audio(a.audio, a.transcript, a.language, a.model, a.device)
    out = Path(a.output); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps({"status":"passed","tokens_aligned":len(result["tokens"]),
                      "phoneme_timestamps_available":False}))

if __name__ == "__main__":
    main()
