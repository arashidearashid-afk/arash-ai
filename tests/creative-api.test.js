import test from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.js";

async function post(body) {
  return worker.fetch(new Request("https://arash-ai-api.example/api", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Origin": "https://arashidearashid-afk.github.io"
    },
    body: JSON.stringify(body)
  }), {});
}

test("character-design API returns shared identity and 3D Blender render profile", async () => {
  const response = await post({
    action: "character-design",
    style: "cartoon-3d",
    name: "Arash Hero",
    prompt: "A hero walks through a forest",
    bodyMotion: "walk",
    outfit: "red jacket and boots",
    hairStyle: "long",
    skinColor: "#B87952",
    hairColor: "#221133",
    outfitColor: "#AA2233",
    expression: "happy"
  });
  assert.equal(response.status, 200);
  const data = await response.json();
  assert.equal(data.success, true);
  assert.equal(data.design.design.style, "cartoon-3d");
  assert.equal(data.pipeline.profile.renderer, "blender-cli");
  assert.equal(data.blenderSpec.hairStyle, "long");
  assert.equal(data.blenderSpec.skinColor, "#B87952");
  assert.equal(data.blenderSpec.outfitColor, "#AA2233");
  assert.equal(data.blenderSpec.expression, "happy");
  assert.equal(data.rendering.submitted, false);
});

test("image-plan API validates image generation requests without claiming a render", async () => {
  const response = await post({
    action: "image-plan",
    mode: "text-to-image",
    prompt: "A bright fantasy castle at sunrise",
    aspectRatio: "16:9",
    quality: "high"
  });
  assert.equal(response.status, 200);
  const data = await response.json();
  assert.equal(data.success, true);
  assert.equal(data.job.execution.submitted, false);
  assert.equal(data.job.execution.status, "not-connected");
});

test("creative API rejects image edits without a source image", async () => {
  const response = await post({
    action: "image-plan",
    mode: "image-to-image",
    prompt: "Change only the coat color"
  });
  assert.equal(response.status, 400);
  const data = await response.json();
  assert.equal(data.success, false);
});

test("character-design API supports anime style as a separate renderer profile", async () => {
  const response = await post({
    action: "character-design",
    style: "anime",
    name: "Original Anime Hero",
    prompt: "An original anime hero jumps over a river",
    bodyMotion: "jump"
  });
  assert.equal(response.status, 200);
  const data = await response.json();
  assert.equal(data.success, true);
  assert.equal(data.design.design.style, "anime");
  assert.equal(data.pipeline.profile.renderer, "anime-cel-2d");
  assert.equal(data.pipeline.input.motion, "jump");
});


test("character-render returns a real generated character image when Cloudflare AI is configured", async () => {
  const db = {
    prepare(sql) {
      return {
        run: async () => ({ success: true }),
        bind() {
          return { first: async () => ({ used: 1 }) };
        }
      };
    }
  };
  const ai = {
    run: async (model, input) => {
      assert.equal(model, "@cf/black-forest-labs/flux-1-schnell");\n      assert.match(input.prompt, /snowy mountain/);
      assert.match(input.prompt, /Original Japanese anime visual language/);
      return { image: new Uint8Array([137, 80, 78, 71]) };
    }
  };
  const response = await worker.fetch(new Request("https://arash-ai-api.example/api", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Origin": "https://arashidearashid-afk.github.io",
      "CF-Connecting-IP": "192.0.2.10"
    },
    body: JSON.stringify({
      action: "character-render",\n      prompt: "A young hero standing on a snowy mountain",
      style: "anime",
      name: "Original Anime Hero",
      presentation: "male",
      hairStyle: "spiky",
      expression: "determined"
    })
  }), { AI: ai, DB: db });
  assert.equal(response.status, 200);
  const data = await response.json();
  assert.equal(data.success, true);
  assert.equal(data.status, "rendered");
  assert.equal(data.style, "anime");
  assert.ok(data.image.startsWith("data:image/jpeg;base64,"));
});
