import test from "node:test";
import assert from "node:assert/strict";
import { createAnimationPlan } from "../src/animation/engine.js";

test("ARASH animation plan splits duration into balanced scenes", () => {
  const plan = createAnimationPlan({
    prompt: "A friendly robot waves and walks through a neon city",
    durationSeconds: 25,
    aspectRatio: "9:16",
    style: "3d",
    motion: "walk",
    quality: "hd"
  });
  assert.equal(plan.status, "planned");
  assert.equal(plan.scenes.length, 3);
  assert.equal(plan.scenes.reduce((sum, scene) => sum + scene.durationSeconds, 0), 25);
  assert.equal(plan.input.motion, "walk");
  assert.equal(plan.input.quality, "hd");
  assert.deepEqual(plan.output, { width: 720, height: 1280, fps: 24, totalFrames: 600, format: "mp4", codec: "h264" });
  assert.equal(plan.render.enabled, false);
});

test("ARASH animation plan rejects empty prompts and unsupported settings", () => {
  assert.throws(() => createAnimationPlan({ prompt: " " }), /توضیح انیمیشن/);
  assert.throws(() => createAnimationPlan({ prompt: "test", durationSeconds: 90 }), /مدت انیمیشن/);
  assert.throws(() => createAnimationPlan({ prompt: "test", aspectRatio: "5:4" }), /نسبت تصویر/);
  assert.throws(() => createAnimationPlan({ prompt: "test", motion: "fly" }), /نوع حرکت/);
  assert.throws(() => createAnimationPlan({ prompt: "test", quality: "8k" }), /کیفیت انتخاب‌شده/);
  assert.throws(() => createAnimationPlan({ prompt: "test", quality: "7k" }), /کیفیت انتخاب‌شده/);
});


test("ARASH animation plan calculates landscape, portrait and square output sizes", () => {
  const base = { prompt: "A character walks", durationSeconds: 30, quality: "fhd" };
  const landscape = createAnimationPlan({ ...base, aspectRatio: "16:9" });
  const portrait = createAnimationPlan({ ...base, aspectRatio: "9:16" });
  const square = createAnimationPlan({ ...base, aspectRatio: "1:1" });
  assert.deepEqual([landscape.output.width, landscape.output.height], [1920, 1080]);
  assert.deepEqual([portrait.output.width, portrait.output.height], [1080, 1920]);
  assert.deepEqual([square.output.width, square.output.height], [1080, 1080]);
  assert.equal(landscape.output.totalFrames, 720);
  assert.equal(landscape.input.durationSeconds, 30);
});


test("ARASH animation manifest carries scene semantics into the Blender worker contract", () => {
  const plan = createAnimationPlan({
    prompt: "یک پسر در جنگل می دود و باران می بارد",
    durationSeconds: 12,
    motion: "run",
    style: "cartoon",
    aspectRatio: "16:9",
    quality: "480p"
  });
  assert.equal(plan.sceneSpec.scene.environment, "forest");
  assert.equal(plan.sceneSpec.scene.weather, "rain");
  assert.equal(plan.render.provider, "blender-cli");
  assert.equal(plan.render.status, "worker-required");
  assert.equal(plan.render.manifest.action, "run");
  assert.equal(plan.render.manifest.environment, "forest");
  assert.equal(plan.scenes[0].weather, "rain");
});

test("ARASH animation accepts the expanded action library", () => {
  for (const motion of ["jump", "swim", "fight", "climb", "dance", "talk"]) {
    const plan = createAnimationPlan({ prompt: "یک شخصیت در حال حرکت", motion });
    assert.equal(plan.render.manifest.action, motion);
  }
});
