// ARASH LEARNING LOOP — free, owner-controlled dataset curation.
// Stores approved text examples and evaluation evidence in D1.
// It deliberately does NOT claim to train or update neural-network weights.
const DOMAINS = new Set(["vision", "characters", "rigging", "motion", "materials", "animation", "general"]);
const MAX_TEXT = 4000;
const MAX_FEEDBACK = 2000;
const MAX_ROWS = 5000;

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
    return response(true, null, 200, {
      engine: "ARASH LEARNING LOOP",
      status: "curated-dataset-foundation",
      approvedExamples: Number(row?.total || 0),
      coveredDomains: Number(row?.domains || 0),
      byDomain: groups.results || [],
      neuralWeightsUpdated: false,
      trainingReady: Number(row?.total || 0) > 0,
      nextStep: "Export the approved dataset, then run a separately provisioned and evaluated LoRA/fine-tuning job."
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
      stored: true,
      deduplicated: Number(result.meta?.changes || 0) === 0,
      neuralWeightsUpdated: false,
      note: "نمونه تأییدشده ذخیره شد؛ این کار به‌تنهایی وزن‌های شبکه عصبی را آموزش نمی‌دهد."
    });
  }
  if (action === "learning-export") {
    const limit = Math.max(1, Math.min(MAX_ROWS, Number(body.limit) || MAX_ROWS));
    const rows = await env.DB.prepare(
      "SELECT domain, prompt, target, feedback, source_license FROM arash_learning_examples WHERE approved = 1 ORDER BY created_at ASC LIMIT ?"
    ).bind(limit).all();
    const examples = (rows.results || []).map(row => ({
      messages: [
        { role: "system", content: "You are ARASH, a specialist assistant for " + row.domain + ". Follow the approved target behavior." },
        { role: "user", content: row.prompt },
        { role: "assistant", content: row.target }
      ],
      metadata: { domain: row.domain, feedback: row.feedback, sourceLicense: row.source_license }
    }));
    return response(true, null, 200, {
      engine: "ARASH LEARNING DATASET",
      format: "jsonl-compatible-chat-records",
      count: examples.length,
      examples,
      training: { executed: false, weightsUpdated: false, method: "LoRA/fine-tuning candidate", requires: ["compatible open-weight model", "licensed dataset review", "GPU or free compute allocation", "held-out evaluation"] }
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
