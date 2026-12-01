
export default {
  async fetch(request, env) {
    const url = new URL(request.url);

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
      if (!env.AI) {
        return json({
          success: false,
          error: "اتصال هوش مصنوعی Cloudflare تنظیم نشده است."
        }, 503);
      }

      const body = await request.json();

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
      // جزئیات داخلی خطا به کاربر نمایش داده نمی‌شود
      console.error("ARASH AI error:", error);

      return json({
        success: false,
        error: "در اجرای درخواست مشکلی پیش آمد. تنظیمات سرور و دسترسی مدل را بررسی کن."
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

function arrayBufferToBase64(buffer) {
  return bytesToBase64(new Uint8Array(buffer));
    }
