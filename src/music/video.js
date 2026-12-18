// ARASH MUSIC VIDEO — local audio visualizer recorder.
// Combines a generated audio Blob with an animated canvas; no upload or paid API.
export async function createMusicVideo(audioBlob, title = "ARASH AI") {
  if (!(audioBlob instanceof Blob)) throw new Error("فایل صوتی معتبر نیست.");
  const AC = globalThis.AudioContext || globalThis.webkitAudioContext;
  if (!AC || !globalThis.MediaRecorder) throw new Error("ضبط ویدئو در این مرورگر پشتیبانی نمی‌شود.");
  const audio = new Audio();
  const audioUrl = URL.createObjectURL(audioBlob);
  audio.src = audioUrl;
  audio.preload = "auto";
  const canvas = document.createElement("canvas");
  canvas.width = 640; canvas.height = 360;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("ساخت بوم ویدئو ممکن نیست.");
  const stream = canvas.captureStream(24);
  const audioContext = new AC();
  const source = audioContext.createMediaElementSource(audio);
  const audioOut = audioContext.createMediaStreamDestination();
  source.connect(audioOut); source.connect(audioContext.destination);
  audioOut.stream.getAudioTracks().forEach(track => stream.addTrack(track));
  const types = ["video/webm;codecs=vp9,opus","video/webm;codecs=vp8,opus","video/webm"];
  const mimeType = types.find(type => MediaRecorder.isTypeSupported(type));
  if (!mimeType) { audioContext.close(); URL.revokeObjectURL(audio.src); throw new Error("فرمت ضبط ویدئو در این مرورگر پشتیبانی نمی‌شود."); }
  const recorder = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: 1800000 });
  const chunks = [];
  const done = new Promise((resolve, reject) => {
    recorder.ondataavailable = event => { if (event.data?.size) chunks.push(event.data); };
    recorder.onerror = () => reject(new Error("ضبط موزیک‌ویدئو ناموفق بود."));
    recorder.onstop = () => resolve(new Blob(chunks, { type: mimeType }));
  });
  const draw = () => {
    const w=canvas.width,h=canvas.height,t=audio.currentTime||0;
    const gradient=ctx.createLinearGradient(0,0,w,h);
    gradient.addColorStop(0,"#09051f"); gradient.addColorStop(.55,"#32105e"); gradient.addColorStop(1,"#061d3b");
    ctx.fillStyle=gradient;ctx.fillRect(0,0,w,h);
    for(let i=0;i<42;i++){
      const wave=Math.abs(Math.sin(t*2.1+i*.47)*Math.cos(t*.8+i*.19));
      const bar=14+wave*118;
      const x=18+i*14;
      const g=ctx.createLinearGradient(0,h/2-bar,0,h/2+bar);
      g.addColorStop(0,"#42e8ff");g.addColorStop(.5,"#d44cff");g.addColorStop(1,"#ff4bb8");
      ctx.fillStyle=g;ctx.fillRect(x,h/2-bar,7,bar*2);
    }
    ctx.textAlign="center";ctx.direction="rtl";ctx.fillStyle="#fff";
    ctx.shadowColor="#b94dff";ctx.shadowBlur=18;ctx.font="bold 27px Tahoma,Arial";
    const clean=String(title).slice(0,55);ctx.fillText(clean,w/2,72,w-50);
    ctx.shadowBlur=0;ctx.font="14px Tahoma,Arial";ctx.fillStyle="#b9eaff";
    ctx.fillText("ARASH AI · LOCAL MUSIC VISUALIZER",w/2,h-24);
    if(!audio.paused&&!audio.ended) requestAnimationFrame(draw);
  };
  try {
    await audioContext.resume();
    await new Promise((resolve,reject)=>{audio.oncanplay=resolve;audio.onerror=()=>reject(new Error("فایل صوتی برای ویدئو آماده نشد."));audio.load();});
    recorder.start(250);
    const ended = new Promise(resolve=>audio.addEventListener("ended",resolve,{once:true}));
    await audio.play();
    draw();
    await ended;
    if(recorder.state!=="inactive")recorder.stop();
    const blob=await done;
    if(blob.size<1000)throw new Error("فایل موزیک‌ویدئو خالی است.");
    return {blob,format:"WebM",duration:audio.duration};
  } finally {
    if(recorder.state!=="inactive")recorder.stop();
    audio.pause();audio.src="";
    URL.revokeObjectURL(audioUrl);
    stream.getTracks().forEach(track=>track.stop());
    await audioContext.close().catch(()=>{});
  }
}
