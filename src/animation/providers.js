// ARASH multi-engine video adapter.
// External providers are optional and are never reported as connected without secrets.
export const VIDEO_ENGINES = {
  "fal-kling-v3-standard": {
    provider: "fal",
    model: "fal-ai/kling-video/v3/standard/text-to-video",
    app: "fal-ai/kling-video",
    label: "Kling 3 Standard"
  },
  "fal-kling-v3-4k": {
    provider: "fal",
    model: "fal-ai/kling-video/v3/4k/text-to-video",
    app: "fal-ai/kling-video",
    label: "Kling 3 4K"
  },
  "runway-seedance-2.5": {
    provider: "runway",
    model: "seedance2_5",
    label: "Seedance 2.5"
  },
  "runway-kling-4": {
    provider: "runway",
    model: "kling_4",
    label: "Kling 4.0"
  }
};

const RATIOS = {
  "16:9": { fal: "16:9", runway: "1280:720" },
  "9:16": { fal: "9:16", runway: "720:1280" },
  "1:1": { fal: "1:1", runway: "960:960" }
};

function safeJson(value) {
  return value && typeof value === "object" ? value : {};
}

async function readJson(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = data?.detail || data?.error?.message || data?.message || "درخواست به موتور ویدئو ناموفق بود.";
    const error = new Error(String(message).slice(0, 500));
    error.status = response.status;
    throw error;
  }
  return safeJson(data);
}

export function getAnimationEngineStatus(env = {}) {
  return {
    blender: { configured: true, role: "scene assembly, compositing and rendering", status: "available-in-repository" },
    fal: {
      configured: Boolean(env.FAL_KEY),
      engines: ["fal-kling-v3-standard", "fal-kling-v3-4k"],
      status: env.FAL_KEY ? "configured-not-yet-live-tested" : "missing-secret",
      requiredSecret: "FAL_KEY"
    },
    runway: {
      configured: Boolean(env.RUNWAY_API_KEY),
      engines: ["runway-seedance-2.5", "runway-kling-4"],
      status: env.RUNWAY_API_KEY ? "configured-not-yet-live-tested" : "missing-secret",
      requiredSecret: "RUNWAY_API_KEY"
    },
    hyMotion: {
      configured: Boolean(env.HYMOTION_API_URL && env.HYMOTION_API_KEY),
      status: env.HYMOTION_API_URL && env.HYMOTION_API_KEY ? "bridge-configured-unverified" : "gpu-bridge-required",
      note: "HY-Motion produces 3D skeleton motion; it needs a GPU inference service and a Blender retargeting bridge."
    },
    asset3d: {
      configured: Boolean(env.ASSET3D_API_URL && env.ASSET3D_API_KEY),
      status: env.ASSET3D_API_URL && env.ASSET3D_API_KEY ? "bridge-configured-unverified" : "gpu-bridge-required",
      note: "Text/image-to-3D generation needs a hosted model service; GitHub Actions is not a suitable GPU inference host."
    }
  };
}

function validateInput(input = {}) {
  const prompt = String(input.prompt || "").trim();
  const engineId = String(input.engine || "fal-kling-v3-standard");
  const engine = VIDEO_ENGINES[engineId];
  const duration = Number(input.duration ?? 5);
  const ratio = String(input.aspectRatio || "16:9");
  if (!prompt) throw new TypeError("توضیح انیمیشن را وارد کن.");
  if (prompt.length > 2400) throw new RangeError("توضیح باید حداکثر ۲۴۰۰ نویسه باشد.");
  if (!engine) throw new TypeError("موتور انتخاب‌شده پشتیبانی نمی‌شود.");
  if (!Number.isInteger(duration) || duration < 3 || duration > 15) {
    throw new RangeError("مدت کلیپ باید بین ۳ تا ۱۵ ثانیه باشد.");
  }
  if (!RATIOS[ratio]) throw new TypeError("نسبت تصویر پشتیبانی نمی‌شود.");
  return { prompt, engineId, engine, duration, ratio };
}

