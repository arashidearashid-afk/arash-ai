#!/usr/bin/env python3
"""Convert externally timestamped Persian/English phonemes into facial shape-key curves.

This module does not perform speech recognition or claim to infer phoneme timing from raw
audio. It consumes timestamped phonemes from an ASR/forced-aligner and produces deterministic,
coarticulated curves for the Stage 13 GLB shape keys.
"""
import argparse
import json
from pathlib import Path

SHAPES = [
    "jawOpen", "mouthSmile_L", "mouthSmile_R", "mouthFrown_L", "mouthFrown_R",
    "mouthPucker", "mouthWide", "mouthFunnel", "mouthClose", "browRaise_L",
    "browRaise_R", "browDown_L", "browDown_R", "blink_L", "blink_R",
    "eyeWide_L", "eyeWide_R", "cheekRaise_L", "cheekRaise_R",
    "viseme_A", "viseme_E", "viseme_O", "viseme_U", "viseme_F", "viseme_M"
]
# Each class is a set of phoneme spellings; both ARPABET and common IPA spellings are accepted.
GROUPS = {
    "A": {"AA", "AE", "AH", "AW", "AY", "a", "ɑ", "æ", "ʌ", "ɐ", "ɒ"},
    "E": {"EH", "ER", "EY", "IY", "e", "ɛ", "ɪ", "i", "ɜ", "ə"},
    "O": {"AO", "OW", "o", "ɔ", "ɒ"},
    "U": {"UH", "UW", "u", "ʊ", "ɯ"},
    "F": {"F", "V", "f", "v"},
    "M": {"M", "B", "P", "m", "b", "p"},
    "CLOSE": {"SIL", "SP", "SPN", "H", "h", "ʔ"}
}
def classify(phone):
    p = str(phone).strip()
    for group, values in GROUPS.items():
        if p in values:
            return group
    # Broad consonant fallbacks for ARPABET and IPA.
    if p in {"W", "Y", "R", "L", "N", "NG", "D", "T", "G", "K", "Z", "S", "SH", "CH", "JH", "TH", "DH"}:
        return "E"
    if p in {"w", "j", "ɹ", "r", "l", "n", "ŋ", "d", "t", "ɡ", "g", "k", "q", "x", "1", "z", "s", "ʃ", "tʃ", "dʒ", "θ", "ð"}:
        return "E"
    raise ValueError(f"Unsupported phoneme: {p}")

def validate(data):
    if data.get("language") not in {"fa", "en"}:
        raise ValueError("language must be 'fa' or 'en'")
    items = data.get("phonemes")
    if not isinstance(items, list) or not items:
        raise ValueError("phonemes must be a non-empty list")
    previous = 0.0
    for i, item in enumerate(items):
        start, end = float(item["start"]), float(item["end"])
        if start < 0 or end <= start or start < previous - 1e-6:
            raise ValueError(f"invalid or unordered timing at phoneme {i}")
        classify(item["phoneme"])
        previous = start
    return items

def build_curves(data, fps=30, coarticulation=0.035):
    items = validate(data)
    end_time = max(float(x["end"]) for x in items)
    frames = int(end_time * fps) + 1
    curves = {name: [0.0] * frames for name in SHAPES}
    for item in items:
        group = classify(item["phoneme"])
        start, end = float(item["start"]), float(item["end"])
        for frame in range(frames):
            t = frame / fps
            # Soft attack/release; neighbouring phonemes can overlap for coarticulation.
            attack = min(1.0, max(0.0, (t - (start - coarticulation)) / max(coarticulation, 1e-6)))
            release = min(1.0, max(0.0, ((end + coarticulation) - t) / max(coarticulation, 1e-6)))
            envelope = min(attack, release)
            if start <= t <= end:
                envelope = max(envelope, 0.85)
            if group == "A":
                targets = {"viseme_A": 1.0, "jawOpen": 0.75}
            elif group == "E":
                targets = {"viseme_E": 1.0, "mouthWide": 0.25}
            elif group == "O":
                targets = {"viseme_O": 1.0, "mouthFunnel": 0.65, "mouthPucker": 0.25}
            elif group == "U":
                targets = {"viseme_U": 1.0, "mouthPucker": 0.65}
            elif group == "F":
                targets = {"viseme_F": 1.0, "mouthClose": 0.25}
            elif group == "M":
                targets = {"viseme_M": 1.0, "mouthClose": 0.85}
            else:
                targets = {"mouthClose": 0.35}
            for name, weight in targets.items():
                curves[name][frame] = max(curves[name][frame], round(envelope * weight, 5))
    return {
        "schema": "arash.viseme-curves.v1",
        "language": data["language"],
        "fps": fps,
        "duration_seconds": round(end_time, 5),
        "frame_count": frames,
        "shape_key_names": SHAPES,
        "curves": curves,
        "source": "timestamped_phoneme_input",
        "timing_is_estimated": bool(data.get("timing_is_estimated", False))
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--fps", type=int, default=30)
    a = p.parse_args()
    data = json.loads(Path(a.input).read_text(encoding="utf-8"))
    result = build_curves(data, fps=a.fps)
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    Path(a.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status":"passed","frames":result["frame_count"],"language":result["language"],"shape_keys":len(result["shape_key_names"])}))

if __name__ == "__main__":
    main()
