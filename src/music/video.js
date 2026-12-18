// ARASH MUSIC VIDEO — local, audio-reactive visualizer recorder.
// Combines a generated audio Blob with live frequency analysis and Canvas capture.
// Everything runs in the browser: no upload, API key, or paid service.
export async function createMusicVideo(audioBlob, title = "ARASH AI") {
  if (!(audioBlob instanceof Blob) || !audioBlob.size) throw new Error("فایل صوتی معتبر نیست.");
  const AC = globalThis.AudioContext || globalThis.webkitAudioContext;
  if (!AC || !globalThis.MediaRecorder || !HTMLCanvasElement.prototype.captureStream) {
    throw new Error("ضبط ویدئو در این مرورگر پشتیبانی نمی‌شود.");
  }

  const audio = new Audio();
  const audioUrl = URL.createObjectURL(audioBlob);
  audio.src = audioUrl;
  audio.preload = "auto";

  const canvas = document.createElement("canvas");
  canvas.width = 960;
  canvas.height = 540;
  const ctx = canvas.getContext("2d", { alpha: false });
  if (!ctx) {
    URL.revokeObjectURL(audioUrl);
    throw new Error("ساخت بوم ویدئو ممکن نیست.");
  }

  const stream = canvas.captureStream(30);
  const audioContext = new AC();
  let recorder;
  let animationFrame = 0;
  let audioOut;
  let source;
  let analyser;
  let audioData;

  const draw = () => {
    const w = canvas.width;
    const h = canvas.height;
    const t = audio.currentTime || 0;
    if (analyser && audioData) analyser.getByteFrequencyData(audioData);

    const energy = audioData
      ? audioData.reduce((sum, value) => sum + value, 0) / (audioData.length * 255)
      : 0;
    const bass = audioData
      ? audioData.slice(0, 12).reduce((sum, value) => sum + value, 0) / (12 * 255)
      : 0;

    const bg = ctx.createLinearGradient(0, 0, w, h);
    bg.addColorStop(0, "#08051c");
    bg.addColorStop(.48, "#25104f");
    bg.addColorStop(1, "#061d38");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    // Soft audio-reactive halo behind the spectrum.
    const radius = 105 + bass * 115;
    const halo = ctx.createRadialGradient(w / 2, h / 2, 8, w / 2, h / 2, radius * 2.4);
    halo.addColorStop(0, `rgba(91,220,255,${.12 + energy * .2})`);
    halo.addColorStop(.55, `rgba(190,65,255,${.08 + bass * .18})`);
    halo.addColorStop(1, "rgba(10,5,30,0)");
    ctx.fillStyle = halo;
    ctx.fillRect(0, 0, w, h);

    // Mirrored frequency bars react to the actual generated audio.
    const count = 64;
    const gap = 5;
    const barWidth = (w - 100 - gap * (count - 1)) / count;
    const baseline = h * .57;
    for (let i = 0; i < count; i++) {
      const bin = audioData ? audioData[Math.min(audioData.length - 1, Math.floor(i * audioData.length / count))] / 255 : 0;
      const pulse = .12 + bin * .88;
      const height = 12 + pulse * (75 + bass * 145);
      const x = 50 + i * (barWidth + gap);
      const gradient = ctx.createLinearGradient(0, baseline - height, 0, baseline + height);
      gradient.addColorStop(0, "#54eaff");
      gradient.addColorStop(.48, "#c65bff");
      gradient.addColorStop(1, "#ff58ba");
      ctx.fillStyle = gradient;
      ctx.shadowColor = "#a74dff";
      ctx.shadowBlur = 8 + energy * 12;
      ctx.fillRect(x, baseline - height, barWidth, height * 2);
    }
    ctx.shadowBlur = 0;

    // Rotating rings subtly expand with the low-frequency energy.
    ctx.save();
    ctx.translate(w / 2, h * .57);
    ctx.rotate(t * .12);
    ctx.strokeStyle = `rgba(180,220,255,${.12 + energy * .22})`;
    ctx.lineWidth = 2;
    for (let i = 0; i < 3; i++) {
      ctx.beginPath();
      ctx.ellipse(0, 0, 105 + i * 19 + bass * 25, 32 + i * 9 + bass * 12, 0, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();

    ctx.direction = "rtl";
    ctx.textAlign = "center";
    ctx.fillStyle = "#fff";
    ctx.shadowColor = "#b94dff";
    ctx.shadowBlur = 22;
    ctx.font = "bold 38px Tahoma,Arial,sans-serif";
    ctx.fillText(String(title || "ARASH AI").slice(0, 55), w / 2, 105, w - 100);
    ctx.shadowBlur = 0;
    ctx.font = "16px Tahoma,Arial,sans-serif";
    ctx.fillStyle = "#b9eaff";
    ctx.fillText("ARASH AI  •  AUDIO-REACTIVE MUSIC VISUALIZER", w / 2, h - 38);
    if (!audio.paused && !audio.ended) animationFrame = requestAnimationFrame(draw);
  };

  try {
    await audioContext.resume();
    source = audioContext.createMediaElementSource(audio);
    analyser = audioContext.createAnalyser();
    analyser.fftSize = 256;
    analyser.smoothingTimeConstant = .82;
    audioData = new Uint8Array(analyser.frequencyBinCount);
    audioOut = audioContext.createMediaStreamDestination();
    source.connect(analyser);
    analyser.connect(audioOut);
    source.connect(audioContext.destination);
    audioOut.stream.getAudioTracks().forEach(track => stream.addTrack(track));

    const types = ["video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm"];
    const mimeType = types.find(type => MediaRecorder.isTypeSupported(type));
    if (!mimeType) throw new Error("فرمت ضبط ویدئو در این مرورگر پشتیبانی نمی‌شود.");

    recorder = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: 2400000 });
    const chunks = [];
    const done = new Promise((resolve, reject) => {
      recorder.ondataavailable = event => {
        if (event.data?.size) chunks.push(event.data);
      };
      recorder.onerror = () => reject(new Error("ضبط موزیک‌ویدئو ناموفق بود."));
      recorder.onstop = () => resolve(new Blob(chunks, { type: mimeType }));
    });

    await new Promise((resolve, reject) => {
      if (audio.readyState >= 2) return resolve();
      audio.oncanplay = resolve;
      audio.onerror = () => reject(new Error("فایل صوتی برای ویدئو آماده نشد."));
      audio.load();
    });

    draw();
    recorder.start(250);
    const ended = new Promise(resolve => audio.addEventListener("ended", resolve, { once: true }));
    await audio.play();
    if (!animationFrame) animationFrame = requestAnimationFrame(draw);
    await ended;
    if (recorder.state !== "inactive") recorder.stop();
    const blob = await done;
    if (blob.size < 1000) throw new Error("فایل موزیک‌ویدئو خالی است.");
    return { blob, format: "WebM", duration: audio.duration };
  } finally {
    cancelAnimationFrame(animationFrame);
    if (recorder && recorder.state !== "inactive") recorder.stop();
    audio.pause();
    audio.removeAttribute("src");
    audio.load();
    URL.revokeObjectURL(audioUrl);
    stream.getTracks().forEach(track => track.stop());
    await audioContext.close().catch(() => {});
  }
}
