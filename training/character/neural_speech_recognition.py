#!/usr/bin/env python3
"""Stage 15: pretrained multilingual neural ASR adapter for ARASH.

This is real neural inference through an open-source pretrained Whisper checkpoint.
It is not fine-tuning and does not claim phoneme-level timestamps. Stage 16 must
perform language-aware text-to-phoneme conversion and forced alignment before
feeding Stage 14's timestamped phoneme bridge.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

DEFAULT_MODEL = "openai/whisper-small"
SUPPORTED_LANGUAGES = {"fa": "persian", "en": "english"}

def transcribe(audio_path: str, language: str, model_id: str = DEFAULT_MODEL,
               device: str = "cpu") -> dict[str, Any]:
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError("language must be 'fa' or 'en'")
    path = Path(audio_path)
    if not path.is_file():
        raise FileNotFoundError(str(path))
    try:
        from transformers import pipeline
    except ImportError as exc:
        raise RuntimeError(
            "Install optional dependencies: pip install torch transformers accelerate"
        ) from exc
    recognizer = pipeline(
        "automatic-speech-recognition",
        model=model_id,
        device=device,
        chunk_length_s=30,
    )
    result = recognizer(
        str(path),
        generate_kwargs={"language": SUPPORTED_LANGUAGES[language], "task": "transcribe"},
        return_timestamps=True,
    )
    chunks = result.get("chunks") or []
    return {
        "schema": "arash.neural-asr.v1",
        "model": model_id,
        "language": language,
        "text": result.get("text", "").strip(),
        "chunks": [
            {"text": str(c.get("text", "")).strip(), "timestamp": c.get("timestamp")}
            for c in chunks
        ],
        "timestamp_type": "whisper_segment_or_chunk",
        "phoneme_timestamps_available": False,
        "next_stage": "language_aware_g2p_and_forced_alignment",
    }

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", required=True)
    parser.add_argument("--language", choices=sorted(SUPPORTED_LANGUAGES), required=True)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = transcribe(args.audio, args.language, args.model, args.device)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "language": args.language,
                      "text_characters": len(result["text"]),
                      "phoneme_timestamps_available": False}))

if __name__ == "__main__":
    main()
