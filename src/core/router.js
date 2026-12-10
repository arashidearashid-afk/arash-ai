// ARASH CORE: central capability and provider registry.
// This module selects configured providers; it does not bypass provider quotas.
export const CORE_CAPABILITIES = {
  chat: { label: "گفتگو", provider: "cloudflare-ai", model: "@cf/meta/llama-3.1-8b-instruct-fast", binding: "AI", status: "connected" },
  translate: { label: "ترجمه", provider: "cloudflare-ai", model: "@cf/meta/llama-3.1-8b-instruct-fast", binding: "AI", status: "connected" },
  image: { label: "ساخت تصویر", provider: "cloudflare-ai", model: "@cf/black-forest-labs/flux-1-schnell", binding: "AI", status: "connected" },
  video: { label: "ساخت ویدئو", provider: "agnes-ai", model: "agnes-video-2.5-flash", binding: "AGNES_API_KEY", status: "external" },
  music: { label: "ساخت موسیقی", provider: null, model: null, binding: null, status: "not-connected" },
  animation: { label: "ساخت انیمیشن", provider: null, model: null, binding: null, status: "not-connected" },
  voice: { label: "صدا و گویندگی", provider: null, model: null, binding: null, status: "not-connected" }
};

export function resolveProvider(action, env) {
  const capability = CORE_CAPABILITIES[action];
  if (!capability) return { supported: false, configured: false, reason: "unknown-capability" };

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
      provider: capability.provider,
      model: capability.model,
      status: route.configured ? "configured" : capability.status === "not-connected" ? "not-connected" : "missing-configuration"
    };
  });
}


// Shared text execution path. All text tools pass through this function so
// provider selection can be expanded without duplicating provider calls.
export async function runTextProvider(action, messages, env) {
  const route = resolveProvider(action, env);
  if (!route.supported || !route.configured || route.provider !== "cloudflare-ai") {
    throw new Error("No configured text provider for " + action);
  }

  const result = await env.AI.run(route.model, { messages });
  return {
    provider: route.provider,
    model: route.model,
    text: result?.response || ""
  };
}
