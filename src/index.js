const TEXT_MODEL = "@cf/meta/llama-3.1-8b-instruct-fast";
const IMAGE_MODEL = "@cf/black-forest-labs/flux-1-schnell";

const SYSTEM_PROMPTS = {
  chat: "You are ARASH AI, a helpful multilingual assistant. Reply in the user's language. Be clear, practical and respectful.",
  video: "You are ARASH AI's film pre-production assistant. Create a useful Persian-language package: logline, short synopsis, scene-by-scene script, shot sizes, camera movement, lighting, sound and a separate image prompt for each scene. Be explicit that this is a written plan, not a rendered video file.",
  music: "You are ARASH AI's music composition assistant. Create a Persian-language composition brief with genre, mood, tempo, instruments, structure, chord suggestions and an original lyrical idea when useful. Do not claim to have rendered an audio file.",
  animation: "You are ARASH AI's animation and VFX assistant. Give a practical storyboard, motion design direction, particle/light/color/camera notes and prompts for visual assets. Clearly distinguish a written design from an exported animation or video.",
  doctor: "You provide general health information only. Do not diagnose or prescribe. Mention emergency care for urgent symptoms and recommend a qualified clinician for personal medical decisions.",
  nurse: "You provide general, safe care and first-aid information. Do not replace professional medical care. For emergencies, advise contacting local emergency services."
};

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (request.method === "GET" || request.method === "HEAD") {
      if (env.ASSETS) return env.ASSETS.fetch(request);
      return new Response("ARASH AI is running.", {
        headers: { "Content-Type": "text/plain; charset=utf-8" }
      });
    }

    if (url.pathname !== "/api" || request.method !== "POST") {
      return json({ success: false, error: "مسیر درخواست معتبر نیست." }, 404);
    }

    try {
      const body = await request.json();
      const action = String(body.action || "chat");
      const prompt = String(body.prompt || "").trim();
      const targetLanguage = String(body.targetLanguage || "English").slice(0, 60);

      if (!prompt) return json({ success: false, error: "متن درخواست خالی است." }, 400);
      if (prompt.length > 5000) return json({ success: false, error: "متن درخواست بیش از حد طولانی است." }, 400);
      if (!env.AI) return json({ success: false, error: "اتصال Workers AI تنظیم نشده است." }, 503);

      if (action === "image") {
        const result = await env.AI.run(IMAGE_MODEL, { prompt, steps: 8 });
        let imageData = result?.image;
        if (imageData instanceof ArrayBuffer) imageData = bytesToBase64(new Uint8Array(imageData));
        else if (imageData instanceof Uint8Array) imageData = bytesToBase64(imageData);
        if (typeof imageData !== "string" || !imageData.length) {
          return json({ success: false, error: "مدل تصویر خروجی قابل استفاده برنگرداند." }, 502);
        }
        if (!imageData.startsWith("data:image/")) imageData = "data:image/jpeg;base64," + imageData;
        return json({ success: true, image: imageData });
      }

      if (action === "translate") {
        const result = await env.AI.run(TEXT_MODEL, {
          messages: [
            { role: "system", content: "Translate the user's text into " + targetLanguage + ". Return only the translation." },
            { role: "user", content: prompt }
          ],
          max_tokens: 1200
        });
        return json({ success: true, reply: result?.response || "" });
      }

      const supportedTextActions = ["chat", "video", "music", "animation", "doctor", "nurse"];
      if (!supportedTextActions.includes(action)) {
        return json({ success: false, error: "این ابزار هنوز به موتور هوش مصنوعی متصل نشده است." }, 400);
      }

      const result = await env.AI.run(TEXT_MODEL, {
        messages: [
          { role: "system", content: SYSTEM_PROMPTS[action] },
          { role: "user", content: prompt }
        ],
        max_tokens: action === "chat" ? 1200 : 2200
      });

      return json({ success: true, reply: result?.response || "پاسخی دریافت نشد." });
    } catch (error) {
      console.error("ARASH AI error:", error);
      return json({
        success: false,
        error: "اجرای درخواست ناموفق بود. سهمیه رایگان، دسترسی مدل و تنظیمات Cloudflare را بررسی کن."
      }, 500);
    }
  }
};

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store"
    }
  });
}

function bytesToBase64(bytes) {
  let binary = "";
  const chunkSize = 0x8000;
  for (let i = 0; i < bytes.length; i += chunkSize) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunkSize));
  }
  return btoa(binary);
}
