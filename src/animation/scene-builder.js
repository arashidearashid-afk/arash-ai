// ARASH WORLD — prompt-to-scene specification builder.
// Converts a natural-language brief into a deterministic, editable scene recipe.
// Rendering is performed by the optional Blender worker script, not by this module.
const includes = (text, words) => words.some(word => text.includes(word));

export function buildSceneSpec(input = {}) {
  const prompt = String(input.prompt || "").trim();
  if (!prompt) throw new TypeError("توضیح صحنه را وارد کن.");
  if (prompt.length > 2000) throw new RangeError("توضیح صحنه حداکثر ۲۰۰۰ نویسه باشد.");

  const text = prompt.toLowerCase();
  const style = ["3d", "2d", "cartoon", "cartoon-2d-classic", "animation-2d", "cartoon-3d", "animation-3d", "anime", "realistic"].includes(input.style) ? input.style : "3d";
  const ratio = ["16:9", "9:16", "1:1", "4:3"].includes(input.aspectRatio) ? input.aspectRatio : "16:9";
  const quality = ["480p", "hd", "fhd"].includes(input.quality) ? input.quality : "hd";

  const environment = includes(text, ["دریا", "ساحل", "اقیانوس", "sea", "ocean", "beach"])
    ? "coast"
    : includes(text, ["جنگل", "درخت", "forest", " trees"])
      ? "forest"
      : includes(text, ["شهر", "خیابان", "ساختمان", "city", "street"])
        ? "city"
        : includes(text, ["کوه", "صخره", "mountain", "cliff", "rock"])
          ? "mountain"
          : "open_land";

  const weather = includes(text, ["برف", "برفی", "snow"])
    ? "snow"
    : includes(text, ["باران", "بارانی", "rain"])
      ? "rain"
      : includes(text, ["طوفان", "storm"])
        ? "storm"
        : includes(text, ["مه", "fog"])
          ? "fog"
          : "clear";

  const action = includes(text, ["کوهنورد", "کوه نورد", "بالا می‌رود", "صعود", "climb"])
    ? "climb"
    : includes(text, ["می‌دود", "دویدن", "run"])
      ? "run"
      : includes(text, ["راه می‌رود", "قدم می‌زند", "walk"])
        ? "walk"
        : includes(text, ["می‌رقصد", "رقص", "dance"])
          ? "dance"
          : includes(text, ["حرف می‌زند", "صحبت", "talk"])
            ? "talk"
            : "idle";

  const subject = includes(text, ["دختر", "زن", "girl", "woman"])
    ? "female"
    : includes(text, ["پسر", "مرد", "boy", "man"])
      ? "male"
      : includes(text, ["کودک", "بچه", "child", "kid"])
        ? "child"
        : includes(text, ["اسب", "horse"])
          ? "horse"
          : includes(text, ["سگ", "dog"])
            ? "dog"
            : "generic";

  const assets = {
    terrain: environment !== "city",
    mountains: environment === "mountain",
    trees: environment === "forest",
    water: environment === "coast",
    rocks: environment === "mountain",
    buildings: environment === "city",
    character: subject,
    weather
  };

  const dimensions = quality === "fhd" ? [1920, 1080] : quality === "480p" ? [854, 480] : [1280, 720];
  let [width, height] = dimensions;
  if (ratio === "9:16") [width, height] = [height, width];
  if (ratio === "1:1") width = height = Math.min(width, height);
  if (ratio === "4:3") { const longEdge = Math.max(width, height); width = longEdge; height = Math.round(longEdge * 3 / 4); }

  return {
    engine: "ARASH WORLD",
    version: "0.1.0",
    status: "scene-spec-ready",
    input: { prompt, style, aspectRatio: ratio, quality },
    scene: { environment, weather, action, subject, assets },
    renderTarget: { width, height, format: "PNG", renderer: "BLENDER_EEVEE_NEXT" },
    limitations: [
      "این خروجی مشخصات صحنه قابل ویرایش است، نه تصویر یا فیلم نهایی.",
      "برای رندر واقعی باید اسکریپت Blender روی رایانه یا سرور دارای Blender اجرا شود.",
      "تشخیص متن در این نسخه قاعده‌محور است و هنوز مدل زبانیِ برنامه‌ریز صحنه نیست."
    ]
  };
}
