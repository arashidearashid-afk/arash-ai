import test from "node:test";
import assert from "node:assert/strict";
import { createGenerationJob, getEngineCapability, listEngineCapabilities } from "../src/engines/registry.js";

test("registry lists the known ARASH engines with explicit maturity", () => {
  const all = listEngineCapabilities();
  assert.ok(all.length >= 10);
  assert.equal(getEngineCapability("world").stage, "foundation");
  assert.equal(getEngineCapability("video").stage, "provider-required");
  assert.equal(getEngineCapability("unknown"), null);
});

test("job planner validates request and keeps execution unsubmitted", () => {
  const job = createGenerationJob({
    engine: "video", output: "video",
    prompt: "یک پسر در کوهستان راه می‌رود",
    options: { quality: "fhd", aspectRatio: "9:16", durationSeconds: 30 }
  });
  assert.equal(job.status, "queued-for-provider");
  assert.equal(job.options.quality, "fhd");
  assert.equal(job.options.aspectRatio, "9:16");
  assert.equal(job.execution.submitted, false);
  assert.equal(job.execution.artifactUrl, null);
});

test("job planner rejects mismatched and empty requests", () => {
  assert.throws(() => createGenerationJob({engine:"video",output:"audio",prompt:"song"}));
  assert.throws(() => createGenerationJob({engine:"image",output:"image",prompt:" "}));
  assert.throws(() => createGenerationJob({engine:"nope",output:"image",prompt:"x"}));
});

test("registry accepts character design and image editing jobs", () => {
  const character = createGenerationJob({ engine: "character", output: "character-design", prompt: "طراحی شخصیت انیمه با لباس جنگجو" });
  const image = createGenerationJob({ engine: "image", output: "image-edit", prompt: "Change only the background" });
  assert.equal(character.engineId, "character");
  assert.equal(image.output, "image-edit");
  assert.equal(character.execution.submitted, false);
  assert.equal(getEngineCapability("character").stage, "specification");
});
