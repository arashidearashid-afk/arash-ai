import test from "node:test";
import assert from "node:assert/strict";
import { buildSceneSpec } from "../src/animation/scene-builder.js";

test("ARASH WORLD maps a Persian mountain-climbing prompt to a scene recipe", () => {
  const result = buildSceneSpec({
    prompt: "یک پسر در حال کوهنوردی است و برف می‌بارد",
    style: "3d",
    aspectRatio: "16:9",
    quality: "hd"
  });
  assert.equal(result.status, "scene-spec-ready");
  assert.equal(result.scene.environment, "mountain");
  assert.equal(result.scene.weather, "snow");
  assert.equal(result.scene.action, "climb");
  assert.equal(result.scene.subject, "male");
  assert.equal(result.renderTarget.width, 1280);
  assert.equal(result.renderTarget.height, 720);
});

test("ARASH WORLD supports forest, coast, city and basic movement", () => {
  assert.equal(buildSceneSpec({prompt:"A woman walks through a forest"}).scene.environment, "forest");
  assert.equal(buildSceneSpec({prompt:"A boy runs beside the sea"}).scene.environment, "coast");
  assert.equal(buildSceneSpec({prompt:"A man walks through a city street"}).scene.environment, "city");
});

test("ARASH WORLD validates prompt length", () => {
  assert.throws(() => buildSceneSpec({prompt:" "}), /توضیح صحنه/);
  assert.throws(() => buildSceneSpec({prompt:"x".repeat(2001)}), /۲۰۰۰/);
});
