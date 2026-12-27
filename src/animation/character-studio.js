// ARASH 3D CHARACTER STUDIO — provider-neutral character pipeline contract.
// This module plans and validates assets; it does not generate meshes or claim a rig exists.
const SOURCE_MODES = new Set(["text", "image"]);
const STYLES = new Set(["3d", "cartoon", "anime", "realistic"]);
const ACTIONS = new Set(["idle", "walk", "run", "sit", "stand", "dance", "talk", "laugh"]);
const OUTPUTS = new Set(["glb"]);
const clean = (value, fallback, max = 500) => String(value ?? fallback).trim().slice(0, max);

export function createCharacterStudioPlan(input = {}) {
  const sourceMode = clean(input.sourceMode, "text", 10).toLowerCase();
  const style = clean(input.style, "3d", 20).toLowerCase();
  const prompt = clean(input.prompt, "", 2000);
  const imageAssetId = clean(input.imageAssetId, "", 160);
  const name = clean(input.name, "شخصیت جدید", 80);
  const output = clean(input.output, "glb", 10).toLowerCase();
  const requestedActions = Array.isArray(input.actions) ? [...new Set(input.actions.map(x => clean(x, "", 20).toLowerCase()))] : ["idle", "walk", "run", "dance", "talk"];
  if (!SOURCE_MODES.has(sourceMode)) throw new TypeError("روش ساخت شخصیت باید text یا image باشد.");
  if (!STYLES.has(style)) throw new TypeError("سبک شخصیت معتبر نیست.");
  if (!OUTPUTS.has(output)) throw new TypeError("قالب خروجی معتبر نیست.");
  if (sourceMode === "text" && !prompt) throw new TypeError("برای ساخت از متن، توضیح شخصیت لازم است.");
  if (sourceMode === "image" && !imageAssetId) throw new TypeError("برای تبدیل عکس، شناسه فایل عکس لازم است.");
  if (prompt.length > 2000) throw new RangeError("توضیح شخصیت بیش از حد طولانی است.");
  if (!requestedActions.length || requestedActions.some(action => !ACTIONS.has(action))) {
    throw new TypeError("یکی از حرکت‌های درخواستی معتبر نیست.");
  }

  const stages = [
    { id: "reference-analysis", label: "تحلیل متن یا عکس", requires: sourceMode === "image" ? ["image-asset"] : ["text-prompt"] },
    { id: "character-mesh", label: "ساخت مش سه‌بعدی بدن و صورت", requires: ["3d-generation-provider"] },
    { id: "hair-clothing-shoes", label: "ساخت مو، لباس و کفش جداگانه", requires: ["3d-generation-provider", "asset-fitting"] },
    { id: "skeleton", label: "ساخت اسکلت انسانی", requires: ["blender"] },
    { id: "rigging", label: "اتصال مش به استخوان‌ها و وزن‌دهی", requires: ["blender", "skin-weights"] },
    { id: "motion-library", label: "آماده‌سازی حرکت‌های قابل استفاده مجدد", requires: ["animation-actions"] },
    { id: "quality-check", label: "آزمون آناتومی، وزن‌ها و حرکت", requires: ["automated-rig-validation"] },
    { id: "export", label: "خروجی مدل قابل استفاده در ARASH AI", requires: ["glb-export"] }
  ];
  return {
    id: "arash_character_" + crypto.randomUUID(),
    engine: "ARASH 3D CHARACTER STUDIO",
    version: "0.1.0-foundation",
    status: "specification-ready",
    source: { mode: sourceMode, prompt: sourceMode === "text" ? prompt : null, imageAssetId: sourceMode === "image" ? imageAssetId : null },
    character: {
      id: clean(input.characterId, "character-" + crypto.randomUUID().slice(0, 8), 80).replace(/[^a-zA-Z0-9_-]/g, "-"),
      name, style, identityLock: true,
      preserve: ["face", "hair", "eye-color", "body-proportions", "outfit", "materials"]
    },
    requestedActions,
    output: { format: output, reusable: true },
    pipeline: stages.map(stage => ({ ...stage, status: "blocked-provider-not-connected" })),
    execution: {
      ready: false,
      meshGenerated: false,
      rigGenerated: false,
      weightsValidated: false,
      animationGenerated: false,
      blockers: ["اتصال مدل تولید مش سه‌بعدی هنوز پیکربندی نشده است.", "اجرای Blender و ریگ/وزن‌دهی باید در محیط رندر واقعی انجام و آزمایش شود."],
      note: "این خروجی قرارداد و برنامه ساخت است؛ هنوز فایل سه‌بعدی یا انیمیشن تولید نشده است."
    }
  };
}
