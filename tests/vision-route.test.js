import test from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.js";

const ORIGIN = "https://arashidearashid-afk.github.io";

function mockDatabase() {
  return {
    prepare() {
      return {
        run: async () => ({ success: true }),
        first: async () => ({ used: 1 }),
        bind() {
          return {
            first: async () => ({ used: 1 }),
            run: async () => ({ meta: { changes: 1 } })
          };
        }
      };
    }
  };
}

function request(body) {
  return new Request("https://arash-worker.test/admin-api", {
    method: "POST",
    headers: { Origin: ORIGIN, "Content-Type": "application/json" },
    body: JSON.stringify(body)
  });
}

test("owner-only vision analysis invokes Clef-2 only after both explicit guards", async () => {
  let invocation = null;
  const env = {
    ADMIN_PASSWORD: "owner-test-password",
    VISION_FREE_PLAN_CONFIRMED: "true",
    VISION_ENABLED: "true",
    DB: mockDatabase(),
    AI: {
      run: async (model, input) => {
        invocation = { model, input };
        return { answers: { contains_person: { value: true } }, usage: { input_tokens: 1200 } };
      }
    }
  };

  const response = await worker.fetch(request({
    action: "vision-analyze",
    password: "owner-test-password",
    image: "data:image/png;base64,eA==",
    question: "آیا تصویر شخصیت دارد؟"
  }), env);
  const data = await response.json();

  assert.equal(response.status, 200);
  assert.equal(invocation.model, "@cf/cloudflare/clef-2");
  assert.equal(invocation.input.images.length, 1);
  assert.equal(data.modelInvocation, true);
  assert.equal(data.imageStored, false);
  assert.equal(data.analysis.contains_person.value, true);
});

test("vision analysis fails closed while disabled and never calls the model", async () => {
  let calls = 0;
  const env = {
    ADMIN_PASSWORD: "owner-test-password",
    VISION_FREE_PLAN_CONFIRMED: "true",
    VISION_ENABLED: "false",
    DB: mockDatabase(),
    AI: { run: async () => { calls++; return {}; } }
  };
  const response = await worker.fetch(request({
    action: "vision-analyze",
    password: "owner-test-password",
    image: "data:image/png;base64,eA=="
  }), env);
  assert.equal(response.status, 423);
  assert.equal(calls, 0);
});

test("vision analysis rejects requests without the owner password", async () => {
  let calls = 0;
  const env = {
    ADMIN_PASSWORD: "owner-test-password",
    VISION_FREE_PLAN_CONFIRMED: "true",
    VISION_ENABLED: "true",
    DB: mockDatabase(),
    AI: { run: async () => { calls++; return {}; } }
  };
  const response = await worker.fetch(request({
    action: "vision-analyze",
    password: "wrong-password",
    image: "data:image/png;base64,eA=="
  }), env);
  assert.equal(response.status, 401);
  assert.equal(calls, 0);
});
