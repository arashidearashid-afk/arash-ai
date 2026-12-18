// ARASH MUSIC ENGINE — lightweight, offline browser synthesizer.
// Creates an original instrumental WAV locally; no API key, server, or uploaded audio required.
const STYLE = {
  pop: { bpm: 112, wave: "triangle", scale: [0,2,4,7,9], drums: 1 },
  rock: { bpm: 126, wave: "sawtooth", scale: [0,2,4,7,9], drums: 1.2 },
  rap: { bpm: 88, wave: "square", scale: [0,3,5,7,10], drums: 1.25 },
  traditional: { bpm: 92, wave: "triangle", scale: [0,2,3,7,8,10], drums: .8 },
  jazz: { bpm: 108, wave: "sine", scale: [0,2,4,6,7,9,10], drums: .7 },
  electronic: { bpm: 124, wave: "sawtooth", scale: [0,2,4,7,9], drums: 1.35 },
  ambient: { bpm: 76, wave: "sine", scale: [0,2,3,7,9], drums: .25 },
  orchestral: { bpm: 84, wave: "triangle", scale: [0,2,3,5,7,9,10], drums: .65 },
  cinematic: { bpm: 90, wave: "triangle", scale: [0,2,3,5,7,8,10], drums: .9 },
  choir: { bpm: 82, wave: "sine", scale: [0,2,4,5,7,9], drums: .45 }
};
const CHORDS = [[0,4,7],[5,9,0],[7,11,2],[3,7,10]];
function seeded(text) {
  let n = 2166136261;
  for (const c of text) n = Math.imul(n ^ c.charCodeAt(0), 16777619);
  return () => { n += 0x6D2B79F5; let t=n; t=Math.imul(t^t>>>15,t|1); t^=t+Math.imul(t^t>>>7,t|61); return ((t^t>>>14)>>>0)/4294967296; };
}
function addTone(ctx, destination, frequency, start, duration, type, volume, pan=0, detune=0) {
  const osc=ctx.createOscillator(), gain=ctx.createGain(), p=ctx.createStereoPanner();
  osc.type=type; osc.frequency.setValueAtTime(frequency,start); osc.detune.value=detune;
  gain.gain.setValueAtTime(.0001,start);
  gain.gain.linearRampToValueAtTime(volume,start+.025);
  gain.gain.setTargetAtTime(.0001,start+Math.max(.04,duration*.72),Math.max(.025,duration*.12));
  p.pan.value=pan; osc.connect(gain); gain.connect(p); p.connect(destination);
  osc.start(start); osc.stop(start+duration+.08);
}
function addKick(ctx, destination, start, volume) {
  const osc=ctx.createOscillator(), gain=ctx.createGain();
  osc.type="sine"; osc.frequency.setValueAtTime(130,start); osc.frequency.exponentialRampToValueAtTime(42,start+.14);
  gain.gain.setValueAtTime(volume,start); gain.gain.exponentialRampToValueAtTime(.001,start+.19);
  osc.connect(gain); gain.connect(destination); osc.start(start); osc.stop(start+.2);
}
function addHat(ctx, destination, start, volume, random) {
  const length=Math.floor(ctx.sampleRate*.045), buffer=ctx.createBuffer(1,length,ctx.sampleRate), data=buffer.getChannelData(0);
  for(let i=0;i<length;i++) data[i]=(random()*2-1)*(1-i/length);
  const src=ctx.createBufferSource(), filter=ctx.createBiquadFilter(), gain=ctx.createGain();
  src.buffer=buffer; filter.type="highpass"; filter.frequency.value=6500;
  gain.gain.value=volume; src.connect(filter); filter.connect(gain); gain.connect(destination); src.start(start);
}

function splitSyllables(text) {
  const clean=String(text||"").replace(/\[[^\]]*\]/g," ").replace(/\([^)]*\)/g," ").trim();
  if(!clean)return [];
  const out=[];
  for(const word of clean.split(/\s+/).filter(Boolean)){
    const chars=Array.from(word);
    if(/[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]/u.test(word)) out.push(...chars);
    else for(let i=0;i<chars.length;i+=2) out.push(chars.slice(i,i+2).join(""));
  }
  return out.slice(0,240);
}
function addSungSyllable(ctx,destination,frequency,start,duration,voice,index) {
  const fundamental=ctx.createOscillator(), envelope=ctx.createGain();
  const pitch=voice==="female"?1.38:voice==="child"?1.62:(voice==="duet"||voice==="both")?1.16:1;
  fundamental.type="sawtooth";fundamental.frequency.setValueAtTime(frequency*pitch,start);
  fundamental.frequency.linearRampToValueAtTime(frequency*pitch*1.012,start+duration*.45);
  envelope.gain.setValueAtTime(.0001,start);
  envelope.gain.linearRampToValueAtTime(voice==="choir"?.075:.11,start+Math.min(.075,duration*.22));
  envelope.gain.setTargetAtTime(.0001,start+duration*.78,Math.max(.035,duration*.12));
  fundamental.connect(envelope);
  const formants=[{f:520+(index%4)*55,q:5,g:.42},{f:1450+(index%3)*130,q:7,g:.25},{f:2450+(index%5)*90,q:9,g:.12}];
  for(const formant of formants){
    const filter=ctx.createBiquadFilter(),gain=ctx.createGain();
    filter.type="bandpass";filter.frequency.value=formant.f;filter.Q.value=formant.q;
    gain.gain.value=formant.g;envelope.connect(filter);filter.connect(gain);gain.connect(destination);
  }
  fundamental.start(start);fundamental.stop(start+duration+.04);
  if(voice==="duet"||voice==="both"||voice==="choir"){
    const harmony=ctx.createOscillator(),hg=ctx.createGain(),filter=ctx.createBiquadFilter();
    harmony.type="triangle";harmony.frequency.value=frequency*(voice==="choir"?1.5:1.26);
    filter.type="bandpass";filter.frequency.value=1050;filter.Q.value=2;
    hg.gain.setValueAtTime(.0001,start);hg.gain.linearRampToValueAtTime(.035,start+.06);hg.gain.setTargetAtTime(.0001,start+duration*.75,.08);
    harmony.connect(filter);filter.connect(hg);hg.connect(destination);harmony.start(start);harmony.stop(start+duration+.04);
  }
}

