import test from "node:test";
import assert from "node:assert/strict";
import { buildCinematicDirectorPrompt, parseCinematicPlan } from "../src/video/cinematic-director.js";

test("cinematic director validates user brief and render targets", () => {
  assert.throws(() => buildCinematicDirectorPrompt({ prompt: "" }), /داستان/);
  assert.throws(() => buildCinematicDirectorPrompt({ prompt: "idea", durationSeconds: 5 }), /مدت/);
  assert.throws(() => buildCinematicDirectorPrompt({ prompt: "idea", aspectRatio: "4:3" }), /نسبت/);
  const input = buildCinematicDirectorPrompt({ prompt: "A child finds a lost star", durationSeconds: 30, aspectRatio: "16:9" });
  assert.equal(input.durationSeconds, 30);
  assert.match(input.systemPrompt, /ONLY valid JSON/);
});

test("cinematic director accepts a bounded multi-scene storyboard", () => {
  const input = buildCinematicDirectorPrompt({ prompt: "A lighthouse keeper saves a ship", durationSeconds: 30 });
  const scene = n => ({ number: n, heading: "Scene " + n, purpose: "Advance the story", durationSeconds: 10,
    shots: [
      { number: 1, shotType: "wide", camera: "slow dolly", visualPrompt: "A lighthouse on a stormy coast, cinematic wide shot", action: "Waves crash", dialogue: "", durationSeconds: 5 },
      { number: 2, shotType: "close-up", camera: "gentle push-in", visualPrompt: "The keeper lights the beacon, warm light on face", action: "The beacon turns on", dialogue: "Hold on!", durationSeconds: 5 }
    ] });
  const plan = parseCinematicPlan(JSON.stringify({
    title: "The Beacon", logline: "A keeper guides a ship home.", visualBible: { palette: "steel blue and amber", lighting: "storm light" },
    characters: [{ name: "Keeper", description: "Older sailor", wardrobe: "yellow coat", continuityAnchor: "white beard" }],
    locations: [{ name: "Lighthouse", description: "Rocky coast" }],
    scenes: [scene(1), scene(2), scene(3)]
  }), input);
  assert.equal(plan.scenes.length, 3);
  assert.equal(plan.shotCount, 6);
  assert.equal(plan.render.enabled, false);
});

test("cinematic director rejects malformed JSON and missing shot prompts", () => {
  const input = buildCinematicDirectorPrompt({ prompt: "A story" });
  assert.throws(() => parseCinematicPlan("not json", input), /JSON/);
  const invalid = { scenes: [{ shots: [] }, { shots: [] }, { shots: [] }], characters: [], locations: [] };
  assert.throws(() => parseCinematicPlan(JSON.stringify(invalid), input), /۲ تا ۴ نما/);
});
