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

import { buildCharacterSheetSpec, buildSceneContinuity } from "../src/animation/character.js";

test("character sheet preserves one identity across visual styles and views", () => {
  const character = {
    id: "spring-girl",
    name: "Spring Girl",
    hair: "short wavy brown hair",
    eyes: "large brown eyes",
    outfit: "yellow shirt, blue jeans, white sneakers",
    palette: "yellow, denim blue, brown"
  };
  const threeD = buildCharacterSheetSpec(character, "3d");
  const anime = buildCharacterSheetSpec(character, "anime");
  assert.equal(threeD.character.id, anime.character.id);
  assert.deepEqual(threeD.continuityLock, anime.continuityLock);
  assert.equal(threeD.views.length, 4);
  assert.ok(threeD.anatomyChecklist.some(item => item.includes("five separated fingers")));
});

test("animation scenes carry the same character identity lock", () => {
  const plan = createAnimationPlan({
    prompt: "The girl walks through a spring park",
    durationSeconds: 20,
    style: "anime",
    motion: "walk",
    character: { id: "spring-girl", hair: "short wavy brown hair" }
  });
  assert.equal(plan.character.character.id, "spring-girl");
  assert.equal(plan.scenes.length, 2);
  assert.ok(plan.scenes.every(scene => scene.characterId === "spring-girl"));
  assert.ok(plan.scenes.every(scene => scene.characterContinuityPrompt.includes("short wavy brown hair")));
  assert.equal(plan.render.enabled, false);
});
