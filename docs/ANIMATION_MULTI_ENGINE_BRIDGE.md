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

## Text-to-3D GLB generation

With `RUNWAY_API_KEY`, ARASH can also generate a static 3D mesh from text:

1. POST `/api` with `{"action":"asset3d-submit","model":"tripo3d_h3_5","quality":"standard","prompt":"A stylized full-body 3D cartoon girl with ..."}`.
2. Save `model` and `taskId`.
3. Poll with `{"action":"asset3d-status","model":"tripo3d_h3_5","taskId":"..."}`.
4. When `status` is `SUCCEEDED`, `glbUrl` is the generated GLB. Use the manual GitHub Actions workflow **ARASH Import AI GLB into Blender**, paste the URL, and download the resulting `.blend` artifact.

This is actual text-to-mesh generation, not primitive geometry. It still produces a static mesh: a generated GLB is not automatically a clean, production-ready, rigged human. Facial controls, retopology, clothing/hair separation and automatic rigging are separate quality gates. The model's API output links are temporary, so import promptly.

Runway's published pricing lists Tripo H3.5 at about $0.40 for a default textured mesh, with detailed geometry and textures costing more. Do not submit a generation until a funded API key is intentionally configured.
