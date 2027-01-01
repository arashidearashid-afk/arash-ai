// ARASH BRAIN: deterministic intent router plus a truthful learned-model registry.
import { getLearnedModelRegistry } from "./learning-registry.js";

export function getBrainLearningStatus() {
  return getLearnedModelRegistry();
}

// It selects an existing capability; it does not pretend an unconnected model exists.
const RULES = [
  { action: "character-build", workspace: "animation", patterns: [/شخصیت.{0,20}(بساز|طراحی|مدل)|کاراکتر.{0,20}(بساز|طراحی|مدل)|ساخت.{0,15}(شخصیت|کاراکتر)|create.{0,20}character|character.{0,20}(build|create|design)/i] },
  { action: "animation-plan", workspace: "animation", patterns: [/انیمیشن|متحرک|کارتون|انیمه|anime|cartoon|animation|animate/i] },
  { action: "music-plan", workspace: "music", patterns: [/آهنگ|موسیقی|ترانه|سرود|ملودی|بیت|موزیک|song|music|lyrics|melody|beat/i] },
  { action: "video-generate", workspace: "video", patterns: [/فیلم|ویدئو|ویدیو|کلیپ|movie|video|clip/i] },
  { action: "image", workspace: "art", patterns: [/عکس|تصویر|پوستر|نقاشی|تصویرسازی|image|picture|poster|illustration|draw/i] },
  { action: "translate", workspace: "chat", patterns: [/ترجمه|ترجمه کن|به انگلیسی|به فارسی|translate|translation/i] },
  { action: "doctor", workspace: "doctor", patterns: [/پزشک|دکتر|علائم|بیماری|دارو|تشخیص|medical|symptom|medicine|doctor/i] },
  { action: "nurse", workspace: "nurse", patterns: [/پرستار|کمک اولیه|مراقبت|زخم|سوختگی|first aid|nursing|wound|burn/i] },
  { action: "chat", workspace: "chat", patterns: [/چت|گفتگو|سؤال|سوال|مشورت|توضیح|chat|ask|explain|help/i] }
];

export function classifyIntent(input) {
  const prompt = String(input || "").trim();
  if (!prompt) return { action: "chat", workspace: "chat", confidence: 0, reason: "empty-input" };
  for (const rule of RULES) {
    if (rule.patterns.some(pattern => pattern.test(prompt))) {
      return {
        action: rule.action,
        workspace: rule.workspace,
        confidence: 0.92,
        reason: "matched-capability-keywords"
      };
    }
  }
  return { action: "chat", workspace: "chat", confidence: 0.65, reason: "safe-default-chat" };
}
