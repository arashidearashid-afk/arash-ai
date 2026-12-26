// ARASH AI — modular character wardrobe catalog.
// Catalog entries are reusable design specifications with rig attachment anchors.
// They do not claim to be production 3D meshes until mesh assets are supplied.
export const WARDROBE_CATALOG = Object.freeze({
  hair: [
    { id: "ponytail-blonde", name: "دم‌اسبی بلوند", prompt: "long blonde hair tied in a clean high ponytail, individual strands, natural hairline, soft flyaways", anchors: ["head", "hair-scalp"] },
    { id: "long-straight", name: "موی بلند صاف", prompt: "long straight layered hair, natural hairline, separated strands", anchors: ["head", "hair-scalp"] },
    { id: "wavy-shoulder", name: "موی موج‌دار تا شانه", prompt: "shoulder-length softly wavy hair with layered strands", anchors: ["head", "hair-scalp"] },
    { id: "short-bob", name: "کوتاهی باب", prompt: "neat chin-length bob haircut with soft layered ends", anchors: ["head", "hair-scalp"] },
    { id: "curly", name: "موی فر", prompt: "defined natural curls with layered volume and individual curl clumps", anchors: ["head", "hair-scalp"] }
  ],
  tops: [
    { id: "tee-white", name: "تی‌شرت سفید آستین‌کوتاه", prompt: "well-fitted white short-sleeve cotton T-shirt with realistic seams and fabric folds", anchors: ["chest", "shoulders", "upper-arms"] },
    { id: "tee-pink", name: "تی‌شرت صورتی آستین‌کوتاه", prompt: "soft pink short-sleeve cotton T-shirt with realistic seams and fabric folds", anchors: ["chest", "shoulders", "upper-arms"] },
    { id: "tee-yellow", name: "تی‌شرت زرد آستین‌کوتاه", prompt: "warm yellow short-sleeve cotton T-shirt with realistic seams and fabric folds", anchors: ["chest", "shoulders", "upper-arms"] },
    { id: "hoodie", name: "هودی", prompt: "casual fitted hoodie with ribbed cuffs, hood, stitching and natural cloth folds", anchors: ["chest", "shoulders", "upper-arms", "neck"] }
  ],
  bottoms: [
    { id: "denim-mini", name: "دامن جین کوتاه", prompt: "modest short blue denim skirt, visible waistband, stitching, pockets and natural denim folds", anchors: ["pelvis", "waist", "upper-legs"] },
    { id: "denim-jeans", name: "شلوار جین", prompt: "blue denim jeans with realistic seams, pockets, waistband and knee folds", anchors: ["pelvis", "waist", "upper-legs", "lower-legs"] },
    { id: "black-leggings", name: "لگ مشکی", prompt: "opaque black athletic leggings with realistic stretch fabric and seam detail", anchors: ["pelvis", "waist", "upper-legs", "lower-legs"] },
    { id: "pleated-skirt", name: "دامن پلیسه", prompt: "knee-length pleated skirt with clean pleats and believable fabric motion", anchors: ["pelvis", "waist", "upper-legs"] }
  ],
  shoes: [
    { id: "sneakers-white-pink", name: "کتانی سفید صورتی", prompt: "pair of white and soft-pink low-top sneakers, matching left and right shoes, detailed laces and rubber soles", anchors: ["left-foot", "right-foot"] },
    { id: "sneakers-white", name: "کتانی سفید", prompt: "pair of clean white low-top sneakers with detailed laces and rubber soles", anchors: ["left-foot", "right-foot"] },
    { id: "ankle-boots", name: "نیم‌بوت", prompt: "pair of ankle boots with matching shape, stitched panels and realistic soles", anchors: ["left-foot", "right-foot"] },
    { id: "knee-boots", name: "بوت بلند", prompt: "pair of knee-high boots with matching shape, structured shafts and detailed soles", anchors: ["left-foot", "right-foot"] }
  ]
});

export const DEFAULT_WARDROBE = Object.freeze({
  hair: "ponytail-blonde",
  top: "tee-white",
  bottom: "denim-mini",
  shoes: "sneakers-white-pink"
});

function findItem(group, id) {
  const item = WARDROBE_CATALOG[group]?.find(entry => entry.id === id);
  if (!item) throw new TypeError("انتخاب یکی از اجزای پوشش معتبر نیست: " + group + "/" + id);
  return item;
}

export function resolveWardrobe(selection = {}) {
  const chosen = {
    hair: findItem("hair", selection.hair || DEFAULT_WARDROBE.hair),
    top: findItem("tops", selection.top || DEFAULT_WARDROBE.top),
    bottom: findItem("bottoms", selection.bottom || DEFAULT_WARDROBE.bottom),
    shoes: findItem("shoes", selection.shoes || DEFAULT_WARDROBE.shoes)
  };
  return {
    selection: {
      hair: chosen.hair.id,
      top: chosen.top.id,
      bottom: chosen.bottom.id,
      shoes: chosen.shoes.id
    },
    items: chosen,
    attachmentMap: Object.fromEntries(Object.entries(chosen).map(([slot, item]) => [slot, item.anchors])),
    visualPrompt: Object.values(chosen).map(item => item.prompt).join("; "),
    requiresMeshAssets: true,
    status: "design-specification"
  };
}

export function buildWardrobeLibrary() {
  return Object.fromEntries(Object.entries(WARDROBE_CATALOG).map(([group, items]) => [
    group,
    items.map(({ id, name, prompt, anchors }) => ({ id, name, prompt, anchors: [...anchors] }))
  ]));
}
