// ARASH persistent learning registry.
// A model is listed as trained only when its checkpoint and evaluation receipt exist.
// All listed components remain experimental and are not yet wired into production inference.
const freeze = (value) => Object.freeze(value);

const model = (id, stage, task, architecture, checkpoint, metrics, limitations, training = {}) =>
  freeze({
    id, stage, status: "trained-experimental", task, architecture,
    training: freeze(training),
    checkpoint,
    metrics,
    runtime: freeze({ integrated: false, inferenceAdapter: null, rigRetargetingValidated: false }),
    limitations: freeze(limitations)
  });

export const LEARNED_MODELS = freeze({
  humanoidMotionNextFrame: model(
    "arash-100style-motion-gru-v1", 1, "next-frame-pose-prediction", "PoseGRU",
    "models/animation/100style/arash-motion-gru.pt",
    "models/animation/100style/training-metrics.json",
    ["not-text-to-animation", "no-face-or-finger-performance", "no-rig-retargeting-validation", "no-foot-contact-guarantee"],
    { dataset: "100STYLE source skeleton motion clips", license: "CC-BY-4.0", device: "cpu", trainedFromScratch: true, epochs: 10, sequences: 50, trainSequences: 40, evaluationSequences: 10, joints: 28, totalFrames: 240300, historyFrames: 16, evaluationMae: 0.007929818704724312 }
  ),
  bodyBiomechanics: model(
    "arash-body-biomechanics-gru-v1", 2, "root-motion-and-root-relative-pose-prediction", "BiomechanicsGRU",
    "models/animation/biomechanics/arash-body-biomechanics-gru.pt",
    "models/animation/biomechanics/training-metrics.json",
    ["no-ground-truth-foot-contact", "no-joint-limit-or-torque-constraints", "not-a-complete-biomechanical-simulator"],
    { dataset: "100STYLE source skeleton motion clips", license: "CC-BY-4.0", device: "cpu", trainedFromScratch: true, epochs: 8, trainingWindows: 189965, evaluationWindows: 49485, evaluationSmoothL1: 0.000005868099833605811, contactLabelsAvailable: false }
  ),
  rigBoneRole: model(
    "arash-rig-bone-role-mlp-v1", 3, "semantic-bone-name-role-classification", "CharacterNgramMLP",
    "models/animation/rigging/arash-rig-bone-role.pt",
    "models/animation/rigging/training-metrics.json",
    ["controlled-bone-name-alias-dataset", "no-skin-weight-generation", "no-mesh-deformation-or-ik", "no-arbitrary-rig-retargeting"],
    { device: "cpu", trainedFromScratch: true, epochs: 12, sourceJointCount: 28, examples: 151, trainExamples: 120, evaluationExamples: 31, evaluationAccuracy: 0.8709677457809448, classes: ["foot","forearm","hand","head","neck","root","shin","spine","upper_arm"] }
  ),
  faceLandmarks: model(
    "arash-face-landmarks-v1", 4, "2d-facial-landmark-regression", "FaceLandmarkRegressor",
    "models/animation/facial/arash-face-landmarks.pt",
    "models/animation/facial/training-metrics.json",
    ["synthetic-drawings-only", "eight-2d-landmarks-only", "not-3d-face-generation", "no-teeth-eyelid-or-blendshape-model"],
    { device: "cpu", trainedFromScratch: true, dataset: "procedurally-generated grayscale faces", samples: 1200, train: 960, heldout: 240, epochs: 8, heldoutMaeNormalized: 0.017314324155449867, landmarks: ["left_eye_center","right_eye_center","nose_tip","left_mouth_corner","right_mouth_corner","chin","left_ear_center","right_ear_center"] }
  ),
  faceParts: model(
    "arash-face-parts-segmentation-v1", 5, "2d-facial-part-semantic-segmentation", "TinyFacePartCNN",
    "models/animation/face-parts/arash-face-parts-segmentation.pt",
    "models/animation/face-parts/training-metrics.json",
    ["synthetic-drawings-only", "not-evaluated-on-photographs", "no-3d-topology-or-blendshapes", "no-independent-teeth-or-tongue-model"],
    { device: "cpu", trainedFromScratch: true, dataset: "procedurally-generated grayscale faces", samples: 1400, train: 1120, heldout: 280, epochs: 10, classes: ["background","face","hair","eyes","eyebrows","nose","mouth","ears"], heldoutMeanForegroundIoU: 0.7659447312989652 }
  ),
  wearables: model(
    "arash-wearables-segmentation-v1", 6, "2d-hair-clothing-shoes-semantic-segmentation", "TinyWearablesCNN",
    "models/animation/wearables/arash-wearables-segmentation.pt",
    "models/animation/wearables/training-metrics.json",
    ["synthetic-drawings-only", "not-evaluated-on-photographs", "no-hair-strands-or-garment-patterns", "no-3d-mesh-fit-or-cloth-physics"],
    { device: "cpu", trainedFromScratch: true, dataset: "locally-generated synthetic front-view character drawings", samples: 1600, train: 1280, heldout: 320, epochs: 10, classes: ["background","skin","hair","upper_clothing","trousers","skirt","shoes"], heldoutMeanForegroundIoU: 0.9336222000236116 }
  )
});

