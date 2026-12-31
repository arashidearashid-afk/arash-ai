import test from "node:test";
import assert from "node:assert/strict";
import {
  ARASH_VISION_MODEL,
  getVisionStatus,
  validateVisionImage
} from "../src/vision/engine.js";

test("visual brain stays disabled until license and explicit admin enablement are present", () => {
  const waiting = getVisionStatus({ AI: {} });
  assert.equal(waiting.status, "awaiting-license-acceptance");
  assert.equal(waiting.configured, false);
  assert.equal(waiting.modelInvocation, false);

  const acceptedButOff = getVisionStatus({
    AI: {},
    VISION_LICENSE_ACCEPTED: "true"
  });
  assert.equal(acceptedButOff.status, "disabled-by-default");
  assert.equal(acceptedButOff.configured, false);

  const enabled = getVisionStatus({
    AI: {},
    VISION_LICENSE_ACCEPTED: "true",
    VISION_ENABLED: "true"
  });
  assert.equal(enabled.status, "ready-for-explicit-request");
  assert.equal(enabled.configured, true);
  assert.equal(enabled.model, ARASH_VISION_MODEL);
  assert.equal(enabled.automaticAnalysis, false);
});

test("visual brain validates supported image types and returns bounded metadata", () => {
  const image = Buffer.from("sample image bytes").toString("base64");
  const result = validateVisionImage({
    image: "data:image/png;base64," + image,
    question: "این تصویر چه اجزایی دارد؟"
  });
  assert.equal(result.mimeType, "image/png");
  assert.equal(result.imageBytes, 19);
  assert.equal(result.task, "visual-understanding");
  assert.equal(result.model, ARASH_VISION_MODEL);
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
  assert.throws(() => validateVisionImage({
    image,
    mimeType: "image/jpeg",
    question: "x".repeat(501)
  }), /۵۰۰/);
});
