# ARASH text/image-to-3D GPU bridge

The Cloudflare Worker does not run Hunyuan3D weights. It securely forwards generation jobs to a separately hosted GPU service.

## Required Worker secrets/variables
- `ARASH_3D_API_URL`: HTTPS endpoint implementing the ARASH bridge contract.
- `ARASH_3D_API_KEY`: bearer token stored as a Cloudflare Worker secret (never in browser code).

## Request
POST JSON:
```json
{
  "action": "generate-3d",
  "mode": "text-to-3d",
  "prompt": "stylized young woman, full body...",
  "image": null,
  "output_format": "glb",
  "target": "blender-rigging",
  "callback_contract": "arash-3d-v1"
}
```
For image mode, `image` is a PNG/JPEG/WebP data URL. Keep request sizes within the Worker/provider limits.

## Response
Return JSON with at least one of:
- `job_id` and optional `status` for asynchronous generation, or
- `model_url` for a completed hosted GLB, or
- `glb_base64` for a completed GLB (base64).

A production bridge should use Hunyuan3D-1/2.1 or another licensed image/text-to-3D model on GPU. Hunyuan3D-1 supports both text and image prompts; its public inference instructions require a CUDA-capable machine and substantial VRAM. A normal Cloudflare Worker or GitHub Actions runner is not the GPU inference host.

## Important
The Worker route is an adapter, not a hosted model. Until the GPU endpoint and secret are configured, requests correctly return HTTP 503 rather than pretending a 3D model was generated. Generated GLBs must pass Blender mesh/topology/rigging validation before animation.
