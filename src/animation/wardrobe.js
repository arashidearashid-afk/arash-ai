// ARASH AI — shared modular wardrobe catalog for female and male characters.
// This file defines selectable design/fit metadata. It does NOT pretend that a
// prompt or catalog entry is already a finished, skinned 3D mesh.
const BODY_PROFILES = Object.freeze({
  female: { id: "female", label: "بدن زنانه", fitKey: "female" },
  male: { id: "male", label: "بدن مردانه", fitKey: "male" },
  androgynous: { id: "androgynous", label: "بدن خنثی", fitKey: "androgynous" }
});

const item = (id, name, prompt, anchors, supportedProfiles = ["female", "male", "androgynous"]) =>
  Object.freeze({ id, name, prompt, anchors: Object.freeze(anchors), supportedProfiles: Object.freeze(supportedProfiles) });

export const WARDROBE_CATALOG = Object.freeze({
  hair: [
    item("ponytail-blonde", "دم‌اسبی بلوند", "high blonde ponytail, groomed layered hair clumps, clean natural hairline, separate bangs and flyaways", ["head", "hair-scalp"]),
    item("long-straight", "موی بلند صاف", "long straight layered hair with clean hairline and separated locks", ["head", "hair-scalp"]),
    item("wavy-shoulder", "موی موج‌دار تا شانه", "shoulder-length soft waves with layered locks", ["head", "hair-scalp"]),
    item("short-bob", "کوتاهی باب", "chin-length bob haircut with shaped layered ends", ["head", "hair-scalp"]),
    item("curly", "موی فر", "defined curls with layered volume and individual curl clumps", ["head", "hair-scalp"]),
    item("short-textured", "موی کوتاه حالت‌دار", "short textured masculine haircut with tapered sides and groomed top", ["head", "hair-scalp"]),
    item("short-classic", "موی کوتاه کلاسیک", "classic short haircut with natural hairline and clean silhouette", ["head", "hair-scalp"])
  ],
  tops: [
    item("tee-white", "تی‌شرت سفید آستین‌کوتاه", "fitted white cotton short-sleeve T-shirt, separate sleeves, collar, hem, seams and natural folds", ["chest", "shoulders", "upper-arms"]),
    item("tee-pink", "تی‌شرت صورتی", "soft pink cotton short-sleeve T-shirt with tailored seams and natural folds", ["chest", "shoulders", "upper-arms"]),
    item("tee-yellow", "تی‌شرت زرد", "warm yellow cotton short-sleeve T-shirt with tailored seams and natural folds", ["chest", "shoulders", "upper-arms"]),
    item("hoodie", "هودی", "hooded sweatshirt with separate hood, ribbed cuffs, waistband, stitching and cloth folds", ["chest", "shoulders", "upper-arms", "neck"]),
    item("shirt-male", "پیراهن مردانه", "tailored men's shirt with collar, button placket, cuffs, seams and fabric folds", ["chest", "shoulders", "upper-arms"], ["male", "androgynous"]),
    item("tank-top", "تاپ", "tailored sleeveless top with finished armholes, neckline and hem", ["chest", "shoulders"], ["female", "androgynous"])
  ],
  bottoms: [
    item("denim-mini", "دامن جین کوتاه", "short denim A-line skirt with waistband, pockets, stitching, hem thickness and natural folds", ["pelvis", "waist", "upper-legs"], ["female", "androgynous"]),
    item("denim-jeans", "شلوار جین", "five-pocket denim jeans with waistband, fly, seams, hems and knee folds", ["pelvis", "waist", "upper-legs", "lower-legs"]),
    item("black-leggings", "لگ مشکی", "opaque athletic leggings with stretch fabric, waistband and seam details", ["pelvis", "waist", "upper-legs", "lower-legs"], ["female", "androgynous"]),
    item("pleated-skirt", "دامن پلیسه", "pleated skirt with distinct pleats, waistband and believable cloth motion", ["pelvis", "waist", "upper-legs"], ["female", "androgynous"]),
    item("denim-shorts", "شلوارک جین", "denim shorts with waistband, pockets, stitched hems and natural folds", ["pelvis", "waist", "upper-legs"]),
    item("tailored-trousers", "شلوار پارچه‌ای", "tailored trousers with waistband, fly, pockets, seams and knee folds", ["pelvis", "waist", "upper-legs", "lower-legs"]),
    item("cargo-pants", "شلوار کارگو", "cargo trousers with side pockets, reinforced seams, waistband and natural folds", ["pelvis", "waist", "upper-legs", "lower-legs"])
  ],
  shoes: [
    item("sneakers-white-pink", "کتانی سفید صورتی", "pair of anatomically fitted white and soft-pink low-top sneakers with separate rubber soles, uppers, tongues, eyelets and laces", ["left-foot", "right-foot"]),
    item("sneakers-white", "کتانی سفید", "pair of white low-top sneakers with separate rubber soles, uppers, tongues and laces", ["left-foot", "right-foot"]),
    item("ankle-boots", "نیم‌بوت", "pair of ankle boots with structured shafts, stitched panels, heel and detailed soles", ["left-foot", "right-foot"]),
    item("knee-boots", "بوت بلند", "pair of knee-high boots with fitted shafts, seams, heel and detailed soles", ["left-foot", "right-foot"], ["female", "androgynous"]),
    item("mens-boots", "بوت مردانه", "pair of sturdy men's boots with structured ankle shafts, eyelets, laces and layered soles", ["left-foot", "right-foot"], ["male", "androgynous"])
  ]
});

