// ARASH persistent learning registry.
// A stage is marked learned only when a real training/evaluation receipt exists.
const freeze = (value) => Object.freeze(value);

export const LEARNED_MODELS = freeze({
  humanoidMotionNextFrame: freeze({
    id: "arash-100style-motion-gru-v1",
    stage: 1,
    status: "trained-experimental",
    task: "next-frame-pose-prediction",
    architecture: "PoseGRU",
    training: freeze({
      dataset: "100STYLE source skeleton motion clips",
      license: "CC-BY-4.0",
      device: "cpu",
      trainedFromScratch: true,
      epochs: 10,
      sequences: 50,
      trainSequences: 40,
      evaluationSequences: 10,
      joints: 28,
      totalFrames: 240300,
      historyFrames: 16,
      evaluationMae: 0.007929818704724312
    }),
    checkpoint: "models/animation/100style/arash-motion-gru.pt",
    provenance: "models/animation/100style/download-manifest.json",
    runtime: freeze({ integrated: false, inferenceAdapter: null, rigRetargetingValidated: false }),
    limitations: freeze(["not-text-to-animation", "no-face-or-finger-performance", "no-rig-retargeting-validation", "no-foot-contact-guarantee"])
  }),
  bodyBiomechanics: freeze({
    id: "arash-body-biomechanics-gru-v1",
    stage: 2,
    status: "trained-experimental",
    task: "root-motion-and-root-relative-pose-prediction",
    architecture: "BiomechanicsGRU",
    training: freeze({
      dataset: "100STYLE source skeleton motion clips",
      license: "CC-BY-4.0",
      device: "cpu",
      trainedFromScratch: true,
      epochs: 8,
      trainingWindows: 189965,
      evaluationWindows: 49485,
      evaluationSmoothL1: 0.000005868099833605811,
      contactLabelsAvailable: false
    }),
    checkpoint: "models/animation/biomechanics/arash-body-biomechanics-gru.pt",
    provenance: "models/animation/100style/download-manifest.json",
    runtime: freeze({ integrated: false, inferenceAdapter: null, rigRetargetingValidated: false }),
    limitations: freeze(["no-ground-truth-foot-contact", "no-joint-limit-or-torque-constraints", "not-a-complete-biomechanical-simulator"])
  })
});

export const LEARNING_CURRICULUM = freeze([
  freeze({ id: "motion-conditioning", stage: 1, title: "حرکت‌های نام‌دار و دستور متنی", status: "foundation-trained; conditioning-not-trained", prerequisites: ["100STYLE motion sequences"], deliverables: ["action labels", "conditioned motion model", "held-out action evaluation"] }),
  freeze({ id: "body-biomechanics", stage: 2, title: "حرکت طبیعی بدن و مفاصل", status: "trained-experimental", prerequisites: ["diverse licensed motion capture", "joint hierarchy", "contact annotations"], deliverables: ["root-relative pose model", "foot-contact evaluation", "motion smoothness tests"] }),
  freeze({ id: "character-rigging", stage: 3, title: "شخصیت سه‌بعدی، اسکلت و ریگ", status: "training-pipeline-added; not-yet-trained", prerequisites: ["licensed rigged character corpus", "retargeting pairs"], deliverables: ["semantic bone-role classifier", "rig compatibility model", "deformation QA", "retargeted Blender test"] }),
  freeze({ id: "face-performance", stage: 4, title: "صورت، چشم، لب، مو و لباس", status: "planned", prerequisites: ["licensed facial blendshape and speech data", "phoneme timing labels", "hair and cloth simulation test assets"], deliverables: ["expression classifier", "phoneme-to-viseme model", "face and deformation QA"] }),
  freeze({ id: "2d-cartoon-anime", stage: 5, title: "انیمیشن دوبعدی، کارتونی و انیمه", status: "planned", prerequisites: ["licensed frame sequences", "character identity labels", "style labels"], deliverables: ["2D pose and frame model", "identity consistency evaluation", "style consistency evaluation"] }),
  freeze({ id: "vision-to-3d", stage: 6, title: "شناخت عکس و بازسازی سه‌بعدی", status: "segmentation-foundation-only; 3d-reconstruction-not-trained", prerequisites: ["real licensed images and masks", "multi-view or 3D ground truth", "camera and scale metadata"], deliverables: ["real-image segmentation evaluation", "multi-view reconstruction baseline", "mesh geometry QA"] }),
  freeze({ id: "self-critique", stage: 7, title: "ارزیابی و اصلاح خودکار", status: "planned", prerequisites: ["verified outputs from stages 1-6", "human-approved QA labels"], deliverables: ["artifact defect detector", "repair loop", "regression suite and acceptance thresholds"] })
]);

export function getLearnedModelRegistry() {
  return LEARNED_MODELS;
}

export function getLearningCurriculum() {
  return LEARNING_CURRICULUM;
}
