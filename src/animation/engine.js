// ARASH ANIMATION ENGINE — validated prompt, scene and Blender render manifest.
// Planning is local and deterministic. A manifest is not a rendered media file.
import { buildSceneSpec } from "./scene-builder.js";
const ALLOWED_RATIOS = new Set(["16:9", "9:16", "1:1", "4:3"]);
const ALLOWED_STYLES = new Set(["3d", "2d", "anime", "realistic", "cartoon", "cartoon-2d-classic", "animation-2d", "cartoon-3d", "animation-3d"]);
const ALLOWED_MOTIONS = new Set(["idle", "walk", "run", "jump", "climb", "talk", "dance", "swim", "fight", "custom"]);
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
  const sceneSpec = buildSceneSpec({ prompt, style, aspectRatio, quality });
  let width = profile.width;
  let height = profile.height;
  if (aspectRatio === "9:16") [width, height] = [height, width];
  if (aspectRatio === "1:1") width = height = Math.min(width, height);
  if (aspectRatio === "4:3") {
    const longEdge = Math.max(width, height);
    // Keep integer dimensions on an exact 4:3 pixel grid.
    width = Math.floor(longEdge / 4) * 4;
    height = width * 3 / 4;
  }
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
    environment: sceneSpec.scene.environment,
    weather: sceneSpec.scene.weather,
    subject: sceneSpec.scene.subject,
    prompt
  }));

  return {
    id: "arasha_" + crypto.randomUUID(),
    engine: "ARASH ANIMATION ENGINE",
    version: "0.1.0",
    status: "planned",
    createdAt: new Date().toISOString(),
    input: { prompt, durationSeconds, aspectRatio, style, motion, quality },
    output: { width, height, fps, totalFrames, format: "mp4", codec: "h264" },
    scenes,
    sceneSpec,
    render: {
      enabled: false,
      provider: "blender-cli",
      status: "worker-required",
      manifest: {
        script: "tools/blender/render_prompt_animation.py",
        action: motion === "custom" ? sceneSpec.scene.action : motion,
        environment: sceneSpec.scene.environment,
        weather: sceneSpec.scene.weather,
        subject: sceneSpec.scene.subject,
        durationSeconds,
        aspectRatio,
        quality,
        fps
      },
      profile: quality,
      tier: profile.tier,
      relativeLoad: profile.relativeLoad,
      executionReady: false,
      note: "پرامپت به مشخصات صحنه و manifest قابل اجرای Blender تبدیل شد؛ برای ساخت MP4 باید worker رندر به API متصل شود. این مرحله به‌تنهایی فایل نهایی تولید نمی‌کند. اجرای 4K روی زیرساخت رایگان تضمین‌شده نیست."
    }
  };
}
