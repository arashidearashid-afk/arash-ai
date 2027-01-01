import test from "node:test";
import assert from "node:assert/strict";

import { classifyIntent } from "../src/core/brain.js";
import { CORE_CAPABILITIES, getCoreStatus, resolveProvider } from "../src/core/router.js";
import { getMusicLibrary } from "../src/core/music-library.js";
import { detectMedicalEmergency, prepareMedicalRequest, createMedicalEmergencyReply } from "../src/medical/engine.js";

test("ARASH BRAIN routes image, video, music, translation and medical requests", () => {
  const cases = [
    ["یک تصویر از یک شهر بساز", "image", "art"],
    ["برای من یک فیلم بساز", "video-generate", "video"],
    ["یک آهنگ شاد بساز", "music-plan", "music"],
    ["این متن را ترجمه کن", "translate", "chat"],
    ["علائم بیماری چیست؟", "doctor", "doctor"],
    ["کمک‌های اولیه برای سوختگی", "nurse", "nurse"]
  ];

  for (const [prompt, action, workspace] of cases) {
    const route = classifyIntent(prompt);
    assert.equal(route.action, action, prompt);
    assert.equal(route.workspace, workspace, prompt);
    assert.ok(route.confidence > 0);
  }
});

test("ARASH BRAIN safely defaults to chat and handles empty input", () => {
  assert.equal(classifyIntent("یک موضوع نامشخص").action, "chat");
  assert.equal(classifyIntent("   ").reason, "empty-input");
});

test("provider registry exposes every declared capability", () => {
  for (const key of ["brain", "chat", "translate", "image", "video", "music", "animation", "voice", "discovery"]) {
    assert.ok(CORE_CAPABILITIES[key], key);
    assert.equal(resolveProvider(key, { AI: {} }).supported, true, key);
  }
});

test("free local configuration does not pretend external media adapters are connected", () => {
  const status = getCoreStatus({ AI: {} });
  const byName = Object.fromEntries(status.map(item => [item.capability, item]));
  assert.equal(byName.brain.status, "ready");
  assert.equal(byName.chat.configured, true);
  assert.equal(byName.translate.configured, true);
  assert.equal(byName.video.configured, true);
  assert.equal(byName.video.readyForUse, true);
  assert.equal(byName.video.provider, "arash-local-browser-video-renderer");
  assert.equal(byName.music.configured, true);
  assert.equal(byName.music.readyForUse, true);
  assert.equal(byName.music.provider, "arash-local-browser-synth");
  assert.equal(byName.animation.configured, false);
  assert.equal(byName.voice.configured, true); // Browser-native speech is available when supported by the client.
});

test("music library has unique IDs and valid tempo ranges", () => {
  const library = getMusicLibrary();
  assert.ok(library.genres.length >= 8);
  assert.ok(library.instruments.length >= 8);
  for (const group of ["genres", "instruments", "supportedLanguages", "vocalDirections", "moods", "mixProfiles"]) {
    const ids = library[group].map(item => item.id);
    assert.equal(new Set(ids).size, ids.length, group + " IDs must be unique");
  }
  for (const genre of library.genres) {
    assert.equal(genre.tempoBpm.length, 2, genre.id);
    assert.ok(genre.tempoBpm[0] > 0 && genre.tempoBpm[0] < genre.tempoBpm[1], genre.id);
  }
  assert.ok(library.audioAssetRules.length > 0);
});

 
test("ARASH ANIMATION creates a bounded scene plan without claiming rendered output", async () => {
  const { createAnimationPlan } = await import("../src/animation/engine.js");
  const plan = createAnimationPlan({ prompt: "A small robot waves", durationSeconds: 12, motion: "talk" });
  assert.equal(plan.engine, "ARASH ANIMATION ENGINE");
  assert.equal(plan.status, "planned");
  assert.equal(plan.scenes.reduce((sum, scene) => sum + scene.durationSeconds, 0), 12);
  assert.equal(plan.render.enabled, false);
  assert.equal(plan.input.motion, "talk");
});

