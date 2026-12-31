import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");
const scripts = [...html.matchAll(/<script\\b([^>]*)>([\\s\\S]*?)<\\/script>/gi)]
  .filter(([, attributes, source]) => !/\\bsrc\\s*=/.test(attributes) && source.trim());

test("all inline browser scripts in index.html parse successfully", () => {
  assert.ok(scripts.length >= 4, "expected the dashboard's inline scripts to be present");
  for (const [index, [, attributes, source]] of scripts.entries()) {
    assert.doesNotThrow(
      () => new vm.Script(source, { filename: "index.html:inline-script-" + index }),
      "inline script " + index + " should parse"
    );
  }
});
