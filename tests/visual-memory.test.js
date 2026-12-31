import test from "node:test";
import assert from "node:assert/strict";
import { handleVisualMemoryAction } from "../src/vision/visual-memory.js";

function fakeDb(rows = []) {
  return {
    prepare(sql) {
      return {
        async run() { return { success: true }; },
        async all() { return { results: rows }; },
        async first() { return null; },
        bind() { return this; }
      };
    }
  };
}

test("visual memory refuses storage when D1 is not connected", async () => {
  const response = await handleVisualMemoryAction({ action: "visual-sample-list" }, null, {});
  assert.equal(response.status, 503);
  assert.match((await response.json()).error, /D1/);
});

test("visual memory refuses storage when private vault is not connected", async () => {
  const response = await handleVisualMemoryAction({ action: "visual-sample-list" }, null, { DB: fakeDb() });
  assert.equal(response.status, 503);
  assert.match((await response.json()).error, /ASSET_VAULT/);
});

test("visual memory manifest stays not-ready for an empty approved dataset", async () => {
  const response = await handleVisualMemoryAction(
    { action: "visual-dataset-manifest" }, null,
    { DB: fakeDb(), ASSET_VAULT: {} }
  );
  const body = await response.json();
  assert.equal(response.status, 200);
  assert.equal(body.manifest.counts.total, 0);
  assert.equal(body.manifest.readyForTraining, false);
});

test("visual memory rejects unknown actions after schema initialization", async () => {
  const response = await handleVisualMemoryAction(
    { action: "visual-not-a-real-action" }, null,
    { DB: fakeDb(), ASSET_VAULT: {} }
  );
  assert.equal(response.status, 400);
});

test("visual class map rejects non-contiguous IDs and accepts a valid binary map", async () => {
  const invalid = await handleVisualMemoryAction(
    { action: "visual-class-map-save", classesJson: JSON.stringify({ background: 0, person: 2 }) },
    null,
    { DB: fakeDb(), ASSET_VAULT: {} }
  );
  assert.equal(invalid.status, 400);

  const valid = await handleVisualMemoryAction(
    { action: "visual-class-map-save", classesJson: JSON.stringify({ background: 0, subject: 1 }) },
    null,
    { DB: fakeDb(), ASSET_VAULT: {} }
  );
  assert.equal(valid.status, 200);
  assert.equal((await valid.json()).success, true);
});
