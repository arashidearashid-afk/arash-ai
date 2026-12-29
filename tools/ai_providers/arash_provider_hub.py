#!/usr/bin/env python3
"""ARASH provider hub: safe API submission metadata + reusable experience memory.

This module does not train provider models or copy their weights. It records
approved prompt/settings/output metadata so ARASH can retrieve proven workflows.
Paid API submissions require an explicit --confirm-paid-request flag.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DEFAULT_MEMORY = ROOT / "ARASH_PROVIDER_EXPERIENCES.jsonl"
PROVIDERS: dict[str, dict[str, Any]] = {
    "meshy": {
        "title": "Meshy",
        "env": "MESHY_API_KEY",
        "base_url": "https://api.meshy.ai",
        "default_endpoint": "/openapi/v1/text-to-3d",
        "enabled": False,
        "web_free_mode": True,
        "web_url": "https://www.meshy.ai/",
        "capabilities": ["free-web-image-to-3d-limited"],
        "docs": "https://docs.meshy.ai/en",
        "note": "Free website tier exists; official docs say API requires Pro or higher. API disabled to prevent charges.",
    },
    "viggle": {
        "title": "Viggle",
        "env": "VIGGLE_API_KEY",
        "base_url": "https://apis.viggle.ai",
        "default_endpoint": "/v1/videos",
        "enabled": False,
        "web_free_mode": True,
        "web_url": "https://viggle.ai/",
        "capabilities": ["free-web-character-video-limited"],
        "docs": "https://docs.viggle.ai/v1/introduction",
        "note": "Website free tier has daily credits; API has introductory credits then pay-as-you-go. API disabled to guarantee no charge.",
    },
    "wavespeed": {
        "title": "WaveSpeed AI",
        "env": "WAVESPEED_API_KEY",
        "base_url": "https://api.wavespeed.ai",
        "default_endpoint": "",
        "enabled": False,
        "web_free_mode": False,
        "web_url": "https://wavespeed.ai/",
        "capabilities": ["image-generation", "image-to-video", "text-to-video", "3d-models"],
        "docs": "https://wavespeed.ai/docs/get-started-api",
        "note": "Disabled until a verifiable no-cost generation route is available.",
    },
    "kinemiq": {
        "title": "KinemIQ",
        "env": "",
        "base_url": "",
        "default_endpoint": "",
        "enabled": False,
        "capabilities": ["motion-capture-review-pending"],
        "docs": "",
        "note": "Disabled: no verified official public API contract found yet.",
    },
}

SECRET_PATTERNS = (
    re.compile(r"(?i)((?:api[_-]?key|authorization|bearer|token|secret)\s*[:=]\s*(?:bearer\s+)?)[^\s,;]+"),
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def safe_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def redact(value: Any) -> Any:
    """Remove likely credentials before anything is written to experience memory."""
    if isinstance(value, dict):
        return {k: ("[REDACTED]" if re.search(r"(?i)(key|token|secret|authorization)", str(k)) else redact(v))
                for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, str):
        result = value
        for pattern in SECRET_PATTERNS:
            result = pattern.sub(r"\1[REDACTED]", result)
        return result
    return value


def load_experiences(path: Path = DEFAULT_MEMORY) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
            if isinstance(item, dict):
                rows.append(item)
        except json.JSONDecodeError:
            continue
    return rows


def append_experience(record: dict[str, Any], path: Path = DEFAULT_MEMORY) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(safe_json(redact(record)) + "\n")


def record_external_result(provider: str, task: str, prompt: str,
                           request_settings: dict[str, Any] | None = None,
                           response_metadata: dict[str, Any] | None = None,
                           outcome: str = "pending",
                           notes: str = "", path: Path = DEFAULT_MEMORY) -> str:
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider: {provider}")
    record_id = str(uuid.uuid4())
    append_experience({
        "id": record_id,
        "created_at": utc_now(),
        "provider": provider,
        "task": task,
        "prompt": prompt,
        "settings": request_settings or {},
        "response": response_metadata or {},
        "outcome": outcome,
        "approved": False,
        "quality_score": None,
        "notes": notes,
        "learning_status": "awaiting_human_review",
    }, path)
    return record_id


def approve_experience(record_id: str, score: int, notes: str = "",
                       path: Path = DEFAULT_MEMORY) -> bool:
    if not 1 <= score <= 5:
        raise ValueError("score must be from 1 to 5")
    rows = load_experiences(path)
    found = False
    for row in rows:
        if row.get("id") == record_id:
            row["approved"] = True
            row["quality_score"] = score
            row["reviewed_at"] = utc_now()
            if notes:
                row["review_notes"] = notes
            row["learning_status"] = "approved_reusable_experience"
            found = True
            break
    if found:
        path.write_text("".join(safe_json(redact(row)) + "\n" for row in rows), encoding="utf-8")
    return found


def recommend_experiences(task: str, provider: str | None = None,
                           path: Path = DEFAULT_MEMORY, limit: int = 5) -> list[dict[str, Any]]:
    rows = load_experiences(path)
    matches = [r for r in rows if r.get("approved") is True
               and (provider is None or r.get("provider") == provider)
               and (task.lower() in str(r.get("task", "")).lower()
                    or task.lower() in str(r.get("prompt", "")).lower())]
    return sorted(matches, key=lambda r: (r.get("quality_score") or 0, r.get("reviewed_at", "")),
                  reverse=True)[:limit]


def submit_json(provider: str, endpoint: str, payload: dict[str, Any],
                confirm_paid_request: bool = False, timeout: int = 60) -> dict[str, Any]:
    """Submit one API job. No retries: a timed-out POST may already be billable."""
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider: {provider}")
    raise PermissionError("Zero-cost policy: live API submissions are disabled. Use the provider free website and record the result with the record command.")
    env_name = config["env"]
    api_key = os.environ.get(env_name, "") if env_name else ""
    if not api_key:
        raise RuntimeError(f"Missing environment secret: {env_name}")
    if provider == "wavespeed" and not endpoint:
        raise ValueError("WaveSpeed requires a model-specific endpoint path, e.g. /api/v3/vendor/model")
    endpoint = endpoint or config["default_endpoint"]
    if not endpoint.startswith("/") or endpoint.startswith("//"):
        raise ValueError("endpoint must be a relative path beginning with one slash")
    url = config["base_url"] + endpoint
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            result = json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:2000]
        raise RuntimeError(f"{provider} API returned HTTP {exc.code}: {detail}") from exc
    # Never persist the request body or authorization header; only response metadata.
    return {"provider": provider, "endpoint": endpoint, "http_status": 200,
            "response": redact(result), "submitted_at": utc_now(),
            "warning": "A job was submitted. Check provider billing and task status."}


def command_line(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ARASH safe AI provider and learning hub")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("providers", help="show supported provider connectors")

    rec = sub.add_parser("record", help="record an external provider result for review")
    rec.add_argument("--provider", choices=PROVIDERS, required=True)
    rec.add_argument("--task", required=True)
    rec.add_argument("--prompt", required=True)
    rec.add_argument("--settings", default="{}")
    rec.add_argument("--response", default="{}")
    rec.add_argument("--outcome", choices=["pending", "success", "failed"], default="pending")
    rec.add_argument("--notes", default="")

    approve = sub.add_parser("approve", help="approve a result for future reuse")
    approve.add_argument("--id", required=True)
    approve.add_argument("--score", type=int, choices=range(1, 6), required=True)
    approve.add_argument("--notes", default="")

    recommend = sub.add_parser("recommend", help="retrieve approved experiences")
    recommend.add_argument("--task", required=True)
    recommend.add_argument("--provider", choices=PROVIDERS)
    recommend.add_argument("--limit", type=int, default=5)

    submit = sub.add_parser("submit", help="submit one JSON task to a provider (may consume credits)")
    submit.add_argument("--provider", choices=PROVIDERS, required=True)
    submit.add_argument("--endpoint", default="")
    submit.add_argument("--payload-file", required=True)
    submit.add_argument("--confirm-paid-request", action="store_true",
                        help="explicitly authorize one potentially billable API submission")

    args = parser.parse_args(argv)
    if args.command == "providers":
        for key, item in PROVIDERS.items():
            print(safe_json({"id": key, **item, "api_key_present": bool(item["env"] and os.getenv(item["env"]))}))
        return 0
    if args.command == "record":
        try:
            settings, response = json.loads(args.settings), json.loads(args.response)
        except json.JSONDecodeError as exc:
            parser.error(f"settings/response must be valid JSON: {exc}")
        record_id = record_external_result(args.provider, args.task, args.prompt, settings,
                                           response, args.outcome, args.notes)
        print(safe_json({"recorded": True, "id": record_id, "approved": False}))
        return 0
    if args.command == "approve":
        if not approve_experience(args.id, args.score, args.notes):
            print("Experience ID not found", file=sys.stderr)
            return 2
        print(safe_json({"approved": True, "id": args.id}))
        return 0
    if args.command == "recommend":
        print(safe_json(recommend_experiences(args.task, args.provider, limit=args.limit)))
        return 0
    if args.command == "submit":
        payload = json.loads(Path(args.payload_file).read_text(encoding="utf-8"))
        result = submit_json(args.provider, args.endpoint, payload, args.confirm_paid_request)
        record_id = record_external_result(args.provider, "api_submission", "external task",
                                            {"endpoint": args.endpoint}, result, "pending")
        result["experience_id"] = record_id
        print(safe_json(result))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(command_line())
