// ARASH shared character pipeline profiles.
// Shared identity/specification flow with style-specific rendering instructions.
export const CHARACTER_STYLE_PROFILES = Object.freeze({
  "cartoon-2d-classic": Object.freeze({
    kind: "animated-2d", renderer: "svg-frames-ffmpeg",
    visual: "classic hand-drawn 2D cel look, bold ink outlines, flat colors, squash-and-stretch",
    motion: ["idle", "walk", "run", "jump", "talk", "dance"],
    output: ["png", "mp4"]
  }),
  "animation-2d": Object.freeze({
    kind: "animated-2d", renderer: "layered-2d-ffmpeg",
    visual: "original modern 2D animation, layered character parts, clean shapes and readable silhouettes",
    motion: ["idle", "walk", "run", "jump", "talk", "dance", "climb"],
    output: ["png", "mp4"]
  }),
  "cartoon-3d": Object.freeze({
    kind: "animated-3d", renderer: "blender-cli",
    visual: "original stylized 3D cartoon character, complete body and clothing, expressive proportions, rigged for full-body animation",
    motion: ["idle", "walk", "run", "jump", "talk", "dance", "climb", "swim", "fight"],
    output: ["png", "mp4"]
  }),
  "animation-3d": Object.freeze({
    kind: "animated-3d", renderer: "blender-cli",
    visual: "original 3D animated character with complete modeled body, articulated rig, skinning and consistent materials",
    motion: ["idle", "walk", "run", "jump", "talk", "dance", "climb", "swim", "fight"],
    output: ["png", "mp4"]
  }),
  anime: Object.freeze({
    kind: "animated-2d", renderer: "anime-cel-2d",
    visual: "original anime design, expressive eyes, stylized hair, cel shading",
    motion: ["idle", "walk", "run", "jump", "talk", "fight"],
    output: ["png", "mp4"]
  }),
  photo: Object.freeze({
    kind: "still-image", renderer: "image-provider",
    visual: "photorealistic lighting, natural texture and anatomy",
    motion: [],
    output: ["png", "jpg"]
  })
});

export function getCharacterStyleProfile(style) {
  const key = String(style ?? "").trim().toLowerCase();
  const profile = CHARACTER_STYLE_PROFILES[key];
  if (!profile) throw new TypeError("سبک شخصیت پشتیبانی نمی‌شود.");
  return { style: key, ...profile, pipeline: "shared-character-core" };
}

export function createCharacterPipelinePlan(input = {}) {
  const profile = getCharacterStyleProfile(input.style ?? "cartoon-2d-classic");
  const prompt = String(input.prompt ?? "").trim();
  if (!prompt) throw new TypeError("توضیح شخصیت یا صحنه را وارد کن.");
  if (prompt.length > 2000) throw new RangeError("توضیح حداکثر ۲۰۰۰ نویسه باشد.");
  const output = String(input.output ?? (profile.kind === "still-image" ? "png" : "mp4")).toLowerCase();
  if (!profile.output.includes(output)) throw new TypeError("قالب خروجی با سبک انتخاب‌شده سازگار نیست.");
  const motion = String(input.motion ?? (profile.motion[0] ?? "still")).toLowerCase();
  if (profile.kind === "still-image" && motion !== "still") throw new TypeError("سبک عکس ثابت است و حرکت ندارد.");
  if (profile.kind !== "still-image" && !profile.motion.includes(motion)) throw new TypeError("این حرکت برای سبک انتخاب‌شده تعریف نشده است.");
  return {
    engine: "ARASH SHARED CHARACTER PIPELINE",
    version: "0.1.0",
    status: "render-plan-ready",
    profile,
    input: { prompt, output, motion },
    render: {
      submitted: false,
      provider: profile.renderer,
      status: "renderer-adapter-required",
      artifactUrl: null
    },
    limitations: ["این برنامه‌ریز سبک و مشخصات رندر را انتخاب می‌کند؛ تا اجرای renderer واقعی فایل تصویر یا ویدئو تحویل نمی‌دهد.", "پروفایل‌های سه‌بعدی به Blender و منابع پردازشی نیاز دارند؛ این پروفایل به‌تنهایی مدل‌سازی خودکار جزئیات نامحدود از متن را تضمین نمی‌کند.", "رندر ویدئوی مدل‌های مولد سنگین به GPU و منابع محاسباتی نیاز دارد."]
  };
}
