import test from "node:test";
import assert from "node:assert/strict";
import { createImageJob } from "../src/image/image-engine.js";

test("text-to-image request creates a provider-neutral job without claiming a render", () => {
  const job = createImageJob({ prompt: "A fantasy castle at sunrise", aspectRatio: "16:9", quality: "high" });
  assert.equal(job.mode, "text-to-image");
  assert.equal(job.execution.submitted, false);
  assert.equal(job.execution.status, "not-connected");
  assert.equal(job.provider.preferred, "self-hosted-comfyui");
});

test("image editing requires a source and preserves identity by default", () => {
  assert.throws(() => createImageJob({ mode: "image-to-image", prompt: "Change the jacket" }), /تصویر ورودی/);
  const job = createImageJob({ mode: "image-to-image", prompt: "Change only the jacket to green", sourceImage: "upload:123", strength: 0.3 });
  assert.equal(job.edit.preserveIdentity, true);
  assert.equal(job.edit.preserveComposition, true);
  assert.equal(job.edit.strength, 0.3);
});

test("image engine rejects invalid modes and edit strengths", () => {
  assert.throws(() => createImageJob({ mode: "magic", prompt: "test" }), /حالت ساخت/);
  assert.throws(() => createImageJob({ mode: "inpaint", prompt: "edit" }), /تصویر ورودی/);
  assert.throws(() => createImageJob({ prompt: "test", quality: "8k" }), /کیفیت تصویر/);
  assert.throws(() => createImageJob({ mode: "image-to-image", prompt: "edit", sourceImage: "x", strength: 2 }), /قدرت ویرایش/);
});

test("mirror mode creates a deterministic flip instruction and requires an image", () => {
  assert.throws(() => createImageJob({ mode: "mirror", prompt: "mirror" }), /تصویر ورودی/);
  const job = createImageJob({ mode: "mirror", prompt: "آینه‌ای کن", sourceImage: "upload:mirror-1", mirrorDirection: "horizontal" });
  assert.deepEqual(job.transform, { operation: "flip", direction: "horizontal", deterministic: true });
  assert.equal(job.provider.preferred, "server-side-image-transform");
  assert.equal(job.execution.submitted, false);
  assert.throws(() => createImageJob({ mode: "mirror", prompt: "flip", sourceImage: "x", mirrorDirection: "diagonal" }), /جهت آینه‌ای/);
});
