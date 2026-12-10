// ARASH CORE: central capability and provider registry.
// Provider quotas remain independent; this router only uses authorized credentials.
const TEXT_MODEL = "openai/gpt-oss-20b";

export const CORE_CAPABILITIES = {
  chat: { label: "گفتگو", kind: "text" },
  translate: { label: "ترجمه", kind: "text" },
  image: { label: "ساخت تصویر", provider: "cloudflare-ai", model: "@cf/black-forest-labs/flux-1-schnell", binding: "AI", status: "connected" },
  video: { label: "ساخت ویدئو", provider: "agnes-ai", model: "agnes-video-2.5-flash", binding: "AGNES_API_KEY", status: "external" },
  music: { label: "ساخت موسیقی", provider: null, model: null, binding: null, status: "not-connected" },
  animation: { label: "ساخت انیمیشن", provider: null, model: null, binding: null, status: "not-connected" },
  voice: { label: "صدا و گویندگی", provider: null, model: null, binding: null, status: "not-connected" }
};

export function resolveProvider(action, env) {
  const capability = CORE_CAPABILITIES[action];
  if (!capability) return { supported: false, configured: false, reason: "unknown-capability" };

  if (capability.kind === "text") {
    const provider = env?.GROQ_API_KEY ? "groq" : "cloudflare-ai";
    const configured = provider === "groq" ? true : Boolean(env?.AI);
    return {
      supported: true,
      configured,
      provider,
      model: provider === "groq" ? TEXT_MODEL : "@cf/meta/llama-3.1-8b-instruct-fast",
      fallback: provider === "groq" && env?.AI ? "cloudflare-ai" : null,
      reason: configured ? null : "provider-not-configured"
    };
  }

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

// Shared text execution path. Groq is optional; Cloudflare AI is the fallback.
export async function runTextProvider(action, messages, env) {
  const route = resolveProvider(action, env);
  if (!route.supported || !route.configured) {
    throw new Error("No configured text provider for " + action);
  }

  if (env?.GROQ_API_KEY) {
    try {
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
      const text = data?.choices?.[0]?.message?.content;
      if (typeof text !== "string" || !text.trim()) {
        throw new Error("Groq returned an empty response");
      }
      return { provider: "groq", model: TEXT_MODEL, text };
    } catch (error) {
      console.error("ARASH CORE Groq provider failed:", JSON.stringify({
        status: Number(error?.status) || null,
        message: String(error?.message || error).slice(0, 500)
      }));
      // Fall back only to the already-configured Cloudflare binding.
      if (!env?.AI) throw error;
    }
  }

  if (!env?.AI) throw new Error("No fallback text provider is configured");
  const model = "@cf/meta/llama-3.1-8b-instruct-fast";
  const result = await env.AI.run(model, { messages });
  return {
    provider: "cloudflare-ai",
    model,
    text: result?.response || ""
  };
}
