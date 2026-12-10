// ARASH CORE: central capability registry and provider router.
// Provider credentials are read only from Cloudflare Worker secrets/bindings.
const TEXT_MODEL = "openai/gpt-oss-20b";
const COMPATIBLE_HOSTS = new Set([
  "api.cerebras.ai",
  "api.together.xyz",
  "api.sambanova.ai",
  "api.deepseek.com",
  "api.mistral.ai",
  "openrouter.ai"
]);

export const CORE_CAPABILITIES = {
  chat: { label: "گفتگو", kind: "text" },
  translate: { label: "ترجمه", kind: "text" },
  image: { label: "ساخت تصویر", provider: "cloudflare-ai", model: "@cf/black-forest-labs/flux-1-schnell", binding: "AI", status: "connected" },
  video: { label: "ساخت ویدئو", provider: "agnes-ai", model: "agnes-video-2.5-flash", binding: "AGNES_API_KEY", status: "external" },
  music: { label: "ساخت موسیقی", provider: null, model: null, binding: null, status: "not-connected" },
  animation: { label: "ساخت انیمیشن", provider: null, model: null, binding: null, status: "not-connected" },
  voice: { label: "صدا و گویندگی", provider: null, model: null, binding: null, status: "not-connected" }
};

function getCompatibleConfig(env) {
  const apiKey = env?.ARASH_COMPAT_API_KEY;
  const model = env?.ARASH_COMPAT_MODEL;
  const endpoint = env?.ARASH_COMPAT_BASE_URL;
  if (!apiKey || !model || !endpoint) return null;

  try {
    const url = new URL(endpoint);
    if (
      url.protocol !== "https:" ||
      !COMPATIBLE_HOSTS.has(url.hostname) ||
      !url.pathname.endsWith("/chat/completions") ||
      url.username || url.password || url.search || url.hash
    ) return null;

    return {
      provider: String(env?.ARASH_COMPAT_PROVIDER || "compatible-api").slice(0, 40),
      apiKey,
      model,
      endpoint: url.toString()
    };
  } catch (_) {
    return null;
  }
}

function getTextRoute(env) {
  const compatible = getCompatibleConfig(env);
  const chain = [];
  if (env?.GROQ_API_KEY) chain.push({ type: "groq", provider: "groq", model: TEXT_MODEL });
  if (compatible) chain.push({ type: "compatible", provider: compatible.provider, model: compatible.model });
  if (env?.AI) chain.push({ type: "cloudflare", provider: "cloudflare-ai", model: "@cf/meta/llama-3.1-8b-instruct-fast" });

  const primary = chain[0] || null;
  return {
    supported: true,
    configured: Boolean(primary),
    provider: primary?.provider || null,
    model: primary?.model || null,
    fallback: chain[1]?.provider || null,
    chain,
    reason: primary ? null : "provider-not-configured"
  };
}

export function resolveProvider(action, env) {
  const capability = CORE_CAPABILITIES[action];
  if (!capability) return { supported: false, configured: false, reason: "unknown-capability" };

  if (capability.kind === "text") return getTextRoute(env);

  const configured = capability.binding === "AI"
    ? Boolean(env?.AI)
    : capability.binding === "AGNES_API_KEY"
      ? Boolean(env?.AGNES_API_KEY)
      : false;

  return {
    supported: true,
    configured,
    provider: capability.provider,
    model: capability.model,
    binding: capability.binding,
    reason: configured ? null : "provider-not-configured"
  };
}

export function getCoreStatus(env) {
  return Object.entries(CORE_CAPABILITIES).map(([key, capability]) => {
    const route = resolveProvider(key, env);
    return {
      capability: key,
      label: capability.label,
      provider: route.provider,
      model: route.model,
      fallback: route.fallback || null,
      status: route.configured ? "configured" : capability.status === "not-connected" ? "not-connected" : "missing-configuration"
    };
  });
}

async function runCompatibleProvider(config, messages) {
  const response = await fetch(config.endpoint, {
    method: "POST",
    headers: {
      "Authorization": "Bearer " + config.apiKey,
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      model: config.model,
      messages,
      temperature: 0.3,
      max_tokens: 2048
    })
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data?.error?.message || "Compatible provider request failed");
    error.status = response.status;
    throw error;
  }
  const text = data?.choices?.[0]?.message?.content;
  if (typeof text !== "string" || !text.trim()) {
    throw new Error("Compatible provider returned an empty response");
  }
  return text;
}

// Shared text execution path. Providers are tried in order; configured fallbacks
// are used automatically when an upstream service is unavailable.
export async function runTextProvider(action, messages, env) {
  const route = resolveProvider(action, env);
  if (!route.supported || !route.configured) {
    throw new Error("No configured text provider for " + action);
  }

  const compatible = getCompatibleConfig(env);
  const failures = [];

  for (const candidate of route.chain) {
    try {
      let text;
      if (candidate.type === "groq") {
        const response = await fetch("https://api.groq.com/openai/v1/chat/completions", {
          method: "POST",
          headers: {
            "Authorization": "Bearer " + env.GROQ_API_KEY,
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            model: TEXT_MODEL,
            messages,
            temperature: 0.3,
            max_tokens: 2048
          })
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) {
          const error = new Error(data?.error?.message || "Groq request failed");
          error.status = response.status;
          throw error;
        }
        text = data?.choices?.[0]?.message?.content;
        if (typeof text !== "string" || !text.trim()) throw new Error("Groq returned an empty response");
      } else if (candidate.type === "cloudflare") {
        const result = await env.AI.run(candidate.model, { messages });
        text = result?.response || "";
        if (typeof text !== "string" || !text.trim()) throw new Error("Cloudflare AI returned an empty response");
      } else {
        if (!compatible) throw new Error("Compatible provider configuration is unavailable");
        text = await runCompatibleProvider(compatible, messages);
      }

      return { provider: candidate.provider, model: candidate.model, text };
    } catch (error) {
      const failure = {
        provider: candidate.provider,
        status: Number(error?.status) || null,
        message: String(error?.message || error).slice(0, 300)
      };
      failures.push(failure);
      console.error("ARASH CORE provider failed:", JSON.stringify(failure));
    }
  }

  const finalError = new Error("All configured ARASH CORE text providers failed");
  finalError.failures = failures;
  throw finalError;
}
