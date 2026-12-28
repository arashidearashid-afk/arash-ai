import test from "node:test";
import assert from "node:assert/strict";
import {
  VIDEO_ENGINES,
  getAnimationEngineStatus,
  submitAnimationVideo,
  getAnimationVideoStatus,
  submit3DAsset,
  get3DAssetStatus
} from "../src/animation/providers.js";

test("ARASH exposes multiple independently selectable hosted video engines", () => {
  assert.ok(VIDEO_ENGINES["fal-kling-v3-standard"]);
  assert.ok(VIDEO_ENGINES["fal-kling-v3-4k"]);
  assert.ok(VIDEO_ENGINES["runway-seedance-2.5"]);
  assert.ok(VIDEO_ENGINES["runway-kling-4"]);
});

test("provider status never claims a missing secret is connected", () => {
  const status = getAnimationEngineStatus({});
  assert.equal(status.fal.configured, false);
  assert.equal(status.runway.configured, false);
  assert.equal(status.asset3d.configured, false);
  assert.equal(status.hyMotion.configured, false);
});

test("fal video submission fails clearly when the API key is absent", async () => {
  await assert.rejects(
    submitAnimationVideo({ engine: "fal-kling-v3-standard", prompt: "A girl dances in a forest" }, {}),
    error => error.status === 503 && /FAL_KEY/.test(error.message)
  );
});

test("Runway video submission fails clearly when the API key is absent", async () => {
  await assert.rejects(
    submitAnimationVideo({ engine: "runway-seedance-2.5", prompt: "A girl dances in a forest" }, {}),
    error => error.status === 503 && /RUNWAY_API_KEY/.test(error.message)
  );
});

test("3D generation fails clearly when the Runway API key is absent", async () => {
  await assert.rejects(
    submit3DAsset({ model: "tripo3d_h3_5", prompt: "A stylized 3D cartoon fox" }, {}),
    error => error.status === 503 && /RUNWAY_API_KEY/.test(error.message)
  );
});

test("task polling rejects unrecognized engines and malformed task IDs", async () => {
  await assert.rejects(getAnimationVideoStatus({ provider: "unknown", engine: "unknown", taskId: "12345678" }, {}));
  await assert.rejects(get3DAssetStatus({ model: "tripo3d_h3_5", taskId: "bad" }, {}));
});
