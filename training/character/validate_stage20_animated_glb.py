#!/usr/bin/env python3
"""Structural validation for the Stage 20 animated GLB."""
import argparse
import json
import struct
from pathlib import Path


def read_glb(path):
    raw = Path(path).read_bytes()
    if len(raw) < 20:
        raise ValueError("GLB is too small")
    magic, version, total = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF" or version != 2 or total != len(raw):
        raise ValueError("Invalid GLB header/length")
    offset = 12
    document = None
    while offset < len(raw):
        if offset + 8 > len(raw):
            raise ValueError("Truncated GLB chunk header")
        length, kind = struct.unpack_from("<I4s", raw, offset)
        offset += 8
        if offset + length > len(raw):
            raise ValueError("Truncated GLB chunk")
        chunk = raw[offset:offset + length]
        offset += length
        if kind == b"JSON":
            document = json.loads(chunk.decode("utf-8").rstrip(" \t\r\n\0"))
    if document is None:
        raise ValueError("GLB JSON chunk missing")
    return document


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    doc = read_glb(args.input)
    animations = doc.get("animations", [])
    channels = [channel for animation in animations
                for channel in animation.get("channels", [])]
    weight_channels = [
        channel for channel in channels
        if channel.get("target", {}).get("path") == "weights"
    ]
    if not animations or not weight_channels:
        raise ValueError("No exported morph-weight animation channels found")
    result = {
        "stage": 20, "status": "passed",
        "animations": len(animations),
        "animation_channels": len(channels),
        "morph_weight_channels": len(weight_channels),
        "structural_animation_export_validated": True,
        "visual_quality_validated": False,
        "human_speech_accuracy_validated": False,
        "neural_training": False
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
