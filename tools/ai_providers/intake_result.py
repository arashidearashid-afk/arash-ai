#!/usr/bin/env python3
"""Validate a mobile-submitted free-provider result and store it in ARASH memory."""
from __future__ import annotations

import json
import os
from urllib.parse import urlparse

from tools.ai_providers.arash_provider_hub import PROVIDERS, record_external_result

def main() -> int:
    provider = os.environ.get("ARASH_PROVIDER", "").strip().lower()
    task = os.environ.get("ARASH_TASK", "").strip()
    prompt = os.environ.get("ARASH_PROMPT", "").strip()
    output_url = os.environ.get("ARASH_OUTPUT_URL", "").strip()
    settings_raw = os.environ.get("ARASH_SETTINGS_JSON", "{}")
    outcome = os.environ.get("ARASH_OUTCOME", "pending").strip().lower()
    notes = os.environ.get("ARASH_NOTES", "").strip()

    if provider not in {"meshy", "viggle"}:
        raise SystemExit("Only verified free-web providers (Meshy and Viggle) are accepted in zero-cost intake.")
    if not task or not prompt:
        raise SystemExit("Task and prompt are required.")
    if outcome not in {"pending", "success", "failed"}:
        raise SystemExit("Invalid outcome.")
    if output_url:
        parsed = urlparse(output_url)
        if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
            raise SystemExit("Output URL must be a public HTTPS link without embedded credentials.")
    try:
        settings = json.loads(settings_raw)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Settings must be valid JSON: {exc}")
    if not isinstance(settings, dict):
        raise SystemExit("Settings JSON must be an object.")

    response = {"artifact_url": output_url} if output_url else {}
    record_id = record_external_result(
        provider=provider,
        task=task[:160],
        prompt=prompt[:4000],
        request_settings=settings,
        response_metadata=response,
        outcome=outcome,
        notes=notes[:2000],
    )
    print(json.dumps({"stored": True, "provider": provider, "id": record_id,
                      "approved": False, "memory_file": "tools/ai_providers/ARASH_PROVIDER_EXPERIENCES.jsonl"},
                     ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
