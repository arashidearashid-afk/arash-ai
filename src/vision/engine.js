// ARASH VISUAL BRAIN — structured, explicitly gated visual understanding.
// Model: Cloudflare Clef 2 (Apache-2.0). This is classification, not segmentation or 3D reconstruction.
export const ARASH_VISION_MODEL = "@cf/cloudflare/clef-2";
export const MAX_VISION_IMAGE_BYTES = 4 * 1024 * 1024;
export const VISION_DAILY_REQUEST_LIMIT = 2;
const ALLOWED_IMAGE_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);

export const ARASH_VISION_QUESTIONS = Object.freeze({
  subject_category: {
    type: "choice",
    instructions: "What is the primary subject or content category visible in the image?",
    criteria: {
      person: "A human person or character",
      animal: "An animal",
      vehicle: "A vehicle, aircraft, or vessel",
      building: "A building or constructed structure",
      nature: "A natural scene, plant, mountain, or landscape",
      object: "A household, industrial, or other physical object",
      document: "A document, page, or text-heavy image",
      artwork: "A drawing, painting, illustration, or stylized artwork",
      diagram: "A chart, diagram, map, or technical drawing",
      screenshot: "A software or device screenshot",
      mixed: "Several equally prominent categories",
      unclear: "The primary subject cannot be determined"
    }
  },
  visual_style: {
    type: "choice",
    instructions: "Which visual style best describes the image?",
    criteria: {
      photograph: "A photograph or photorealistic image",
      anime: "Japanese anime or anime-inspired art",
      cartoon: "A cartoon or stylized 3D cartoon",
      three_d_render: "A 3D render or computer-generated scene",
      illustration: "A 2D illustration or digital painting",
      traditional_art: "Traditional painting, sketch, or hand-drawn art",
      diagram: "A diagram, infographic, or technical visualization",
      screenshot: "A user-interface or screen capture",
      mixed: "A mixture of visual styles",
      unclear: "The style is unclear"
    }
  },
  scene_setting: {
    type: "choice",
    instructions: "What is the most likely setting shown?",
    criteria: {
      indoor: "An indoor room or interior",
      urban: "An outdoor urban or built environment",
      nature: "An outdoor natural environment",
      studio: "A studio, stage, or controlled backdrop",
      digital: "A digital, abstract, or virtual environment",
      not_applicable: "No meaningful scene setting is visible"
    }
  },
  contains_person: {
    type: "noul",
    instructions: "Does the image contain at least one visible human person or human-like character?"
  },
  contains_animal: {
    type: "noul",
    instructions: "Does the image contain at least one visible animal?"
  },
  contains_vehicle: {
    type: "noul",
    instructions: "Does the image contain a visible vehicle, aircraft, or vessel?"
  },
  contains_readable_text: {
    type: "noul",
    instructions: "Does the image contain visible text that appears intended to be read?"
  },
  character_face_visible: {
    type: "noul",
    instructions: "If a person or character is present, is a face visibly shown?"
  },
  character_hair_visible: {
    type: "noul",
    instructions: "If a person or character is present, is hair visibly shown?"
  },
  character_clothing_visible: {
    type: "noul",
    instructions: "If a person or character is present, is clothing visibly shown?"
  },
  composition_complexity: {
    type: "score",
    instructions: "How visually complex is the composition?",
    criteria: ["Simple: one clear subject and few details", "Moderate: several visible elements", "Complex: many overlapping or detailed elements"]
  }
});

export function getVisionStatus(env = {}) {
  const hasBinding = Boolean(env.AI);
  const explicitlyEnabled = env.VISION_ENABLED === "true";
  const freePlanConfirmed = env.VISION_FREE_PLAN_CONFIRMED === "true";
  let status = "awaiting-model-configuration";
  if (!hasBinding) status = "ai-binding-unavailable";
  else if (!freePlanConfirmed) status = "awaiting-free-plan-confirmation";
  else if (!explicitlyEnabled) status = "disabled-by-default";
  else status = "ready-for-owner-request";

  return {
    engine: "ARASH VISUAL BRAIN",
    model: ARASH_VISION_MODEL,
    modelLicense: "Apache-2.0",
    status,
    configured: hasBinding && freePlanConfirmed && explicitlyEnabled,
    freePlanConfirmed,
    explicitlyEnabled,
    automaticAnalysis: false,
    modelInvocation: hasBinding && freePlanConfirmed && explicitlyEnabled,
    dailyRequestLimit: VISION_DAILY_REQUEST_LIMIT,
    supportedImageTypes: [...ALLOWED_IMAGE_TYPES],
    maxImageBytes: MAX_VISION_IMAGE_BYTES,
    capabilities: ["subject-classification", "visual-style-classification", "scene-classification", "visual-attribute-presence"],
    notYetSupported: ["free-form-captioning", "pixel-segmentation", "depth-estimation", "3d-reconstruction", "rigging", "animation"],
    billingNote: "هر تحلیل از سهمیه Neurons مدل استفاده می‌کند. این مسیر فقط پس از تأیید پلن رایگان و فعال‌سازی صریح مدیر اجرا می‌شود؛ در پلن رایگان با پایان سهمیه درخواست‌ها خطا می‌خورند."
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
    task: "structured-visual-understanding",
    model: ARASH_VISION_MODEL
  };
}

export function buildVisionInferenceInput(image) {
  return {
    model: "clef-2",
    state: [
      "You are the visual analysis component of ARASH AI.",
      "Classify the supplied image using only the typed questions below.",
      "Do not infer details that are not visible.",
      "User question (Persian): " + (image.question || "تصویر را از نظر موضوع، سبک و اجزای قابل مشاهده بررسی کن."),
      "Return the structured answers and probabilities."
    ].join("\n"),
    images: ["data:" + image.mimeType + ";base64," + image.imageBase64],
    questions: ARASH_VISION_QUESTIONS
  };
}
