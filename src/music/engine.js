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

// Lightweight multilingual phoneme approximation. This is a formant synthesizer,
// not a neural singing model; vowel colour is selected from the lyric script.
const VOWELS = {
  a: [800, 1200, 2500], e: [500, 1900, 2600], i: [300, 2200, 3000],
  o: [500, 900, 2400], u: [350, 800, 2200],
  "ا": [780, 1250, 2500], "آ": [780, 1250, 2500], "َ": [800, 1300, 2500],
  "ِ": [350, 2050, 2850], "ُ": [400, 900, 2300], "و": [420, 900, 2250],
  "ی": [330, 2150, 2900], "ې": [480, 1800, 2600], "ە": [600, 1500, 2500],
  "َا": [780, 1250, 2500], "ा": [750, 1300, 2500], "ि": [350, 2100, 2900],
  "ी": [320, 2200, 2950], "ु": [400, 900, 2250], "ू": [350, 800, 2200],
  "ે": [500, 1850, 2600], "ી": [330, 2150, 2900], "ો": [500, 950, 2400],
  "ા": [800, 1250, 2500]
};
export function phonemeUnits(text, language = "auto") {
  const clean = String(text || "")
    .replace(/\[[^\]]*\]/g, " ")
    .replace(/\([^)]*\)/g, " ")
    .replace(/\r/g, "")
    .trim();
  if (!clean) return [];
  const units = [];
  const cjk = /[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]/u;
  const persian = /[\u0600-\u06ff\u0750-\u077f]/u;
  const indic = /[\u0900-\u0dff]/u;
  const vowelMap = {
    a: [800, 1200, 2500], e: [500, 1900, 2600], i: [300, 2200, 3000],
    o: [500, 900, 2400], u: [350, 800, 2200], y: [390, 1850, 2700],
    "ا": [780, 1250, 2500], "آ": [780, 1250, 2500], "َ": [800, 1300, 2500],
    "ِ": [350, 2050, 2850], "ُ": [400, 900, 2300], "و": [420, 900, 2250],
    "ی": [330, 2150, 2900], "ې": [480, 1800, 2600], "ە": [600, 1500, 2500],
    "ा": [750, 1300, 2500], "ि": [350, 2100, 2900], "ी": [320, 2200, 2950],
    "ु": [400, 900, 2250], "ू": [350, 800, 2200], "ે": [500, 1850, 2600],
    "ી": [330, 2150, 2900], "ો": [500, 950, 2400], "ા": [800, 1250, 2500]
  };
  const baseLetter = ch => String(ch || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const isLatinVowel = ch => /[aeiouy]/i.test(baseLetter(ch));
  const pushWord = word => {
    if (cjk.test(word)) {
      for (const ch of Array.from(word)) units.push({ text: ch, formants: [520, 1450, 2450], voiced: true, syllable: true });
      return;
    }
    const chars = Array.from(word.normalize("NFC"));
    if (!persian.test(word) && !indic.test(word)) {
      const lower = chars.join("").toLowerCase();
      const digraphs = ["sh","ch","th","ph","ng","ee","oo","ai","ay","ou","ow","ea","oi","oy","au"];
      const tokens = [];
      for (let i=0;i<chars.length;) {
        const pair=(chars[i]+(chars[i+1]||"")).toLowerCase();
        if(digraphs.includes(pair)){tokens.push(pair);i+=2;}else{tokens.push(chars[i]);i++;}
      }
      // Approximate syllable grouping around vowel nuclei, retaining consonant onsets.
      let current = "", hasVowel = false;
      for (let i=0;i<tokens.length;i++) {
        const token=tokens[i], vowel=isLatinVowel(token[0]);
        if(vowel && hasVowel && current) {
          const last=current.slice(-1);
          if(current.length>1 && !isLatinVowel(last)) {
            const onset=current.slice(-1); current=current.slice(0,-1);
            const vowelToken=current.split("").find(isLatinVowel) || "a";
            units.push({text:current,formants:vowelMap[baseLetter(vowelToken)]||vowelMap.a,voiced:true,syllable:true});
            current=onset;
          } else {
            const vowelToken=current.split("").find(isLatinVowel) || "a";
            units.push({text:current,formants:vowelMap[baseLetter(vowelToken)]||vowelMap.a,voiced:true,syllable:true});
            current="";
          }
          hasVowel=false;
        }
        current+=token;
        if(vowel)hasVowel=true;
      }
      if(current) {
        const vowelToken=current.split("").find(isLatinVowel) || "a";
        units.push({text:current,formants:vowelMap[baseLetter(vowelToken)]||[480,1450,2550],voiced:hasVowel,syllable:true});
      }
      if(!lower) return;
      return;
    }
    // Script-aware grapheme grouping: keep combining marks attached and form short pronounceable units.
    let graphemes;
    if (typeof Intl !== "undefined" && Intl.Segmenter) {
      try {
        const locale = /^[a-z]{2,3}(-[A-Z]{2})?$/i.test(language) ? language : undefined;
        graphemes = Array.from(new Intl.Segmenter(locale, {granularity:"grapheme"}).segment(word), x=>x.segment);
      } catch { graphemes = chars; }
    } else graphemes = chars;
    const groups=[];
    for(let i=0;i<graphemes.length;) {
      const first=graphemes[i];
      if(/[\u064b-\u065f\u0670]/u.test(first) && groups.length){groups[groups.length-1]+=first;i++;continue;}
      let take=1;
      if(persian.test(word) && i+1<graphemes.length && !/[\u064b-\u065f\u0670]/u.test(graphemes[i+1])) take=2;
      if(indic.test(word) && i+1<graphemes.length) take=2;
      groups.push(graphemes.slice(i,i+take).join(""));i+=take;
    }
    for(const token of groups) {
      const charsIn=Array.from(token);
      const vowelChar=charsIn.find(ch=>vowelMap[ch]);
      const formants=vowelMap[vowelChar] || (indic.test(token)?[520,1500,2500]:[480,1450,2550]);
      const voiced=!!vowelChar || /[بجدرزژعغلمهنوی]/u.test(token);
      units.push({text:token,formants,voiced,syllable:true});
    }
  };
  const pieces = clean.match(/[\p{L}\p{M}]+|[.,!?;:،؛؟…]+/gu) || [];
  for(const piece of pieces) {
    if(/^[.,!?;:،؛؟…]+$/u.test(piece)) {
      const mark=piece.slice(-1);
      units.push({text:mark,pause:mark==="."||mark==="؟"||mark==="!"||mark==="?"?0.34:0.18});
    } else pushWord(piece);
  }
  return units.slice(0, 240);
}

