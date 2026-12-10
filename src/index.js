
export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    // CORS: allow the GitHub Pages frontend to call this Worker.
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders() });
    }

    // نمایش فایل‌های سایت
    if (request.method === "GET" || request.method === "HEAD") {
      if (env.ASSETS) {
        return env.ASSETS.fetch(request);
      }

      return new Response("ARASH AI is running.", {
        headers: { "Content-Type": "text/plain; charset=utf-8" }
      });
    }

    // فقط مسیر API
    if (url.pathname !== "/api" || request.method !== "POST") {
      return json({ success: false, error: "مسیر درخواست معتبر نیست." }, 404);
    }

    try {
      const body = await request.json();

      // اتصال آزمایشی امن به دیتابیس D1؛ هیچ داده‌ای از کاربران برگردانده نمی‌شود.
      if (body.action === "db-check") {
        if (!env.DB) {
          return json({ success: false, error: "اتصال D1 در تنظیمات Worker در دسترس نیست." }, 503);
        }
        try {
          await env.DB.prepare("SELECT 1 AS ok").first();
          return json({ success: true, database: "connected" });
        } catch (dbError) {
          console.error("D1 connection check failed:", dbError);
          return json({ success: false, error: "اتصال به دیتابیس برقرار نشد." }, 503);
        }
      }

      // ARASH CORE — مرحله اول: ساخت طرح پروژه ویدئویی بدون هزینه مدل
      if (body.action === "video-plan") {
        const prompt = String(body.prompt || "").trim();
        const duration = Number(body.duration || 30);
        const aspectRatio = String(body.aspectRatio || "16:9");
        const style = String(body.style || "cinematic");

        if (!prompt) {
          return json({ success: false, error: "توضیح ویدئو را وارد کن." }, 400);
        }
        if (prompt.length > 3000) {
          return json({ success: false, error: "توضیح ویدئو حداکثر ۳۰۰۰ نویسه باشد." }, 400);
        }
        if (!Number.isInteger(duration) || duration < 5 || duration > 60) {
          return json({ success: false, error: "در مرحله اول مدت ویدئو باید بین ۵ تا ۶۰ ثانیه باشد." }, 400);
        }
        if (!["16:9", "9:16", "1:1"].includes(aspectRatio)) {
          return json({ success: false, error: "نسبت تصویر معتبر نیست." }, 400);
        }
        if (!["cinematic", "anime", "realistic", "fantasy"].includes(style)) {
          return json({ success: false, error: "سبک انتخاب‌شده معتبر نیست." }, 400);
        }

        const sceneCount = Math.max(2, Math.min(6, Math.ceil(duration / 10)));
        const baseDuration = Math.floor(duration / sceneCount);
        const extraSeconds = duration % sceneCount;
        const scenes = Array.from({ length: sceneCount }, (_, index) => ({
          scene: index + 1,
          durationSeconds: baseDuration + (index < extraSeconds ? 1 : 0),
          status: "waiting",
          visualPrompt: prompt,
          camera: index === 0 ? "نمای معرفی و establishing" :
            index === sceneCount - 1 ? "نمای پایانی و جمع‌بندی" : "نمای میانی با حرکت نرم دوربین"
        }));

        const project = {
          id: "arashv_" + crypto.randomUUID(),
          engine: "ARASH CORE",
          type: "video",
          status: "planned",
          createdAt: new Date().toISOString(),
          input: { prompt, durationSeconds: duration, aspectRatio, style },
          scenes,
          generation: {
            enabled: false,
            provider: null,
            note: "این مرحله فقط طرح و ساختار پروژه را ایجاد می‌کند؛ هنوز کلیپ واقعی تولید نمی‌شود."
          }
        };

        return json({ success: true, project });
      }

      // ARASH CORE — اتصال آزمایشی به Agnes AI Video 2.5 Flash
      // کلید فقط از Cloudflare Worker Secret خوانده می‌شود و هرگز به مرورگر فرستاده نمی‌شود.
      if (body.action === "video-generate") {
        if (!env.AGNES_API_KEY) {
          return json({
            success: false,
            error: "کلید رایگان Agnes هنوز در Cloudflare تنظیم نشده است."
          }, 503);
        }

        const videoPrompt = String(body.prompt || "").trim();
        const seconds = String(body.seconds || "5");
        const aspectRatio = String(body.aspectRatio || "16:9");
        if (!videoPrompt || videoPrompt.length > 3000) {
          return json({ success: false, error: "توضیح ویدئو را وارد کن (حداکثر ۳۰۰۰ نویسه)." }, 400);
        }
        if (!["4", "5", "6", "7", "8", "9", "10", "11", "12"].includes(seconds)) {
          return json({ success: false, error: "مدت آزمایشی باید بین ۴ تا ۱۲ ثانیه باشد." }, 400);
        }
        if (!["16:9", "9:16", "1:1"].includes(aspectRatio)) {
          return json({ success: false, error: "نسبت تصویر معتبر نیست." }, 400);
        }

        const upstream = await fetch("https://apihub.agnes-ai.com/v1/videos", {
          method: "POST",
          headers: {
            "Authorization": "Bearer " + env.AGNES_API_KEY,
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            model: "agnes-video-2.5-flash",
            prompt: videoPrompt,
            mode: "text",
            seconds,
            size: "720P",
            aspect_ratio: aspectRatio,
            n: 1
          })
        });
        const result = await upstream.json().catch(() => ({}));
        if (!upstream.ok) {
          console.error("Agnes video create failed:", upstream.status, result);
          return json({
            success: false,
            error: result.message || result.error?.message || "سرویس آزمایشی ویدئو فعلاً درخواست را نپذیرفت."
          }, 502);
        }
        return json({
          success: true,
          provider: "Agnes AI",
          model: "agnes-video-2.5-flash",
          videoId: result.video_id || result.id,
          status: result.status || "queued",
          seconds: result.seconds || seconds
        });
      }

      // پیگیری وضعیت ساخت و دریافت لینک ویدئوی نهایی
      if (body.action === "video-status") {
        if (!env.AGNES_API_KEY) {
          return json({ success: false, error: "کلید Agnes در Cloudflare تنظیم نشده است." }, 503);
        }
        const videoId = String(body.videoId || "").trim();
        if (!videoId || videoId.length > 200) {
          return json({ success: false, error: "شناسه ویدئو معتبر نیست." }, 400);
        }
        const modelName = "agnes-video-2.5-flash";
        const statusUrl = "https://apihub.agnes-ai.com/agnesapi?video_id=" +
          encodeURIComponent(videoId) + "&model_name=" + encodeURIComponent(modelName);
        const upstream = await fetch(statusUrl, {
          headers: { "Authorization": "Bearer " + env.AGNES_API_KEY }
        });
        const result = await upstream.json().catch(() => ({}));
        if (!upstream.ok) {
          console.error("Agnes video status failed:", upstream.status, result);
          return json({ success: false, error: "دریافت وضعیت ویدئو از سرویس انجام نشد." }, 502);
        }
        return json({
          success: true,
          provider: "Agnes AI",
          status: result.status || "processing",
          progress: Number(result.progress || 0),
          videoUrl: result.url || null,
          error: result.error || null
        });
      }

      if (!env.AI) {
        return json({
          success: false,
          error: "اتصال هوش مصنوعی Cloudflare تنظیم نشده است."
        }, 503);
      }

      const prompt = String(body.prompt || "").trim();
      const action = String(body.action || "chat");
      const targetLanguage = String(body.targetLanguage || "en");

      if (!prompt) {
        return json({
          success: false,
          error: "متن درخواست خالی است."
        }, 400);
      }

      if (prompt.length > 5000) {
        return json({
          success: false,
          error: "متن درخواست بیش از حد طولانی است."
        }, 400);
      }

      // گفتگوی هوش مصنوعی
      if (action === "chat") {
        const result = await env.AI.run(
          "@cf/meta/llama-3.1-8b-instruct-fast",
          {
            messages: [
              {
                role: "system",
                content:
                  "You are ARASH AI, a helpful, friendly, multilingual assistant. " +
                  "Answer in the same language as the user's message unless asked otherwise. " +
                  "Be clear, useful and respectful."
              },
              {
                role: "user",
                content: prompt
              }
            ]
          }
        );

        return json({
          success: true,
          reply: result.response || "پاسخی دریافت نشد."
        });
      }

      // ترجمه متن
      if (action === "translate") {
        const result = await env.AI.run(
          "@cf/meta/llama-3.1-8b-instruct-fast",
          {
            messages: [
              {
                role: "system",
                content:
                  "Translate the user's text into the requested language. " +
                  "Return only the translation, without explanations."
              },
              {
                role: "user",
                content:
                  "Target language: " +
                  targetLanguage +
                  "\n\nText:\n" +
                  prompt
              }
            ]
          }
        );

        return json({
          success: true,
          reply: result.response || ""
        });
      }

      // ساخت تصویر
      if (action === "image") {
        const result = await env.AI.run(
          "@cf/black-forest-labs/flux-1-schnell",
          {
            prompt,
            steps: 8
          }
        );

        let imageData = result.image;

        if (imageData instanceof ArrayBuffer) {
          imageData = arrayBufferToBase64(imageData);
        } else if (imageData instanceof Uint8Array) {
          imageData = bytesToBase64(imageData);
        }

        if (typeof imageData !== "string" || !imageData.length) {
          return json({
            success: false,
            error: "مدل تصویر خروجی قابل استفاده برنگرداند."
          }, 502);
        }

        if (!imageData.startsWith("data:image/")) {
          imageData = "data:image/jpeg;base64," + imageData;
        }

        return json({
          success: true,
          image: imageData
        });
      }

      return json({
        success: false,
        error: "این ابزار هنوز پشتیبانی نمی‌شود."
      }, 400);

    } catch (error) {
      // ثبت جزئیات تشخیصی خطا بدون ثبت متن درخواست کاربر یا اسرار محیط
      const diagnostic = {
        name: String(error?.name || "Error").slice(0, 120),
        message: String(error?.message || error || "Unknown error").slice(0, 1500),
        code: error?.code == null ? null : String(error.code).slice(0, 120),
        status: Number.isFinite(Number(error?.status)) ? Number(error.status) : null,
        cause: error?.cause == null ? null : String(error.cause?.message || error.cause).slice(0, 500)
      };
      console.error("ARASH AI error details:", JSON.stringify(diagnostic));

      return json({
        success: false,
        error: "در اجرای درخواست مشکلی پیش آمد. تنظیمات سرور و دسترسی مدل را بررسی کن."
      }, 500);
    }
  }
};

function corsHeaders() {
  return {
    "Access-Control-Allow-Origin": "https://arashidearashid-afk.github.io",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Max-Age": "86400",
    "Vary": "Origin"
  };
}

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      ...corsHeaders(),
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

function arrayBufferToBase64(buffer) {
  return bytesToBase64(new Uint8Array(buffer));
    }
