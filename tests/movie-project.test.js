import test from "node:test";
import assert from "node:assert/strict";
import { buildStoryPlan } from "../src/movie/story-planner.js";
import { createMovieProject } from "../src/movie/movie-project.js";

test("ARASH STORY splits a Persian story into ordered scenes", () => {
  const plan = buildStoryPlan({
    story: "مردی سوار هواپیما می‌شود. سپس به آمریکا می‌رسد. بعدش در شهر قدم می‌زند.",
    durationSeconds: 15
  });
  assert.equal(plan.status, "screenplay-outline-ready");
  assert.equal(plan.sceneCount, 3);
  assert.equal(plan.scenes[0].action, "travel");
  assert.equal(plan.scenes[0].location, "airport-or-flight");
  assert.equal(plan.scenes[1].action, "arrival");
  assert.equal(plan.scenes[2].action, "walk");
  assert.deepEqual(plan.scenes.map(scene => scene.durationSeconds), [5, 5, 5]);
});

test("ARASH STORY detects a flood rescue and keeps character labels", () => {
  const plan = buildStoryPlan({ story: "زنی در سیل گرفتار می‌شود و مردی برای نجات او می‌دود.", durationSeconds: 10 });
  assert.equal(plan.sceneCount, 1);
  assert.equal(plan.scenes[0].action, "rescue");
  assert.ok(plan.scenes[0].characters.includes("female"));
  assert.ok(plan.scenes[0].characters.includes("male"));
});

test("ARASH MOVIE builds a consistent timeline and MP4 render manifest", () => {
  const project = createMovieProject({
    story: "بتمن با جوکر می‌جنگد. سپس از شهر دور می‌شود.",
    durationSeconds: 12,
    aspectRatio: "16:9",
    quality: "hd",
    style: "cinematic",
    fps: 24
  });
  assert.equal(project.status, "project-plan-ready");
  assert.equal(project.screenplay.sceneCount, 2);
  assert.equal(project.timeline.totalFrames, 288);
  assert.deepEqual(project.renderManifest.output, {
    format: "mp4", codec: "h264", width: 1280, height: 720, fps: 24
  });
  assert.equal(project.renderManifest.execution.submitted, false);
  assert.ok(project.assets.characters.some(character => character.type === "batman"));
  assert.ok(project.assets.characters.some(character => character.type === "joker"));
  assert.equal(project.audioPlan[0].effects[0], "action-impact");
  assert.equal(project.assets.characters.find(character => character.type === "batman").continuity, "reuse-same-character-design-across-scenes");
  assert.equal(project.renderManifest.stages.render, "not-connected");
});

test("ARASH MOVIE validates output options and scene duration", () => {
  assert.throws(() => createMovieProject({ story: "یک مرد می‌دود", quality: "ultra" }));
  assert.throws(() => createMovieProject({ story: "یک مرد می‌دود", aspectRatio: "2:1" }));
  assert.throws(() => createMovieProject({ story: "یک مرد می‌دود", durationSeconds: 1 }));
  assert.throws(() => createMovieProject({ story: " " }));
});
