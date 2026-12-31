import test from "node:test";
import assert from "node:assert/strict";
import {
  ARASH_VISION_MODEL,
  ARASH_VISION_QUESTIONS,
  VISION_DAILY_REQUEST_LIMIT,
  buildVisionInferenceInput,
  getVisionStatus,
  validateVisionImage
} from "../src/vision/engine.js";

test("visual brain requires the free-plan guard and explicit enablement", () => {
  const waiting = getVisionStatus({ AI: {} });
  assert.equal(waiting.status, "awaiting-free-plan-confirmation");
  assert.equal(waiting.configured, false);
  assert.equal(waiting.modelInvocation, false);

  const freePlanButOff = getVisionStatus({ AI: {}, VISION_FREE_PLAN_CONFIRMED: "true" });
  assert.equal(freePlanButOff.status, "disabled-by-default");
  assert.equal(freePlanButOff.configured, false);

  const enabled = getVisionStatus({
    AI: {},
    VISION_FREE_PLAN_CONFIRMED: "true",
    VISION_ENABLED: "true"
  });
  assert.equal(enabled.status, "ready-for-owner-request");
  assert.equal(enabled.configured, true);
  assert.equal(enabled.model, ARASH_VISION_MODEL);
  assert.equal(enabled.modelLicense, "Apache-2.0");
  assert.equal(enabled.automaticAnalysis, false);
  assert.equal(enabled.dailyRequestLimit, VISION_DAILY_REQUEST_LIMIT);
});

test("visual brain validates supported images and returns bounded metadata", () => {
  const image = Buffer.from("sample image bytes").toString("base64");
  const result = validateVisionImage({
    image: "data:image/png;base64," + image,
    question: "این تصویر چه اجزایی دارد؟"
  });
  assert.equal(result.mimeType, "image/png");
  assert.equal(result.imageBytes, 18);
  assert.equal(result.task, "structured-visual-understanding");
  assert.equal(result.model, ARASH_VISION_MODEL);
});

test("visual brain creates a Clef-2 multimodal request with bounded structured questions", () => {
  const image = validateVisionImage({
    image: Buffer.from("x").toString("base64"),
    mimeType: "image/jpeg",
    question: "شخصیت و سبک تصویر چیست؟"
  });
  const request = buildVisionInferenceInput(image);
  assert.equal(request.model, "clef-2");
  assert.equal(request.images.length, 1);
  assert.match(request.images[0], /^data:image\/jpeg;base64,/);
  assert.match(request.state, /شخصیت و سبک تصویر چیست/);
  assert.ok(request.questions.subject_category);
  assert.ok(request.questions.visual_style);
  assert.ok(request.questions.character_hair_visible);
  assert.ok(Object.keys(request.questions).length <= 64);
  assert.equal(ARASH_VISION_QUESTIONS.subject_category.type, "choice");
});

test("visual brain rejects missing, unsupported, malformed and oversized images", () => {
  assert.throws(() => validateVisionImage({}), /تصویر/);
  assert.throws(() => validateVisionImage({ image: "YWJj", mimeType: "image/gif" }), /JPG/);
  assert.throws(() => validateVisionImage({ image: "not-base64!", mimeType: "image/png" }), /Base64/);
  const large = "A".repeat(5_600_000);
  assert.throws(() => validateVisionImage({ image: large, mimeType: "image/png" }), /۴ مگابایت/);
});

test("visual brain bounds the user's image question", () => {
  const image = Buffer.from("x").toString("base64");
  assert.throws(() => validateVisionImage({ image, mimeType: "image/jpeg", question: "x".repeat(501) }), /۵۰۰/);
});
