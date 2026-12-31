
import { resolveProvider, getCoreStatus, runTextProvider } from "./core/router.js";
import { discoverOpenSource } from "./core/discovery.js";
import { classifyIntent } from "./core/brain.js";
import { ARASH_VISION_MODEL, buildVisionInferenceInput, getVisionStatus, validateVisionImage, VISION_DAILY_REQUEST_LIMIT } from "./vision/engine.js";
import { handleLearningAction } from "./learning/engine.js";
import { getMusicLibrary } from "./core/music-library.js";
import { handleMemoryAction } from "./core/memory.js";
import { createAnimationPlan } from "./animation/engine.js";
import { researchAnimationKnowledge, listAnimationResearch } from "./animation/research.js";
import { prepareMedicalRequest, createMedicalEmergencyReply } from "./medical/engine.js";
import { buildCinematicDirectorPrompt, parseCinematicPlan } from "./video/cinematic-director.js";
import { getLearningArchitectureStatus, createLearningPipelinePlan } from "./core/learning-architecture.js";
import { handleVisualMemoryAction } from "./vision/visual-memory.js";

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const allowedOrigin = "https://arashidearashid-afk.github.io";

    // فقط صفحه اصلی رسمی اجازه ارسال درخواست مرورگری به API را دارد.
    if ((request.method === "OPTIONS" || request.method === "POST") &&
        request.headers.get("Origin") !== allowedOrigin) {
      return json({ success: false, error: "مبدأ درخواست مجاز نیست." }, 403);
    }

    // CORS: allow the GitHub Pages frontend to call this Worker.
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders() });
    }

    // فضای خصوصی دارایی‌های مدیر؛ همه عملیات در سرور احراز هویت می‌شوند.
    if (url.pathname === "/admin-api" && request.method === "POST") {
      return handleAdminVault(request, env);
    }

    // تنظیمات چیدمان عمومی فقط خواندنی است؛ نوشتن همچنان فقط با رمز مدیر انجام می‌شود.
    if (request.method === "GET" && url.pathname === "/layout-config") {
      let layout = {};
      if (env.DB) {
        try {
          await env.DB.prepare("CREATE TABLE IF NOT EXISTS arash_site_settings (setting_key TEXT PRIMARY KEY, setting_value TEXT NOT NULL, updated_at TEXT NOT NULL)").run();
          const row = await env.DB.prepare("SELECT setting_value FROM arash_site_settings WHERE setting_key = ?").bind("button-layout-v1").first();
          if (row?.setting_value) layout = JSON.parse(row.setting_value);
        } catch (error) {
          console.error("Public layout read failed:", String(error?.message || error).slice(0, 200));
        }
      }
      return json({ success: true, layout });
    }

    // بررسی سلامت API بدون اجرای هیچ مدل هوش مصنوعی یا مصرف Neurons
    if (request.method === "GET" && url.pathname === "/health") {
      let database = "unavailable";
      if (env.DB) {
        try {
          await env.DB.prepare("SELECT 1 AS ok").first();
          database = "connected";
        } catch (_) {
          database = "error";
        }
      }
      return json({
        success: true,
        service: "ARASH AI API",
        version: "2026-12-11-arash-brain-v2",
        aiBinding: Boolean(env.AI),
        database,
        adminPasswordConfigured: Boolean(env.ADMIN_PASSWORD || env.OWNER_PANEL_PASSWORD)
      });
    }

    // مشاهده وضعیت موتور مرکزی بدون مصرف سهمیه هوش مصنوعی
    if (request.method === "GET" && url.pathname === "/core-status") {
      return json({ success: true, core: "ARASH CORE", version: "0.2.0", providers: getCoreStatus(env) });
    }

    // آزمون داخلی هسته بدون اجرای مدل یا مصرف Neurons
    if (request.method === "GET" && url.pathname === "/core-diagnostics") {
      const providers = getCoreStatus(env);
      const brainChecks = [
        { prompt: "یک تصویر بساز", expected: "image" },
        { prompt: "یک فیلم بساز", expected: "video-generate" },
        { prompt: "یک آهنگ بساز", expected: "music-plan" },
        { prompt: "این متن را ترجمه کن", expected: "translate" }
      ].map(item => {
        const actual = classifyIntent(item.prompt);
        return { expected: item.expected, actual: actual.action, passed: actual.action === item.expected };
      });
      let database = "unavailable";
      if (env.DB) {
        try {
          await env.DB.prepare("SELECT 1 AS ok").first();
          database = "connected";
        } catch (_) {
          database = "error";
        }
      }
      const musicLibrary = getMusicLibrary();
      const brainPassed = brainChecks.every(item => item.passed);
      return json({
        success: brainPassed,
        core: "ARASH CORE",
        version: "0.2.0",
        checks: {
          brain: brainPassed ? "passed" : "failed",
          database,
          musicLibrary: {
            status: Array.isArray(musicLibrary.genres) && Array.isArray(musicLibrary.instruments) ? "available" : "invalid",
            genres: musicLibrary.genres?.length || 0,
            instruments: musicLibrary.instruments?.length || 0,
            languages: musicLibrary.supportedLanguages?.length || 0
          },
          providers
        },
        brainTests: brainChecks,
        note: "این آزمون هیچ مدل تولیدی را اجرا نمی‌کند و سهمیه AI مصرف نمی‌کند."
      });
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

      // ARASH ANIMATION RESEARCH: read public technical docs, synthesize methods, and persist findings in D1.
      if (body.action === "animation-research") {
        if (!env.DB) return json({ success: false, error: "برای ذخیره دانش پژوهشی، D1 باید متصل باشد." }, 503);
        const textRoute = resolveProvider("chat", env);
        if (!textRoute.configured) return json({ success: false, error: "برای تحلیل مستندات، موتور متنی ARASH CORE فعال نیست." }, 503);
        const researchQuota = await consumeDailyLimit(env, request, "animation-research", 2);
        if (!researchQuota.allowed) return json({ success: false, error: researchQuota.reason === "limit"
          ? "سهمیه پژوهش روزانه تمام شده است."
          : "بررسی سهمیه پژوهش ناموفق بود؛ درخواست متوقف شد." }, researchQuota.reason === "limit" ? 429 : 503);
        try {
          const result = await researchAnimationKnowledge({
            db: env.DB,
            summarize: messages => runTextProvider("chat", messages, env)
          });
          if (!result.success) {
            await refundDailyLimit(env, researchQuota.usageKey);
            return json(result, 502);
          }
          return json({ ...result, quota: { dailyLimit: 2, used: researchQuota.used, remaining: Math.max(0, 2 - researchQuota.used) } });
        } catch (error) {
          await refundDailyLimit(env, researchQuota.usageKey);
          console.error("ARASH animation research failed:", String(error?.message || error).slice(0, 400));
          return json({ success: false, engine: "ARASH ANIMATION RESEARCH", error: "جمع‌آوری یا تحلیل مستندات ناموفق بود؛ سهمیه این تلاش برگشت داده شد.", diagnostic: String(error?.message || error).slice(0, 240) }, 502);
        }
      }

      // Retrieve previously saved animation research notes.
      if (body.action === "animation-research-list") {
        try {
          const items = await listAnimationResearch(env.DB, body.limit);
          return json({ success: true, engine: "ARASH ANIMATION KNOWLEDGE", count: items.length, items });
        } catch (error) {
          return json({ success: false, error: String(error?.message || "خواندن دانش پژوهشی ناموفق بود.") }, 503);
        }
      }



      // ARASH MEDICAL ASSIST: safety-first doctor/nurse guidance with deterministic emergency escalation.
      if (body.action === "medical-assist") {
        let medical;
        try { medical = prepareMedicalRequest({ role: body.role, prompt: body.prompt, age: body.age, duration: body.duration }); }
        catch (error) { return json({ success: false, error: String(error?.message || "درخواست پزشکی معتبر نیست.") }, 400); }
        if (medical.emergency.emergency) {
          return json({ success: true, engine: "ARASH MEDICAL ASSIST", status: "emergency-escalation", triage: "red-flag-detected",
            redFlags: medical.emergency.redFlags, reply: createMedicalEmergencyReply(medical.emergency.redFlags),
            safetyNote: "این ابزار جایگزین خدمات اورژانس یا ارزیابی پزشک نیست." });
        }
        const medicalRoute = resolveProvider(medical.role, env);
        if (!medicalRoute.configured) return json({ success: false, error: "موتور متنی برای راهنمای سلامت در دسترس نیست. در صورت نگرانی پزشکی با پزشک یا مرکز درمانی تماس بگیر." }, 503);
        const medicalQuota = await consumeDailyLimit(env, request, "medical-assist", 20);
        if (!medicalQuota.allowed) return json({ success: false, error: medicalQuota.reason === "limit"
          ? "سهمیه روزانه راهنمای سلامت تمام شده است؛ برای ارزیابی پزشکی با مرکز درمانی تماس بگیر."
          : "بررسی سهمیه امن راهنمای سلامت ناموفق بود؛ درخواست متوقف شد." }, medicalQuota.reason === "limit" ? 429 : 503);
        const result = await runTextProvider(medical.role, [
          { role: "system", content: medical.systemPrompt }, { role: "user", content: medical.userPrompt }
        ], env);
        return json({ success: true, engine: "ARASH MEDICAL ASSIST", role: medical.role, status: "general-guidance",
          triage: "not-assessed", provider: result.provider, model: result.model, reply: result.text || "پاسخی دریافت نشد.",
          safetyNote: "اطلاعات عمومی است و تشخیص یا نسخه پزشکی محسوب نمی‌شود. در صورت بدترشدن علائم یا نگرانی، با پزشک تماس بگیر." });
      }

      // ARASH MUSIC LIBRARY: structured genre/instrument/vocal knowledge; no unlicensed recordings.
      if (body.action === "music-library") {
        return json({ success: true, engine: "ARASH MUSIC KNOWLEDGE LIBRARY", library: getMusicLibrary() });
      }

      // جست‌وجوی مخازن عمومی GitHub؛ کدها دانلود یا اجرا نمی‌شوند.
      if (body.action === "open-source-discover") {
        const category = String(body.category || "general").toLowerCase();
        const allowedCategories = ["image", "video", "music", "animation", "voice", "llm", "general"];
        if (!allowedCategories.includes(category)) {
          return json({ success: false, error: "دسته‌بندی جست‌وجو معتبر نیست." }, 400);
        }
        const quota = await consumeDailyLimit(env, request, "open-source-discover", 10);
        if (!quota.allowed) {
          return json({ success: false, error: "سهمیه جست‌وجوی روزانه تمام شده یا دیتابیس در دسترس نیست." }, quota.reason === "limit" ? 429 : 503);
        }
        const result = await discoverOpenSource(category);
        return json({ success: true, engine: "ARASH OPEN SOURCE DISCOVERY", ...result });
      }

      // ARASH VISUAL BRAIN status is a no-model, no-Neurons diagnostic.
      if (body.action === "vision-status") {
        return json({ success: true, vision: getVisionStatus(env) });
      }

      // Unified learning architecture diagnostics and plan are read-only.
      // Neither action invokes AI, stores images, trains weights, or deploys models.
      if (body.action === "learning-architecture-status") {
        return json({ success: true, architecture: getLearningArchitectureStatus({ env, visionStatus: getVisionStatus(env) }) });
      }

      if (body.action === "learning-pipeline-plan") {
        try {
          return json({ success: true, plan: createLearningPipelinePlan({ modality: body.modality }) });
        } catch (error) {
          return json({ success: false, error: String(error?.message || "حوزه خط لوله معتبر نیست.") }, 400);
        }
      }

      // Validate image intake only; do not invoke the vision model in this foundation stage.
      if (body.action === "vision-validate") {
        const status = getVisionStatus(env);
        if (!status.configured) {
          return json({
            success: false,
            error: "تحلیل تصویری هنوز فعال نیست؛ تأیید پلن رایگان و فعال‌سازی صریح مدیر لازم است.",
            vision: status
          }, 423);
        }
        try {
          const image = validateVisionImage({
            image: body.image,
            mimeType: body.mimeType,
            question: body.question
          });
          return json({
            success: true,
            engine: "ARASH VISUAL BRAIN",
            status: "image-validated-model-not-called",
            image: { mimeType: image.mimeType, imageBytes: image.imageBytes, question: image.question },
            modelInvocation: false,
            note: "تصویر فقط اعتبارسنجی شد؛ برای اجرای تحلیل واقعی از مسیر امن مدیر استفاده کن."
          });
        } catch (error) {
          return json({ success: false, error: String(error?.message || "تصویر معتبر نیست.") }, 400);
        }
      }

      // ARASH BRAIN: تشخیص نوع درخواست و انتخاب قابلیت مناسب؛ این مرحله مدل تولیدی را جعل نمی‌کند.
      if (body.action === "brain") {
        const input = String(body.prompt || "").trim();
        if (!input) return json({ success: false, error: "متن درخواست خالی است." }, 400);
        if (input.length > 5000) return json({ success: false, error: "متن درخواست بیش از حد طولانی است." }, 400);
        const route = classifyIntent(input);
        return json({
          success: true,
          engine: "ARASH BRAIN",
          version: "0.2.0",
          route,
          availableCapabilities: ["chat", "translate", "image", "video-generate", "music-plan", "doctor", "nurse"],
          execution: "intent-routed",
          note: route.action === "music-plan"
            ? "مغز درخواست را به استودیوی موسیقی هدایت می‌کند؛ تولید فایل صوتی به مدل موسیقی متصل نیاز دارد."
            : route.action === "video-generate"
              ? "مغز درخواست را به موتور ویدئو هدایت می‌کند؛ اجرای آن به کلید معتبر ارائه‌دهنده نیاز دارد."
              : "درخواست به ابزار مناسب هدایت شد."
        });
      }

      // ARASH ANIMATION ENGINE: create a validated scene plan without pretending to render.
      if (body.action === "animation-plan") {
        try {
          const project = createAnimationPlan({
            prompt: body.prompt,
            durationSeconds: body.durationSeconds,
            aspectRatio: body.aspectRatio,
            style: body.style,
            motion: body.motion,
            quality: body.quality,
            character: body.character
          });
          return json({ success: true, project });
        } catch (error) {
          const status = error instanceof RangeError ? 400 : 400;
          return json({ success: false, error: String(error?.message || "درخواست انیمیشن معتبر نیست.") }, status);
        }
      }

      // ARASH CINEMATIC DIRECTOR: create a validated screenplay and shot list; no footage is falsely claimed.
      if (body.action === "cinematic-plan") {
        let input;
        try {
          input = buildCinematicDirectorPrompt({
            prompt: body.prompt, durationSeconds: body.durationSeconds,
            aspectRatio: body.aspectRatio, style: body.style
          });
        } catch (error) {
          return json({ success: false, error: String(error?.message || "درخواست فیلم معتبر نیست.") }, 400);
        }
        const route = resolveProvider("chat", env);
        if (!route.configured) return json({ success: false, error: "برای طراحی هوشمند فیلمنامه، موتور متنی ARASH CORE باید فعال باشد." }, 503);
        const quota = await consumeDailyLimit(env, request, "cinematic-plan", 5);
        if (!quota.allowed) return json({ success: false, error: quota.reason === "limit"
          ? "سهمیه روزانه کارگردان سینمایی تمام شده است."
          : "بررسی سهمیه کارگردان ناموفق بود؛ درخواست متوقف شد." }, quota.reason === "limit" ? 429 : 503);
        try {
          const result = await runTextProvider("chat", [
            { role: "system", content: input.systemPrompt },
            { role: "user", content: input.userPrompt }
          ], env);
          const plan = parseCinematicPlan(result.text, input);
          return json({ success: true, engine: "ARASH CINEMATIC DIRECTOR", status: "storyboard-ready",
            provider: result.provider, model: result.model, plan,
            note: "فیلمنامه و فهرست نماها آماده است؛ هنوز فوتیج سینمایی تولید نشده است." });
        } catch (error) {
          return json({ success: false, error: String(error?.message || "ساخت فیلمنامه ناموفق بود.") }, 502);
        }
      }

      // ARASH MUSIC BRAIN: تولید طرح خلاقانه و متن اولیه با موتور متنی؛ فایل صوتی هنوز به مدل موسیقی نیاز دارد.
      if (body.action === "music-plan") {
        const musicPrompt = String(body.prompt || "").trim();
        const language = String(body.language || "fa").slice(0, 20);
        const vocal = String(body.vocal || "both");
        const style = String(body.style || "cinematic");
        const mood = String(body.mood || "auto").slice(0, 40);
        const mixProfile = String(body.mixProfile || "balanced").slice(0, 40);
        if (!musicPrompt) return json({ success: false, error: "موضوع یا توضیح آهنگ را وارد کن." }, 400);
        if (musicPrompt.length > 2500) return json({ success: false, error: "توضیح آهنگ حداکثر ۲۵۰۰ نویسه باشد." }, 400);
        if (!["female", "male", "child", "both", "duet", "choir", "instrumental"].includes(vocal)) {
          return json({ success: false, error: "نوع خواننده معتبر نیست." }, 400);
        }
        const textRoute = resolveProvider("chat", env);
        if (!textRoute.configured) {
          return json({ success: false, error: "برای طراحی هوشمند آهنگ، موتور متنی ARASH CORE باید متصل باشد." }, 503);
        }
        const quota = await consumeDailyLimit(env, request, "music-plan", 10);
        if (!quota.allowed) {
          return json({ success: false, error: quota.reason === "limit"
            ? "سهمیه طراحی آهنگ امروز تمام شده است."
            : "بررسی سهمیه طراحی آهنگ ناموفق بود؛ درخواست متوقف شد." }, quota.reason === "limit" ? 429 : 503);
        }
        const languageNames = { fa: "Persian", en: "English", ar: "Arabic", es: "Spanish", fr: "French", de: "German", tr: "Turkish", hi: "Hindi", zh: "Chinese", ja: "Japanese", ko: "Korean", pt: "Portuguese", ru: "Russian", it: "Italian", both: "Persian and English" };
        const languageName = languageNames[language] || language;
        const vocalName = ({ female: "original synthetic female lead vocal", male: "original synthetic male lead vocal", child: "original synthetic childlike vocal; age-appropriate lyrics and delivery, not based on any real child", both: "original synthetic female and male duet vocals", duet: "original synthetic female and male duet vocals with alternating lines and harmonies", choir: "original synthetic multi-voice choir vocals", instrumental: "instrumental only" })[vocal];
        const messages = [
          {
            role: "system",
            content: "You are ARASH MUSIC BRAIN, an expert original music producer, songwriter and arranger. Create original material only; never imitate a named living artist, clone an identifiable singer voice without consent, or reproduce existing lyrics or melodies. Use the supplied ARASH music knowledge catalogue to choose genre, tempo, mood, instruments, vocal direction and song structure. Return a practical production blueprint with these headings: Concept and emotion; Genre and tempo; Key and groove; Song structure with timestamps; Original lyrics (unless instrumental); Vocal direction; Instrument arrangement and dynamics; Mix and mastering notes; Final generation prompt. Be specific and production-ready. Write the creative content in the requested language."
          },
          {
            role: "user",
            content: "Create a new original song. Brief: " + musicPrompt +
              "\nLanguage: " + languageName +
              "\nVocal: " + vocalName +
              "\nStyle direction: " + style +
              "\nMood/emotion: " + mood + " (if auto, infer from the brief and explain the choice)" +
              "\nMix/mastering profile: " + mixProfile + " (provide practical vocal, instrument, stereo, EQ, compression and loudness guidance)" +
              "\nARASH music knowledge catalogue: " + JSON.stringify(getMusicLibrary()) +
              "\nFor a full song, target a coherent 2–3 minute arrangement. Do not quote or imitate existing songs."
          }
        ];
        const result = await runTextProvider("chat", messages, env);
        const route = resolveProvider("music", env);
        return json({
          success: true,
          engine: "ARASH MUSIC BRAIN",
          status: "creative-blueprint-ready",
          generationEnabled: false,
          audioGenerationStatus: route.configured ? "adapter-configured-unverified" : "not-connected",
          note: "طرح و متن اولیه با ARASH BRAIN ساخته شد؛ خروجی WAV/MP3 تا اتصال و آزمون مدل تولید موسیقی فعال نیست.",
          project: {
            id: "arashm_" + crypto.randomUUID(),
            prompt: musicPrompt,
            language,
            vocal,
            style,
            mood,
            mixProfile,
            blueprint: result.text || "",
            blueprintProvider: result.provider,
            blueprintModel: result.model,
            outputs: ["song-structure", "original-lyrics", "vocal-direction", "arrangement", "mix-notes", "generation-prompt"],
            copyrightPolicy: "Original composition only; use licensed or user-provided source material."
          }
        });
      }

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

      // ARASH FREE BLENDER VIDEO: dispatch a prompt-based render through GitHub Actions.
      if (body.action === "video-free-submit") {
        const token = env.GITHUB_TOKEN;
        if (!token) return json({ success: false, error: "اتصال امن GitHub هنوز کامل نشده است؛ مدیر باید Secret با نام GITHUB_TOKEN را در Cloudflare تنظیم کند." }, 503);
        const prompt = String(body.prompt || "").trim();
        const duration = String(body.duration || "8");
        const aspectRatio = String(body.aspectRatio || "16:9");
        const style = String(body.style || "cinematic");
        if (!prompt || prompt.length > 240) return json({ success: false, error: "توضیح فیلم باید بین ۱ تا ۲۴۰ نویسه باشد." }, 400);
        if (!["5", "8", "10", "12", "15"].includes(duration)) return json({ success: false, error: "مدت انتخاب‌شده معتبر نیست." }, 400);
        if (!["16:9", "9:16", "1:1"].includes(aspectRatio)) return json({ success: false, error: "نسبت تصویر معتبر نیست." }, 400);
        if (!["cinematic", "anime", "realistic", "fantasy"].includes(style)) return json({ success: false, error: "سبک انتخاب‌شده معتبر نیست." }, 400);
        const quota = await consumeDailyLimit(env, request, "video-free-submit", 2);
        if (!quota.allowed) {
          return json({ success: false, error: quota.reason === "limit"
            ? "سهمیه رندر رایگان امروز برای این اتصال تمام شده است."
            : "برای کنترل مصرف، اتصال دیتابیس سهمیه باید فعال باشد." }, quota.reason === "limit" ? 429 : 503);
        }
        const requestId = crypto.randomUUID();
        const dispatch = await fetch("https://api.github.com/repos/arashidearashid-afk/arash-ai/actions/workflows/arash-prompt-video.yml/dispatches", {
          method: "POST",
          headers: { "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "ARASH-AI" },
          body: JSON.stringify({ ref: "main", inputs: { prompt, duration, aspect_ratio: aspectRatio, style, request_id: requestId } })
        });
        if (!dispatch.ok) {
          const detail = await dispatch.text().catch(() => "");
          console.error("GitHub video dispatch failed:", dispatch.status, detail.slice(0, 300));
          return json({ success: false, error: dispatch.status === 401 || dispatch.status === 403
            ? "توکن GitHub مجوز Actions: write ندارد یا معتبر نیست."
            : "شروع رندر در GitHub ناموفق بود؛ تنظیمات توکن و Workflow را بررسی کن." }, 502);
        }
        return json({ success: true, requestId, engine: "ARASH FREE BLENDER", status: "queued", note: "درخواست به صف رندر رایگان فرستاده شد." });
      }

      if (body.action === "video-free-status") {
        const token = env.GITHUB_TOKEN;
        if (!token) return json({ success: false, error: "Secret اتصال GitHub تنظیم نشده است." }, 503);
        const requestId = String(body.requestId || "");
        if (!/^[0-9a-f-]{36}$/i.test(requestId)) return json({ success: false, error: "شناسه درخواست معتبر نیست." }, 400);
        const headers = { "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "ARASH-AI" };
        const runsResponse = await fetch("https://api.github.com/repos/arashidearashid-afk/arash-ai/actions/workflows/arash-prompt-video.yml/runs?event=workflow_dispatch&branch=main&per_page=20", { headers });
        if (!runsResponse.ok) return json({ success: false, error: "وضعیت صف رندر از GitHub خوانده نشد." }, 502);
        const runsData = await runsResponse.json();
        const run = (runsData.workflow_runs || []).find(item => String(item.display_title || "").includes(requestId) || String(item.name || "").includes(requestId));
        if (!run) return json({ success: true, status: "queued", progress: 5, requestId });
        const status = run.status === "completed" ? (run.conclusion === "success" ? "completed" : "failed") : "running";
        const videoUrl = status === "completed"
          ? "https://raw.githubusercontent.com/arashidearashid-afk/arash-ai/main/generated-videos/" + run.id + ".mp4"
          : null;
        return json({ success: true, status, progress: status === "completed" ? 100 : run.status === "in_progress" ? 55 : 15,
          runId: run.id, runUrl: run.html_url, videoUrl, error: status === "failed" ? "رندر ناموفق بود؛ گزارش اجرای GitHub را بررسی کن." : null });
      }

      // ARASH CORE — اتصال آزمایشی به Agnes AI Video 2.5 Flash
      // کلید فقط از Cloudflare Worker Secret خوانده می‌شود و هرگز به مرورگر فرستاده نمی‌شود.
      // ARASH CORE: one entry point for anime/cartoon/animation generation.
      if (body.action === "video-generate" || body.action === "animation-core-submit") {
        const isCoreRequest = body.action === "animation-core-submit";
        if (!env.AGNES_API_KEY) {
          return json({
            success: false,
            error: "کلید رایگان Agnes هنوز در Cloudflare تنظیم نشده است."
          }, 503);
        }

        let videoPrompt = String(body.prompt || "").trim();
        const visualStyle = String(body.style || "animation").toLowerCase();
        if (!["animation", "anime", "cartoon", "cinematic", "fantasy", "realistic"].includes(visualStyle)) {
          return json({ success: false, error: "سبک انتخاب‌شده معتبر نیست." }, 400);
        }
        videoPrompt = "Visual style: " + visualStyle + ". Preserve character identity, costume and scene continuity where possible. " + videoPrompt;
        let researchUsed = false;
        if (isCoreRequest && env.DB) {
          try {
            const saved = await listAnimationResearch(env.DB, 1);
            const knowledge = String(saved?.[0]?.summary || "").slice(0, 1800);
            if (knowledge) {
              videoPrompt += "\\n\\nARASH production guidance from saved technical research: " + knowledge;
              researchUsed = true;
            }
          } catch (error) {
            console.error("ARASH CORE research retrieval failed:", String(error?.message || error).slice(0, 200));
          }
        }
        if (!videoPrompt || videoPrompt.length > 5000) {
          return json({ success: false, error: "توضیح انیمیشن باید وارد شود و حداکثر ۵۰۰۰ نویسه باشد." }, 400);
        }
        const seconds = String(body.seconds || "5");
        const aspectRatio = String(body.aspectRatio || "16:9");
        if (!videoPrompt || videoPrompt.length > (isCoreRequest ? 5000 : 3000)) {
          return json({ success: false, error: isCoreRequest ? "توضیح انیمیشن و راهنمای پژوهشی بیش از حد طولانی است." : "توضیح ویدئو را وارد کن (حداکثر ۳۰۰۰ نویسه)." }, 400);
        }
        if (!["4", "5", "6", "7", "8", "9", "10", "11", "12"].includes(seconds)) {
          return json({ success: false, error: "مدت آزمایشی باید بین ۴ تا ۱۲ ثانیه باشد." }, 400);
        }
        if (!["16:9", "9:16", "1:1"].includes(aspectRatio)) {
          return json({ success: false, error: "نسبت تصویر معتبر نیست." }, 400);
        }

        const videoQuota = await consumeDailyLimit(env, request, "video-generate", 1);
        if (!videoQuota.allowed) {
          return json({
            success: false,
            error: videoQuota.reason === "limit"
              ? "سهمیه آزمایشی ساخت ویدئو برای این اتصال امروز تمام شده است."
              : "بررسی سهمیه ویدئو ناموفق بود؛ برای جلوگیری از مصرف ناخواسته درخواست متوقف شد."
          }, videoQuota.reason === "limit" ? 429 : 503);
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
          engine: isCoreRequest ? "ARASH CORE ANIMATION ORCHESTRATOR" : "Agnes AI",
          provider: "Agnes AI",
          model: "agnes-video-2.5-flash",
          videoId: result.video_id || result.id,
          status: result.status || "queued",
          seconds: result.seconds || seconds,
          style: visualStyle,
          researchUsed,
          pipeline: ["prompt-analysis", "saved-research-retrieval", "ai-video-generation", "status-tracking"],
          note: "این مسیر از سرویس تولید ویدئوی AI استفاده می‌کند؛ تولید اختصاصی مدل سه‌بعدی ریگ‌شده و تضمین ثبات شخصیت در همه نماها هنوز متصل نیست."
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
        const statusQuota = await consumeDailyLimit(env, request, "video-status", 150);
        if (!statusQuota.allowed) {
          return json({ success: false, error: "سهمیه بررسی وضعیت ویدئو امروز تمام شده است." }, statusQuota.reason === "limit" ? 429 : 503);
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

      if (body.action === "animation-core-status") {
        let savedResearchCount = 0;
        if (env.DB) {
          try {
            const row = await env.DB.prepare("SELECT COUNT(*) AS total FROM arash_animation_research").first();
            savedResearchCount = Number(row?.total || 0);
          } catch (_) {}
        }
        return json({
          success: true,
          engine: "ARASH CORE ANIMATION ORCHESTRATOR",
          providers: {
            aiVideo: { configured: Boolean(env.AGNES_API_KEY), provider: "Agnes AI", ready: Boolean(env.AGNES_API_KEY) },
            research: { database: Boolean(env.DB), savedResearchCount },
            blenderPromptVideo: { configured: Boolean(env.GITHUB_TOKEN), limitation: "kinetic typography only; not character animation" },
            riggedCharacterPipeline: { ready: false, limitation: "general prompt-to-rigged-character rendering is not connected yet" }
          }
        });
      }

      if (body.action === "core-status") {
        return json({ success: true, core: "ARASH CORE", version: "0.1.0", providers: getCoreStatus(env) });
      }

      if (!env.AI && !env.GROQ_API_KEY) {
        return json({
          success: false,
          error: "هیچ ارائه‌دهنده متنی در ARASH CORE پیکربندی نشده است."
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
        const route = resolveProvider(action, env);
        if (!route.configured) return json({ success: false, error: "موتور گفتگو پیکربندی نشده است." }, 503);
        const chatQuota = await consumeDailyLimit(env, request, "chat", 40);
        if (!chatQuota.allowed) {
          return json({ success: false, error: "سهمیه گفتگوی روزانه این اتصال تمام شده است." }, chatQuota.reason === "limit" ? 429 : 503);
        }
        const result = await runTextProvider("chat", [
          {
            role: "system",
            content:
              "You are ARASH AI, a helpful, friendly, multilingual assistant. " +
              "Answer in the same language as the user's message unless asked otherwise. " +
              "Be clear, useful and respectful."
          },
          { role: "user", content: prompt }
        ], env);

        return json({
          success: true,
          provider: result.provider,
          model: result.model,
          reply: result.text || "پاسخی دریافت نشد."
        });
      }

      // ترجمه متن
      if (action === "translate") {
        const route = resolveProvider(action, env);
        if (!route.configured) return json({ success: false, error: "موتور ترجمه پیکربندی نشده است." }, 503);
        const translateQuota = await consumeDailyLimit(env, request, "translate", 40);
        if (!translateQuota.allowed) {
          return json({ success: false, error: "سهمیه ترجمه روزانه این اتصال تمام شده است." }, translateQuota.reason === "limit" ? 429 : 503);
        }
        const result = await runTextProvider("translate", [
          {
            role: "system",
            content:
              "Translate the user's text into the requested language. " +
              "Return only the translation, without explanations."
          },
          {
            role: "user",
            content: "Target language: " + targetLanguage + "\n\nText:\n" + prompt
          }
        ], env);

        return json({
          success: true,
          provider: result.provider,
          model: result.model,
          reply: result.text || ""
        });
      }

      // تولید تصویر: پنج تصویر روزانه برای اتصال‌های عادی؛ سهمیه فقط پس از موفقیت نهایی ثبت می‌شود.
      if (action === "image") {
        const route = resolveProvider(action, env);
        if (!route.configured) return json({ success: false, error: "موتور تصویر پیکربندی نشده است." }, 503);
        if (prompt.length > 2048) {
          return json({ success: false, error: "توضیح تصویر حداکثر ۲۰۴۸ نویسه باشد." }, 400);
        }

        // تا زمان اتصال ورود امن، هویت سهمیه با IP هش‌شده تعیین می‌شود؛ مرورگر نمی‌تواند سهمیه را اعلام کند.
        const imageQuota = await consumeDailyLimit(env, request, "image", 5);
        if (!imageQuota.allowed) {
          return json({
            success: false,
            error: imageQuota.reason === "limit"
              ? "سهمیه پنج تصویر امروز تمام شده است. فردا دوباره می‌توانی تصویر بسازی."
              : "بررسی سهمیه تصویر ناموفق بود؛ برای جلوگیری از مصرف ناخواسته درخواست متوقف شد."
          }, imageQuota.reason === "limit" ? 429 : 503);
        }

        let imageData;
        try {
          // چهار گام برای کاهش زمان پردازش و مصرف.
          const result = await env.AI.run(route.model, { prompt, steps: 4 });
          imageData = result?.image;

          if (imageData instanceof ArrayBuffer) {
            imageData = arrayBufferToBase64(imageData);
          } else if (imageData instanceof Uint8Array) {
            imageData = bytesToBase64(imageData);
          }

          if (typeof imageData !== "string" || !imageData.length) {
            throw new Error("مدل تصویر خروجی قابل استفاده برنگرداند.");
          }

          if (!imageData.startsWith("data:image/")) {
            imageData = "data:image/jpeg;base64," + imageData;
          }
        } catch (imageError) {
          await refundDailyLimit(env, imageQuota.usageKey);
          console.error("ARASH image generation failed:", String(imageError?.message || imageError).slice(0, 500));
          return json({
            success: false,
            error: "ساخت تصویر ناموفق بود؛ سهمیه این تلاش به حسابت برگردانده شد. دوباره تلاش کن."
          }, 502);
        }

        return json({
          success: true,
          image: imageData,
          quota: {
            tier: "standard",
            dailyLimit: 5,
            used: imageQuota.used,
            remaining: Math.max(0, 5 - imageQuota.used),
            reset: "UTC midnight"
          }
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

async function refundDailyLimit(env, usageKey) {
  if (!env.DB || !usageKey) return;
  try {
    await env.DB.prepare(
      "UPDATE arash_ai_daily_usage SET used = CASE WHEN used > 0 THEN used - 1 ELSE 0 END, updated_at = ? WHERE usage_key = ?"
    ).bind(new Date().toISOString(), usageKey).run();
  } catch (error) {
    console.error("Daily image quota refund failed:", String(error?.message || error).slice(0, 300));
  }
}

async function consumeDailyLimit(env, request, action, dailyLimit) {
  if (!env.DB) return { allowed: false, reason: "database" };

  try {
    await env.DB.prepare(
      "CREATE TABLE IF NOT EXISTS arash_ai_daily_usage (usage_key TEXT PRIMARY KEY, used INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL)"
    ).run();

    const clientIp = request.headers.get("CF-Connecting-IP") || "unknown";
    const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(clientIp));
    const ipHash = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
    const utcDay = new Date().toISOString().slice(0, 10);
    const usageKey = action + ":" + utcDay + ":" + ipHash;
    const now = new Date().toISOString();

    const row = await env.DB.prepare(
      "INSERT INTO arash_ai_daily_usage (usage_key, used, updated_at) VALUES (?, 1, ?) ON CONFLICT(usage_key) DO UPDATE SET used = used + 1, updated_at = excluded.updated_at WHERE used < ? RETURNING used"
    ).bind(usageKey, now, dailyLimit).first();

    return row ? { allowed: true, used: row.used, usageKey } : { allowed: false, reason: "limit" };
  } catch (error) {
    console.error("Daily usage protection failed:", String(error?.message || error).slice(0, 300));
    return { allowed: false, reason: "database" };
  }
}

async function consumeGlobalDailyLimit(env, action, dailyLimit) {
  if (!env.DB) return { allowed: false, reason: "database" };
  try {
    await env.DB.prepare(
      "CREATE TABLE IF NOT EXISTS arash_ai_global_daily_usage (usage_key TEXT PRIMARY KEY, used INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL)"
    ).run();
    const utcDay = new Date().toISOString().slice(0, 10);
    const usageKey = action + ":" + utcDay;
    const now = new Date().toISOString();
    const row = await env.DB.prepare(
      "INSERT INTO arash_ai_global_daily_usage (usage_key, used, updated_at) VALUES (?, 1, ?) ON CONFLICT(usage_key) DO UPDATE SET used = used + 1, updated_at = excluded.updated_at WHERE used < ? RETURNING used"
    ).bind(usageKey, now, dailyLimit).first();
    return row ? { allowed: true, used: row.used, usageKey } : { allowed: false, reason: "limit" };
  } catch (error) {
    console.error("Global daily usage protection failed:", String(error?.message || error).slice(0, 240));
    return { allowed: false, reason: "database" };
  }
}

async function refundGlobalDailyLimit(env, usageKey) {
  if (!env.DB || !usageKey) return;
  try {
    await env.DB.prepare(
      "UPDATE arash_ai_global_daily_usage SET used = CASE WHEN used > 0 THEN used - 1 ELSE 0 END, updated_at = ? WHERE usage_key = ?"
    ).bind(new Date().toISOString(), usageKey).run();
  } catch (error) {
    console.error("Global vision quota refund failed:", String(error?.message || error).slice(0, 240));
  }
}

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


// Private owner asset vault. Requires Worker secret ADMIN_PASSWORD and Workers KV binding ASSET_VAULT.
async function handleAdminVault(request, env) {
  const origin = request.headers.get("Origin");
  if (origin !== "https://arashidearashid-afk.github.io") {
    return json({ success: false, error: "مبدأ درخواست مجاز نیست." }, 403);
  }
  const adminPassword = env.ADMIN_PASSWORD || env.OWNER_PANEL_PASSWORD;
  if (!adminPassword) {
    return json({ success: false, error: "رمز مدیر هنوز در Cloudflare تنظیم نشده است." }, 503);
  }

  const contentType = request.headers.get("Content-Type") || "";
  let body = {};
  let form = null;
  try {
    if (contentType.includes("multipart/form-data")) {
      form = await request.formData();
      body = { action: form.get("action"), password: form.get("password") };
    } else {
      body = await request.json();
    }
  } catch (_) {
    return json({ success: false, error: "درخواست قابل خواندن نیست." }, 400);
  }

  const supplied = String(body.password || "");
  if (!supplied || supplied !== adminPassword) {
    return json({ success: false, error: "رمز مدیر نادرست است." }, 401);
  }

  const action = String(body.action || "");
  if (action === "vision-status") {
    return json({ success: true, vision: getVisionStatus(env) });
  }
  if (action === "vision-analyze") {
    const status = getVisionStatus(env);
    if (!status.configured) {
      return json({
        success: false,
        error: "تحلیل تصویری هنوز غیرفعال است؛ ابتدا پلن رایگان Cloudflare را تأیید و سپس قابلیت را صریحاً فعال کن.",
        vision: status
      }, 423);
    }

    let image;
    try {
      image = validateVisionImage({
        image: body.image,
        mimeType: body.mimeType,
        question: body.question
      });
    } catch (error) {
      return json({ success: false, error: String(error?.message || "تصویر معتبر نیست.") }, 400);
    }

    const quota = await consumeGlobalDailyLimit(env, "vision-analyze", VISION_DAILY_REQUEST_LIMIT);
    if (!quota.allowed) {
      return json({
        success: false,
        error: quota.reason === "limit"
          ? "سهمیه تحلیل تصویری مدیر برای امروز تمام شده است."
          : "برای جلوگیری از مصرف ناخواسته، تحلیل تصویری بدون دیتابیس سهمیه اجرا نشد."
      }, quota.reason === "limit" ? 429 : 503);
    }

    try {
      const result = await env.AI.run(ARASH_VISION_MODEL, buildVisionInferenceInput(image));
      return json({
        success: true,
        engine: "ARASH VISUAL BRAIN",
        model: ARASH_VISION_MODEL,
        status: "structured-analysis-complete",
        analysis: result?.answers || {},
        usage: result?.usage || null,
        imageStored: false,
        modelInvocation: true,
        limitations: ["این نسخه دسته‌بندی و ویژگی‌های قابل مشاهده را برمی‌گرداند؛ ماسک پیکسلی، عمق، مش سه‌بعدی و ریگ تولید نمی‌کند."]
      });
    } catch (error) {
      await refundGlobalDailyLimit(env, quota.usageKey);
      console.error("ARASH visual analysis failed:", String(error?.message || error).slice(0, 300));
      return json({
        success: false,
        error: "مدل بینایی پاسخ نداد؛ سهمیه این تلاش برگشت داده شد.",
        diagnostic: String(error?.message || error).slice(0, 180)
      }, 502);
    }
  }
  if (action === "login") {
    return json({ success: true, message: "ورود مدیر تأیید شد." });
  }
  if (action.startsWith("visual-")) {
    return handleVisualMemoryAction(body, form, env);
  }
  if (action.startsWith("learning-")) {
    return handleLearningAction(body, env);
  }
  if (action.startsWith("memory-")) {
    if (action === "memory-init") {
      const quota = await consumeDailyLimit(env, request, "memory-init", 10);
      if (!quota.allowed) {
        return json({ success: false, error: "راه‌اندازی حافظه ممکن نیست؛ سهمیه روزانه یا دیتابیس را بررسی کن." }, quota.reason === "limit" ? 429 : 503);
      }
    }
    return handleMemoryAction(body, env);
  }
  try {

    if (action === "layout-get") {
      if (!env.DB) return json({ success: false, error: "دیتابیس تنظیمات مدیر به Worker متصل نیست." }, 503);
      await env.DB.prepare("CREATE TABLE IF NOT EXISTS arash_site_settings (setting_key TEXT PRIMARY KEY, setting_value TEXT NOT NULL, updated_at TEXT NOT NULL)").run();
      const row = await env.DB.prepare("SELECT setting_value FROM arash_site_settings WHERE setting_key = ?").bind("button-layout-v1").first();
      let layout = {};
      if (row?.setting_value) {
        try { layout = JSON.parse(row.setting_value); } catch (_) {
          return json({ success: false, error: "تنظیمات ذخیره‌شده قابل خواندن نیست." }, 500);
        }
      }
      return json({ success: true, layout });
    }

    if (action === "layout-save") {
      if (!env.DB) return json({ success: false, error: "دیتابیس تنظیمات مدیر به Worker متصل نیست." }, 503);
      const rawLayout = body.layout;
      if (!rawLayout || typeof rawLayout !== "object" || Array.isArray(rawLayout)) {
        return json({ success: false, error: "ساختار تنظیمات جای دکمه‌ها معتبر نیست." }, 400);
      }
      const serialized = JSON.stringify(rawLayout);
      if (serialized.length > 100000) {
        return json({ success: false, error: "حجم تنظیمات بیش از حد مجاز است." }, 413);
      }
      await env.DB.prepare("CREATE TABLE IF NOT EXISTS arash_site_settings (setting_key TEXT PRIMARY KEY, setting_value TEXT NOT NULL, updated_at TEXT NOT NULL)").run();
      const savedAt = new Date().toISOString();
      await env.DB.prepare("INSERT INTO arash_site_settings (setting_key, setting_value, updated_at) VALUES (?, ?, ?) ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value, updated_at = excluded.updated_at").bind("button-layout-v1", serialized, savedAt).run();
      return json({ success: true, savedAt });
    }

    if (!env.ASSET_VAULT) {
      return json({ success: false, error: "فضای ذخیره‌سازی خصوصی هنوز به Worker متصل نشده است." }, 503);
    }

    if (action === "list") {
      const result = await env.ASSET_VAULT.list({ prefix: "uploads/", limit: 500 });
      const files = (result.keys || []).map(item => ({
        key: item.name,
        size: Number(item.metadata?.size || 0),
        uploaded: item.metadata?.uploadedAt || null,
        contentType: item.metadata?.contentType || "application/octet-stream",
        name: item.metadata?.originalName || item.name.split("/").pop()
      }));
      return json({ success: true, files, truncated: !result.list_complete });
    }

    if (action === "upload") {
      const file = form?.get("file");
      if (!file || typeof file.arrayBuffer !== "function") {
        return json({ success: false, error: "فایلی برای بارگذاری انتخاب نشده است." }, 400);
      }
      if (file.size < 1 || file.size > 20 * 1024 * 1024) {
        return json({ success: false, error: "حجم هر فایل باید حداکثر ۲۰ مگابایت باشد." }, 413);
      }
      const originalName = String(file.name || "file").replace(/[\\\\/\\x00-\\x1F]/g, "_").slice(0, 120);
      const contentTypeValue = file.type || "application/octet-stream";
      const key = "uploads/" + Date.now() + "-" + crypto.randomUUID();
      await env.ASSET_VAULT.put(key, await file.arrayBuffer(), {
        metadata: {
          originalName,
          contentType: contentTypeValue,
          size: file.size,
          uploadedAt: new Date().toISOString()
        }
      });
      return json({ success: true, key, name: originalName, size: file.size });
    }

    if (action === "delete") {
      const key = String(body.key || "");
      if (!key.startsWith("uploads/") || key.includes("..")) {
        return json({ success: false, error: "شناسه فایل معتبر نیست." }, 400);
      }
      await env.ASSET_VAULT.delete(key);
      return json({ success: true });
    }

    if (action === "download") {
      const key = String(body.key || "");
      if (!key.startsWith("uploads/") || key.includes("..")) {
        return json({ success: false, error: "شناسه فایل معتبر نیست." }, 400);
      }
      const stored = await env.ASSET_VAULT.getWithMetadata(key, "arrayBuffer");
      if (!stored || !stored.value) {
        return json({ success: false, error: "فایل پیدا نشد." }, 404);
      }
      const headers = new Headers(corsHeaders());
      headers.set("Content-Type", stored.metadata?.contentType || "application/octet-stream");
      headers.set("Cache-Control", "private, no-store");
      headers.set("Content-Disposition", "inline");
      headers.set("X-Content-Type-Options", "nosniff");
      return new Response(stored.value, { headers });
    }

    return json({ success: false, error: "عملیات مدیر شناخته نشد." }, 400);
  } catch (error) {
    console.error("Private asset vault operation failed:", String(error?.message || error).slice(0, 300));
    return json({ success: false, error: "عملیات فایل انجام نشد؛ اتصال فضای ذخیره‌سازی را بررسی کن." }, 500);
  }
}
