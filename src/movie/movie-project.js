// ARASH MOVIE — film project orchestrator and render manifest builder.
// Planning only: provider dispatch, asset generation, rendering and MP4 delivery are not connected yet.
import { buildStoryPlan } from "./story-planner.js";

const RATIOS = new Set(["16:9", "9:16", "1:1", "4:3"]);
const STYLES = new Set(["realistic", "3d", "cartoon", "anime", "cinematic"]);
const QUALITIES = new Set(["480p", "hd", "fhd", "4k"]);
const DIMENSIONS = {
  "480p": [854, 480],
  hd: [1280, 720],
  fhd: [1920, 1080],
  "4k": [3840, 2160]
};

function dimensionsFor(quality, ratio) {
  let [width, height] = DIMENSIONS[quality];
  if (ratio === "9:16") [width, height] = [height, width];
  if (ratio === "1:1") width = height = Math.min(width, height);
  if (ratio === "4:3") {
    const longEdge = Math.max(width, height);
    width = Math.floor(longEdge / 4) * 4;
    height = width * 3 / 4;
  }
  return { width, height };
}

export function createMovieProject(input = {}) {
  const aspectRatio = String(input.aspectRatio || "16:9");
  const quality = String(input.quality || "480p").toLowerCase();
  const style = String(input.style || "cinematic").toLowerCase();
  const fps = Number.isInteger(input.fps) ? input.fps : 24;
  if (!RATIOS.has(aspectRatio)) throw new TypeError("نسبت تصویر فیلم معتبر نیست.");
  if (!QUALITIES.has(quality)) throw new TypeError("کیفیت فیلم معتبر نیست.");
  if (!STYLES.has(style)) throw new TypeError("سبک فیلم معتبر نیست.");
  if (![24, 25, 30].includes(fps)) throw new TypeError("نرخ فریم باید ۲۴، ۲۵ یا ۳۰ باشد.");

  const storyPlan = buildStoryPlan({
    story: input.story ?? input.prompt,
    durationSeconds: input.durationSeconds,
    maxScenes: input.maxScenes
  });
  const durationSeconds = storyPlan.scenes.reduce((sum, scene) => sum + scene.durationSeconds, 0);
  const { width, height } = dimensionsFor(quality, aspectRatio);
  const totalFrames = durationSeconds * fps;

  return {
    projectId: "arash_movie_" + storyPlan.source.characterCount + "_" + durationSeconds,
    engine: "ARASH MOVIE",
    version: "0.1.0",
    status: "project-plan-ready",
    input: { aspectRatio, quality, style, fps, durationSeconds },
    screenplay: storyPlan,
    timeline: {
      totalFrames,
      scenes: storyPlan.scenes.map((scene, index) => ({
        sceneId: scene.sceneId,
        startFrame: storyPlan.scenes.slice(0, index).reduce((sum, prior) => sum + prior.durationSeconds * fps, 0) + 1,
        endFrame: storyPlan.scenes.slice(0, index + 1).reduce((sum, prior) => sum + prior.durationSeconds * fps, 0)
      }))
    },
    renderManifest: {
      output: { format: "mp4", codec: "h264", width, height, fps },
      requiredStages: ["story", "characters", "world", "action", "camera", "audio", "edit", "render"],
      stages: {
        story: "planned",
        characters: "specification-only",
        world: "specification-only",
        action: "specification-only",
        camera: "planned",
        audio: "not-generated",
        edit: "not-rendered",
        render: "not-connected"
      },
      execution: { submitted: false, provider: null, jobId: null, artifactUrl: null }
    },
    limitations: [
      "این خروجی پروژه و برنامه تولید فیلم است، نه فایل MP4.",
      "برای تکمیل تولید باید مولد شخصیت/محیط/حرکت، صدا، تدوین و رندر به صف اجرای واقعی متصل شوند.",
      "کیفیت 4K فقط مشخصات خروجی است و تا فراهم شدن سخت‌افزار مناسب تضمین رندر نیست."
    ]
  };
}
