// ARASH MEMORY v1 — private, browser-device-scoped memory on Cloudflare D1.
// The returned token is a bearer secret. Store it only on the user's own device.
// Losing the token means the memory cannot be recovered; there is no account recovery yet.
const SESSION_DAYS = 30;
const MAX_ITEMS = 50;
const MAX_TITLE = 120;
const MAX_CONTENT = 10000;

export async function handleMemoryAction(body, env) {
  if (!env?.DB) return response(false, "دیتابیس ARASH MEMORY متصل نیست.", 503);
  await ensureTables(env.DB);

  const action = String(body?.action || "");
  if (action === "memory-init") {
    const rawToken = randomToken();
    const tokenHash = await hashToken(rawToken);
    const now = new Date();
    const expires = new Date(now.getTime() + SESSION_DAYS * 86400000);
    await env.DB.prepare(
      "INSERT INTO arash_memory_sessions (token_hash, created_at, expires_at) VALUES (?, ?, ?)"
    ).bind(tokenHash, now.toISOString(), expires.toISOString()).run();
    return response(true, null, 200, {
      engine: "ARASH MEMORY",
      token: rawToken,
      expiresAt: expires.toISOString(),
      maxItems: MAX_ITEMS,
      note: "این کلید فقط برای همین دستگاه است. آن را با دیگران به اشتراک نگذارید؛ هنوز حساب کاربری و بازیابی کلید وجود ندارد."
    });
  }

  const rawToken = String(body?.memoryToken || "");
  if (!/^[a-f0-9]{64}$/i.test(rawToken)) return response(false, "کلید حافظه معتبر نیست؛ ابتدا حافظه را راه‌اندازی کن.", 401);
  const tokenHash = await hashToken(rawToken);
  const nowIso = new Date().toISOString();
  const session = await env.DB.prepare(
    "SELECT token_hash FROM arash_memory_sessions WHERE token_hash = ? AND expires_at > ?"
  ).bind(tokenHash, nowIso).first();
  if (!session) return response(false, "نشست حافظه منقضی یا نامعتبر است؛ حافظه را دوباره راه‌اندازی کن.", 401);

  if (action === "memory-context") {
    const prompt = String(body.prompt || "").trim();
    if (!prompt || prompt.length > 1000) return response(false, "درخواست بازیابی حافظه معتبر نیست.", 400);
    const result = await env.DB.prepare(
      "SELECT title, content, updated_at FROM arash_memory_items WHERE token_hash = ? ORDER BY updated_at DESC LIMIT ?"
    ).bind(tokenHash, MAX_ITEMS).all();
    const selected = selectMemoryContext(result.results || [], prompt);
    return response(true, null, 200, {
      engine: "ARASH MEMORY",
      retrieval: "keyword-and-recency",
      count: selected.length,
      context: selected.map(item => "عنوان: " + item.title + "\\nیادداشت: " + item.content).join("\\n\\n")
    });
  }

  if (action === "memory-list") {
    const result = await env.DB.prepare(
      "SELECT item_id, title, content, created_at, updated_at FROM arash_memory_items WHERE token_hash = ? ORDER BY updated_at DESC LIMIT ?"
    ).bind(tokenHash, MAX_ITEMS).all();
    return response(true, null, 200, { engine: "ARASH MEMORY", items: result.results || [], count: (result.results || []).length, maxItems: MAX_ITEMS });
  }

  if (action === "memory-save") {
    const title = String(body.title || "").trim();
    const content = String(body.content || "").trim();
    if (!title || title.length > MAX_TITLE) return response(false, "عنوان باید بین ۱ تا ۱۲۰ نویسه باشد.", 400);
    if (!content || content.length > MAX_CONTENT) return response(false, "متن حافظه باید بین ۱ تا ۱۰۰۰۰ نویسه باشد.", 400);
    const countRow = await env.DB.prepare(
      "SELECT COUNT(*) AS total FROM arash_memory_items WHERE token_hash = ?"
    ).bind(tokenHash).first();
    const itemId = String(body.itemId || "");
    const now = nowIso;
    if (itemId) {
      if (!/^[a-f0-9-]{36}$/i.test(itemId)) return response(false, "شناسه حافظه معتبر نیست.", 400);
      const updated = await env.DB.prepare(
        "UPDATE arash_memory_items SET title = ?, content = ?, updated_at = ? WHERE token_hash = ? AND item_id = ?"
      ).bind(title, content, now, tokenHash, itemId).run();
      if (!updated.meta?.changes) return response(false, "این یادداشت پیدا نشد.", 404);
      return response(true, null, 200, { engine: "ARASH MEMORY", itemId, updatedAt: now });
    }
    if (Number(countRow?.total || 0) >= MAX_ITEMS) return response(false, "ظرفیت حافظه این دستگاه پر شده است؛ ابتدا یک مورد را حذف کن.", 409);
    const newId = crypto.randomUUID();
    await env.DB.prepare(
      "INSERT INTO arash_memory_items (item_id, token_hash, title, content, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)"
    ).bind(newId, tokenHash, title, content, now, now).run();
    return response(true, null, 201, { engine: "ARASH MEMORY", itemId: newId, createdAt: now, updatedAt: now });
  }

  if (action === "memory-delete") {
    const itemId = String(body.itemId || "");
    if (!/^[a-f0-9-]{36}$/i.test(itemId)) return response(false, "شناسه حافظه معتبر نیست.", 400);
    const deleted = await env.DB.prepare(
      "DELETE FROM arash_memory_items WHERE token_hash = ? AND item_id = ?"
    ).bind(tokenHash, itemId).run();
    if (!deleted.meta?.changes) return response(false, "این یادداشت پیدا نشد.", 404);
    return response(true, null, 200, { engine: "ARASH MEMORY", deleted: true });
  }

  if (action === "memory-clear") {
    await env.DB.prepare("DELETE FROM arash_memory_items WHERE token_hash = ?").bind(tokenHash).run();
    return response(true, null, 200, { engine: "ARASH MEMORY", cleared: true });
  }

  if (action === "memory-revoke") {
    await env.DB.prepare("DELETE FROM arash_memory_items WHERE token_hash = ?").bind(tokenHash).run();
    await env.DB.prepare("DELETE FROM arash_memory_sessions WHERE token_hash = ?").bind(tokenHash).run();
    return response(true, null, 200, { engine: "ARASH MEMORY", revoked: true, cleared: true });
  }

  return response(false, "عملیات حافظه پشتیبانی نمی‌شود.", 400);
}

