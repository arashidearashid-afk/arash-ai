// ARASH VISUAL BRAIN — safe, explicitly gated vision intake.
// This module validates image requests and reports readiness. It never calls a model.
export const ARASH_VISION_MODEL = "@cf/meta/llama-3.2-11b-vision-instruct";
export const MAX_VISION_IMAGE_BYTES = 4 * 1024 * 1024;
const ALLOWED_IMAGE_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);

export function getVisionStatus(env = {}) {
  const hasBinding = Boolean(env.AI);
  const licenseAccepted = env.VISION_LICENSE_ACCEPTED === "true";
  const explicitlyEnabled = env.VISION_ENABLED === "true";
  let status = "awaiting-model-configuration";
  if (!hasBinding) status = "ai-binding-unavailable";
  else if (!licenseAccepted) status = "awaiting-license-acceptance";
  else if (!explicitlyEnabled) status = "disabled-by-default";
  else status = "ready-for-explicit-request";

  return {
    engine: "ARASH VISUAL BRAIN",
    model: ARASH_VISION_MODEL,
    status,
    configured: hasBinding && licenseAccepted && explicitlyEnabled,
    licenseAccepted,
    explicitlyEnabled,
    automaticAnalysis: false,
    modelInvocation: false,
    maxImageBytes: MAX_VISION_IMAGE_BYTES,
    supportedImageTypes: [...ALLOWED_IMAGE_TYPES],
    note: "این وضعیت‌سنجی هیچ تصویری ارسال نمی‌کند و هیچ Neurons مصرف نمی‌کند. فعال‌سازی مدل نیازمند پذیرش مجوز Meta و تنظیم صریح مدیر است."
  };
}

export function validateVisionImage({ image, mimeType, question = "" } = {}) {
  if (typeof image !== "string" || !image.trim()) {
    throw new TypeError("تصویر برای تحلیل ارسال نشده است.");
  }

  let payload = image.trim();
  let detectedType = String(mimeType || "").toLowerCase();
  const dataUrl = payload.match(/^data:(image\/(?:jpeg|png|webp));base64,([\s\S]+)$/i);
  if (dataUrl) {
    detectedType = dataUrl[1].toLowerCase();
    payload = dataUrl[2];
  }

  if (!ALLOWED_IMAGE_TYPES.has(detectedType)) {
    throw new TypeError("فقط تصویرهای JPG، PNG یا WebP پشتیبانی می‌شوند.");
  }
  if (!/^[A-Za-z0-9+/]+={0,2}$/.test(payload) || payload.length % 4 !== 0) {
    throw new TypeError("ساختار تصویر Base64 معتبر نیست.");
  }

  const estimatedBytes = Math.floor(payload.length * 3 / 4) -
    (payload.endsWith("==") ? 2 : payload.endsWith("=") ? 1 : 0);
  if (estimatedBytes < 1) throw new TypeError("فایل تصویر خالی است.");
  if (estimatedBytes > MAX_VISION_IMAGE_BYTES) {
    throw new RangeError("حجم تصویر باید حداکثر ۴ مگابایت باشد.");
  }

  const safeQuestion = String(question || "").trim();
  if (safeQuestion.length > 500) throw new RangeError("پرسش درباره تصویر حداکثر ۵۰۰ نویسه باشد.");

  return {
    mimeType: detectedType,
    imageBase64: payload,
    imageBytes: estimatedBytes,
    question: safeQuestion,
    task: "visual-understanding",
    model: ARASH_VISION_MODEL
  };
}