export const LEARNING_CURRICULUM = freeze([
  freeze({ id: "motion-conditioning", stage: 1, title: "پیش‌بینی حرکت بدن", status: "trained-experimental; text-conditioning-not-trained", prerequisites: ["licensed motion sequences"], deliverables: ["pose prediction", "held-out motion evaluation", "rig retargeting"] }),
  freeze({ id: "body-biomechanics", stage: 2, title: "بیومکانیک بدن", status: "trained-experimental; no contact physics", prerequisites: ["diverse licensed motion capture", "contact annotations"], deliverables: ["root-relative pose model", "foot-contact evaluation", "joint constraints"] }),
  freeze({ id: "character-rigging", stage: 3, title: "شناخت اسکلت و ریگ", status: "trained-experimental; semantic names only", prerequisites: ["licensed rigged mesh corpus", "retargeting pairs"], deliverables: ["bone-role mapping", "skin weights", "IK", "deformation QA"] }),
  freeze({ id: "face-landmarks", stage: 4, title: "نقاط کلیدی صورت", status: "trained-synthetic; real-face evaluation missing", prerequisites: ["licensed real-face landmarks"], deliverables: ["robust landmark detector", "face topology alignment"] }),
  freeze({ id: "face-parts", stage: 5, title: "تفکیک اجزای صورت", status: "trained-synthetic; real-photo evaluation missing", prerequisites: ["licensed real-face masks"], deliverables: ["real-photo segmentation", "eyelid/lash/teeth/tongue geometry", "facial blendshapes"] }),
  freeze({ id: "wearables", stage: 6, title: "مو، لباس و کفش", status: "trained-synthetic; real-photo evaluation missing", prerequisites: ["licensed real-person and garment masks", "body measurements"], deliverables: ["hair geometry", "garment patterns", "shoe meshes", "fit and collision tests"] }),
  freeze({ id: "character-assembly", stage: 7, title: "مونتاژ شخصیت سه‌بعدی", status: "asset-pipeline-validation-in-progress; neural assembly-not-trained", prerequisites: ["face/body/hair/clothing/shoe assets", "compatible rig"], deliverables: ["assembled rigged GLB", "skin deformation checks", "facial rig checks", "motion retargeting tests"] }),
  freeze({ id: "2d-cartoon-anime", stage: 8, title: "کارتون و انیمه دوبعدی", status: "planned", prerequisites: ["licensed frame sequences", "character identity labels", "style labels"], deliverables: ["2D pose/frame model", "identity consistency", "style consistency"] }),
  freeze({ id: "vision-to-3d", stage: 9, title: "بازسازی سه‌بعدی از عکس", status: "not-trained", prerequisites: ["licensed multi-view images", "3D ground truth", "camera metadata"], deliverables: ["multi-view reconstruction", "mesh geometry QA"] }),
  freeze({ id: "self-critique", stage: 10, title: "ارزیابی و اصلاح خودکار", status: "planned", prerequisites: ["verified outputs", "human-approved QA labels"], deliverables: ["defect detector", "repair loop", "regression suite"] })
]);

export function getLearnedModelRegistry() {
  return LEARNED_MODELS;
}

export function getLearningCurriculum() {
  return LEARNING_CURRICULUM;
}
