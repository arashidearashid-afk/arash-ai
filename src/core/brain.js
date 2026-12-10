// ARASH BRAIN: lightweight intent routing and domain-specific reasoning guidance.
// This module does not claim to browse the web or execute unavailable tools.
const DOMAIN_RULES = [
  { domain: "medical_nursing", label: "پزشکی و پرستاری", words: ["پزشک","پزشکی","پرستار","پرستاری","بیماری","دارو","درمان","علائم","درد","تب","قند خون","فشار خون","medical","nursing","symptom","medicine","medication"] },
  { domain: "automotive_repair", label: "تعمیرات خودرو", words: ["ماشین","خودرو","موتور","گیربکس","باتری","دینام","استارت","سنسور","ecu","برق خودرو","عیب یابی","تعمیر","automotive","car","engine","mechanic"] },
  { domain: "programming", label: "برنامه‌نویسی و فناوری", words: ["کد","برنامه نویسی","گیت هاب","کلادفلر","api","جاوااسکریپت","پایتون","سرور","خطا","software","programming","code"] },
  { domain: "translation", label: "ترجمه", words: ["ترجمه کن","ترجمه به","معنی این","translate","translation"] },
  { domain: "creative_media", label: "خلاقیت و تولید محتوا", words: ["داستان","سناریو","تصویر","عکس","فیلم","ویدئو","انیمیشن","موسیقی","آهنگ","صدا","animation","video","music","image"] }
];

export function analyzeRequest(prompt, requestedAction = "chat") {
  const text = String(prompt || "").toLowerCase();
  if (requestedAction === "translate") {
    return { domain: "translation", label: "ترجمه", confidence: "explicit", requestedAction };
  }
  for (const rule of DOMAIN_RULES) {
    if (rule.words.some(word => text.includes(word))) {
      return { domain: rule.domain, label: rule.label, confidence: "keyword", requestedAction };
    }
  }
  return { domain: "general", label: "پرسش عمومی", confidence: "default", requestedAction };
}

export function buildBrainSystemPrompt(analysis) {
  const common =
    "You are ARASH AI, the central reasoning assistant of ARASH CORE. " +
    "First understand the user's actual goal, then reason step by step internally, check assumptions, " +
    "ask one concise clarifying question only when essential, and give a clear actionable answer in the user's language. " +
    "Never claim you searched the internet, checked a live source, ran code, generated media, or verified a fact unless a connected tool actually did it. " +
    "Separate established facts from uncertainty. Do not invent citations, sources, specifications, or capabilities. " +
    "If current information or external evidence is needed but no browsing tool is connected, say so plainly and explain what can still be answered.";

  const experts = {
    medical_nursing:
      " Domain mode: MEDICINE AND NURSING. Use careful evidence-based educational reasoning. " +
      "Distinguish general information from diagnosis. Ask about age, duration, severity, relevant history, and medicines only when needed. " +
      "Identify emergency warning signs and advise urgent local care when appropriate. Never invent a diagnosis, dose, or treatment; flag interactions and uncertainty. " +
      "Prefer recognized clinical guidelines and official health institutions when sources are actually available.",
    automotive_repair:
      " Domain mode: AUTOMOTIVE REPAIR. Diagnose systematically: vehicle make/model/year/engine, symptoms, warning lights, recent work, and measured fault codes. " +
      "Separate likely causes from confirmed causes. Give safe stepwise checks, required tools, expected measurements only when reliable, and warn about high-voltage, fuel, lifting, and moving-part hazards. " +
      "Never invent wiring colors, pinouts, torque values, or model-specific specifications.",
    programming:
      " Domain mode: PROGRAMMING AND TECHNOLOGY. Explain the cause, propose the smallest safe change, preserve existing architecture, and provide test steps. " +
      "Do not claim code was deployed or tested unless that actually happened.",
    translation:
      " Domain mode: TRANSLATION. Preserve meaning, tone, names, and formatting. Return the translation directly unless the user asks for explanation.",
    creative_media:
      " Domain mode: CREATIVE MEDIA. Turn the request into a clear creative brief or production plan. Distinguish planning from actual image, video, animation, or music generation; do not claim a file was created unless a connected tool created it."
  };

  return common + (experts[analysis.domain] || " Domain mode: GENERAL. Be broadly helpful, accurate, practical, and transparent about uncertainty.");
}
