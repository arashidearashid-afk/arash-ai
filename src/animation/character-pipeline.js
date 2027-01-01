// ARASH character assembly contract.
// Connects character requests to the validated open-source asset pipeline.
// This module plans and validates assembly; it does not synthesize new geometry.
import { normalizeCharacter, buildCharacterSheetSpec } from "./character.js";

const COMPONENTS = Object.freeze([
  "head", "eyes", "eyelids", "eyelashes", "eyebrows", "nose", "ears",
  "lips", "mouth", "teeth", "tongue", "hair", "neck", "torso",
  "upper-clothing", "trousers", "skirt", "hands", "fingers", "legs",
  "feet", "shoes", "skeleton", "skin-weights"
]);

const STYLES = new Set(["3d", "realistic", "cartoon", "anime", "2d"]);

export function createCharacterBuildPlan(input = {}) {
  const style = String(input.style || "3d").toLowerCase();
  if (!STYLES.has(style)) throw new TypeError("سبک شخصیت معتبر نیست.");
  const character = normalizeCharacter(input.character || input);
  const sheet = buildCharacterSheetSpec(character, style);
  const requested = Array.isArray(input.components) ? input.components : COMPONENTS;
  const selected = [...new Set(requested.map(value => String(value)))];
  const unknown = selected.filter(value => !COMPONENTS.includes(value));
  if (unknown.length) throw new TypeError("اجزای ناشناخته شخصیت: " + unknown.join(", "));
  return {
    engine: "ARASH CHARACTER ASSEMBLY",
    version: "0.1.0",
    status: "validated-build-plan",
    execution: { started: false, geometryGenerated: false, neuralGeneration: false },
    character,
    style,
    components: selected,
    characterSheet: sheet,
    source: {
      generator: "Ara 3D Gen",
      generatorCommit: "3d78dcad462feeeb64db7fe667a7c34105a10a45",
      codeLicense: "MIT",
      anatomyAssetsLicense: "CC0-1.0",
      outputFormat: "GLB",
      reusableAssetFolder: "models/character/foundation/"
    },
    requiredValidation: [
      "all-requested-meshes-present",
      "five-fingers-per-hand",
      "skinned-mesh-has-joints",
      "face-eyes-and-jaw-rig-when-present",
      "clothing-and-shoe-fit",
      "animation-channels-survive-export"
    ],
    limitations: [
      "asset-pipeline-not-a-trained-text-to-3d-model",
      "facial-microgeometry-and-expression-rig-require-separate-validation",
      "hair-and-cloth-physics-not-guaranteed",
      "anime-and-cartoon-styles-need-dedicated-style-generation"
    ]
  };
}

export function getCharacterAssemblyCapabilities() {
  return {
    sourcePipeline: "available-on-training-branch",
    generatedAsset: "awaiting-permanent-persistence-workflow",
    neuralAssembly: false,
    photoTo3D: false,
    textTo3D: false,
    supportedExport: ["GLB"],
    componentChecklist: [...COMPONENTS]
  };
}
