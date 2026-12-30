import { getAnimationLearningCurriculum } from "./learning-curriculum.js";
// ARASH ANIMATION RESEARCH & LEARNING ENGINE
// Collects public technical documentation, summarizes actionable methods,
// and stores versioned research notes in D1. It does NOT train model weights.
const SOURCES = [
  {
    id: "genra-rigged-animation",
    name: "GenRA",
    url: "https://raw.githubusercontent.com/MacPaw/GenRA/main/README.md",
    focus: "LLM-driven keyframe animation for an existing rigged 3D character"
  },
  {
    id: "ai4animation-python",
    name: "AI4AnimationPy",
    url: "https://raw.githubusercontent.com/facebookresearch/ai4animationpy/main/README.md",
    focus: "Neural character animation, motion processing, training and inference"
  },
  {
    id: "animato-text-to-animation",
    name: "Animato",
    url: "https://raw.githubusercontent.com/otdnnc/Animato/main/README.md",
    focus: "Text-to-animation for an existing rigged character using Blender automation"
  },
  {
    id: "comfyui-animoflow",
    name: "ComfyUI AnimoFlow",
    url: "https://raw.githubusercontent.com/AnimoFlow/comfyui-animoflow/main/README.md",
    focus: "Text-to-motion models, rigging, cleanup and export pipeline"
  },
  {
    id: "blender-rigify",
    name: "Blender Rigify",
    url: "https://raw.githubusercontent.com/blender/blender/main/scripts/addons_core/rigify/README.md",
    focus: "Production character rig generation, controls, deformation and animation-ready skeletons"
  },
  {
    id: "makehuman-community",
    name: "MakeHuman",
    url: "https://raw.githubusercontent.com/makehumancommunity/makehuman/master/README.md",
    focus: "Human body generation, proportion controls, mesh topology, materials and export for character pipelines"
  },
  {
    id: "mb-lab",
    name: "MB-Lab",
    url: "https://raw.githubusercontent.com/animate1978/MB-Lab/master/README.md",
    focus: "Parametric human character creation, facial/body shape, materials and rigging inside Blender"
  },
  {
    id: "mesh2motion",
    name: "Mesh2Motion",
    url: "https://raw.githubusercontent.com/mesh2motion/mesh2motion/main/README.md",
    focus: "Browser-based 3D character auto-rigging and animation workflow; verify repository availability and license"
  }
];

const MAX_SOURCE_CHARS = 4000;
const MAX_SUMMARY_CHARS = 7000;

