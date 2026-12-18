// ARASH WEB — bounded web search adapter.
// Uses Brave Search only when an owner-configured API key is present.
// Search snippets are untrusted source material, never executable instructions.
export async function searchWeb(query, env, { count = 6, country = "DE", searchLang = "en" } = {}) {
  const q = String(query || "").trim();
  if (!q) throw new TypeError("عبارت جست‌وجو خالی است.");
  if (q.length > 500) throw new RangeError("عبارت جست‌وجو حداکثر ۵۰۰ نویسه باشد.");
  const key = String(env?.BRAVE_SEARCH_API_KEY || "");
  if (!key) { const error = new Error("موتور ARASH WEB هنوز به کلید امن BRAVE_SEARCH_API_KEY متصل نشده است."); error.status = 503; throw error; }
  const limit = Math.max(1, Math.min(8, Number(count) || 6));
  const safeLang = /^[a-z]{2}$/.test(String(searchLang)) ? String(searchLang) : "en";\n  const params = new URLSearchParams({ q, count: String(limit), country, search_lang: safeLang, safesearch: "moderate" });
  const response = await fetch("https://api.search.brave.com/res/v1/web/search?" + params, { headers: { "Accept": "application/json", "X-Subscription-Token": key } });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) { const error = new Error(payload?.message || "جست‌وجوی وب ناموفق بود."); error.status = response.status === 401 || response.status === 403 ? 503 : response.status; throw error; }
  const results = Array.isArray(payload?.web?.results) ? payload.web.results : [];
  return { engine: "ARASH WEB", provider: "Brave Search", query: q, checkedAt: new Date().toISOString(), resultCount: results.length,
    results: results.slice(0, limit).map(item => ({ title: String(item.title || "").slice(0, 300), url: String(item.url || ""), description: String(item.description || "").slice(0, 1200), age: item.age || null })) };
}
