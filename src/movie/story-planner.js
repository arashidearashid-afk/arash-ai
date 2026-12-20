// ARASH STORY — deterministic Persian/English film beat planner.
// Produces an editable screenplay outline; it does not generate media or claim LLM understanding.
const splitStory = (value) => value
  .replace(/\s*(?:سپس|بعد از آن|بعدش|و بعد)\s*/g, ". ")
  .split(/[.!؟?؛;\n]+/)
  .map(part => part.trim().replace(/^[،,:\-\s]+|[،,:\-\s]+$/g, ""))
  .filter(Boolean);

const has = (text, words) => words.some(word => text.includes(word));

function detectAction(text) {
  if (has(text, ["می‌جنگد", "جنگ", "مبارزه", "fight", "battle"])) return "fight";
  if (has(text, ["سوار هواپیما", "پرواز", "هواپیما", "flies", "airplane", "flight"])) return "travel";
  if (has(text, ["سیل", "غرق", "نجات", "flood", "rescue", "drowning"])) return "rescue";
  if (has(text, ["می‌دود", "دویدن", "فرار", "run", "chase"])) return "run";
  if (has(text, ["راه می‌رود", "قدم می‌زند", "walk", "เดิน"])) return "walk";
  if (has(text, ["صحبت", "حرف می‌زند", "گفت", "talk", "speaks"])) return "dialogue";
  if (has(text, ["می‌رسد", "ورود", "arrives", "enters"])) return "arrival";
  return "general";
}

function detectLocation(text) {
  if (has(text, ["آمریکا", "فرودگاه", "هواپیما", "airport", "plane"])) return "airport-or-flight";
  if (has(text, ["سیل", "رودخانه", "دریا", "آب", "flood", "river", "sea"])) return "water";
  if (has(text, ["جنگل", "درخت", "forest", "woods"])) return "forest";
  if (has(text, ["کوه", "کوهستان", "mountain"])) return "mountain";
  if (has(text, ["شهر", "خیابان", "ساختمان", "city", "street"])) return "city";
  return "unspecified";
}

function detectCharacters(text) {
  const people = [];
  if (has(text, ["مرد", "پسر", "مردی", "پسرکی", "man", "boy"])) people.push("male");
  if (has(text, ["زن", "دختر", "زنی", "دختری", "woman", "girl"])) people.push("female");
  if (has(text, ["کودک", "بچه", "child", "kid"])) people.push("child");
  if (has(text, ["بتمن", "batman"])) people.push("batman");
  if (has(text, ["جوکر", "joker"])) people.push("joker");
  return [...new Set(people.length ? people : ["unspecified"])];
}

export function buildStoryPlan(input = {}) {
  const story = String(input.story ?? input.prompt ?? "").trim();
  if (!story) throw new TypeError("داستان فیلم را وارد کن.");
  if (story.length > 10000) throw new RangeError("داستان حداکثر ۱۰۰۰۰ نویسه باشد.");

  const beats = splitStory(story);
  if (!beats.length) throw new TypeError("متن داستان قابل‌خواندن نیست.");
  const maxScenes = Math.max(1, Math.min(20, Number.isInteger(input.maxScenes) ? input.maxScenes : 8));
  const selected = beats.slice(0, maxScenes);
  const sceneCount = selected.length;
  const durationSeconds = Number.isInteger(input.durationSeconds) ? input.durationSeconds : Math.max(10, sceneCount * 5);
  if (durationSeconds < sceneCount * 2 || durationSeconds > 600) {
    throw new RangeError("مدت فیلم باید حداقل دو ثانیه برای هر صحنه و حداکثر ۶۰۰ ثانیه باشد.");
  }
  const base = Math.floor(durationSeconds / sceneCount);
  const remainder = durationSeconds % sceneCount;

  const scenes = selected.map((description, index) => {
    const action = detectAction(description.toLowerCase());
    const characters = detectCharacters(description.toLowerCase());
    return {
      sceneNumber: index + 1,
      sceneId: "arash_scene_" + String(index + 1).padStart(3, "0"),
      description,
      durationSeconds: base + (index < remainder ? 1 : 0),
      location: detectLocation(description.toLowerCase()),
      action,
      characters,
      camera: index === 0 ? "establishing-wide" : action === "dialogue" ? "medium-dialogue" : action === "fight" ? "dynamic-action" : "story-medium",
      continuityGroup: characters.join("+")
    };
  });

  return {
    engine: "ARASH STORY",
    version: "0.1.0",
    status: "screenplay-outline-ready",
    source: { language: /[\u0600-\u06FF]/.test(story) ? "fa" : "en", characterCount: story.length },
    sceneCount,
    scenes,
    notes: [
      "این نسخه متن را با قواعد مشخص به طرح صحنه تبدیل می‌کند؛ هنوز مدل زبانی کامل برای فهم داستان نیست.",
      "شخصیت‌ها و لوکیشن‌ها برچسب اولیه‌اند و هنوز مدل سه‌بعدی یا ویدیوی واقعی تولید نشده است."
    ]
  };
}
