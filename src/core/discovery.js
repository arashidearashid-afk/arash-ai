// ARASH OPEN SOURCE DISCOVERY
// Searches public GitHub metadata only. It never downloads or executes repository code.
const SEARCHES = {
  image: "topic:text-to-image OR topic:image-generation",
  video: "topic:text-to-video OR topic:video-generation",
  music: "topic:music-generation OR topic:audio-generation",
  animation: "topic:3d-animation OR topic:animation",
  voice: "topic:text-to-speech OR topic:voice-cloning",
  llm: "topic:llm OR topic:large-language-model",
  general: "topic:artificial-intelligence topic:opensource"
};

export async function discoverOpenSource(category = "general") {
  const selected = SEARCHES[category] ? category : "general";
  const query = SEARCHES[selected] + " archived:false";
  const url = "https://api.github.com/search/repositories?q=" +
    encodeURIComponent(query) + "&sort=updated&order=desc&per_page=8";
  const response = await fetch(url, {
    headers: {
      "Accept": "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "ARASH-CORE-Open-Source-Discovery"
    }
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(payload?.message || "GitHub repository search failed");
    error.status = response.status;
    throw error;
  }

  const repositories = Array.isArray(payload.items) ? payload.items : [];
  return {
    category: selected,
    source: "GitHub public repository search",
    checkedAt: new Date().toISOString(),
    totalMatched: Number(payload.total_count || 0),
    results: repositories.map(repo => {
      const license = repo.license?.spdx_id || (repo.license ? repo.license.name : "UNKNOWN");
      const hasClearLicense = Boolean(repo.license?.spdx_id && repo.license.spdx_id !== "NOASSERTION");
      const archived = Boolean(repo.archived);
      const score = Math.max(0, Math.min(100,
        (hasClearLicense ? 35 : 0) +
        (repo.pushed_at && Date.now() - Date.parse(repo.pushed_at) < 365 * 86400000 ? 25 : 0) +
        (repo.stargazers_count >= 1000 ? 20 : repo.stargazers_count >= 100 ? 12 : 5) +
        (!archived ? 10 : 0) +
        (repo.description ? 10 : 0)
      ));
      return {
        name: repo.full_name,
        description: repo.description || "",
        url: repo.html_url,
        stars: repo.stargazers_count || 0,
        language: repo.language || "Unknown",
        license,
        licenseVerified: hasClearLicense,
        lastUpdated: repo.pushed_at || null,
        archived,
        defaultBranch: repo.default_branch,
        discoveryScore: score,
        recommendation: archived
          ? "آرشیوشده؛ برای اتصال توصیه نمی‌شود."
          : !hasClearLicense
            ? "مجوز روشن نیست؛ پیش از هر استفاده، مجوز را دستی بررسی کن."
            : "نامزد بررسی بیشتر؛ امتیاز، تأیید امنیت یا سازگاری نیست."
      };
    })
  };
}
