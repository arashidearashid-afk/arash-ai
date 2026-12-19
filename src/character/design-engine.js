// ARASH CHARACTER DESIGN — validated character sheets and reusable identity specs.
// Produces structured design prompts/specifications; it does not claim to render images.
const STYLES = new Set(["cartoon", "anime"]);
const FACE_SHAPES = new Set(["oval", "round", "square", "heart", "long"]);
const BODY_TYPES = new Set(["slim", "average", "athletic", "curvy", "child"]);
const EXPRESSIONS = new Set(["neutral", "happy", "sad", "angry", "surprised", "fearful", "determined", "laughing", "crying"]);
const POSES = new Set(["standing", "sitting", "walking", "running", "jumping", "dancing", "talking", "climbing", "swimming", "fighting"]);
const BODY_MOTIONS = new Set(["idle", "walk", "run", "jump", "dance", "talk", "climb", "swim", "fight"]);
const text = (value, fallback, max = 80) => {
  const result = String(value ?? fallback).trim();
  if (!result || result.length > max) throw new TypeError("فیلد طراحی شخصیت خالی یا بیش از حد طولانی است.");
  return result;
};
const pick = (value, allowed, fallback, label) => {
  const result = String(value ?? fallback).toLowerCase();
  if (!allowed.has(result)) throw new TypeError(label + " معتبر نیست.");
  return result;
};

export function createCharacterDesign(input = {}) {
  const style = pick(input.style, STYLES, "cartoon", "سبک شخصیت");
  const faceShape = pick(input.faceShape, FACE_SHAPES, "oval", "فرم چهره");
  const bodyType = pick(input.bodyType, BODY_TYPES, "average", "اندام");
  const expression = pick(input.expression, EXPRESSIONS, "neutral", "حالت چهره");
  const pose = pick(input.pose, POSES, "standing", "حالت بدن");
  const bodyMotion = pick(input.bodyMotion, BODY_MOTIONS, "idle", "حرکت بدن");
  const characterName = text(input.name, "ARASH Character", 60);
  const design = {
    characterName, style,
    ageGroup: pick(input.ageGroup, new Set(["child", "teen", "adult", "elder"]), "adult", "گروه سنی"),
    presentation: pick(input.presentation, new Set(["female", "male", "androgynous", "creature"]), "androgynous", "ظاهر شخصیت"),
    face: {
      shape: faceShape,
      eyes: text(input.eyes, style === "anime" ? "large expressive eyes" : "expressive friendly eyes"),
      nose: text(input.nose, "soft stylized nose"),
      mouth: text(input.mouth, "natural stylized mouth"),
      skinOrSurface: text(input.skinOrSurface, "user-selected tone or material"),
      expression
    },
    hair: { style: text(input.hairStyle, "layered hairstyle"), color: text(input.hairColor, "dark") },
    outfit: {
      description: text(input.outfit, "original everyday outfit", 240),
      colors: Array.isArray(input.outfitColors) ? input.outfitColors.slice(0, 5).map(v => text(v, "", 24)) : ["midnight blue", "silver"],
      accessories: Array.isArray(input.accessories) ? input.accessories.slice(0, 8).map(v => text(v, "", 40)) : []
    },
    body: { type: bodyType, proportions: text(input.proportions, style === "anime" ? "stylized anime proportions" : "balanced cartoon proportions") },
    pose,
    bodyMotion,
    identity: { seed: Number.isInteger(input.seed) ? input.seed : null, keepFaceConsistent: input.keepFaceConsistent !== false }
  };
  const prompt = [
    "Create an original " + style + " character design sheet.",
    "Character: " + characterName + "; age group: " + design.ageGroup + "; presentation: " + design.presentation + ".",
    "Face: " + faceShape + ", " + design.face.eyes + ", " + design.face.nose + ", " + design.face.mouth + "; expression: " + expression + ".",
    "Hair: " + design.hair.style + ", " + design.hair.color + ".",
    "Outfit: " + design.outfit.description + "; colors: " + design.outfit.colors.join(", ") + ".",
    "Body: " + bodyType + ", " + design.body.proportions + "; pose: " + pose + "; motion cycle: " + bodyMotion + ".",
    "Show front, side and three-quarter views with consistent identity; clean uncluttered background."
  ].join(" ");
  return {
    engine: "ARASH CHARACTER",
    version: "0.1.0",
    status: "character-design-spec-ready",
    design,
    prompt,
    expressionLibrary: [...EXPRESSIONS],
    poseLibrary: [...POSES],
    bodyMotionLibrary: [...BODY_MOTIONS],
    render: { submitted: false, provider: null, artifactUrl: null, status: "provider-required" },
    limitations: ["این خروجی برگه مشخصات و پرامپت شخصیت است؛ تصویر نهایی تا اتصال مدل تولید تصویر ساخته نمی‌شود.", "ثبات چهره بین چند تصویر به مدل تصویر و تنظیمات seed/reference وابسته است."]
  };
}
