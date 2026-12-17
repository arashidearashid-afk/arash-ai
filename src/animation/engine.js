// ARASH ANIMATION ENGINE — deterministic project planner.
// This module prepares validated animation jobs; it does not claim to render media.
const ALLOWED_RATIOS = new Set(["16:9", "9:16", "1:1"]);
const ALLOWED_STYLES = new Set(["3d", "2d", "anime", "realistic", "cartoon"]);
const ALLOWED_MOTIONS = new Set(["idle", "walk", "run", "talk", "dance", "custom"]);

export function createAnimationPlan(input = {}) {
  const prompt = String(input.prompt || "").trim();
  const durationSeconds = Number(input.durationSeconds ?? 10);
  const aspectRatio = String(input.aspectRatio || "9:16");
  const style = String(input.style || "3d");
  const motion = String(input.motion || "idle");

  if (!prompt) throw new TypeError("توضیح انیمیشن را وارد کن.");
  if (prompt.length > 2000) throw new RangeError("توضیح انیمیشن حداکثر ۲۰۰۰ نویسه باشد.");
  if (!Number.isInteger(durationSeconds) || durationSeconds < 2 || durationSeconds > 60) {
    throw new RangeError("مدت انیمیشن باید بین ۲ تا ۶۰ ثانیه باشد.");
  }
  if (!ALLOWED_RATIOS.has(aspectRatio)) throw new TypeError("نسبت تصویر معتبر نیست.");
  if (!ALLOWED_STYLES.has(style)) throw new TypeError("سبک انیمیشن معتبر نیست.");
  if (!ALLOWED_MOTIONS.has(motion)) throw new TypeError("نوع حرکت معتبر نیست.");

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

  return {
    id: "arasha_" + crypto.randomUUID(),
    engine: "ARASH ANIMATION ENGINE",
    version: "0.1.0",
    status: "planned",
    createdAt: new Date().toISOString(),
    input: { prompt, durationSeconds, aspectRatio, style, motion },
    scenes,
    render: {
      enabled: false,
      provider: null,
      status: "not-connected",
      note: "طرح انیمیشن آماده است؛ رندر واقعی پس از اتصال موتور رندر فعال می‌شود."
    }
  };
}
