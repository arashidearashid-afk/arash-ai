import test from "node:test";
import assert from "node:assert/strict";
import { createCharacterStudioPlan } from "../src/animation/character-studio.js";

test("character studio accepts text-to-character requests without claiming a generated model", () => {
  const plan = createCharacterStudioPlan({
    sourceMode: "text",
    prompt: "دختر کارتونی با موهای بلوند دم اسبی، دامن جین و کتانی صورتی",
    style: "cartoon",
    actions: ["idle", "walk", "run", "dance"]
  });
  assert.equal(plan.engine, "ARASH 3D CHARACTER STUDIO");
  assert.equal(plan.source.mode, "text");
  assert.equal(plan.status, "specification-ready");
  assert.equal(plan.execution.ready, false);
  assert.equal(plan.execution.meshGenerated, false);
  assert.ok(plan.pipeline.some(stage => stage.id === "rigging"));
  assert.ok(plan.pipeline.every(stage => stage.status === "blocked-provider-not-connected"));
});

test("character studio accepts uploaded-image asset references", () => {
  const plan = createCharacterStudioPlan({
    sourceMode: "image",
    imageAssetId: "upload_123",
    name: "دختر مرجع",
    actions: ["walk", "sit", "talk"]
  });
  assert.equal(plan.source.imageAssetId, "upload_123");
  assert.equal(plan.source.prompt, null);
  assert.deepEqual(plan.requestedActions, ["walk", "sit", "talk"]);
});

test("character studio rejects missing source data and unknown actions", () => {
  assert.throws(() => createCharacterStudioPlan({ sourceMode: "text" }), /توضیح شخصیت/);
  assert.throws(() => createCharacterStudioPlan({ sourceMode: "image" }), /شناسه فایل عکس/);
  assert.throws(() => createCharacterStudioPlan({
    sourceMode: "text", prompt: "robot", actions: ["teleport"]
  }), /حرکت‌های درخواستی/);
});
