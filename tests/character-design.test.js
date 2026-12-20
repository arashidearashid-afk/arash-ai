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

test("dedicated 3D anime style builds a complete anime-specific prompt", () => {
  const result = createCharacterDesign({ style: "anime-3d", name: "Original 3D Anime Hero", bodyMotion: "jump" });
  assert.equal(result.design.style, "anime-3d");
  assert.match(result.prompt, /3D anime character/);
  assert.match(result.prompt, /complete articulated body/);
});

test("character designer validates controlled fields", () => {
  assert.equal(createCharacterDesign({ style: "photo" }).design.style, "photo");
  assert.throws(() => createCharacterDesign({ style: "unknown" }), /سبک شخصیت/);
  assert.throws(() => createCharacterDesign({ expression: "sleepy" }), /حالت چهره/);
  assert.throws(() => createCharacterDesign({ pose: "fly" }), /حالت بدن/);
});

test("character sheet records a separate reusable body motion cycle", () => {
  const result = createCharacterDesign({ style: "cartoon", pose: "climbing", bodyMotion: "climb" });
  assert.equal(result.design.pose, "climbing");
  assert.equal(result.design.bodyMotion, "climb");
  assert.ok(result.bodyMotionLibrary.includes("swim"));
  assert.match(result.prompt, /motion cycle: climb/);
  assert.throws(() => createCharacterDesign({ bodyMotion: "teleport" }), /حرکت بدن/);
});

// Regression coverage for the repaired character motion library syntax.

// Regression run: validate Blender 5 compatibility fix.