export async function submitAnimationVideo(input, env = {}) {
  const job = validateInput(input);
  if (job.engine.provider === "fal") {
    if (!env.FAL_KEY) {
      const error = new Error("کلید FAL_KEY در Cloudflare Worker تنظیم نشده است؛ موتور Kling هنوز متصل نیست.");
      error.status = 503;
      throw error;
    }
    const response = await fetch("https://queue.fal.run/" + job.engine.model, {
      method: "POST",
      headers: {
        "Authorization": "Key " + env.FAL_KEY,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        prompt: job.prompt,
        duration: String(job.duration),
        aspect_ratio: job.ratio,
        generate_audio: true,
        enable_safety_checker: true
      })
    });
    const data = await readJson(response);
    if (!data.request_id) throw new Error("موتور fal شناسه درخواست برنگرداند.");
    return {
      success: true,
      provider: "fal",
      engine: job.engineId,
      model: job.engine.model,
      taskId: data.request_id,
      status: "IN_QUEUE",
      queuePosition: Number.isInteger(data.queue_position) ? data.queue_position : null,
      note: "درخواست در صف موتور ویدئو ثبت شد؛ برای دریافت نتیجه وضعیت آن را بررسی کن."
    };
  }

  if (!env.RUNWAY_API_KEY) {
    const error = new Error("کلید RUNWAY_API_KEY در Cloudflare Worker تنظیم نشده است؛ موتور Runway هنوز متصل نیست.");
    error.status = 503;
    throw error;
  }
  const response = await fetch("https://api.dev.runwayml.com/v1/text_to_video", {
    method: "POST",
    headers: {
      "Authorization": "Bearer " + env.RUNWAY_API_KEY,
      "X-Runway-Version": "2024-11-06",
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      model: job.engine.model,
      promptText: job.prompt,
      ratio: RATIOS[job.ratio].runway,
      duration: job.duration
    })
  });
  const data = await readJson(response);
  if (!data.id) throw new Error("Runway پاسخی بدون شناسه وظیفه برگرداند.");
  return {
    success: true,
    provider: "runway",
    engine: job.engineId,
    model: job.engine.model,
    taskId: data.id,
    status: data.status || "PENDING",
    note: "وظیفه در Runway ثبت شد؛ برای دریافت نتیجه وضعیت آن را بررسی کن."
  };
}

