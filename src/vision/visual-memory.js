const MAX_FILE_BYTES = 8 * 1024 * 1024;
const ALLOWED_IMAGE_TYPES = new Set(["image/png", "image/jpeg", "image/webp"]);
const ALLOWED_DOMAINS = new Set(["character", "animal", "vehicle", "building", "nature", "object", "other"]);

export async function handleVisualMemoryAction(body, form, env) {
  if (!env.DB) return reply({ success: false, error: "اتصال D1 در دسترس نیست." }, 503);
  if (!env.ASSET_VAULT) return reply({ success: false, error: "فضای خصوصی ASSET_VAULT به Worker متصل نیست؛ هیچ فایلی ذخیره نشد." }, 503);

  await ensureSchema(env.DB);
  const action = String(body.action || "");

  if (action === "visual-class-map-save") {
    let classes;
    try { classes = JSON.parse(String(body.classesJson || "")); }
    catch (_) { return reply({ success: false, error: "JSON کلاس‌ها معتبر نیست." }, 400); }
    if (!classes || typeof classes !== "object" || Array.isArray(classes) || Object.keys(classes).length < 2 || Object.keys(classes).length > 64) {
      return reply({ success: false, error: "نقشه کلاس باید بین ۲ تا ۶۴ کلاس داشته باشد." }, 400);
    }
    const ids = Object.values(classes);
    if (Object.keys(classes).some(name => !/^[a-z][a-z0-9_]{0,39}$/.test(name)) ||
        ids.some(id => !Number.isInteger(id) || id < 0) ||
        [...ids].sort((a,b) => a-b).some((id,index) => id !== index) ||
        classes.background !== 0) {
      return reply({ success: false, error: "نام کلاس‌ها باید انگلیسی ساده باشد؛ شناسه‌ها پیوسته از صفر باشند و background برابر صفر باشد." }, 400);
    }
    const now = new Date().toISOString();
    await env.DB.prepare("INSERT INTO arash_visual_class_maps (map_id,classes_json,updated_at) VALUES ('global',?,?) ON CONFLICT(map_id) DO UPDATE SET classes_json=excluded.classes_json,updated_at=excluded.updated_at")
      .bind(JSON.stringify(classes), now).run();
    return reply({ success: true, classes, updatedAt: now });
  }

  if (action === "visual-class-map-get") {
    const row = await env.DB.prepare("SELECT classes_json,updated_at FROM arash_visual_class_maps WHERE map_id = 'global'").first();
    return reply({ success: true, classes: row?.classes_json ? JSON.parse(row.classes_json) : null, updatedAt: row?.updated_at || null });
  }

  if (action === "visual-model-register") {
    if (!form) return reply({ success: false, error: "فایل مدل باید به‌صورت multipart ارسال شود." }, 400);
    const modelFile = form.get("modelFile");
    const modelName = String(form.get("modelName") || "arash-vision-segmentation").trim().slice(0, 100);
    const version = String(form.get("version") || "").trim().slice(0, 80);
    const runtimeAdapter = String(form.get("runtimeAdapter") || "");
    const manifestHash = String(form.get("datasetManifestSha256") || "");
    let metrics;
    try { metrics = JSON.parse(String(form.get("metricsJson") || "")); }
    catch (_) { return reply({ success: false, error: "گزارش ارزیابی JSON معتبر نیست." }, 400); }
    if (!isFile(modelFile) || modelFile.size < 1 || modelFile.size > 20 * 1024 * 1024) {
      return reply({ success: false, error: "فایل ONNX باید بین ۱ بایت تا ۲۰ مگابایت باشد." }, 413);
    }
    if (!modelName || !/^[a-zA-Z0-9._-]{1,80}$/.test(version) || runtimeAdapter !== "onnxruntime-web" || !/^[a-f0-9]{64}$/i.test(manifestHash)) {
      return reply({ success: false, error: "نام، نسخه، runtime یا هش مجموعه داده معتبر نیست." }, 400);
    }
    const trainCount = Number(metrics.training_examples);
    const evalCount = Number(metrics.evaluation_examples);
    const miou = Number(metrics.validation_mIoU);
    if (!Number.isInteger(trainCount) || !Number.isInteger(evalCount) || trainCount < 1 || evalCount < 1 ||
        !Number.isFinite(miou) || miou < 0 || miou > 1 || metrics.architecture !== "deeplabv3_mobilenet_v3_large") {
      return reply({ success: false, error: "گزارش ارزیابی مدل ناقص یا نامعتبر است." }, 400);
    }
    const bytes = await modelFile.arrayBuffer();
    const artifactHash = await sha256(bytes);
    const modelId = crypto.randomUUID();
    const objectKey = "models/vision-segmentation/" + modelId + ".onnx";
    try {
      await env.ASSET_VAULT.put(objectKey, bytes, { metadata: { contentType: "application/onnx", modelId, artifactHash } });
      await env.DB.prepare(
        "INSERT INTO arash_model_registry (model_id,modality,model_name,version,artifact_object_key,artifact_sha256,metrics_json,dataset_manifest_sha256,runtime_adapter,status,created_at,approved_at) VALUES (?,'segmentation',?,?,?,?,?,?,?,'evaluated',?,NULL)"
      ).bind(modelId, modelName, version, objectKey, artifactHash, JSON.stringify(metrics), manifestHash, runtimeAdapter, new Date().toISOString()).run();
    } catch (error) {
      await env.ASSET_VAULT.delete(objectKey);
      console.error("Model registry write failed:", String(error?.message || error).slice(0, 240));
      return reply({ success: false, error: "ثبت مدل در registry ناموفق بود؛ فایل ناقص پاک شد." }, 503);
    }
    return reply({ success: true, modelId, status: "evaluated-awaiting-owner-approval", metrics: { validation_mIoU: miou, training_examples: trainCount, evaluation_examples: evalCount } });
  }

  if (action === "visual-model-list") {
    const result = await env.DB.prepare(
      "SELECT model_id,modality,model_name,version,artifact_sha256,metrics_json,dataset_manifest_sha256,runtime_adapter,status,created_at,approved_at FROM arash_model_registry ORDER BY created_at DESC LIMIT 50"
    ).all();
    return reply({ success: true, models: result.results || [] });
  }

  if (action === "visual-model-review") {
    const modelId = String(body.modelId || "");
    const decision = String(body.decision || "");
    if (!/^[0-9a-f-]{36}$/i.test(modelId) || !["approve","reject"].includes(decision)) {
      return reply({ success: false, error: "شناسه مدل یا تصمیم معتبر نیست." }, 400);
    }
    const row = await env.DB.prepare("SELECT artifact_object_key,status FROM arash_model_registry WHERE model_id = ?").bind(modelId).first();
    if (!row) return reply({ success: false, error: "مدل در registry پیدا نشد." }, 404);
    if (decision === "approve") {
      if (row.status !== "evaluated") return reply({ success: false, error: "فقط مدل ارزیابی‌شده قابل تأیید است." }, 409);
      const artifact = await env.ASSET_VAULT.get(row.artifact_object_key, "arrayBuffer");
      if (!artifact) return reply({ success: false, error: "فایل مدل در فضای خصوصی پیدا نشد." }, 409);
    }
    await env.DB.prepare("UPDATE arash_model_registry SET status = ?, approved_at = ? WHERE model_id = ?")
      .bind(decision === "approve" ? "approved" : "rejected", decision === "approve" ? new Date().toISOString() : null, modelId).run();
    return reply({ success: true, modelId, status: decision === "approve" ? "approved" : "rejected" });
  }

  if (action === "visual-model-file") {
    const modelId = String(body.modelId || "");
    if (!/^[0-9a-f-]{36}$/i.test(modelId)) return reply({ success: false, error: "شناسه مدل معتبر نیست." }, 400);
    const row = await env.DB.prepare("SELECT artifact_object_key,status,artifact_sha256 FROM arash_model_registry WHERE model_id = ?").bind(modelId).first();
    if (!row || row.status !== "approved") return reply({ success: false, error: "مدل تأییدشده‌ای برای اجرا پیدا نشد." }, 404);
    const artifact = await env.ASSET_VAULT.getWithMetadata(row.artifact_object_key, "arrayBuffer");
    if (!artifact?.value) return reply({ success: false, error: "فایل مدل پیدا نشد." }, 404);
    return new Response(artifact.value, { headers: { "Content-Type": "application/onnx", "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff", "Access-Control-Allow-Origin": "https://arashidearashid-afk.github.io", "Vary": "Origin" } });
  }

  if (action === "visual-sample-upload") {
    if (!form) return reply({ success: false, error: "برای ثبت نمونه باید فایل تصویر و ماسک ارسال شود." }, 400);
    const image = form.get("image");
    const mask = form.get("mask");
    const domain = String(form.get("domain") || "").trim().toLowerCase();
    const sourceLicense = String(form.get("sourceLicense") || "").trim().slice(0, 160);
    const sourceReference = String(form.get("sourceReference") || "").trim().slice(0, 500);
    const width = Number(form.get("width"));
    const height = Number(form.get("height"));

    if (!isFile(image) || !isFile(mask)) return reply({ success: false, error: "هر دو فایل تصویر و ماسک الزامی‌اند." }, 400);
    if (!ALLOWED_IMAGE_TYPES.has(image.type) || mask.type !== "image/png") {
      return reply({ success: false, error: "تصویر باید PNG/JPEG/WebP و ماسک باید PNG باشد." }, 415);
    }
    if (image.size < 1 || mask.size < 1 || image.size > MAX_FILE_BYTES || mask.size > MAX_FILE_BYTES) {
      return reply({ success: false, error: "حجم هر فایل باید حداکثر ۸ مگابایت باشد." }, 413);
    }
    if (!ALLOWED_DOMAINS.has(domain) || !sourceLicense || !sourceReference ||
        !Number.isInteger(width) || !Number.isInteger(height) || width < 1 || height < 1 || width > 8192 || height > 8192) {
      return reply({ success: false, error: "دسته‌بندی، مجوز/منبع و ابعاد معتبر تصویر لازم است." }, 400);
    }

    const imageBytes = await image.arrayBuffer();
    const maskBytes = await mask.arrayBuffer();
    const imageHash = await sha256(imageBytes);
    const maskHash = await sha256(maskBytes);
    const duplicate = await env.DB.prepare(
      "SELECT sample_id FROM arash_visual_samples WHERE image_sha256 = ? AND mask_sha256 = ?"
    ).bind(imageHash, maskHash).first();
    if (duplicate) return reply({ success: false, error: "این جفت تصویر و ماسک قبلاً ثبت شده است.", sampleId: duplicate.sample_id }, 409);

    const sampleId = crypto.randomUUID();
    const imageKey = "visual/images/" + sampleId;
    const maskKey = "visual/masks/" + sampleId;
    const createdAt = new Date().toISOString();
    try {
      await env.ASSET_VAULT.put(imageKey, imageBytes, { metadata: { contentType: image.type, sampleId } });
      await env.ASSET_VAULT.put(maskKey, maskBytes, { metadata: { contentType: "image/png", sampleId } });
      await env.DB.prepare(
        "INSERT INTO arash_visual_samples (sample_id,image_object_key,mask_object_key,mime_type,source_license,source_reference,domain,approved,split,image_sha256,mask_sha256,width,height,created_at,approved_at) VALUES (?,?,?,?,?,?,?,0,'unassigned',?,?,?,?,?,NULL)"
      ).bind(sampleId, imageKey, maskKey, image.type, sourceLicense, sourceReference, domain, imageHash, maskHash, width, height, createdAt).run();
    } catch (error) {
      await Promise.allSettled([env.ASSET_VAULT.delete(imageKey), env.ASSET_VAULT.delete(maskKey)]);
      console.error("Visual sample registration failed:", String(error?.message || error).slice(0, 240));
      return reply({ success: false, error: "ذخیره نمونه کامل نشد؛ فایل ناقص پاک‌سازی شد." }, 503);
    }
    return reply({ success: true, sampleId, status: "pending-review", approved: false, note: "نمونه ثبت شد؛ تا تأیید مدیر وارد مجموعه آموزش نمی‌شود." });
  }

  if (action === "visual-memory-status") {
    const classMap = await env.DB.prepare("SELECT classes_json FROM arash_visual_class_maps WHERE map_id = 'global'").first();
    const total = await env.DB.prepare("SELECT COUNT(*) AS count FROM arash_visual_samples").first();
    const approved = await env.DB.prepare("SELECT COUNT(*) AS count FROM arash_visual_samples WHERE approved = 1").first();
    const evaluation = await env.DB.prepare("SELECT COUNT(*) AS count FROM arash_visual_samples WHERE approved = 1 AND split = 'evaluation'").first();
    const domains = await env.DB.prepare("SELECT domain, COUNT(*) AS count FROM arash_visual_samples WHERE approved = 1 GROUP BY domain ORDER BY domain").all();
    const count = Number(approved?.count || 0);
    const evalCount = Number(evaluation?.count || 0);
    const domainRows = domains.results || [];
    return reply({
      success: true,
      storage: { database: "connected", privateVault: "connected" },
      samples: { total: Number(total?.count || 0), approved: count, pending: Number(total?.count || 0) - count, evaluation: evalCount, domains: domainRows },
      readyForTraining: Boolean(classMap?.classes_json) && count >= 100 && evalCount >= 10 && domainRows.every(row => Number(row.count) >= 20),
      classesConfigured: Boolean(classMap?.classes_json),
      classes: classMap?.classes_json ? JSON.parse(classMap.classes_json) : null,
      modelTraining: "not-run",
      inference: "not-connected",
      note: "وضعیت اتصال واقعی پس از احراز هویت مدیر؛ آمادگی داده به معنی آموزش مدل نیست."
    });
  }

  if (action === "visual-sample-list") {
    const result = await env.DB.prepare(
      "SELECT sample_id,domain,mime_type,source_license,source_reference,approved,split,width,height,created_at,approved_at FROM arash_visual_samples ORDER BY created_at DESC LIMIT 200"
    ).all();
    return reply({ success: true, samples: result.results || [] });
  }

  if (action === "visual-sample-review") {
    const sampleId = String(body.sampleId || "");
    const decision = String(body.decision || "");
    if (!/^[0-9a-f-]{36}$/i.test(sampleId) || !["approve", "reject"].includes(decision)) {
      return reply({ success: false, error: "شناسه نمونه یا تصمیم معتبر نیست." }, 400);
    }
    const row = await env.DB.prepare("SELECT sample_id,image_object_key,mask_object_key,image_sha256,mask_sha256 FROM arash_visual_samples WHERE sample_id = ?").bind(sampleId).first();
    if (!row) return reply({ success: false, error: "نمونه پیدا نشد." }, 404);
    if (decision === "reject") {
      await env.DB.prepare("UPDATE arash_visual_samples SET approved = 0, split = 'unassigned', approved_at = NULL WHERE sample_id = ?").bind(sampleId).run();
      return reply({ success: true, sampleId, status: "rejected" });
    }
    const [imageBytes, maskBytes] = await Promise.all([env.ASSET_VAULT.get(row.image_object_key, "arrayBuffer"), env.ASSET_VAULT.get(row.mask_object_key, "arrayBuffer")]);
    if (!imageBytes || !maskBytes) return reply({ success: false, error: "فایل تصویر یا ماسک در فضای خصوصی پیدا نشد؛ نمونه تأیید نشد." }, 409);
    const digest = await sha256(new TextEncoder().encode(sampleId));
    const split = parseInt(digest.slice(0, 8), 16) % 5 === 0 ? "evaluation" : "train";
    await env.DB.prepare("UPDATE arash_visual_samples SET approved = 1, split = ?, approved_at = ? WHERE sample_id = ?")
      .bind(split, new Date().toISOString(), sampleId).run();
    return reply({ success: true, sampleId, status: "approved", split });
  }

  if (action === "visual-dataset-manifest") {
    const result = await env.DB.prepare(
      "SELECT sample_id,image_object_key,mask_object_key,mime_type,domain,split,image_sha256,mask_sha256,width,height,source_license,source_reference FROM arash_visual_samples WHERE approved = 1 ORDER BY sample_id"
    ).all();
    const samples = result.results || [];
    const classMap = await env.DB.prepare("SELECT classes_json FROM arash_visual_class_maps WHERE map_id = 'global'").first();
    const classes = classMap?.classes_json ? JSON.parse(classMap.classes_json) : null;
    const counts = { total: samples.length, train: samples.filter(x => x.split === "train").length, evaluation: samples.filter(x => x.split === "evaluation").length };
    const ready = Boolean(classes) && counts.total >= 100 && counts.evaluation >= 10 &&
      [...new Set(samples.map(x => x.domain))].every(domain => samples.filter(x => x.domain === domain).length >= 20);
    return reply({ success: true, manifest: { version: 1, generatedAt: new Date().toISOString(), classes, samples, counts, readyForTraining: ready }, note: "این فقط manifest است؛ مدل آموزش داده نشده است." });
  }

  if (action === "visual-sample-file") {
    const key = String(body.key || "");
    if (!/^visual\/(images|masks)\/[0-9a-f-]{36}$/i.test(key)) return reply({ success: false, error: "کلید فایل معتبر نیست." }, 400);
    const stored = await env.ASSET_VAULT.getWithMetadata(key, "arrayBuffer");
    if (!stored?.value) return reply({ success: false, error: "فایل پیدا نشد." }, 404);
    const type = key.startsWith("visual/masks/") ? "image/png" : (stored.metadata?.contentType || "application/octet-stream");
    return new Response(stored.value, { headers: { "Content-Type": type, "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff", "Access-Control-Allow-Origin": "https://arashidearashid-afk.github.io", "Vary": "Origin" } });
  }

  return reply({ success: false, error: "عملیات حافظه تصویری ناشناخته است." }, 400);
}

