import test from "node:test";
import assert from "node:assert/strict";
import { get3DProviderStatus, generate3DAsset } from "../src/three-d/bridge.js";

test("3D bridge reports missing GPU configuration honestly", () => {
  const status = get3DProviderStatus({});
  assert.equal(status.configured, false);
  assert.equal(status.readyForUse, false);
  assert.equal(status.modes.length, 2);
});

test("3D bridge refuses generation without a GPU endpoint", async () => {
  await assert.rejects(
    () => generate3DAsset({ mode: "text-to-3d", prompt: "a girl" }, {}),
    error => error.status === 503
  );
});

test("3D bridge validates text and image inputs", async () => {
  const env = { ARASH_3D_API_URL: "https://gpu.example/generate", ARASH_3D_API_KEY: "test" };
  await assert.rejects(
    () => generate3DAsset({ mode: "text-to-3d", prompt: "" }, env),
    /توضیحات/
  );
  await assert.rejects(
    () => generate3DAsset({ mode: "image-to-3d", imageDataUrl: "https://example.com/a.png" }, env),
    /عکس معتبر/
  );
});
