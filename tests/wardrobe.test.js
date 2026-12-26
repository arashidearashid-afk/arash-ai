import test from "node:test";
import assert from "node:assert/strict";
import { DEFAULT_WARDROBE, WARDROBE_CATALOG, resolveWardrobe, buildWardrobeLibrary } from "../src/animation/wardrobe.js";
import { normalizeCharacter, buildCharacterSheetSpec } from "../src/animation/character.js";

test("shared catalog includes hair, tops, bottoms and shoes for multiple body profiles", () => {
  assert.ok(WARDROBE_CATALOG.hair.length >= 7);
  assert.ok(WARDROBE_CATALOG.tops.length >= 6);
  assert.ok(WARDROBE_CATALOG.bottoms.length >= 7);
  assert.ok(WARDROBE_CATALOG.shoes.length >= 5);
  assert.ok(WARDROBE_CATALOG.tops.some(entry => entry.supportedProfiles.includes("male")));
  assert.ok(WARDROBE_CATALOG.bottoms.some(entry => entry.id === "denim-jeans"));
  assert.ok(WARDROBE_CATALOG.bottoms.some(entry => entry.id === "denim-shorts"));
  assert.ok(WARDROBE_CATALOG.shoes.some(entry => entry.id === "mens-boots"));
});

test("first character keeps the requested ponytail, denim skirt and white-pink sneakers", () => {
  const wardrobe = resolveWardrobe(DEFAULT_WARDROBE);
  assert.equal(wardrobe.selection.hair, "ponytail-blonde");
  assert.equal(wardrobe.selection.bottom, "denim-mini");
  assert.equal(wardrobe.selection.shoes, "sneakers-white-pink");
  assert.match(wardrobe.visualPrompt, /high blonde ponytail/);
  assert.match(wardrobe.visualPrompt, /denim A-line skirt/);
  assert.match(wardrobe.visualPrompt, /white and soft-pink/);
});

test("male profile can resolve male-compatible clothing and footwear", () => {
  const wardrobe = resolveWardrobe({
    hair: "short-textured",
    top: "shirt-male",
    bottom: "denim-jeans",
    shoes: "mens-boots"
  }, { bodyProfile: "male" });
  assert.equal(wardrobe.bodyProfile, "male");
  assert.equal(wardrobe.selection.top, "shirt-male");
  assert.equal(wardrobe.selection.bottom, "denim-jeans");
  assert.equal(wardrobe.selection.shoes, "mens-boots");
  assert.equal(wardrobe.requiresProfileFit, true);
});

test("profile mismatch is rejected rather than attaching an unfit asset", () => {
  assert.throws(() => resolveWardrobe({ bottom: "denim-mini" }, { bodyProfile: "male" }), /فیت نشده/);
  assert.throws(() => resolveWardrobe({}, { bodyProfile: "unknown" }), /فرم بدن معتبر/);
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
  assert.ok(sheet.anatomyChecklist.some(entry => entry.includes("clothing seams")));
  assert.equal(sheet.productionNote.includes("wearable meshes"), true);
});

test("shared wardrobe library stays serializable and keeps legacy group access", () => {
  const library = buildWardrobeLibrary();
  assert.ok(library.hair.some(entry => entry.id === "ponytail-blonde"));
  assert.ok(library.bottoms.some(entry => entry.id === "denim-mini"));
  assert.ok(library.bodyProfiles.some(profile => profile.id === "male"));
  assert.ok(library.slots.shoes.some(entry => entry.id === "mens-boots"));
  assert.ok(library.assetContract.required.includes("pose-deformation-tests"));
});