function wavBlob(buffer) {
  const channels=buffer.numberOfChannels, frames=buffer.length, bytes=44+frames*channels*2;
  const out=new ArrayBuffer(bytes), view=new DataView(out);
  const write=(offset,str)=>{for(let i=0;i<str.length;i++)view.setUint8(offset+i,str.charCodeAt(i));};
  write(0,"RIFF"); view.setUint32(4,bytes-8,true); write(8,"WAVE"); write(12,"fmt ");
  view.setUint32(16,16,true); view.setUint16(20,1,true); view.setUint16(22,channels,true);
  view.setUint32(24,buffer.sampleRate,true); view.setUint32(28,buffer.sampleRate*channels*2,true);
  view.setUint16(32,channels*2,true); view.setUint16(34,16,true); write(36,"data"); view.setUint32(40,bytes-44,true);
  const data=Array.from({length:channels},(_,i)=>buffer.getChannelData(i));
  let offset=44;
  for(let i=0;i<frames;i++) for(let c=0;c<channels;c++){
    const sample=Math.max(-1,Math.min(1,data[c][i]));
    view.setInt16(offset,sample<0?sample*32768:sample*32767,true); offset+=2;
  }
  return new Blob([out],{type:"audio/wav"});
}
export async function generateMusicWav({prompt="",style="cinematic",mood="auto",duration=24,lyrics="",vocal="instrumental"}={}) {
  const preset=STYLE[style]||STYLE.cinematic, seed=seeded(prompt+"|"+style+"|"+mood);
  const seconds=Math.max(12,Math.min(36,Number(duration)||24)), sampleRate=22050;
  const Offline=globalThis.OfflineAudioContext||globalThis.webkitOfflineAudioContext;
  if(!Offline) throw new Error("مرورگر از تولید صوت آفلاین پشتیبانی نمی‌کند.");
  const ctx=new Offline(2,Math.ceil(seconds*sampleRate),sampleRate);
  const master=ctx.createGain(), compressor=ctx.createDynamicsCompressor();
  master.gain.value=.62; compressor.threshold.value=-18; compressor.ratio.value=3;
  master.connect(compressor); compressor.connect(ctx.destination);
  const beat=60/preset.bpm, bar=beat*4, root=mood==="sad"||mood==="mysterious"?146.83: mood==="happy"||mood==="dance"?164.81:146.83;
  const bars=Math.ceil(seconds/bar);
  for(let b=0;b<bars;b++){
    const chord=CHORDS[(b+(mood==="sad"?1:0))%CHORDS.length], start=b*bar;
    chord.forEach((semi,i)=>{
      const f=root*Math.pow(2,semi/12);
      addTone(ctx,master,f/2,start,bar*.96,"sine",.075,-.25+i*.25);
      addTone(ctx,master,f,start,bar*.9,preset.wave,.035,-.3+i*.3);
    });
    addTone(ctx,master,root/2,start,beat*3.7,"triangle",.13,0);
    for(let step=0;step<8;step++){
      const t=start+step*beat/2;
      if(step%2===0) addKick(ctx,master,t,.24*preset.drums);
      if(step%2===1 || (style==="rock"&&step===6)) addHat(ctx,master,t,.035*preset.drums,seed);
      if((style==="pop"||style==="rock"||style==="rap"||style==="electronic")&&step===4){
        addTone(ctx,master,190,t,.12,"triangle",.055,0);
      }
    }
    for(let n=0;n<8;n++){
      const t=start+n*beat/2, degree=preset.scale[Math.floor(seed()*preset.scale.length)];
      const octave=seed()>.78?2:1, freq=root*Math.pow(2,(degree+12*octave)/12);
      addTone(ctx,master,freq,t,beat*.36,preset.wave,.065,seed()*.8-.4,seed()*8-4);
    }
  }
  const syllables=splitSyllables(lyrics);
  if(vocal!=="instrumental"&&syllables.length){
    const voiceRoot=vocal==="female"?196:vocal==="child"?220:vocal==="choir"?164.81:146.83;
    const noteStep=beat*.48, noteDuration=Math.min(noteStep*.92,.42);
    syllables.forEach((syllable,i)=>{
      const start=.35+i*noteStep;
      if(start+noteDuration>=seconds)return;
      const degree=preset.scale[(i*3+Math.floor(seed()*preset.scale.length))%preset.scale.length];
      const octave=(i%7===5)?2:1;
      const freq=voiceRoot*Math.pow(2,(degree+12*octave)/12);
      addSungSyllable(ctx,master,freq,start,noteDuration,vocal,i);
    });
  }
  const rendered=await ctx.startRendering();
  return {blob:wavBlob(rendered),duration:seconds,format:"WAV",engine:syllables.length&&vocal!=="instrumental"?"ARASH LOCAL SYNTH + FORMANT VOICE v2":"ARASH LOCAL SYNTH v1",details:syllables.length&&vocal!=="instrumental"?"موسیقی و صدای آوازی مصنوعی فرمَنتی، به‌صورت محلی تولید شده؛ تلفظ هنوز طبیعی و در حد خواننده انسانی نیست.":"موسیقی بی‌کلام ساخته‌شده با سنتز محلی مرورگر"};
}
