// ARASH BRAIN: deterministic intent router.
// It selects an existing capability; it does not pretend an unconnected model exists.
const RULES = [\n  { action: "crew", workspace: "chat", patterns: [/چند عامل|گروهی بررسی|گروه هوشمند|تیم هوشمند|چند متخصص|multi.?agent|agent team|crew review/i] },\n  { action: "web-search", workspace: "chat", patterns: [/جستجو(?:ی)? (?:وب|اینترنت)|در اینترنت بگرد|در وب بگرد|منابع آنلاین|search the web|web search|look up online/i] },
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