export function createVocalSchedule(units, {duration=24, secondsPerSyllable=0.34}={}) {
  const syllables=units.filter(unit=>!unit.pause);
  const pauses=units.filter(unit=>unit.pause).length;
  if(!syllables.length)return [];
  const totalPause=units.reduce((sum,unit)=>sum+(unit.pause||0),0);
  const available=Math.max(1,Number(duration)-0.6-totalPause);
  const step=Math.min(secondsPerSyllable,available/syllables.length);
  const noteDuration=Math.max(0.07,step*0.86);
  const schedule=[];
  let cursor=0.35;
  let index=0;
  for(const unit of units) {
    if(unit.pause){cursor+=Math.min(unit.pause,available*.08);continue;}
    schedule.push({unit,index,start:cursor,duration:noteDuration});
    cursor+=step;
    index++;
  }
  return schedule.filter(item=>item.start+item.duration<Number(duration));
}

function addSungSyllable(ctx, destination, frequency, start, duration, voice, unit, index, random) {
  const fundamental = ctx.createOscillator(), envelope = ctx.createGain();
  const pitch = voice === "female" ? 1.38 : voice === "child" ? 1.62 :
    (voice === "duet" || voice === "both") ? 1.16 : 1;
  fundamental.type = "sawtooth";
  fundamental.frequency.setValueAtTime(frequency * pitch, start);
  fundamental.frequency.linearRampToValueAtTime(frequency * pitch * (index % 2 ? .994 : 1.012), start + duration * .45);
  // A restrained, delayed vibrato gives sustained notes a less static character.
  const vibrato = ctx.createOscillator(), vibratoDepth = ctx.createGain();
  vibrato.type = "sine";
  vibrato.frequency.value = voice === "choir" ? 4.8 : 5.2;
  vibratoDepth.gain.value = duration > .18 ? 5.5 : 2.5;
  vibrato.connect(vibratoDepth); vibratoDepth.connect(fundamental.detune);
  vibrato.start(start + Math.min(.07, duration * .2));
  vibrato.stop(start + duration + .04);
  envelope.gain.setValueAtTime(.0001, start);
  envelope.gain.linearRampToValueAtTime(voice === "choir" ? .065 : .09, start + Math.min(.055, duration * .2));
  envelope.gain.setTargetAtTime(.0001, start + duration * .76, Math.max(.025, duration * .1));
  fundamental.connect(envelope);

  const formants = unit.formants || [520, 1450, 2450];
  const gains = [.55, .28, .12];
  formants.forEach((hz, i) => {
    const filter = ctx.createBiquadFilter(), gain = ctx.createGain();
    filter.type = "bandpass";
    filter.frequency.setValueAtTime(hz, start);
    filter.frequency.linearRampToValueAtTime(hz * (unit.voiced ? 1.018 : .99), start + duration * .62);
    filter.Q.value = i === 0 ? 5 : 8;
    gain.gain.value = gains[i];
    envelope.connect(filter); filter.connect(gain); gain.connect(destination);
  });

  // Short, quiet breath/noise onset makes consonants less like a continuous organ tone.
  if (!unit.voiced && duration > .09) {
    const length = Math.max(32, Math.floor(ctx.sampleRate * Math.min(.035, duration * .18)));
    const buffer = ctx.createBuffer(1, length, ctx.sampleRate), data = buffer.getChannelData(0);
    for (let i = 0; i < length; i++) data[i] = (random() * 2 - 1) * (1 - i / length);
    const noise = ctx.createBufferSource(), high = ctx.createBiquadFilter(), ng = ctx.createGain();
    noise.buffer = buffer; high.type = "highpass"; high.frequency.value = 1800;
    ng.gain.setValueAtTime(.0001, start); ng.gain.linearRampToValueAtTime(.012, start + .008);
    ng.gain.exponentialRampToValueAtTime(.0001, start + length / ctx.sampleRate);
    noise.connect(high); high.connect(ng); ng.connect(destination); noise.start(start);
  }
  fundamental.start(start); fundamental.stop(start + duration + .04);

  if (voice === "duet" || voice === "both" || voice === "choir") {
    const harmony = ctx.createOscillator(), hg = ctx.createGain(), filter = ctx.createBiquadFilter();
    harmony.type = "triangle";
    harmony.frequency.value = frequency * (voice === "choir" ? 1.5 : 1.26);
    filter.type = "bandpass"; filter.frequency.value = formants[1] || 1050; filter.Q.value = 2;
    hg.gain.setValueAtTime(.0001, start);
    hg.gain.linearRampToValueAtTime(.025, start + .05);
    hg.gain.setTargetAtTime(.0001, start + duration * .72, .07);
    harmony.connect(filter); filter.connect(hg); hg.connect(destination);
    harmony.start(start); harmony.stop(start + duration + .04);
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
export async function generateMusicWav({prompt="",style="cinematic",mood="auto",duration=24,lyrics="",vocal="instrumental",language="auto"}={}) {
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
  const syllables=phonemeUnits(lyrics,language);
  const vocalBus=ctx.createGain();
  vocalBus.gain.value=.86;
  vocalBus.connect(master);
  // A small generated impulse gives the synthetic lead a shared acoustic space.
  if(vocal!=="instrumental"&&syllables.length){
    const impulseLength=Math.floor(sampleRate*.55);
    const impulse=ctx.createBuffer(2,impulseLength,sampleRate);
    for(let channel=0;channel<2;channel++){
      const data=impulse.getChannelData(channel);
      for(let i=0;i<impulseLength;i++) data[i]=(seed()*2-1)*Math.pow(1-i/impulseLength,3);
    }
    const reverb=ctx.createConvolver(), wet=ctx.createGain();
    reverb.buffer=impulse; wet.gain.value=.12;
    vocalBus.connect(reverb); reverb.connect(wet); wet.connect(master);
    const echo=ctx.createDelay(.3), feedback=ctx.createGain(), echoWet=ctx.createGain();
    echo.delayTime.value=.16; feedback.gain.value=.11; echoWet.gain.value=.07;
    vocalBus.connect(echo); echo.connect(feedback); feedback.connect(echo); echo.connect(echoWet); echoWet.connect(master);
    const voiceRoot=vocal==="female"?196:vocal==="child"?220:vocal==="choir"?164.81:146.83;
    const schedule=createVocalSchedule(syllables,{duration:seconds,secondsPerSyllable:Math.min(.36,beat*.52)});
    schedule.forEach(({unit,start,duration},i)=>{
      const degree=preset.scale[(i*3+Math.floor(seed()*preset.scale.length))%preset.scale.length];
      const octave=(i%7===5)?2:1;
      const freq=voiceRoot*Math.pow(2,(degree+12*octave)/12);
      addSungSyllable(ctx,vocalBus,freq,start,duration,vocal,unit,i,seed);
    });
  }
  const rendered=await ctx.startRendering();
  return {blob:wavBlob(rendered),duration:seconds,format:"WAV",engine:syllables.length&&vocal!=="instrumental"?"ARASH LOCAL SYNTH + PHRASE-TIMED MULTILINGUAL VOCALS v4":"ARASH LOCAL SYNTH v1",details:syllables.length&&vocal!=="instrumental"?"موسیقی با زمان‌بندی تقریبی هجاها، مکث‌های نشانه‌گذاری، فرمَنت‌های چندزبانه، لرزش ملایم زیر و بمی و افکت فضایی محلی تولید شده؛ این موتور عصبی نیست و تلفظ طبیعی یا دقیق تضمین نمی‌شود.":"موسیقی بی‌کلام ساخته‌شده با سنتز محلی مرورگر"};
}
