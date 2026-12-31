import test from "node:test";
import assert from "node:assert/strict";
import { normalizeLearningExample, handleLearningAction, getLearningSplit, assessTrainingReadiness } from "../src/learning/engine.js";

test("learning examples require owner approval and provenance", () => {
  const valid = { domain: "characters", prompt: "make a character", target: "include complete topology", sourceLicense: "original user-authored", approved: true };
  assert.equal(normalizeLearningExample(valid).approved, true);
  assert.throws(() => normalizeLearningExample({ ...valid, approved: false }), /تأیید صریح/);
  assert.throws(() => normalizeLearningExample({ ...valid, sourceLicense: "" }), /مجوز/);
  assert.throws(() => normalizeLearningExample({ ...valid, domain: "unknown" }), /حوزه/);
});

test("learning example text fields are bounded", () => {
  const valid = { domain: "vision", prompt: "x", target: "y", sourceLicense: "CC0", approved: true };
  assert.throws(() => normalizeLearningExample({ ...valid, prompt: "x".repeat(4001) }), /۴۰۰۰/);
  assert.throws(() => normalizeLearningExample({ ...valid, target: "" }), /خروجی مطلوب/);
});

test("stable hash split is deterministic and keeps duplicates together", () => {
  assert.equal(getLearningSplit("0000000aabcdef12"), "evaluation");
  assert.equal(getLearningSplit("0000000babcdef12"), "train");
  assert.equal(getLearningSplit("0000000aabcdef12"), getLearningSplit("0000000aabcdef12"));
  assert.equal(getLearningSplit("bad"), "train");
});

test("training readiness requires a real dataset and held-out examples", () => {
  const enough = assessTrainingReadiness({
    total: 120,
    byDomain: [{ domain: "characters", total: 100 }, { domain: "motion", total: 20 }],
    evaluationExamples: 12
  });
  assert.equal(enough.datasetReadyForTraining, true);
  const tiny = assessTrainingReadiness({ total: 1, byDomain: [{ total: 1 }], evaluationExamples: 0 });
  assert.equal(tiny.datasetReadyForTraining, false);
  assert.ok(tiny.missing.includes("more-approved-examples"));
  assert.ok(tiny.missing.includes("held-out-evaluation-examples"));
});

test("learning endpoints fail closed without D1", async () => {
  const result = await handleLearningAction({ action: "learning-status" }, {});
  assert.equal(result.status, 503);
  const body = await result.json();
  assert.equal(body.success, false);
});
