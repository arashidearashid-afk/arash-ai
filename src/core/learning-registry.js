// Persistent registry of models trained for ARASH.
// This metadata is part of the brain's knowledge; it does not claim runtime inference
// until a compatible inference adapter has been installed and validated.
export const LEARNED_MODELS = Object.freeze({
  humanoidMotionNextFrame: Object.freeze({
    id: "arash-100style-motion-gru-v1",
    status: "trained-and-registered",
    task: "next-frame-pose-prediction",
    architecture: "PoseGRU",
    training: Object.freeze({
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
    runtime: Object.freeze({
      integrated: false,
      inferenceAdapter: null,
      rigRetargetingValidated: false
    }),
    capabilities: Object.freeze([
      "predict-next-3d-joint-position-frame-from-16-frame-history"
    ]),
    limitations: Object.freeze([
      "not-text-to-animation",
      "not-text-to-video",
      "no-facial-expression-generation",
      "no-hand-or-finger-performance",
      "no-clothing-or-hair-simulation",
      "no-rig-retargeting-validation",
      "no-foot-contact-guarantee",
      "no-scene-or-camera-generation"
    ])
  })
});

export function getLearnedModelRegistry() {
  return LEARNED_MODELS;
}
