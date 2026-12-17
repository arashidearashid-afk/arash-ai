import test from "node:test";
import assert from "node:assert/strict";
import { createAnimationPlan } from "../src/animation/engine.js";

test("ARASH animation plan splits duration into balanced scenes", () => {
  const plan = createAnimationPlan({
    prompt: "A friendly robot waves and walks through a neon city",
    durationSeconds: 25,
    aspectRatio: "9:16",
    style: "3d",
    motion: "walk"
  });
  assert.equal(plan.status, "planned");
  assert.equal(plan.scenes.length, 3);
  assert.equal(plan.scenes.reduce((sum, scene) => sum + scene.durationSeconds, 0), 25);
  assert.equal(plan.input.motion, "walk");
  assert.equal(plan.render.enabled, false);
});

test("ARASH animation plan rejects empty prompts and unsupported settings", () => {
  assert.throws(() => createAnimationPlan({ prompt: " " }), /توضیح انیمیشن/);
  assert.throws(() => createAnimationPlan({ prompt: "test", durationSeconds: 90 }), /مدت انیمیشن/);
  assert.throws(() => createAnimationPlan({ prompt: "test", aspectRatio: "5:4" }), /نسبت تصویر/);
  assert.throws(() => createAnimationPlan({ prompt: "test", motion: "fly" }), /نوع حرکت/);
});
