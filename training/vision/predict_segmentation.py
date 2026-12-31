#!/usr/bin/env python3
"""Run the trained ARASH semantic-segmentation ONNX model on a new image.

This is an offline inference adapter. It does not upload images or call paid APIs.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

INPUT_SIZE = 512
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 1, 3)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 1, 3)


def split_for(stem):
    return "evaluation" if int(hashlib.sha256(stem.encode()).hexdigest()[:8], 16) % 5 == 0 else "train"


def find_evaluation_image(dataset):
    root = Path(dataset) / "images"
    candidates = sorted(p for p in root.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"} and split_for(p.stem) == "evaluation")
    if not candidates:
        raise ValueError("No held-out evaluation image found; pass --image with an image path.")
    return candidates[0]


def preprocess_image(image):
    rgb = image.convert("RGB")
    resized = rgb.resize((INPUT_SIZE, INPUT_SIZE), Image.Resampling.BILINEAR)
    pixels = np.asarray(resized, dtype=np.float32) / 255.0
    normalized = (pixels - MEAN) / STD
    return np.transpose(normalized, (2, 0, 1))[None, ...].astype(np.float32)


def decode_logits(logits, class_count, original_size):
    values = np.asarray(logits)
    if values.ndim != 4 or values.shape[0] != 1 or values.shape[1] != class_count:
        raise ValueError(f"Unexpected model output shape {values.shape}; expected [1,{class_count},H,W].")
    if not np.isfinite(values).all():
        raise ValueError("Model output contains non-finite values.")
    probabilities = np.exp(values - values.max(axis=1, keepdims=True))
    probabilities /= np.maximum(probabilities.sum(axis=1, keepdims=True), 1e-12)
    labels = probabilities.argmax(axis=1)[0].astype(np.uint8)
    confidence = probabilities.max(axis=1)[0]
    mask = Image.fromarray(labels, mode="L").resize(original_size, Image.Resampling.NEAREST)
    return mask, float(confidence.mean())


def palette_for(classes):
    colors = [(0, 0, 0), (235, 75, 75), (75, 190, 95), (70, 125, 235), (220, 165, 55), (175, 90, 210)]
    palette = []
    for index in range(256):
        color = colors[index] if index < len(colors) else ((index * 67) % 255, (index * 113) % 255, (index * 173) % 255)
        palette.extend(color)
    return palette


def run_inference(model_path, metrics_path, image_path, output_dir):
    try:
        import onnxruntime as ort
    except ImportError as exc:
        raise RuntimeError("Install the free CPU runtime first: pip install onnxruntime") from exc

    metrics = json.loads(Path(metrics_path).read_text(encoding="utf-8"))
    classes = metrics.get("classes")
    if not isinstance(classes, dict) or not classes or classes.get("background") != 0:
        raise ValueError("Model metrics must include the trained class map with background=0.")
    ids = sorted(classes.values())
    if ids != list(range(len(ids))) or any(not isinstance(v, int) for v in ids):
        raise ValueError("Model class IDs must be contiguous integers starting at zero.")

    source = Image.open(image_path).convert("RGB")
    tensor = preprocess_image(source)
    session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
    if not session.get_inputs() or not session.get_outputs():
        raise ValueError("ONNX model has no input or output.")
    input_name = session.get_inputs()[0].name
    output_name = session.get_outputs()[0].name
    logits = session.run([output_name], {input_name: tensor})[0]
    mask, mean_confidence = decode_logits(logits, len(classes), source.size)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    mask_path = out / "segmentation-mask.png"
    overlay_path = out / "segmentation-overlay.png"
    mask_path.write_bytes(_indexed_mask_bytes(mask, classes))
    color_mask = mask.convert("P")
    color_mask.putpalette(palette_for(classes))
    color_rgb = color_mask.convert("RGB")
    overlay = Image.blend(source, color_rgb, 0.42)
    overlay.save(overlay_path)

    pixels = np.asarray(mask)
    counts = {name: int((pixels == class_id).sum()) for name, class_id in classes.items()}
    total = int(pixels.size)
    report = {
        "engine": "ARASH ONNX Segmentation Inference",
        "model": Path(model_path).name,
        "input_image": Path(image_path).name,
        "image_size": {"width": source.width, "height": source.height},
        "classes": classes,
        "pixel_counts": counts,
        "pixel_percentages": {name: round(count / total * 100, 2) for name, count in counts.items()},
        "mean_pixel_confidence": round(mean_confidence, 5),
        "outputs": [mask_path.name, overlay_path.name],
        "limitations": ["Semantic segmentation only; this does not create a 3D mesh, rig, texture, or animation.", "Model was trained for one epoch on a small synthetic dataset; predictions are experimental."]
    }
    (out / "prediction-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def _indexed_mask_bytes(mask, classes):
    # Preserve class IDs exactly in an 8-bit grayscale PNG.
    from io import BytesIO
    buffer = BytesIO()
    mask.save(buffer, format="PNG")
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="model-artifact/arash-vision-segmentation.onnx")
    parser.add_argument("--metrics", default="model-artifact/training-metrics.json")
    parser.add_argument("--image", help="Path to a new JPG/PNG/WebP image.")
    parser.add_argument("--dataset", default="dataset", help="Used to select a held-out sample when --image is omitted.")
    parser.add_argument("--output-dir", default="vision-inference-output")
    args = parser.parse_args()
    image_path = Path(args.image) if args.image else find_evaluation_image(args.dataset)
    report = run_inference(args.model, args.metrics, image_path, args.output_dir)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
