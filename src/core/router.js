// ARASH CORE: central capability and provider registry.
const TEXT_MODEL = "openai/gpt-oss-20b";
const CLOUDFLARE_TEXT_MODEL = "@cf/zai-org/glm-4.7-flash";

export const CORE_CAPABILITIES = {
  brain: { label: "مغز و مسیریابی هوشمند", kind: "internal", provider: "arash-brain-router", model: "rule-based-intent-v1", status: "connected" },
  chat: { label: "گفتگو", kind: "text" },
  doctor: { label: "راهنمای اطلاعات پزشکی", kind: "text" },
  nurse: { label: "راهنمای پرستاری و کمک‌های اولیه", kind: "text" },
  translate: { label: "ترجمه", kind: "text" },
  image: { label: "ساخت تصویر", provider: "cloudflare-ai", model: "@cf/black-forest-labs/flux-1-schnell", binding: "AI", status: "connected" },
  video: { label: "ساخت ویدئو", kind: "client", provider: "arash-local-browser-video-renderer", model: "Canvas + MediaRecorder WebM", binding: null, status: "local" },
  music: { label: "ساخت موسیقی", kind: "client", provider: "arash-local-browser-synth", model: "Web Audio OfflineAudioContext", binding: null, status: "local" },
  animation: { label: "ساخت انیمیشن", provider: "blender-pipeline", model: null, binding: "ANIMATION_API_URL", status: "optional-adapter" },
  voice: { label: "گفتار و شنیدن", kind: "client", provider: "browser-native-speech", model: "Web Speech API", binding: null, status: "browser-dependent" },
  discovery: { label: "کشف متن‌باز", provider: "github-public-api", model: "GitHub REST API", binding: null, status: "public" }
};

export function resolveProvider(action, env) {
  const capability = CORE_CAPABILITIES[action];
  if (!capability) return { supported: false, configured: false, reason: "unknown-capability" };

  if (capability.kind === "client") {
    return { supported: true, configured: true, provider: capability.provider, model: capability.model, binding: null, reason: null };
  }

  if (capability.kind === "internal") {
    return { supported: true, configured: true, provider: capability.provider, model: capability.model, binding: null, reason: null };
  }

  if (capability.kind === "text") {
    const provider = env?.GROQ_API_KEY ? "groq" : "cloudflare-ai";
    const configured = provider === "groq" ? true : Boolean(env?.AI);
    return {
      supported: true, configured, provider,
      model: provider === "groq" ? TEXT_MODEL : CLOUDFLARE_TEXT_MODEL,
      fallback: provider === "groq" && env?.AI ? "cloudflare-ai" : null,
      reason: configured ? null : "provider-not-configured"
    };
  }

  let configured = false;
  if (action === "image") configured = Boolean(env?.AI);
  else if (action === "video") configured = Boolean(env?.AGNES_API_KEY);
  else if (action === "music") configured = Boolean(env?.MUSIC_API_URL && env?.MUSIC_API_KEY);
  else if (action === "animation") configured = Boolean(env?.ANIMATION_API_URL && env?.ANIMATION_API_KEY);
  else if (action === "voice") configured = Boolean(env?.VOICE_API_URL && env?.VOICE_API_KEY);
  else if (action === "discovery") configured = true;

  return {
    supported: true, configured,
    provider: capability.provider, model: capability.model,
    binding: capability.binding,
    reason: configured ? null : "provider-not-configured"
  };
}

export function getCoreStatus(env) {
  return Object.entries(CORE_CAPABILITIES).map(([key, capability]) => {
    const route = resolveProvider(key, env);
    const isExternalAdapter = ["animation"].includes(key);
    const isInternal = capability.kind === "internal";
    const status = isInternal ? "ready"
      : !route.configured
      ? capability.status === "public" ? "available"
        : capability.status === "optional-adapter" ? "not-connected"
        : capability.status === "not-connected" ? "not-connected"
        : "missing-configuration"
      : isExternalAdapter ? "configured-unverified" : "configured";
    return {
      capability: key,
      label: capability.label,
      provider: route.provider,
      model: route.model,
      binding: route.binding || capability.binding || null,
      configured: Boolean(route.configured),
      readyForUse: Boolean(route.configured && (!isExternalAdapter || isInternal || capability.kind === "client")),
      verificationRequired: Boolean(route.configured && isExternalAdapter),
      fallback: route.fallback || null,
      status
    };
  });
}
export async function runTextProvider(action, messages, env) {
  const route = resolveProvider(action, env);
  if (!route.supported || !route.configured) throw new Error("No configured text provider for " + action);

  if (env?.GROQ_API_KEY) {
    try {
      const response = await fetch("https://api.groq.com/openai/v1/chat/completions", {
        method: "POST",
        headers: { "Authorization": "Bearer " + env.GROQ_API_KEY, "Content-Type": "application/json" },
        body: JSON.stringify({ model: TEXT_MODEL, messages, temperature: 0.3, max_tokens: 2048 })
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        const error = new Error(data?.error?.message || "Groq request failed");
        error.status = response.status;
        throw error;
      }
      const text = data?.choices?.[0]?.message?.content;
      if (typeof text !== "string" || !text.trim()) throw new Error("Groq returned an empty response");
      return { provider: "groq", model: TEXT_MODEL, text };
    } catch (error) {
      console.error("ARASH CORE Groq provider failed:", JSON.stringify({
        status: Number(error?.status) || null,
        message: String(error?.message || error).slice(0, 500)
      }));
      if (!env?.AI) throw error;
    }
  }

  if (!env?.AI) throw new Error("No fallback text provider is configured");
  const model = CLOUDFLARE_TEXT_MODEL;
  const result = await env.AI.run(model, { messages });
  const candidates = [
    result?.response,
    result?.output_text,
    result?.text,
    result?.choices?.[0]?.message?.content,
    result?.result?.response,
    result?.result?.output_text
  ];
  let text = candidates.find(value => typeof value === "string" && value.trim()) || "";
  if (!text && Array.isArray(result?.content)) {
    text = result.content
      .map(item => typeof item?.text === "string" ? item.text : "")
      .filter(Boolean)
      .join("\n");
  }
  if (!text) {
    const keys = result && typeof result === "object" ? Object.keys(result).slice(0, 20).join(",") : typeof result;
    throw new Error("Cloudflare AI returned no usable text; response shape: " + keys);
  }
  return { provider: "cloudflare-ai", model, text: text.trim() };
}
