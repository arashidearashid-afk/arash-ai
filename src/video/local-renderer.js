// ARASH LOCAL VIDEO ENGINE — browser-only animated prompt video renderer.
// Produces a real downloadable WebM without API keys, server jobs, or uploads.
const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));
function wrapText(ctx,text,maxWidth,maxLines=3){
 const words=String(text||"ARASH AI").split(/\s+/),lines=[];let line="";
 for(const word of words){
  const next=line?line+" "+word:word;
  if(ctx.measureText(next).width>maxWidth&&line){lines.push(line);line=word;}else line=next;
  if(lines.length>=maxLines)break;
 }
 if(line&&lines.length<maxLines)lines.push(line);
 return lines;
}
export async function renderPromptVideo({prompt="",duration=8,aspectRatio="16:9",style="cinematic",onProgress=()=>{}}={}){
 const text=String(prompt||"").trim();
 if(!text)throw new TypeError("توضیح ویدئو را وارد کن.");
 if(text.length>240)throw new RangeError("توضیح ویدئو حداکثر ۲۴۰ نویسه باشد.");
 const seconds=clamp(Number(duration)||8,5,15);
 const sizes={"16:9":[960,540],"9:16":[540,960],"1:1":[640,640]};
 const [width,height]=sizes[aspectRatio]||sizes["16:9"];
 const canvas=document.createElement("canvas");canvas.width=width;canvas.height=height;
 const ctx=canvas.getContext("2d",{alpha:false});
 if(!ctx)throw new Error("مرورگر امکان ساخت بوم ویدئو را ندارد.");
 const stream=canvas.captureStream(30);
 const mime=["video/webm;codecs=vp9","video/webm;codecs=vp8","video/webm"].find(x=>MediaRecorder.isTypeSupported(x));
 if(!mime){stream.getTracks().forEach(t=>t.stop());throw new Error("ضبط WebM در این مرورگر پشتیبانی نمی‌شود.");}
 const recorder=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:2500000});
 const chunks=[];
 const done=new Promise((resolve,reject)=>{
  recorder.ondataavailable=e=>{if(e.data?.size)chunks.push(e.data);};
  recorder.onerror=()=>reject(new Error("ضبط ویدئوی محلی ناموفق بود."));
  recorder.onstop=()=>resolve(new Blob(chunks,{type:mime}));
 });
 const start=performance.now(), total=seconds*1000;
 let raf=0, stopped=false;
 const palette=style==="neon"?["#071b3a","#10265b","#b34cff"]:["#09051d","#25105a","#16a6cf"];
 const seed=Array.from(text).reduce((a,c)=>((a*33)^c.charCodeAt(0))>>>0,5381);
 const particles=Array.from({length:42},(_,i)=>({x:((seed*(i+3))%997)/997,y:((seed*(i+17))%991)/991,r:2+(i%5),speed:.025+(i%7)*.009,phase:i*.71}));
 const draw=now=>{
  if(stopped)return;
  const elapsed=now-start,t=elapsed/1000,p=clamp(elapsed/total,0,1);
  const bg=ctx.createLinearGradient(0,0,width,height);bg.addColorStop(0,palette[0]);bg.addColorStop(.55,palette[1]);bg.addColorStop(1,palette[2]);
  ctx.fillStyle=bg;ctx.fillRect(0,0,width,height);
  const cx=width/2,cy=height/2;
  for(const q of particles){
   const x=(q.x*width+Math.sin(t*q.speed*8+q.phase)*width*.035+width)%width;
   const y=(q.y*height-t*q.speed*height*.22+height*2)%(height*1.1);
   ctx.beginPath();ctx.arc(x,y,q.r*(.65+.35*Math.sin(t+q.phase)),0,Math.PI*2);
   ctx.fillStyle="rgba(170,225,255,.48)";ctx.fill();
  }
  ctx.save();ctx.translate(cx,cy);ctx.rotate(Math.sin(t*.22)*.025);
  const radius=Math.min(width,height)*(.25+.025*Math.sin(t*1.4));
  ctx.strokeStyle="rgba(170,220,255,.3)";ctx.lineWidth=Math.max(2,width*.002);
  for(let i=0;i<4;i++){ctx.beginPath();ctx.ellipse(0,0,radius+i*width*.035,radius*.32+i*height*.018,t*.08+i*.4,0,Math.PI*2);ctx.stroke();}
  ctx.restore();
  const lines=wrapText(ctx,text,width*.78,4);
  const fontSize=Math.min(width*.075,height*.12,72);
  ctx.textAlign="center";ctx.textBaseline="middle";ctx.direction="auto";
  ctx.font="800 "+fontSize+"px Tahoma,Arial,sans-serif";
  const blockHeight=lines.length*fontSize*1.3;
  const entrance=clamp((p-.08)/.18,0,1),exit=clamp((1-p)/.12,0,1);
  ctx.globalAlpha=Math.min(entrance,exit);
  ctx.shadowColor="#b34cff";ctx.shadowBlur=26;
  lines.forEach((line,i)=>ctx.fillText(line,cx,cy-blockHeight/2+i*fontSize*1.3,width*.84));
  ctx.shadowBlur=0;ctx.font="600 "+Math.max(16,fontSize*.28)+"px Tahoma,Arial,sans-serif";
  ctx.fillStyle="rgba(220,240,255,.88)";ctx.fillText("ARASH AI  •  ORIGINAL MOTION GRAPHICS",cx,height*.88,width*.9);
  ctx.globalAlpha=1;
  ctx.fillStyle="rgba(255,255,255,.55)";ctx.fillRect(0,height-5,width*p,5);
  onProgress(Math.min(99,Math.floor(p*100)));
  if(elapsed<total)raf=requestAnimationFrame(draw);
  else{stopped=true;recorder.stop();}
 };
 recorder.start(250);raf=requestAnimationFrame(draw);
 const blob=await done;
 cancelAnimationFrame(raf);stream.getTracks().forEach(track=>track.stop());
 if(blob.size<1500)throw new Error("فایل ویدئو خالی یا ناقص است.");
 onProgress(100);
 return {blob,format:"WebM",duration:seconds,width,height,engine:"ARASH LOCAL MOTION GRAPHICS v1",
  details:"ویدئوی واقعی WebM با موشن‌گرافیک و متن متحرک، مستقیماً در مرورگر ساخته شد؛ این نسخه تولید ویدئوی سینمایی مولد یا فوتورئال نیست."};
}
