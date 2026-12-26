// ARASH CHARACTER BIBLE — reusable identity and continuity contract.
import { DEFAULT_WARDROBE, resolveWardrobe } from "./wardrobe.js";
// This creates structured character specifications; it does not synthesize artwork or 3D meshes.
const STYLES = new Set(["3d", "2d", "anime", "realistic", "cartoon"]);
const MOTIONS = new Set(["idle", "walk", "run", "talk", "dance", "custom"]);
const EXPRESSIONS = new Set(["neutral", "happy", "sad", "angry", "surprised", "focused"]);

function clean(value, fallback, max = 120) {
  return String(value ?? fallback).trim().slice(0, max);
}

export function normalizeCharacter(input = {}) {
  const character = {
    id: clean(input.id, "character-main", 80).replace(/[^a-zA-Z0-9_-]/g, "-"),
    name: clean(input.name, "شخصیت اصلی", 80),
    ageGroup: clean(input.ageGroup, "adult", 20),
    presentation: clean(input.presentation, "female", 20),
    hair: clean(input.hair, "قهوه‌ای موج‌دار تا روی شانه", 160),
    eyes: clean(input.eyes, "قهوه‌ای درشت", 100),
    outfit: clean(input.outfit, "لباس انتخاب‌شده از کتابخانه پوشش ARASH AI", 200),
    wardrobe: resolveWardrobe({ ...DEFAULT_WARDROBE, ...(input.wardrobe || {}) }),
    palette: clean(input.palette, "زرد، آبی جین، قهوه‌ای", 100),
    signatureFeatures: clean(input.signatureFeatures, "لبخند دوستانه و گوشواره کوچک", 200),
    proportions: clean(input.proportions, "stylized natural proportions; full body, consistent anatomy", 160)
  };
  if (!["child", "teen", "adult", "fantasy"].includes(character.ageGroup)) {
    throw new TypeError("گروه سنی شخصیت معتبر نیست.");
  }
  if (!["female", "male", "neutral", "creature"].includes(character.presentation)) {
    throw new TypeError("نوع طراحی شخصیت معتبر نیست.");
  }
  return character;
}

export function buildCharacterSheetSpec(input = {}, style = "3d") {
  if (!STYLES.has(style)) throw new TypeError("سبک طراحی شخصیت معتبر نیست.");
  const character = normalizeCharacter(input);
  return {
    character,
    style,
    views: ["front", "three-quarter", "side", "back"],
    poses: ["neutral-standing", "walk-contact", "run-contact", "sit", "arms-raised"],
    expressions: [...EXPRESSIONS],
    anatomyChecklist: [
      "complete head and neck",
      "torso and pelvis with natural proportions",
      "two complete arms, wrists, palms and five separated fingers per hand",
      "two complete legs, knees, ankles and feet",
      "visible clothing seams and material definition",
      "consistent face, hair silhouette and costume in every view",
      "wardrobe items use separate rig attachment anchors; never fuse shoes, skirt or hair into primitive body geometry"
    ],
    continuityLock: {
      identityId: character.id,
      preserve: ["face-shape", "eye-color", "hair-shape", "hair-color", "body-proportions", "outfit", "palette", "signature-features"],
      allowChanges: ["pose", "expression", "camera-angle", "lighting", "background"],
      forbidUnrequestedChanges: true
    },
    wardrobe: character.wardrobe,
    productionNote: "Character identity and wardrobe are specified. Actual wearable meshes, skinning and attachment still require a connected 3D asset builder and rigged mesh files."
  };
}

export function buildSceneContinuity(input = {}, scenes = []) {
  const character = normalizeCharacter(input);
  return scenes.map((scene, index) => ({
    ...scene,
    characterId: character.id,
    characterContinuityPrompt: [
      "Use the exact same recurring character in this scene.",
      "Identity lock: " + JSON.stringify(character),
      "Do not redesign the face, hair, body proportions, outfit or palette.",
      "Only change the pose, expression and camera framing required by this scene."
    ].join(" "),
    sceneIndex: index + 1
  }));
}