export async function researchAnimationKnowledge({ db, summarize }) {
  if (!db) throw new Error("D1 database is not connected.");
  if (typeof summarize !== "function") throw new Error("A configured text model is required for research synthesis.");
  await ensureResearchTable(db);

  const collected = await Promise.all(SOURCES.map(async source => {
    try {
      const response = await fetch(source.url, {
        headers: { "Accept": "text/plain", "User-Agent": "ARASH-AI-Animation-Research/1.0" },
        signal: AbortSignal.timeout(18000)
      });
      if (!response.ok) throw new Error("HTTP " + response.status);
      const text = (await response.text()).slice(0, MAX_SOURCE_CHARS);
      if (!text.trim()) throw new Error("Empty document");
      return { ...source, status: "collected", text };
    } catch (error) {
      return { ...source, status: "unavailable", error: String(error?.message || error).slice(0, 180) };
    }
  }));

  const available = collected.filter(item => item.status === "collected");
  if (!available.length) {
    return { success: false, engine: "ARASH ANIMATION RESEARCH", status: "sources-unavailable",
      checkedAt: new Date().toISOString(), sources: collected.map(({id,name,url,status,error}) => ({id,name,url,status,error})) };
  }

  const curriculum = getAnimationLearningCurriculum();
  const curriculumBrief = curriculum.map(domain =>
    domain.id + " | " + domain.name + " | skills: " + domain.skills.join(", ") + " | acceptance: " + domain.acceptance
  ).join("\n");
  const researchPrompt = "ARASH PRODUCTION CURRICULUM (use this as the required capability map; do not claim any capability is learned without evidence):\n" + curriculumBrief + "\n\n" + available.map(item =>
    "SOURCE: " + item.name + "\nFOCUS: " + item.focus + "\nURL: " + item.url + "\nDOCUMENT:\n" + item.text
  ).join("\n\n================ SOURCE BREAK ================\n\n");

  const synthesis = await summarize([
    {
      role: "system",
      content: [
        "You are ARASH Animation Research Engineer.",
        "Analyze only the supplied public technical documentation. Do not invent capabilities, benchmarks, APIs, free tiers, or compatibility.",
        "Write concise Persian technical notes under these headings:",
        "1) روش واقعی هر پروژه",
        "2) ورودی‌ها و خروجی‌های لازم",
        "3) نیازمندی سخت‌افزار و نرم‌افزار",
        "4) محدودیت‌ها و مجوز استفاده (if not stated, say unknown)",
        "5) چه بخش‌هایی را می‌توان با معماری ARASH تطبیق داد",
        "6) آزمایش بعدی قابل‌اندازه‌گیری برای هر حوزه از نقشه قابلیت ARASH",
        "7) وابستگی‌های فنی و ترتیب اجرای حوزه‌ها",
        "8) شواهد لازم برای تأیید واقعی هر قابلیت؛ صرف وجود فایل یا موفقیت workflow را یادگیری حساب نکن",
        "Separate documented facts from your recommendations. Never claim ARASH has connected to or executed these projects.",
        "CRITICAL: distinguish primitive procedural geometry, reusable authored assets, parametric character generators, motion retargeting, and neural generative models. They are different technologies.",
        "For each source, identify whether it can create a complete high-quality asset from scratch or only rig/animate an existing asset. Never describe a rigging tool as a character generator.",
        "Prioritize a zero-cost CPU/cloud-CPU-compatible prototype path, but explicitly flag GPU/model-weight requirements and any commercial/non-commercial license restrictions. Never assume a hosted free GPU is available.",
        "Design measurable practical exercises for five deliverables: realistic human girl, mountain landscape, passenger aircraft, road vehicle, and dense natural forest. Each exercise must specify input assets, build steps, render output, objective checks, and visual approval gate.",
        "Recommend replacing primitive-only output with a hybrid pipeline: licensed high-quality base assets or parametric generators, detailed materials, rigging/retargeting, scene assembly, and automatic QA. Do not claim that reading documentation trains model weights."
      ].join("\n")
    },
    { role: "user", content: researchPrompt }
  ]);
  const note = String(synthesis?.text || "").trim().slice(0, MAX_SUMMARY_CHARS);
  if (!note) throw new Error("Research synthesis returned no usable text.");

  const now = new Date().toISOString();
  const researchId = crypto.randomUUID();
  await db.prepare(
    "INSERT INTO arash_animation_research (research_id, title, summary, sources_json, created_at) VALUES (?, ?, ?, ?, ?)"
  ).bind(
    researchId,
    "Animation research " + now.slice(0, 10),
    note,
    JSON.stringify(available.map(({id,name,url,focus}) => ({id,name,url,focus}))),
    now
  ).run();

  return {
    success: true,
    engine: "ARASH ANIMATION RESEARCH & LEARNING",
    status: "research-saved",
    researchId,
    checkedAt: now,
    sourceCount: available.length,
    sources: collected.map(({id,name,url,focus,status,error}) => ({id,name,url,focus,status,error})),
    knowledge: note,
    curriculum: curriculum.map(({id,name,prerequisites,evidence,acceptance}) => ({id,name,prerequisites,evidence,acceptance})),
    learningType: "document-research-and-retrieval",
    modelWeightTraining: false,
    note: "این موتور مستندات عمومی را خوانده، خلاصه کاربردی را در D1 ذخیره کرده است؛ وزن‌های مدل را آموزش نداده و هنوز موتور رندر انیمیشن نیست."
  };
}

export async function listAnimationResearch(db, limit = 10) {
  if (!db) throw new Error("D1 database is not connected.");
  await ensureResearchTable(db);
  const safeLimit = Math.max(1, Math.min(20, Number(limit) || 10));
  const result = await db.prepare(
    "SELECT research_id, title, summary, sources_json, created_at FROM arash_animation_research ORDER BY created_at DESC LIMIT ?"
  ).bind(safeLimit).all();
  return (result.results || []).map(row => ({
    ...row,
    sources: JSON.parse(row.sources_json || "[]")
  }));
}

async function ensureResearchTable(db) {
  await db.prepare(`CREATE TABLE IF NOT EXISTS arash_animation_research (
    research_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    sources_json TEXT NOT NULL,
    created_at TEXT NOT NULL
  )`).run();
  await db.prepare("CREATE INDEX IF NOT EXISTS idx_arash_animation_research_created ON arash_animation_research(created_at)").run();
}
