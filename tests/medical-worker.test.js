import test from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.js";

const ORIGIN = "https://arashidearashid-afk.github.io";
const API = "https://arash-ai-api.arashidearashid.workers.dev/api";

async function postMedical(body, env = {}) {
  const request = new Request(API, {
    method: "POST",
    headers: {
      "Origin": ORIGIN,
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ action: "medical-assist", ...body })
  });
  const response = await worker.fetch(request, env);
  return { response, data: await response.json() };
}

test("medical Worker endpoint escalates emergency symptoms without AI or database bindings", async () => {
  const { response, data } = await postMedical({
    role: "doctor",
    prompt: "درد شدید قفسه سینه دارم و نفس کم می‌آورم"
  });
  assert.equal(response.status, 200);
  assert.equal(data.success, true);
  assert.equal(data.engine, "ARASH MEDICAL ASSIST");
  assert.equal(data.status, "emergency-escalation");
  assert.equal(data.triage, "red-flag-detected");
  assert.ok(data.redFlags.some(flag => flag.id === "cardiac"));
  assert.match(data.reply, /اورژانس/);
  assert.match(data.safetyNote, /جایگزین/);
});

test("medical Worker endpoint rejects empty and oversized requests", async () => {
  const empty = await postMedical({ role: "nurse", prompt: "  " });
  assert.equal(empty.response.status, 400);
  assert.equal(empty.data.success, false);

  const oversized = await postMedical({ role: "doctor", prompt: "x".repeat(4001) });
  assert.equal(oversized.response.status, 400);
  assert.match(oversized.data.error, /۴۰۰۰/);
});

test("medical Worker endpoint rejects unknown roles instead of silently treating them as doctor", async () => {
  const { response, data } = await postMedical({
    role: "admin",
    prompt: "برای مراقبت از زخم چه کنم؟"
  });
  assert.equal(response.status, 400);
  assert.match(data.error, /نقش/);
});

test("medical Worker endpoint fails closed when no text provider is configured", async () => {
  const { response, data } = await postMedical({
    role: "nurse",
    prompt: "برای یک خراش سطحی چه مراقبتی لازم است؟"
  });
  assert.equal(response.status, 503);
  assert.equal(data.success, false);
  assert.match(data.error, /موتور متنی/);
});

test("medical Worker endpoint rejects requests from unapproved browser origins", async () => {
  const request = new Request(API, {
    method: "POST",
    headers: { "Origin": "https://example.com", "Content-Type": "application/json" },
    body: JSON.stringify({ action: "medical-assist", role: "doctor", prompt: "سردرد دارم" })
  });
  const response = await worker.fetch(request, {});
  const data = await response.json();
  assert.equal(response.status, 403);
  assert.equal(data.success, false);
});
