// ARASH production learning curriculum.
// This is an executable capability/evidence registry, not a trained generative model.
// A capability is learned only when a repeatable test produces stored evidence.
export const ANIMATION_LEARNING_CURRICULUM = Object.freeze([
  {
    id: "human-character",
    name: "Human character construction",
    skills: ["continuous body topology", "face and eyes", "hands and fingers", "skin materials", "proportions"],
    prerequisites: [],
    evidence: ["source_asset_license", "front_side_back_reviews", "topology_report", "body_measurements"],
    acceptance: "A complete, proportionate character passes multi-view review with no missing facial or body parts."
  },
  {
    id: "hair-grooming",
    name: "Hair and grooming",
    skills: ["hair caps", "curves or particle strands", "hairline", "volume", "head attachment", "deformation"],
    prerequisites: ["human-character"],
    evidence: ["hair_asset_or_groom_report", "hairline_review", "head_turn_test"],
    acceptance: "Hair covers the intended scalp, follows head motion, and has no visible detachment or major intersections."
  },
  {
    id: "wardrobe-fitting",
    name: "Clothing, tailoring and footwear",
    skills: ["body measurements", "garment patterns or meshes", "surface fitting", "skin weights", "cloth thickness", "shoe-to-foot fit"],
    prerequisites: ["human-character"],
    evidence: ["garment_fit_metrics", "weight_transfer_report", "cloth_pose_review", "shoe_fit_review"],
    acceptance: "Each garment fits the measured body, deforms with the rig, and passes pose/intersection checks."
  },
  {
    id: "rigging",
    name: "Rigging and deformation",
    skills: ["skeleton hierarchy", "skin weighting", "IK/FK", "hands", "facial controls", "corrective shapes"],
    prerequisites: ["human-character"],
    evidence: ["skeleton_report", "weight_validation", "pose_deformation_tests", "facial_expression_tests"],
    acceptance: "Required joints articulate without severe collapsing, detachment or unintended deformation."
  },
  {
    id: "motion",
    name: "Character motion and acting",
    skills: ["walk cycles", "run cycles", "balance", "foot contact", "body mechanics", "retargeting", "facial acting"],
    prerequisites: ["rigging"],
    evidence: ["motion_source_license", "five_second_render", "foot_contact_report", "motion_review"],
    acceptance: "A continuous five-second motion has stable foot contact, no sliding or rig breaks, and passes visual review."
  },
  {
    id: "animals",
    name: "Animals and creatures",
    skills: ["species anatomy", "quadruped rigs", "wing rigs", "gaits", "fur and feathers"],
    prerequisites: [],
    evidence: ["anatomy_reference", "rig_report", "species_motion_test", "visual_review"],
    acceptance: "A selected species has correct major anatomy and a repeatable species-appropriate motion test."
  },
  {
    id: "vehicles-machines",
    name: "Vehicles and mechanical objects",
    skills: ["hard-surface modeling", "aerodynamic fuselage lofting", "swept wing geometry", "cockpit and windows", "engines and nacelles", "parts hierarchy", "mechanical constraints"],
    prerequisites: [],
    evidence: ["component_inventory", "mechanical_hierarchy", "geometry_detail_report", "multi_view_review"],
    acceptance: "A vehicle or aircraft has coherent aerodynamic proportions, connected detailed parts and passes front, side and top view review."
  },
  {
    id: "environments",
    name: "Worlds and environments",
    skills: ["height-field terrain", "mountain ridges and snow caps", "gable-roof architecture", "window and door detailing", "broadleaf and pine trees", "procedural forest distribution", "understory vegetation", "sky and clouds", "scene scale"],
    prerequisites: [],
    evidence: ["scene_inventory", "terrain_geometry_report", "vegetation_distribution_report", "scale_checks", "lighting_review", "camera_review"],
    acceptance: "A mountain, building or forest scene has varied natural forms, consistent scale, coherent layout and readable lighting/camera composition."
  },
  {
    id: "materials",
    name: "Materials, surfaces and simulation",
    skills: ["PBR materials", "skin", "fabric", "metal", "glass", "water", "cloth simulation", "hair shading"],
    prerequisites: [],
    evidence: ["material_manifest", "shader_review", "simulation_stability_report"],
    acceptance: "Materials respond plausibly to lighting and required simulations remain stable in the test scene."
  },
  {
    id: "cinematography",
    name: "Camera, lighting and composition",
    skills: ["shot sizes", "camera movement", "three-point lighting", "continuity", "composition", "color management"],
    prerequisites: ["environments"],
    evidence: ["shot_list", "camera_path_test", "lighting_review", "continuity_review"],
    acceptance: "A shot sequence communicates the action clearly with stable exposure, continuity and composition."
  },
  {
    id: "audio",
    name: "Dialogue, sound and lip sync",
    skills: ["dialogue timing", "phonemes", "lip sync", "voice continuity", "ambience", "effects", "mixing"],
    prerequisites: ["human-character", "motion"],
    evidence: ["audio_license_or_origin", "phoneme_timing_report", "lip_sync_review", "mix_report"],
    acceptance: "Dialogue timing and facial mouth shapes are synchronized and the mix is intelligible."
  },
  {
    id: "render-delivery",
    name: "Rendering, editing and delivery",
    skills: ["render profiles", "frame validation", "color management", "editing", "encoding", "artifact QA"],
    prerequisites: ["cinematography"],
    evidence: ["render_metadata", "frame_integrity_report", "video_probe", "final_review"],
    acceptance: "The delivered video has the requested duration, resolution, frame rate, intact frames and reviewed output."
  }
]);

const REQUIRED_EVIDENCE = ["source_asset_license"];
export function getAnimationLearningCurriculum() {
  return ANIMATION_LEARNING_CURRICULUM.map(domain => ({
    ...domain,
    skills: [...domain.skills],
    prerequisites: [...domain.prerequisites],
    evidence: [...domain.evidence]
  }));
}

// Evidence must be explicit, non-empty and tied to a test run. A successful workflow
// alone is not enough to mark an artistic capability as learned or production-ready.
export function evaluateCapabilityEvidence(domainId, evidence = {}) {
  const domain = ANIMATION_LEARNING_CURRICULUM.find(item => item.id === domainId);
  if (!domain) throw new Error("Unknown ARASH animation capability: " + domainId);
  const missing = domain.evidence.filter(key => {
    const value = evidence[key];
    return value === undefined || value === null || value === "" || value === false;
  });
  const hasRun = Boolean(evidence.runId);
  const hasReview = Boolean(evidence.visualReview === "passed");
  const passed = hasRun && hasReview && missing.length === 0 && evidence.testStatus === "passed";
  return {
    domainId,
    status: passed ? "validated" : (hasRun ? "needs-repair-or-review" : "not-tested"),
    learned: passed,
    productionReady: passed,
    missingEvidence: missing,
    requiresRunId: !hasRun,
    requiresVisualReview: !hasReview,
    note: passed
      ? "Capability validated by recorded test evidence."
      : "Do not mark this capability learned until its repeatable tests and visual review pass."
  };
}