test("ARASH ANIMATION rejects invalid requests", async () => {
  const { createAnimationPlan } = await import("../src/animation/engine.js");
  assert.throws(() => createAnimationPlan({ prompt: "" }), /توضیح/);
  assert.throws(() => createAnimationPlan({ prompt: "test", durationSeconds: 100 }), /مدت/);
});

test("ARASH vocal tokenizer handles Latin, Persian and CJK lyric scripts", async () => {
  const { phonemeUnits } = await import("../src/music/engine.js");
  const latin = phonemeUnits("shine together", "en");
  const persian = phonemeUnits("سلام دنیا", "fa");
  const japanese = phonemeUnits("こんにちは", "ja");
  assert.ok(latin.length > 0);
  assert.ok(persian.length > 0);
  assert.ok(japanese.length > 0);
  assert.ok(latin.every(unit => Array.isArray(unit.formants) && unit.formants.length === 3));
  assert.ok(persian.every(unit => Array.isArray(unit.formants) && unit.formants.length === 3));
});

test("ARASH vocal schedule respects punctuation pauses and fits the track", async () => {
  const { phonemeUnits, createVocalSchedule } = await import("../src/music/engine.js");
  const units = phonemeUnits("Hello, world! سلام دنیا", "both");
  const schedule = createVocalSchedule(units, { duration: 12, secondsPerSyllable: 0.3 });
  assert.ok(schedule.length > 4);
  assert.ok(schedule.every(item => item.start >= 0 && item.duration > 0));
  assert.ok(schedule.every(item => item.start + item.duration < 12));
  const comma = units.findIndex(item => item.pause);
  assert.ok(comma >= 0);
  assert.ok(units.some(item => item.text === "سلا" || item.text === "سل"));
});

test("ARASH vocal tokenizer handles accented Latin text and ignores bracketed directions", async () => {
  const { phonemeUnits } = await import("../src/music/engine.js");
  const units = phonemeUnits("[Verse] corazón, été!");
  assert.ok(units.length > 0);
  assert.ok(units.every(unit => unit.text !== "Verse"));
  assert.ok(units.some(unit => unit.voiced));
  assert.ok(units.some(unit => unit.pause));
});

test("ARASH local music engine exposes offline WAV generation without a provider adapter", async () => {
  const { generateMusicWav } = await import("../src/music/engine.js");
  assert.equal(typeof generateMusicWav, "function");
  // Node has no OfflineAudioContext; the browser-only engine must fail clearly rather than call a paid API.
  await assert.rejects(() => generateMusicWav({ prompt: "original test", style: "pop" }), /مرورگر از تولید صوت آفلاین پشتیبانی نمی‌کند/);
});

test("ARASH local music video engine exposes browser recording capability", async () => {
  const { createMusicVideo } = await import("../src/music/video.js");
  assert.equal(typeof createMusicVideo, "function");
  await assert.rejects(
    () => createMusicVideo(new Blob(["audio"]), "test"),
    /ضبط ویدئو در این مرورگر پشتیبانی نمی‌شود/
  );
});


test("ARASH medical engine detects emergency red flags and provides immediate escalation", () => {
 const result=prepareMedicalRequest({role:"doctor",prompt:"درد شدید قفسه سینه دارم و نفس کم می‌آورم"});
 assert.equal(result.emergency.emergency,true);
 assert.ok(result.emergency.redFlags.some(item=>item.id==="cardiac"));
 assert.match(createMedicalEmergencyReply(result.emergency.redFlags),/اورژانس/);
});
test("ARASH medical engine does not escalate explicitly denied symptoms",()=>{
 assert.equal(detectMedicalEmergency("درد قفسه سینه ندارم و تنگی نفس ندارم").emergency,false);
});
test("ARASH medical engine validates age, role and input length",()=>{
 assert.equal(prepareMedicalRequest({role:"nurse",prompt:"مراقبت از زخم",age:"42"}).role,"nurse");
 assert.throws(()=>prepareMedicalRequest({prompt:"سؤال",age:"999"}),/سن/);
 assert.throws(()=>prepareMedicalRequest({prompt:""}),/شرح سؤال/);
});
test("ARASH medical engine builds role-specific safety prompts",()=>{
 assert.match(prepareMedicalRequest({role:"doctor",prompt:"سردرد دارم"}).systemPrompt,/diagnose/);
 assert.match(prepareMedicalRequest({role:"nurse",prompt:"کمک اولیه"}).systemPrompt,/first-aid/);
});


