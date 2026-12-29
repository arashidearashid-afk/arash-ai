# ARASH AI Provider + Learning Hub

This is an experimental, server-side connector foundation. It is not deployed to
the ARASH website and does not run provider jobs automatically.

## What it connects

| Provider | Intended role | Current connector status |
|---|---|---|
| Meshy | Text/image to 3D, textures, rigging and animation | API-ready; requires `MESHY_API_KEY` |
| Viggle | Character animation, motion transfer and video | API-ready; requires `VIGGLE_API_KEY` |
| WaveSpeed AI | Selectable image/video/3D model APIs | API-ready; requires `WAVESPEED_API_KEY` and a model-specific endpoint |
| KinemIQ | Motion capture / motion conversion research | Disabled until an official public API contract is verified |

Official references:
- Meshy: https://docs.meshy.ai/en
- Viggle: https://docs.viggle.ai/v1/introduction
- WaveSpeed: https://wavespeed.ai/docs/get-started-api

## Safety and cost controls

- No provider is called on import, on page load, or by the CI workflow.
- No automatic paid generation is enabled.
- A task submission requires an explicit `--confirm-paid-request` flag.
- A POST is never retried automatically: a timed-out request may already have been accepted and billed.
- API keys are read only from environment variables; never commit them or place them in browser code.
- KinemIQ stays disabled until its official API, auth and pricing are verified.
- Provider outputs are recorded as **unapproved**. They are not reusable learning examples until a human reviews and approves them.
- ARASH stores prompt/settings/result metadata and review notes, not provider model weights or proprietary internal data.

## CLI examples

List connector status (does not call providers):

```bash
python tools/ai_providers/arash_provider_hub.py providers
```

Record an output that was generated manually in a provider website:

```bash
python tools/ai_providers/arash_provider_hub.py record \
  --provider meshy --task image-to-3d --prompt "stylized female character" \
  --settings '{"format":"glb"}' --response '{"artifact":"character.glb"}' \
  --outcome success
```

Approve only after visual/technical QA:

```bash
python tools/ai_providers/arash_provider_hub.py approve --id YOUR_RECORD_ID --score 5 \
  --notes "Rig and proportions checked; approved for reuse"
```

Retrieve approved examples:

```bash
python tools/ai_providers/arash_provider_hub.py recommend --task "character"
```

Submit a JSON API task only after checking provider pricing and configuring the
secret outside the repository:

```bash
MESHY_API_KEY=... python tools/ai_providers/arash_provider_hub.py submit \
  --provider meshy --endpoint /openapi/v1/text-to-3d \
  --payload-file request.json --confirm-paid-request
```

WaveSpeed requires an endpoint such as
`/api/v3/vendor/model-name`; consult its model catalogue and pricing before use.
Viggle endpoints and request bodies must follow the current V1 API docs.

## Learning model

This is retrieval/reuse learning, not fine-tuning:
1. Store the provider, task, prompt, settings, output metadata and failure notes.
2. Keep every new record unapproved.
3. Human QA assigns a 1–5 score and approves a valid result.
4. Future tasks retrieve approved examples to reuse prompts/settings.
5. Rejected outputs remain history, not positive examples.

Large binary outputs (GLB/FBX/MP4) should be stored in a separate artifact store,
not appended to JSONL or committed to Git history.

## Local checks

```bash
python -m unittest tests.test_arash_provider_hub -v
```
