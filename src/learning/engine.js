// ARASH LEARNING LOOP — owner-approved, provenance-aware dataset curation.
// This prepares and evaluates data splits; it does NOT train or update model weights.
const DOMAINS = new Set(["vision", "characters", "rigging", "motion", "materials", "animation", "general"]);
const MAX_TEXT = 4000;
const MAX_FEEDBACK = 2000;
const MAX_ROWS = 5000;
const MAX_EXPORT_ROWS = 200;
export const MIN_TRAINING_EXAMPLES = 100;
export const MIN_EXAMPLES_PER_DOMAIN = 20;
export const MIN_EVALUATION_EXAMPLES = 10;

export function normalizeLearningExample(input = {}) {
  const domain = String(input.domain || "general").trim().toLowerCase();
  const prompt = String(input.prompt || "").trim();
  const target = String(input.target || "").trim();
  const feedback = String(input.feedback || "").trim();
  const sourceLicense = String(input.sourceLicense || "").trim();
  if (!DOMAINS.has(domain)) throw new TypeError("حوزه یادگیری معتبر نیست.");
  if (!prompt || prompt.length > MAX_TEXT) throw new RangeError("متن ورودی باید بین ۱ تا ۴۰۰۰ نویسه باشد.");
  if (!target || target.length > MAX_TEXT) throw new RangeError("خروجی مطلوب باید بین ۱ تا ۴۰۰۰ نویسه باشد.");
  if (feedback.length > MAX_FEEDBACK) throw new RangeError("بازخورد بیش از حد طولانی است.");
  if (!sourceLicense || sourceLicense.length > 200) throw new TypeError("منشأ و مجوز داده باید مشخص باشد.");
  if (input.approved !== true) throw new TypeError("نمونه فقط پس از تأیید صریح مدیر قابل ثبت است.");
  return { domain, prompt, target, feedback, sourceLicense, approved: true };
}

// Stable split by content hash keeps duplicate examples in the same partition.
export function getLearningSplit(exampleHash = "") {
  const hex = String(exampleHash).slice(0, 8);
  if (!/^[a-f0-9]{8}$/i.test(hex)) return "train";
  return Number.parseInt(hex, 16) % 10 === 0 ? "evaluation" : "train";
}

export function assessTrainingReadiness({ total = 0, byDomain = [], evaluationExamples = 0 } = {}) {
  const domainCounts = (byDomain || []).map(item => Number(item.total || 0));
  const enoughPerDomain = domainCounts.length > 0 && domainCounts.every(count => count >= MIN_EXAMPLES_PER_DOMAIN);
  const ready = Number(total) >= MIN_TRAINING_EXAMPLES &&
    enoughPerDomain && Number(evaluationExamples) >= MIN_EVALUATION_EXAMPLES;
  return {
    datasetReadyForTraining: ready,
    minimumExamples: MIN_TRAINING_EXAMPLES,
    minimumPerDomain: MIN_EXAMPLES_PER_DOMAIN,
    minimumEvaluationExamples: MIN_EVALUATION_EXAMPLES,
    missing: [
      ...(Number(total) < MIN_TRAINING_EXAMPLES ? ["more-approved-examples"] : []),
      ...(!enoughPerDomain ? ["more-examples-in-each-included-domain"] : []),
      ...(Number(evaluationExamples) < MIN_EVALUATION_EXAMPLES ? ["held-out-evaluation-examples"] : [])
    ]
  };
}