export const DEFAULT_WARDROBE = Object.freeze({
  hair: "ponytail-blonde",
  top: "tee-white",
  bottom: "denim-mini",
  shoes: "sneakers-white-pink"
});

function findItem(group, id, bodyProfile) {
  const entry = WARDROBE_CATALOG[group]?.find(candidate => candidate.id === id);
  if (!entry) throw new TypeError("انتخاب یکی از اجزای پوشش معتبر نیست: " + group + "/" + id);
  if (!entry.supportedProfiles.includes(bodyProfile)) {
    throw new TypeError("این مدل برای فرم بدن انتخاب‌شده هنوز فیت نشده است: " + id + "/" + bodyProfile);
  }
  return entry;
}

export function resolveWardrobe(selection = {}, options = {}) {
  const bodyProfile = options.bodyProfile || "female";
  if (!Object.hasOwn(BODY_PROFILES, bodyProfile)) {
    throw new TypeError("فرم بدن معتبر نیست: " + bodyProfile);
  }
  const chosen = {
    hair: findItem("hair", selection.hair || DEFAULT_WARDROBE.hair, bodyProfile),
    top: findItem("tops", selection.top || DEFAULT_WARDROBE.top, bodyProfile),
    bottom: findItem("bottoms", selection.bottom || DEFAULT_WARDROBE.bottom, bodyProfile),
    shoes: findItem("shoes", selection.shoes || DEFAULT_WARDROBE.shoes, bodyProfile)
  };
  return {
    bodyProfile,
    selection: {
      hair: chosen.hair.id,
      top: chosen.top.id,
      bottom: chosen.bottom.id,
      shoes: chosen.shoes.id
    },
    items: chosen,
    attachmentMap: Object.fromEntries(Object.entries(chosen).map(([slot, entry]) => [slot, [...entry.anchors]])),
    visualPrompt: Object.values(chosen).map(entry => entry.prompt).join("; "),
    requiresMeshAssets: true,
    requiresProfileFit: true,
    status: "design-specification"
  };
}

export function buildWardrobeLibrary() {
  const slots = Object.fromEntries(Object.entries(WARDROBE_CATALOG).map(([group, entries]) => [
    group,
    entries.map(({ id, name, prompt, anchors, supportedProfiles }) => ({
      id, name, prompt, anchors: [...anchors], supportedProfiles: [...supportedProfiles]
    }))
  ]));
  return {
    ...slots,
    bodyProfiles: Object.values(BODY_PROFILES).map(profile => ({ ...profile })),
    slots,
    assetContract: {
      required: ["real-3d-mesh", "clean-topology", "uvs", "materials", "body-profile-fit", "armature-weights", "pose-deformation-tests"],
      status: "specification-only-until-mesh-assets-are-built-and-validated"
    }
  };
}
