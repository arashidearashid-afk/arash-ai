import test from "node:test";
import assert from "node:assert/strict";
import { getBrainLearningStatus } from "./brain.js";
import { getLearningCurriculum } from "./learning-registry.js";

test("ARASH brain reports all six genuinely trained experimental model components", () => {
  const models = getBrainLearningStatus();
  assert.equal(Object.keys(models).length, 6);
  for (const item of Object.values(models)) {
    assert.equal(item.status, "trained-experimental");
    assert.equal(item.runtime.integrated, false);
    assert.ok(item.checkpoint);
    assert.ok(item.metrics);
    assert.ok(item.limitations.length > 0);
  }
});

test("ten learning stages distinguish trained foundations from missing production capabilities", () => {
  const stages = getLearningCurriculum();
  assert.equal(stages.length, 10);
  assert.equal(stages[0].status, "trained-experimental; text-conditioning-not-trained");
  assert.equal(stages[1].status, "trained-experimental; no contact physics");
  assert.equal(stages[2].status, "trained-experimental; semantic names only");
  assert.equal(stages[3].status, "trained-synthetic; real-face evaluation missing");
  assert.equal(stages[4].status, "trained-synthetic; real-photo evaluation missing");
  assert.equal(stages[5].status, "trained-synthetic; real-photo evaluation missing");
  assert.equal(stages[6].status, "asset-pipeline-validation-in-progress; neural assembly-not-trained");
  assert.ok(stages.slice(7).every(stage => stage.status === "planned" || stage.status === "not-trained"));
});
