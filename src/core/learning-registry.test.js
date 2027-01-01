import test from "node:test";
import assert from "node:assert/strict";
import { getBrainLearningStatus } from "./brain.js";
import { getLearningCurriculum } from "./learning-registry.js";

test("ARASH brain reports one genuinely trained motion foundation", () => {
  const models = getBrainLearningStatus();
  assert.equal(models.humanoidMotionNextFrame.status, "trained-experimental");
  assert.equal(models.humanoidMotionNextFrame.runtime.integrated, false);
});

test("seven learning stages are registered without falsely claiming they are trained", () => {
  const stages = getLearningCurriculum();
  assert.equal(stages.length, 7);
  assert.equal(stages[0].status, "foundation-trained; conditioning-not-trained");
  assert.ok(stages.slice(1).some(stage => stage.status === "planned"));
});
