import test from "node:test";
import assert from "node:assert/strict";
import { ANIMATION_LEARNING_CURRICULUM, getAnimationLearningCurriculum, evaluateCapabilityEvidence } from "../src/animation/learning-curriculum.js";

test("curriculum covers characters, motion, objects, environments and delivery", () => {
  const ids = new Set(ANIMATION_LEARNING_CURRICULUM.map(item => item.id));
  for (const id of ["human-character", "hair-grooming", "wardrobe-fitting", "rigging", "motion", "animals", "vehicles-machines", "environments", "materials", "cinematography", "audio", "render-delivery"]) {
    assert.ok(ids.has(id), "missing capability: " + id);
  }
});

test("curriculum getter returns independent arrays", () => {
  const first = getAnimationLearningCurriculum();
  first[0].skills.push("tampered");
  assert.equal(getAnimationLearningCurriculum()[0].skills.includes("tampered"), false);
});

test("a successful workflow without evidence is not learning", () => {
  const result = evaluateCapabilityEvidence("hair-grooming", { runId: "123", testStatus: "passed" });
  assert.equal(result.learned, false);
  assert.equal(result.status, "needs-repair-or-review");
  assert.ok(result.missingEvidence.length > 0);
});

test("capability is learned only with all required evidence and visual approval", () => {
  const domain = ANIMATION_LEARNING_CURRICULUM.find(item => item.id === "hair-grooming");
  const evidence = Object.fromEntries(domain.evidence.map(key => [key, "verified artifact"]));
  const result = evaluateCapabilityEvidence("hair-grooming", {
    ...evidence, runId: "run-123", testStatus: "passed", visualReview: "passed"
  });
  assert.equal(result.learned, true);
  assert.equal(result.productionReady, true);
});

test("unknown capability is rejected", () => {
  assert.throws(() => evaluateCapabilityEvidence("magic", {}), /Unknown ARASH animation capability/);
});
