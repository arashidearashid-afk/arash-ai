#!/usr/bin/env python3
"""Safe ARASH ↔ Animato bridge.

Uploads a backed-up rigged GLB to a private Animato instance and requests the
skeleton-aware motion prompt. It deliberately does NOT call /api/chat or
/api/run: those endpoints execute AI-generated Python and must not be exposed
to an untrusted network or CI runner.
"""
from __future__ import annotations
import argparse, json, mimetypes, os, shutil, sys, time, urllib.error, urllib.request
from pathlib import Path

def request_json(url: str, data: bytes | None = None, headers: dict | None = None) -> dict:
    req = urllib.request.Request(url, data=data, headers=headers or {}, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            payload = response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise RuntimeError(f"Animato HTTP {exc.code}: {detail[:1200]}") from exc
    except Exception as exc:
        raise RuntimeError(f"Cannot reach private Animato server at {url}: {exc}") from exc
    try:
        result = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Animato returned non-JSON data from {url}") from exc
    if not isinstance(result, dict):
        raise RuntimeError("Animato returned an unexpected response shape")
    return result

def multipart_upload(url: str, file_path: Path) -> dict:
    boundary = "----ARASHAnimatoBoundary" + str(int(time.time() * 1000))
    mime = mimetypes.guess_type(file_path.name)[0] or "model/gltf-binary"
    prefix = (f"--{boundary}\\r\\n" f'Content-Disposition: form-data; name="file"; filename="{file_path.name}"\\r\\n' f"Content-Type: {mime}\\r\\n\\r\\n").encode()
    suffix = f"\\r\\n--{boundary}--\\r\\n".encode()
    return request_json(url, prefix + file_path.read_bytes() + suffix, {"Content-Type": f"multipart/form-data; boundary={boundary}"})

def prepare(base_url: str, model: Path, motion: str, output: Path) -> dict:
    if not model.is_file() or model.suffix.lower() not in {".glb", ".gltf", ".fbx"}:
        raise ValueError("Input must be an existing rigged .glb, .gltf, or .fbx file")
    if model.stat().st_size < 1024:
        raise ValueError("Input model is unexpectedly small")
    output.mkdir(parents=True, exist_ok=True)
    backup = output / f"{model.stem}.source-backup{model.suffix}"
    if model.resolve() != backup.resolve():
        shutil.copy2(model, backup)
    base = base_url.rstrip("/")
    uploaded = multipart_upload(base + "/api/upload", model)
    filename = uploaded.get("filename")
    if not isinstance(filename, str) or not filename:
        raise RuntimeError(f"Upload response did not contain a filename: {uploaded}")
    prompt_result = request_json(base + "/api/prompt", json.dumps({"filename": filename, "message": motion}).encode(), {"Content-Type": "application/json"})
    prompt = prompt_result.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise RuntimeError(f"Prompt response did not contain a prompt: {prompt_result}")
    record = {
        "status": "prompt_ready_manual_review_required", "engine": "Animato",
        "model": str(model), "backup": str(backup), "uploaded_filename": filename,
        "motion_request": motion, "prompt": prompt,
        "execution_policy": "AI-generated Python is NOT executed by this bridge. Review it in a trusted local Blender environment first."
    }
    destination = output / f"{model.stem}.animato-motion-request.json"
    destination.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"status": record["status"], "request_file": str(destination), "backup": str(backup), "uploaded_filename": filename}

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.environ.get("ANIMATO_BASE_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--motion", default="Walk naturally in place with a relaxed posture and a repeating walk cycle.")
    parser.add_argument("--output", type=Path, default=Path("ARASH_ANIMATO"))
    args = parser.parse_args()
    try:
        print(json.dumps(prepare(args.base_url, args.model, args.motion, args.output), ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"ARASH_ANIMATO_BRIDGE_ERROR: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
