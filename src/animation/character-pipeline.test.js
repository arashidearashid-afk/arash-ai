import test from "node:test";
import assert from "node:assert/strict";
import { classifyIntent } from "../core/brain.js";
import { createCharacterBuildPlan, getCharacterAssemblyCapabilities } from "./character-pipeline.js";
import { createAnimationPlan } from "./engine.js";

test("brain routes character and animation creation to the animation workspace", () => {
  for (const prompt of ["یک شخصیت سه‌بعدی بساز", "یک کارتون بساز", "Create an anime character"]) {
    const route = classifyIntent(prompt);
    assert.equal(route.workspace, "animation", prompt);
    assert.ok(["character-build", "animation-plan"].includes(route.action), prompt);
  }
});

test("character assembly plan includes requested anatomy and honest execution boundaries", () => {
  const plan = createCharacterBuildPlan({
    style: "3d",
    character: { name: "ARASH demo", presentation: "female", hair: "black ponytail" }
  });
  for (const part of ["eyes", "eyelids", "eyelashes", "teeth", "tongue", "fingers", "skirt", "shoes", "skeleton"]) {
    assert.ok(plan.components.includes(part), part);
  }
  assert.equal(plan.execution.started, false);
  assert.equal(plan.execution.geometryGenerated, false);
  assert.equal(plan.source.anatomyAssetsLicense, "CC0-1.0");
  assert.ok(plan.requiredValidation.includes("five-fingers-per-hand"));
  assert.equal(getCharacterAssemblyCapabilities().neuralAssembly, false);
});

test("character assembly rejects unsupported styles and component names", () => {
  assert.throws(() => createCharacterBuildPlan({ style: "unknown" }), /سبک/);
  assert.throws(() => createCharacterBuildPlan({ components: ["magic-mesh"] }), /ناشناخته/);
});
