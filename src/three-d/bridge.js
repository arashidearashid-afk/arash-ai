// ARASH 3D generation bridge.
// Connects the Worker to a separately hosted GPU inference service.
// The GPU service must implement the documented ARASH JSON contract in docs/3d-generation-bridge.md.
export function get3DProviderStatus(env = {}) {
  const configured = Boolean(env.ARASH_3D_API_URL && env.ARASH_3D_API_KEY);
  return {
    provider: "arash-hunyuan3d-compatible-gpu-bridge",
    configured,
    readyForUse: configured,
    modes: ["text-to-3d", "image-to-3d"],
    modelFamily: "Hunyuan3D-compatible",
    status: configured ? "configured-unverified" : "waiting-for-gpu-endpoint-and-secret"
  };
}

export async function generate3DAsset({ mode, prompt, imageDataUrl }, env = {}) {
  if (!["text-to-3d", "image-to-3d"].includes(mode)) {
    throw new Error("حالت ساخت سه‌بعدی معتبر نیست.");
  }
  if (!env.ARASH_3D_API_URL || !env.ARASH_3D_API_KEY) {
    const error = new Error("موتور تولید سه‌بعدی هنوز به سرویس GPU متصل نشده است. نشانی API و کلید امن سرویس لازم است.");
    error.status = 503;
    throw error;
  }
  const cleanPrompt = String(prompt || "").trim();
  if (cleanPrompt.length > 3000) throw new Error("توضیحات شخصیت بیش از حد طولانی است.");
  if (mode === "text-to-3d" && !cleanPrompt) throw new Error("توضیحات شخصیت را وارد کن.");
  if (mode === "image-to-3d" && (typeof imageDataUrl !== "string" ||
      !/^data:image\/(png|jpeg|webp);base64,/i.test(imageDataUrl) ||
      imageDataUrl.length > 12 * 1024 * 1024)) {
    throw new Error("عکس معتبر نیست یا حجم آن بیش از حد مجاز است (حداکثر حدود ۹ مگابایت).");
  }

  const response = await fetch(env.ARASH_3D_API_URL, {
    method: "POST",
    headers: {
      "Authorization": "Bearer " + env.ARASH_3D_API_KEY,
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      action: "generate-3d",
      mode,
      prompt: cleanPrompt,
      image: mode === "image-to-3d" ? imageDataUrl : null,
      output_format: "glb",
      target: "blender-rigging",
      callback_contract: "arash-3d-v1"
    })
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(String(payload.error || payload.message || "سرویس تولید سه‌بعدی پاسخ موفق نداد.").slice(0, 500));
    error.status = response.status;
    throw error;
  }
  if (!payload.job_id && !payload.model_url && !payload.glb_base64) {
    throw new Error("پاسخ سرویس GPU فاقد شناسهٔ کار یا فایل GLB است؛ قرارداد اتصال را بررسی کن.");
  }
  return {
    success: true,
    engine: "ARASH TEXT/IMAGE TO 3D",
    provider: "arash-hunyuan3d-compatible-gpu-bridge",
    mode,
    status: payload.status || (payload.job_id ? "queued" : "completed"),
    jobId: payload.job_id || null,
    modelUrl: payload.model_url || null,
    glbBase64: payload.glb_base64 || null,
    note: "فایل GLB باید پیش از ریگ نهایی در Blender از نظر مش، بافت و آناتومی بررسی شود."
  };
}
