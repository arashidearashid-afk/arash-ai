// ARASH ENGINE REGISTRY — honest capability map and provider-neutral job planner.
// This module does not claim that a plan is a rendered image, audio track, animation or video.
const ENGINES = Object.freeze({
  brain: { name: "ARASH BRAIN", kind: "router", stage: "prototype", output: "intent-route" },
  world: { name: "ARASH WORLD", kind: "scene-planner", stage: "foundation", output: "editable-scene-spec" },
  character: { name: "ARASH CHARACTER", kind: "character-design", stage: "specification", output: "character-sheet-spec" },
  animation: { name: "ARASH ANIMATION", kind: "animation-planner", stage: "prototype", output: "animation-plan" },
  image: { name: "ARASH IMAGE", kind: "image-generator-and-editor", stage: "provider-required", output: "image-file" },
  video: { name: "ARASH AI VIDEO", kind: "video-generator", stage: "provider-required", output: "video-file" },
  movie: { name: "ARASH MOVIE", kind: "film-orchestrator", stage: "foundation", output: "movie-project-manifest" },
  music: { name: "ARASH MUSIC", kind: "audio-generator", stage: "library-only", output: "audio-file" },
  voice: { name: "ARASH VOICE", kind: "speech-generator", stage: "browser-limited", output: "audio-file" },
  medical: { name: "ARASH MEDICAL ASSIST", kind: "text-assistant", stage: "text-guidance", output: "medical-guidance" },
  chat: { name: "ARASH CHAT", kind: "text-assistant", stage: "provider-connected", output: "text" },
  translate: { name: "ARASH TRANSLATE", kind: "text-assistant", stage: "provider-connected", output: "text" }
});

const REQUESTS = Object.freeze({
  world: new Set(["scene", "animation"]),
  character: new Set(["character-design"]),
  animation: new Set(["animation"]),
  image: new Set(["image", "image-edit"]),
  video: new Set(["video"]),
  movie: new Set(["movie-project"]),
  music: new Set(["audio"]),
  voice: new Set(["audio"])
});

export function listEngineCapabilities() {
  return Object.entries(ENGINES).map(([id, value]) => ({ id, ...value }));
}

export function getEngineCapability(id) {
  return ENGINES[id] ? { id, ...ENGINES[id] } : null;
}

export function createGenerationJob(input = {}) {
  const engineId = String(input.engine || "").trim().toLowerCase();
  const capability = ENGINES[engineId];
  if (!capability) throw new TypeError("موتور درخواستی شناخته نشد.");
  const output = String(input.output || "").trim().toLowerCase();
  if (!REQUESTS[engineId]?.has(output)) {
    throw new TypeError("نوع خروجی با موتور انتخاب‌شده سازگار نیست.");
  }
  const prompt = String(input.prompt || "").trim();
  if (!prompt) throw new TypeError("توضیح پروژه خالی است.");
  if (prompt.length > 5000) throw new RangeError("توضیح پروژه حداکثر ۵۰۰۰ نویسه باشد.");

  const options = input.options && typeof input.options === "object" && !Array.isArray(input.options)
    ? input.options : {};
  const aspectRatio = ["16:9", "9:16", "1:1", "4:3"].includes(options.aspectRatio)
    ? options.aspectRatio : "16:9";
  const quality = ["480p", "hd", "fhd", "4k"].includes(options.quality)
    ? options.quality : "hd";
  const durationSeconds = Number.isFinite(Number(options.durationSeconds))
    ? Math.max(1, Math.min(600, Math.floor(Number(options.durationSeconds)))) : 10;

  return {
    engine: capability.name,
    engineId,
    status: "queued-for-provider",
    output,
    prompt,
    options: { aspectRatio, quality, durationSeconds },
    execution: {
      submitted: false,
      provider: null,
      jobId: null,
      artifactUrl: null
    },
    message: "درخواست اعتبارسنجی شد؛ هنوز به موتور رندر یا تولید فایل متصل و اجرا نشده است."
  };
}
