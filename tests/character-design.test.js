import test from "node:test";
import assert from "node:assert/strict";
import { createCharacterDesign } from "../src/character/design-engine.js";

test("cartoon and anime character sheets retain face, outfit and motion details", () => {
  const cartoon = createCharacterDesign({ name: "Nika", style: "cartoon", expression: "happy", pose: "running", outfit: "red explorer jacket", hairColor: "black" });
  assert.equal(cartoon.status, "character-design-spec-ready");
  assert.match(cartoon.prompt, /red explorer jacket/);
  assert.equal(cartoon.design.face.expression, "happy");
  assert.equal(cartoon.design.pose, "running");
  const anime = createCharacterDesign({ style: "anime", faceShape: "heart", expression: "determined", pose: "fighting", outfitColors: ["red", "black"] });
  assert.equal(anime.design.style, "anime");
  assert.equal(anime.design.face.shape, "heart");
  assert.deepEqual(anime.design.outfit.colors, ["red", "black"]);
  assert.equal(anime.render.status, "provider-required");
});

test("character designer validates controlled fields", () => {
  assert.throws(() => createCharacterDesign({ style: "photo" }), /سبک شخصیت/);
  assert.throws(() => createCharacterDesign({ expression: "sleepy" }), /حالت چهره/);
  assert.throws(() => createCharacterDesign({ pose: "fly" }), /حالت بدن/);
});