export async function handleLearningAction(body = {}, env = {}) {
  if (!env.DB) return response(false, "دیتابیس یادگیری ARASH متصل نیست.", 503);
  await ensureTables(env.DB);
  const action = String(body.action || "");
  if (action === "learning-status") {
    const row = await env.DB.prepare(
      "SELECT COUNT(*) AS total, COUNT(DISTINCT domain) AS domains FROM arash_learning_examples WHERE approved = 1"
    ).first();
    const groups = await env.DB.prepare(
      "SELECT domain, COUNT(*) AS total FROM arash_learning_examples WHERE approved = 1 GROUP BY domain ORDER BY domain"
    ).all();
    const examples = await env.DB.prepare(
      "SELECT example_hash FROM arash_learning_examples WHERE approved = 1 ORDER BY created_at ASC LIMIT ?"
    ).bind(MAX_ROWS).all();
    const evaluationExamples = (examples.results || []).filter(item => getLearningSplit(item.example_hash) === "evaluation").length;
    const readiness = assessTrainingReadiness({ total: Number(row?.total || 0), byDomain: groups.results || [], evaluationExamples });
    return response(true, null, 200, {
      engine: "ARASH LEARNING LOOP",
      status: "curated-dataset-foundation",
      approvedExamples: Number(row?.total || 0),
      coveredDomains: Number(row?.domains || 0),
      evaluationExamples,
      byDomain: groups.results || [],
      ...readiness,
      neuralWeightsUpdated: false,
      trainingExecuted: false,
      nextStep: readiness.datasetReadyForTraining
        ? "Review the dataset license and run a separately provisioned LoRA/fine-tuning job with held-out evaluation."
        : "Collect more owner-approved, licensed examples; no model training is started automatically."
    });
  }
  if (action === "learning-record") {
    let example;
    try { example = normalizeLearningExample(body.example || body); }
    catch (error) { return response(false, String(error?.message || "نمونه معتبر نیست."), 400); }
    const count = await env.DB.prepare("SELECT COUNT(*) AS total FROM arash_learning_examples").first();
    if (Number(count?.total || 0) >= MAX_ROWS) return response(false, "ظرفیت مجموعه یادگیری پر شده است.", 409);
    const canonical = JSON.stringify([example.domain, example.prompt, example.target, example.feedback, example.sourceLicense]);
    const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(canonical));
    const hash = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, "0")).join("");
    const now = new Date().toISOString();
    const result = await env.DB.prepare(
      "INSERT OR IGNORE INTO arash_learning_examples (example_id, example_hash, domain, prompt, target, feedback, source_license, approved, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)"
    ).bind(crypto.randomUUID(), hash, example.domain, example.prompt, example.target, example.feedback, example.sourceLicense, now, now).run();
    return response(true, null, 201, {
      engine: "ARASH LEARNING LOOP",
      stored: Number(result.meta?.changes || 0) > 0,
      deduplicated: Number(result.meta?.changes || 0) === 0,
      neuralWeightsUpdated: false,
      note: "نمونه تأییدشده ذخیره شد؛ وزن‌های شبکه عصبی هنوز آموزش داده نشده‌اند."
    });
  }
  if (action === "learning-export") {
    const requested = Number(body.limit) || MAX_EXPORT_ROWS;
    const limit = Math.max(1, Math.min(MAX_EXPORT_ROWS, requested));
    const rows = await env.DB.prepare(
      "SELECT example_hash, domain, prompt, target, feedback, source_license FROM arash_learning_examples WHERE approved = 1 ORDER BY created_at ASC LIMIT ?"
    ).bind(limit).all();
    const examples = (rows.results || []).map(row => {
      const split = getLearningSplit(row.example_hash);
      return {
        messages: [
          { role: "system", content: "You are ARASH, a specialist assistant for " + row.domain + ". Follow the approved target behavior." },
          { role: "user", content: row.prompt },
          { role: "assistant", content: row.target }
        ],
        metadata: { domain: row.domain, feedback: row.feedback, sourceLicense: row.source_license, split }
      };
    });
    const trainingExamples = examples.filter(item => item.metadata.split === "train");
    const evaluationExamples = examples.filter(item => item.metadata.split === "evaluation");
    return response(true, null, 200, {
      engine: "ARASH LEARNING DATASET",
      format: "jsonl",
      count: examples.length,
      trainingCount: trainingExamples.length,
      evaluationCount: evaluationExamples.length,
      jsonl: examples.map(item => JSON.stringify(item)).join("\n"),
      examples,
      training: {
        executed: false,
        weightsUpdated: false,
        method: "LoRA/fine-tuning candidate",
        requires: ["compatible open-weight model", "licensed dataset review", "free compute allocation with enough memory", "held-out evaluation"],
        note: "Exporting data does not train a neural network."
      }
    });
  }
  return response(false, "عملیات یادگیری پشتیبانی نمی‌شود.", 400);
}

async function ensureTables(db) {
  await db.prepare(`CREATE TABLE IF NOT EXISTS arash_learning_examples (
    example_id TEXT PRIMARY KEY,
    example_hash TEXT NOT NULL UNIQUE,
    domain TEXT NOT NULL,
    prompt TEXT NOT NULL,
    target TEXT NOT NULL,
    feedback TEXT NOT NULL DEFAULT '',
    source_license TEXT NOT NULL,
    approved INTEGER NOT NULL CHECK (approved = 1),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
  )`).run();
  await db.prepare("CREATE INDEX IF NOT EXISTS idx_arash_learning_domain_created ON arash_learning_examples(domain, created_at)").run();
}

function response(success, error, status = 200, extra = {}) {
  return new Response(JSON.stringify({ success, ...(error ? { error } : {}), ...extra }), {
    status,
    headers: {
      "Access-Control-Allow-Origin": "https://arashidearashid-afk.github.io",
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Vary": "Origin",
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store"
    }
  });
}
