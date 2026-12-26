import test from "node:test";
import assert from "node:assert/strict";
import { DEFAULT_WARDROBE, WARDROBE_CATALOG, resolveWardrobe, buildWardrobeLibrary } from "../src/animation/wardrobe.js";
import { normalizeCharacter, buildCharacterSheetSpec } from "../src/animation/character.js";

test("wardrobe catalog includes hair, tops, bottoms and shoes", () => {
  assert.ok(WARDROBE_CATALOG.hair.length >= 5);
  assert.ok(WARDROBE_CATALOG.tops.length >= 4);
  assert.ok(WARDROBE_CATALOG.bottoms.length >= 4);
  assert.ok(WARDROBE_CATALOG.shoes.length >= 4);
});

test("first character uses the requested ponytail, denim skirt and white-pink sneakers", () => {
  const wardrobe = resolveWardrobe(DEFAULT_WARDROBE);
  assert.equal(wardrobe.selection.hair, "ponytail-blonde");
  assert.equal(wardrobe.selection.bottom, "denim-mini");
  assert.equal(wardrobe.selection.shoes, "sneakers-white-pink");
  assert.match(wardrobe.visualPrompt, /high ponytail/);
  assert.match(wardrobe.visualPrompt, /denim skirt/);
  assert.match(wardrobe.visualPrompt, /white and soft-pink/);
});

test("character identity retains selected wardrobe and rig attachment anchors", () => {
  const character = normalizeCharacter({ name: "ARASH Girl", wardrobe: { top: "tee-pink" } });
  assert.equal(character.wardrobe.selection.top, "tee-pink");
  assert.deepEqual(character.wardrobe.attachmentMap.shoes, ["left-foot", "right-foot"]);
  assert.equal(character.wardrobe.status, "design-specification");
});

test("invalid wardrobe item is rejected rather than silently substituted", () => {
  assert.throws(() => resolveWardrobe({ hair: "unknown-style" }), /پوشش معتبر/);
});

test("character sheet carries wardrobe continuity", () => {
  const sheet = buildCharacterSheetSpec({ wardrobe: DEFAULT_WARDROBE }, "3d");
  assert.equal(sheet.wardrobe.selection.bottom, "denim-mini");
  assert.ok(sheet.anatomyChecklist.some(item => item.includes("clothing seams")));
  assert.equal(sheet.productionNote.includes("wearable meshes"), true);
});

test("wardrobe library is serializable for the client editor", () => {
  const library = buildWardrobeLibrary();
  assert.ok(library.hair.some(item => item.id === "ponytail-blonde"));
  assert.ok(library.bottoms.some(item => item.id === "denim-mini"));
});
