// ARASH ANIMATION ENGINE — deterministic project planner.
// This module prepares validated animation jobs; it does not claim to render media.
import { buildCharacterSheetSpec, buildSceneContinuity } from "./character.js";
import { createCharacterBuildPlan } from "./character-pipeline.js";
const ALLOWED_RATIOS = new Set(["16:9", "9:16", "1:1"]);
const ALLOWED_STYLES = new Set(["3d", "2d", "anime", "realistic", "cartoon"]);
const ALLOWED_MOTIONS = new Set(["idle", "walk", "run", "talk", "dance", "custom"]);
const QUALITY_PROFILES = {
  "480p": { width: 854, height: 480, tier: "اقتصادی", relativeLoad: 1 },
  "hd": { width: 1280, height: 720, tier: "استاندارد", relativeLoad: 2 },
  "fhd": { width: 1920, height: 1080, tier: "سنگین", relativeLoad: 4 },
  "4k": { width: 3840, height: 2160, tier: "بسیار سنگین", relativeLoad: 12 }
};

export function createAnimationPlan(input = {}) {
  const prompt = String(input.prompt || "").trim();
  const durationSeconds = Number(input.durationSeconds ?? 10);
  const aspectRatio = String(input.aspectRatio || "9:16");
  const style = String(input.style || "3d");
  const motion = String(input.motion || "idle");
  const quality = String(input.quality || "480p").toLowerCase();
  const characterInput = input.character && typeof input.character === "object" ? input.character : {};

  if (!prompt) throw new TypeError("توضیح انیمیشن را وارد کن.");
  if (prompt.length > 2000) throw new RangeError("توضیح انیمیشن حداکثر ۲۰۰۰ نویسه باشد.");
  if (!Number.isInteger(durationSeconds) || durationSeconds < 2 || durationSeconds > 60) {
    throw new RangeError("مدت انیمیشن باید بین ۲ تا ۶۰ ثانیه باشد.");
  }
  if (!ALLOWED_RATIOS.has(aspectRatio)) throw new TypeError("نسبت تصویر معتبر نیست.");
  if (!ALLOWED_STYLES.has(style)) throw new TypeError("سبک انیمیشن معتبر نیست.");
  if (!ALLOWED_MOTIONS.has(motion)) throw new TypeError("نوع حرکت معتبر نیست.");
  if (!Object.hasOwn(QUALITY_PROFILES, quality)) throw new TypeError("کیفیت انتخاب‌شده معتبر نیست.");

  const profile = QUALITY_PROFILES[quality];
  let width = profile.width;
  let height = profile.height;
  if (aspectRatio === "9:16") [width, height] = [height, width];
  if (aspectRatio === "1:1") width = height = Math.min(width, height);
  const fps = 24;
  const totalFrames = durationSeconds * fps;
  const sceneCount = Math.max(1, Math.min(6, Math.ceil(durationSeconds / 10)));
  const base = Math.floor(durationSeconds / sceneCount);
  const remainder = durationSeconds % sceneCount;
  const scenes = Array.from({ length: sceneCount }, (_, index) => ({
    index: index + 1,
    durationSeconds: base + (index < remainder ? 1 : 0),
    characterAction: motion,
    camera: index === 0 ? "establishing" : index === sceneCount - 1 ? "closing" : "continuous",
    prompt
  }));

  const characterSheet = buildCharacterSheetSpec(characterInput, style);
  const characterBuild = createCharacterBuildPlan({ style, character: characterInput });
  const continuousScenes = buildSceneContinuity(characterSheet.character, scenes);

  return {
    id: "arasha_" + crypto.randomUUID(),
    engine: "ARASH ANIMATION ENGINE",
    version: "0.1.0",
    status: "planned",
    createdAt: new Date().toISOString(),
    input: { prompt, durationSeconds, aspectRatio, style, motion, quality },
    output: { width, height, fps, totalFrames, format: "mp4", codec: "h264" },
    character: characterSheet,
    characterBuild,
    scenes: continuousScenes,
    render: {
      enabled: false,
      provider: null,
      status: "not-connected",
      characterGeneration: "specification-only",
      profile: quality,
      tier: profile.tier,
      relativeLoad: profile.relativeLoad,
      executionReady: false,
      note: "تنظیمات خروجی محاسبه شد؛ این نسخه هنوز رندر سفارشی بر اساس درخواست را اجرا نمی‌کند. اجرای 4K روی سرور رایگان تضمین‌شده نیست."
    }
  };
}