async function ensureSchema(db) {
  await db.prepare(`CREATE TABLE IF NOT EXISTS arash_visual_samples (
    sample_id TEXT PRIMARY KEY, image_object_key TEXT NOT NULL, mask_object_key TEXT NOT NULL,
    mime_type TEXT NOT NULL, source_license TEXT NOT NULL, source_reference TEXT NOT NULL,
    domain TEXT NOT NULL, approved INTEGER NOT NULL DEFAULT 0, split TEXT NOT NULL DEFAULT 'unassigned',
    image_sha256 TEXT NOT NULL, mask_sha256 TEXT NOT NULL, width INTEGER NOT NULL, height INTEGER NOT NULL,
    created_at TEXT NOT NULL, approved_at TEXT
  )`).run();
  await db.prepare("CREATE UNIQUE INDEX IF NOT EXISTS idx_arash_visual_sample_hashes ON arash_visual_samples(image_sha256,mask_sha256)").run();
  await db.prepare("CREATE INDEX IF NOT EXISTS idx_arash_visual_samples_approved ON arash_visual_samples(approved,domain,split)").run();
  await db.prepare(`CREATE TABLE IF NOT EXISTS arash_model_registry (
    model_id TEXT PRIMARY KEY, modality TEXT NOT NULL, model_name TEXT NOT NULL, version TEXT NOT NULL,
    artifact_object_key TEXT NOT NULL, artifact_sha256 TEXT NOT NULL, metrics_json TEXT NOT NULL,
    dataset_manifest_sha256 TEXT NOT NULL, runtime_adapter TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('candidate','evaluated','approved','retired','rejected')),
    created_at TEXT NOT NULL, approved_at TEXT,
    UNIQUE(modality,model_name,version)
  )`).run();
  await db.prepare("CREATE INDEX IF NOT EXISTS idx_arash_model_registry_status ON arash_model_registry(modality,status,created_at)").run();
  await db.prepare(`CREATE TABLE IF NOT EXISTS arash_visual_class_maps (
    map_id TEXT PRIMARY KEY, classes_json TEXT NOT NULL, updated_at TEXT NOT NULL
  )`).run();
}

function isFile(value) {
  return value && typeof value === "object" && typeof value.arrayBuffer === "function" && Number.isFinite(value.size);
}

async function sha256(bytes) {
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
}

function reply(data, status = 200) {
  return new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "Access-Control-Allow-Origin": "https://arashidearashid-afk.github.io", "Vary": "Origin" } });
}
