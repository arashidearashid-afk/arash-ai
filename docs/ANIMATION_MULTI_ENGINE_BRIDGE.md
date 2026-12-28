# ARASH multi-engine animation bridge

This change adds a real server-side adapter layer for hosted AI video engines. It does not pretend that Blender or GitHub Actions can run billion-parameter GPU models.

## Supported video engines

Set secrets on the Cloudflare Worker (never in browser JavaScript or GitHub source):

- `FAL_KEY`: enables fal queue models:
  - `fal-kling-v3-standard`
  - `fal-kling-v3-4k`
- `RUNWAY_API_KEY`: enables Runway Dev models:
  - `runway-seedance-2.5`
  - `runway-kling-4`

The API is asynchronous:

1. POST `/api` with `{"action":"animation-submit","engine":"fal-kling-v3-standard","prompt":"...","duration":5,"aspectRatio":"16:9"}`.
2. Save `provider`, `engine`, and `taskId`.
3. POST `/api` with `{"action":"animation-status","provider":"fal","engine":"fal-kling-v3-standard","taskId":"..."}` until `status` is `SUCCEEDED`; then use `videoUrl`.

Other actions:

- `{"action":"animation-providers"}` reports which services are configured without exposing secrets.
- The API returns a clear 503 if a provider key is absent. It never falls back to a fake or procedural animation.

## Important distinction: video vs editable 3D

Kling and Seedance produce rendered video files. Blender can composite or edit those clips, but they do not return a rigged, editable 3D character.

For editable 3D animation, the next GPU bridge is HY-Motion 1.0 / FlowHMR for skeletal motion and a separate image-to-3D service (for example TRELLIS.2, Hunyuan3D or Stable Fast 3D) for geometry. These need a GPU inference host. HY-Motion's published checkpoints require roughly 24–26 GB VRAM; TRELLIS.2 needs at least 24 GB. GitHub Actions and the user's phone are not suitable for running these models locally.

No provider is live until its secret is configured and a real request is successfully completed. API generation may incur charges at the provider.