async function ensureTables(db) {
  await db.prepare(`CREATE TABLE IF NOT EXISTS arash_memory_sessions (
    token_hash TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
  )`).run();
  await db.prepare(`CREATE TABLE IF NOT EXISTS arash_memory_items (
    item_id TEXT PRIMARY KEY,
    token_hash TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
  )`).run();
  await db.prepare("CREATE INDEX IF NOT EXISTS idx_arash_memory_items_owner_updated ON arash_memory_items(token_hash, updated_at)").run();
}

function randomToken() {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  return Array.from(bytes, value => value.toString(16).padStart(2, "0")).join("");
}

async function hashToken(token) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(token));
  return Array.from(new Uint8Array(digest), value => value.toString(16).padStart(2, "0")).join("");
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

export function selectMemoryContext(items, prompt) {
  const stopWords = new Set(["از","با","برای","این","آن","که","را","در","به","و","یا","من","منو","حافظه","استفاده","کن","کنید","my","use","memory","please","the","and","for","with"]);
  const terms = String(prompt || "").toLocaleLowerCase().split(/[^\\p{L}\\p{N}]+/u).filter(term => term.length > 2 && !stopWords.has(term));
  const ranked = (Array.isArray(items) ? items : []).map((item, index) => {
    const title = String(item.title || "");
    const content = String(item.content || "");
    const haystack = (title + " " + content).toLocaleLowerCase();
    const score = terms.reduce((total, term) => total + (title.toLocaleLowerCase().includes(term) ? 3 : 0) + (haystack.includes(term) ? 1 : 0), 0);
    return { title, content, updated_at: item.updated_at || "", score, index };
  }).sort((a, b) => b.score - a.score || b.updated_at.localeCompare(a.updated_at) || a.index - b.index);
  const matching = ranked.filter(item => item.score > 0);
  return (matching.length ? matching : ranked).slice(0, 3).map(item => ({
    title: item.title.slice(0, MAX_TITLE),
    content: item.content.slice(0, 1400),
    updated_at: item.updated_at
  }));
}
