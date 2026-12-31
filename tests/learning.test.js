import test from "node:test";
import assert from "node:assert/strict";
import { normalizeLearningExample, handleLearningAction } from "../src/learning/engine.js";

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

test("learning endpoints fail closed without D1", async () => {
  const result = await handleLearningAction({ action: "learning-status" }, {});
  assert.equal(result.status, 503);
  const body = await result.json();
  assert.equal(body.success, false);
});
