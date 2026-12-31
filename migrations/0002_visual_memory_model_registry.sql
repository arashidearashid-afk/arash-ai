-- ARASH visual dataset and model registry metadata.
-- Image and mask bytes are stored in a private Cloudflare KV namespace binding (ASSET_VAULT); D1 stores metadata only.
CREATE TABLE IF NOT EXISTS arash_visual_samples (
  sample_id TEXT PRIMARY KEY,
  image_object_key TEXT NOT NULL,
  mask_object_key TEXT NOT NULL,
  mime_type TEXT NOT NULL CHECK (mime_type IN ('image/jpeg','image/png','image/webp')),
  source_license TEXT NOT NULL,
  source_reference TEXT NOT NULL,
  domain TEXT NOT NULL,
  approved INTEGER NOT NULL DEFAULT 0 CHECK (approved IN (0,1)),
  split TEXT NOT NULL DEFAULT 'unassigned' CHECK (split IN ('unassigned','train','evaluation')),
  image_sha256 TEXT NOT NULL,
  mask_sha256 TEXT NOT NULL,
  width INTEGER NOT NULL CHECK (width > 0),
  height INTEGER NOT NULL CHECK (height > 0),
  created_at TEXT NOT NULL,
  approved_at TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_arash_visual_sample_hashes
  ON arash_visual_samples(image_sha256, mask_sha256);
CREATE INDEX IF NOT EXISTS idx_arash_visual_samples_approved
  ON arash_visual_samples(approved, domain, split);

CREATE TABLE IF NOT EXISTS arash_model_registry (
  model_id TEXT PRIMARY KEY,
  modality TEXT NOT NULL,
  model_name TEXT NOT NULL,
  version TEXT NOT NULL,
  artifact_object_key TEXT NOT NULL,
  artifact_sha256 TEXT NOT NULL,
  metrics_json TEXT NOT NULL,
  dataset_manifest_sha256 TEXT NOT NULL,
  runtime_adapter TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('candidate','evaluated','approved','retired','rejected')),
  created_at TEXT NOT NULL,
  approved_at TEXT,
  UNIQUE(modality, model_name, version)
);
CREATE INDEX IF NOT EXISTS idx_arash_model_registry_status
  ON arash_model_registry(modality, status, created_at);

CREATE TABLE IF NOT EXISTS arash_visual_class_maps (
  map_id TEXT PRIMARY KEY,
  classes_json TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
