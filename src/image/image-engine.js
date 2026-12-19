// ARASH IMAGE — provider-neutral text-to-image and image-edit request builder.
// No external model is called here. A configured inference endpoint is required for real files.
const MODES = new Set(["text-to-image", "image-to-image", "inpaint", "outpaint", "mirror"]);
const RATIOS = new Set(["1:1", "3:2", "2:3", "16:9", "9:16", "4:3"]);
const QUALITIES = new Set(["draft", "standard", "high"]);
const clean = (v, label, max) => {
  const s = String(v ?? "").trim();
  if (!s || s.length > max) throw new TypeError(label + " خالی یا بیش از حد طولانی است.");
  return s;
};

export function createImageJob(input = {}) {
  const mode = String(input.mode || "text-to-image").toLowerCase();
  if (!MODES.has(mode)) throw new TypeError("حالت ساخت یا ویرایش تصویر معتبر نیست.");
  const prompt = clean(input.prompt, "توضیح تصویر", 4000);
  const negativePrompt = String(input.negativePrompt || "").trim().slice(0, 2000);
  const aspectRatio = String(input.aspectRatio || "1:1");
  const quality = String(input.quality || "standard");
  if (!RATIOS.has(aspectRatio)) throw new TypeError("نسبت تصویر معتبر نیست.");
  if (!QUALITIES.has(quality)) throw new TypeError("کیفیت تصویر معتبر نیست.");
  const sourceImage = input.sourceImage ? String(input.sourceImage).trim() : null;
  const mirrorDirection = String(input.mirrorDirection || "horizontal").toLowerCase();
  if (mode === "mirror" && !new Set(["horizontal", "vertical"]).has(mirrorDirection)) throw new TypeError("جهت آینه‌ای معتبر نیست.");
  if (mode !== "text-to-image" && !sourceImage) throw new TypeError("برای ویرایش تصویر، تصویر ورودی لازم است.");
  if (sourceImage && sourceImage.length > 200000) throw new RangeError("شناسه یا نشانی تصویر ورودی بیش از حد طولانی است.");
  const strength = Number(input.strength ?? 0.65);
  if (!Number.isFinite(strength) || strength < 0 || strength > 1) throw new RangeError("قدرت ویرایش باید بین صفر و یک باشد.");
  return {
    engine: "ARASH IMAGE",
    version: "0.1.0",
    status: "validated-awaiting-provider",
    mode, prompt, negativePrompt, aspectRatio, quality,
    sourceImage,
    ...(mode === "mirror" ? { transform: { operation: "flip", direction: mirrorDirection, deterministic: true } } : {}),
    edit: {
      strength: mode === "text-to-image" ? null : strength,
      preserveComposition: input.preserveComposition !== false,
      preserveIdentity: input.preserveIdentity !== false,
      mask: input.mask ? String(input.mask).slice(0, 200000) : null
    },
    provider: {
      preferred: mode === "mirror" ? "server-side-image-transform" : "self-hosted-comfyui",
      alternatives: ["local-diffusers"],
      endpointConfigured: false,
      modelConfigured: false
    },
    execution: { submitted: false, jobId: null, artifactUrl: null, status: "not-connected" },
    limitations: [
      mode === "mirror"
        ? "حالت آینه‌ای به یک پردازشگر تصویر سمت سرور نیاز دارد؛ این ماژول فقط دستور flip را آماده می‌کند."
        : "این مرحله فقط درخواست معتبر و قابل ارسال می‌سازد؛ هنوز مدل تولید تصویر اجرا نشده است.",
      "برای تولید واقعی باید یک سرور دارای GPU و مدل متن‌باز یا endpoint سازگار متصل شود؛ GitHub Actions محل اجرای دائمی مدل تصویر نیست.",
      "رایگان بودن کد و مدل به معنی رایگان بودن برق، GPU یا میزبانی نیست."
    ]
  };
}
