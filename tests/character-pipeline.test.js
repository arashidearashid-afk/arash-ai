import test from "node:test";
import assert from "node:assert/strict";
import { createCharacterDesign } from "../src/character/design-engine.js";
import { createCharacterPipelinePlan, getCharacterStyleProfile } from "../src/character/pipeline.js";

test("supports four independent character design styles", () => {
  for (const style of ["cartoon-2d-classic", "animation-2d", "cartoon-3d", "animation-3d", "anime", "photo"]) {
    const result = createCharacterDesign({ style, name: "Test", keepFaceConsistent: true });
    assert.equal(result.design.style, style);
    assert.ok(result.prompt.length > 30);
    assert.equal(result.render.submitted, false);
  }
});

test("shared pipeline selects a dedicated renderer profile per style", () => {
  const classic = createCharacterPipelinePlan({ style: "cartoon-2d-classic", prompt: "A child running", motion: "run" });
  const anime = createCharacterPipelinePlan({ style: "anime", prompt: "A hero jumping", motion: "jump" });
  const photo = createCharacterPipelinePlan({ style: "photo", prompt: "Portrait of a person", output: "jpg" });
  assert.equal(classic.profile.pipeline, "shared-character-core");
  assert.notEqual(classic.profile.renderer, anime.profile.renderer);
  assert.equal(photo.profile.kind, "still-image");
  assert.equal(photo.render.submitted, false);
});

test("rejects unsupported style, motion and animated photo output", () => {
  assert.throws(() => getCharacterStyleProfile("unknown"), /پشتیبانی/);
  assert.throws(() => createCharacterPipelinePlan({ style: "photo", prompt: "Portrait", motion: "walk" }), /عکس ثابت/);
  assert.throws(() => createCharacterPipelinePlan({ style: "anime", prompt: "Hero", motion: "swim" }), /حرکت/);
});

test("3D cartoon and animation profiles route to Blender with full-body motion options", () => {
  for (const style of ["cartoon-3d", "animation-3d"]) {
    const design = createCharacterDesign({
      style, name: "Arash Hero", presentation: "male",
      outfit: "green jacket and boots", bodyMotion: "run"
    });
    const plan = createCharacterPipelinePlan({
      style, prompt: design.prompt, motion: "run", output: "mp4"
    });
    assert.equal(plan.profile.kind, "animated-3d");
    assert.equal(plan.profile.renderer, "blender-cli");
    assert.ok(plan.profile.motion.includes("run"));
    assert.match(design.prompt, /complete modeled/);
    assert.equal(plan.render.submitted, false);
  }
});