test("ARASH medical red-flag matrix covers breathing, stroke, poisoning, pregnancy and severe abdominal pain", () => {
  const cases = [
    ["تنگی نفس دارم", "breathing"],
    ["ناگهان یک طرف صورتم افتاده", "stroke"],
    ["I may have overdosed on pills", "poisoning"],
    ["I am pregnant and bleeding", "pregnancy"],
    ["sudden severe abdominal pain", "abdominal"],
    ["Schlaganfall symptoms with sudden numbness", "stroke"],
    ["Atemnot", "breathing"]
  ];
  for (const [prompt, expected] of cases) {
    const result = detectMedicalEmergency(prompt);
    assert.equal(result.emergency, true, prompt);
    assert.ok(result.redFlags.some(flag => flag.id === expected), prompt);
  }
});

test("ARASH medical red-flag matrix respects common Persian and English negation", () => {
  const cases = [
    "درد قفسه سینه ندارم",
    "تنگی نفس ندارم",
    "I do not have chest pain",
    "No shortness of breath"
  ];
  for (const prompt of cases) {
    assert.equal(detectMedicalEmergency(prompt).emergency, false, prompt);
  }
});

test("ARASH medical request bounds duration and preserves age context", () => {
  const result = prepareMedicalRequest({
    role: "doctor",
    prompt: "برای سردرد چه اطلاعاتی لازم است؟",
    age: "28",
    duration: "از دیروز"
  });
  assert.match(result.userPrompt, /Age: 28/);
  assert.match(result.userPrompt, /Duration: از دیروز/);
  assert.ok(result.systemPrompt.includes("Never claim"));
});

test("ARASH local video engine validates prompt and duration before browser rendering", async () => {
  const { renderPromptVideo } = await import("../src/video/local-renderer.js");
  await assert.rejects(() => renderPromptVideo({ prompt: "" }), /توضیح/);
  await assert.rejects(() => renderPromptVideo({ prompt: "x".repeat(241) }), /۲۴۰/);
});

test("ARASH unified learning architecture reports honest no-execution boundaries", async () => {
  const { getLearningArchitectureStatus, createLearningPipelinePlan } = await import("../src/core/learning-architecture.js");
  const status = getLearningArchitectureStatus({ env: {}, visionStatus: { configured: false, model: "@cf/cloudflare/clef-2" } });
  assert.equal(status.status, "foundation-connected");
  assert.equal(status.modelInvocation, false);
  assert.equal(status.trainingExecuted, false);
  assert.equal(status.safety.automaticImageStorage, false);
  assert.equal(status.stages.find(item => item.id === "production-inference").status, "not-connected");
  const plan = createLearningPipelinePlan({ modality: "vision" });
  assert.equal(plan.status, "plan-only");
  assert.equal(plan.executionStarted, false);
  assert.equal(plan.steps.length, 7);
  assert.throws(() => createLearningPipelinePlan({ modality: "unknown" }), /حوزه/);
});

test("ARASH learning registry lists every persisted experimental animation model truthfully", async () => {
  const { LEARNED_MODELS, getLearningCurriculum } = await import("../src/core/learning-registry.js");
  const { existsSync } = await import("node:fs");
  const models = Object.values(LEARNED_MODELS);
  assert.equal(models.length, 6);
  for (const entry of models) {
    assert.equal(entry.status, "trained-experimental", entry.id);
    assert.ok(existsSync(entry.checkpoint), "missing checkpoint: " + entry.checkpoint);
    assert.ok(existsSync(entry.metrics), "missing metrics: " + entry.metrics);
    assert.equal(entry.runtime.integrated, false, entry.id + " must not claim runtime integration");
    assert.ok(entry.limitations.length > 0, entry.id + " must disclose limitations");
  }
  const curriculum = getLearningCurriculum();
  assert.equal(curriculum.length, 10);
  assert.equal(curriculum.find(item => item.id === "character-assembly").status,
    "asset-pipeline-validation-in-progress; neural assembly-not-trained");
});