export async function getAnimationVideoStatus(input = {}, env = {}) {
  const provider = String(input.provider || "");
  const engineId = String(input.engine || "");
  const taskId = String(input.taskId || "");
  const engine = VIDEO_ENGINES[engineId];
  if (!engine || engine.provider !== provider) throw new TypeError("شناسه موتور یا ارائه‌دهنده معتبر نیست.");
  if (!/^[A-Za-z0-9_-]{8,100}$/.test(taskId)) throw new TypeError("شناسه وظیفه معتبر نیست.");

  if (provider === "fal") {
    if (!env.FAL_KEY) {
      const error = new Error("کلید FAL_KEY تنظیم نشده است.");
      error.status = 503;
      throw error;
    }
    const base = "https://queue.fal.run/" + engine.app + "/requests/" + encodeURIComponent(taskId);
    const status = await readJson(await fetch(base + "/status", {
      headers: { "Authorization": "Key " + env.FAL_KEY }
    }));
    if (status.status !== "COMPLETED") {
      return { success: true, provider, engine: engineId, taskId, status: status.status || "IN_PROGRESS", queuePosition: status.queue_position ?? null };
    }
    const result = await readJson(await fetch(base, {
      headers: { "Authorization": "Key " + env.FAL_KEY }
    }));
    const videoUrl = result?.video?.url || result?.output?.video?.url || null;
    return {
      success: true, provider, engine: engineId, taskId,
      status: videoUrl ? "SUCCEEDED" : "FAILED",
      videoUrl,
      error: videoUrl ? null : "خروجی ویدئویی در پاسخ موتور پیدا نشد."
    };
  }

  if (!env.RUNWAY_API_KEY) {
    const error = new Error("کلید RUNWAY_API_KEY تنظیم نشده است.");
    error.status = 503;
    throw error;
  }
  const response = await fetch("https://api.dev.runwayml.com/v1/tasks/" + encodeURIComponent(taskId), {
    headers: {
      "Authorization": "Bearer " + env.RUNWAY_API_KEY,
      "X-Runway-Version": "2024-11-06"
    }
  });
  const data = await readJson(response);
  const videoUrl = Array.isArray(data.output) ? data.output.find(item => typeof item === "string" && item.startsWith("https://")) : null;
  return {
    success: true, provider, engine: engineId, taskId,
    status: data.status || "UNKNOWN",
    videoUrl: data.status === "SUCCEEDED" ? videoUrl : null,
    error: data.status === "FAILED" ? (data.failure || data.failureCode || "تولید ویدئو ناموفق بود.") : null
  };
}
\nexport async function submit3DAsset(input = {}, env = {}) {\n  const prompt = String(input.prompt || "").trim();\n  const model = String(input.model || "tripo3d_h3_5");\n  const quality = String(input.quality || "standard");\n  if (!prompt || prompt.length > 1024) throw new TypeError("توضیح مدل سه‌بعدی باید بین ۱ تا ۱۰۲۴ نویسه باشد.");\n  if (!["tripo3d_h3_1", "tripo3d_h3_5"].includes(model)) throw new TypeError("مدل سه‌بعدی انتخاب‌شده پشتیبانی نمی‌شود.");\n  if (!["standard", "detailed"].includes(quality)) throw new TypeError("کیفیت هندسه معتبر نیست.");\n  if (!env.RUNWAY_API_KEY) {\n    const error = new Error("کلید RUNWAY_API_KEY تنظیم نشده است؛ تولید GLB هنوز متصل نیست.");\n    error.status = 503;\n    throw error;\n  }\n  const response = await fetch("https://api.dev.runwayml.com/v1/text_to_mesh", {\n    method: "POST",\n    headers: {\n      "Authorization": "Bearer " + env.RUNWAY_API_KEY,\n      "X-Runway-Version": "2024-11-06",\n      "Content-Type": "application/json"\n    },\n    body: JSON.stringify({\n      model, promptText: prompt, faceLimit: quality === "detailed" ? 1500000 : 500000,\n      texture: true, pbr: true, textureQuality: quality, geometryQuality: quality, autoSize: true\n    })\n  });\n  const data = await readJson(response);\n  if (!data.id) throw new Error("موتور سه‌بعدی شناسه وظیفه برنگرداند.");\n  return { success: true, provider: "runway", model, taskId: data.id, status: data.status || "PENDING",\n    note: "درخواست تولید مش سه‌بعدی ثبت شد؛ پس از تکمیل، فایل GLB برای ورود به Blender برمی‌گردد. این خروجی هنوز ریگ‌شده نیست." };\n}\n\nexport async function get3DAssetStatus(input = {}, env = {}) {\n  const taskId = String(input.taskId || "");\n  const model = String(input.model || "");\n  if (!["tripo3d_h3_1", "tripo3d_h3_5"].includes(model)) throw new TypeError("مدل سه‌بعدی معتبر نیست.");\n  if (!/^[A-Za-z0-9_-]{8,100}$/.test(taskId)) throw new TypeError("شناسه وظیفه معتبر نیست.");\n  if (!env.RUNWAY_API_KEY) {\n    const error = new Error("کلید RUNWAY_API_KEY تنظیم نشده است.");\n    error.status = 503;\n    throw error;\n  }\n  const data = await readJson(await fetch("https://api.dev.runwayml.com/v1/tasks/" + encodeURIComponent(taskId), {\n    headers: { "Authorization": "Bearer " + env.RUNWAY_API_KEY, "X-Runway-Version": "2024-11-06" }\n  }));\n  const glbUrl = Array.isArray(data.output) ? data.output.find(item => typeof item === "string" && item.startsWith("https://")) : null;\n  return { success: true, provider: "runway", model, taskId, status: data.status || "UNKNOWN",\n    glbUrl: data.status === "SUCCEEDED" ? glbUrl : null,\n    error: data.status === "FAILED" ? (data.failure || data.failureCode || "ساخت مدل سه‌بعدی ناموفق بود.") : null };\n}\n