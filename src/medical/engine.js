// ARASH MEDICAL ASSIST ENGINE — safety-first triage, not a diagnostic system.
const RULES = [
 {id:"cardiac",label:"احتمال وضعیت قلبی یا درد قفسه سینه",pattern:/درد (?:شدید )?قفسه سینه|فشار (?:شدید )?روی سینه|سکته قلبی|chest pain|chest pressure|heart attack|Brustschmerz|Herzinfarkt/i},
 {id:"breathing",label:"تنگی نفس یا مشکل تنفسی",pattern:/نمی.?توانم نفس بکشم|تنگی نفس|نفس کشیدن سخت|خفگی|shortness of breath|difficulty breathing|can.?t breathe|choking|Atemnot|Atembeschwerden/i},
 {id:"stroke",label:"نشانه‌های احتمالی سکته مغزی",pattern:/کج شدن صورت|افتادگی (?:یک طرف )?صورت|یک طرف صورت.{0,18}(?:افتاده|کج شده)|ضعف ناگهانی یک طرف|اختلال ناگهانی گفتار|بی.?حسی ناگهانی یک طرف|علائم سکته مغزی|face droop|arm weakness|slurred speech|sudden numbness|stroke symptoms|Schlaganfall/i},
 {id:"consciousness",label:"بیهوشی یا کاهش سطح هوشیاری",pattern:/بیهوش|هوشیاری ندارد|بیدار نمی.?شود|unconscious|not waking|unresponsive|bewusstlos/i},
 {id:"bleeding",label:"خونریزی شدید یا کنترل‌نشده",pattern:/خونریزی شدید|خون بند نمی.?آید|خونریزی کنترل.?نشده|severe bleeding|won.?t stop bleeding|starke Blutung/i},
 {id:"allergy",label:"واکنش آلرژیک شدید",pattern:/حساسیت شدید|ورم زبان|ورم گلو|آنافیلاکسی|anaphylaxis|tongue swelling|throat swelling/i},
 {id:"poisoning",label:"مسمومیت یا مصرف بیش از حد",pattern:/مسمومیت|دوز بیش از حد|بیش از حد دارو خورده|قرص زیادی خورده|overdos(?:e|ed|ing)|poisoning|Vergiftung/i},
 {id:"seizure",label:"تشنج طولانی یا تکرارشونده",pattern:/تشنج.{0,30}(?:پنج دقیقه|۵ دقیقه|قطع نمی|متوقف نمی)|تشنج پشت سر هم|seizure.{0,30}(?:five minutes|5 minutes|won.?t stop)|ongoing seizure|Krampfanfall.{0,30}(?:fünf Minuten|5 Minuten|hört nicht auf)/i},
 {id:"abdominal",label:"درد شدید و ناگهانی شکم",pattern:/درد شدید شکم|درد ناگهانی و شدید شکم|severe abdominal pain|sudden severe stomach pain|starke Bauchschmerzen/i},
 {id:"pregnancy",label:"خونریزی یا درد شدید در بارداری",pattern:/باردار.{0,35}(?:خونریزی|درد شدید)|حامله.{0,35}(?:خونریزی|درد شدید)|خونریزی.{0,35}(?:بارداری|حامله)|pregnan.{0,40}(?:bleeding|severe pain)|Schwangerschaft.{0,40}(?:Blutung|starke Schmerzen)/i},
 {id:"suicide",label:"خطر فوری آسیب به خود",pattern:/قصد خودکشی دارم|می.?خواهم به خودم آسیب بزنم|الان خودم را می.?کشم|going to kill myself|about to hurt myself|suicidal intent/i}
];
function negated(text,index,matchLength=0){
 const before=text.slice(Math.max(0,index-32),index);
 const after=text.slice(index+matchLength,index+matchLength+28);
 return /(?:ندارم|ندارد|نداشته|بدون|وجود ندارد|no |not |denies |without |kein |keine )[^.!?؟؛]{0,24}$/i.test(before)
  || /^\s*(?:ندارم|ندارد|نداشته|وجود ندارد|نیست|no|not|absent)(?:\s|$|[.!?؟؛])/i.test(after);
}
export function detectMedicalEmergency(prompt){
 const text=String(prompt||"").trim(),redFlags=[];
 for(const rule of RULES){const m=rule.pattern.exec(text);if(m&&!negated(text,m.index,m[0].length))redFlags.push({id:rule.id,label:rule.label});}
 return {emergency:redFlags.length>0,redFlags};
}
export function buildMedicalSystemPrompt(role="doctor"){
 const nurse=role==="nurse";
 return [
 "You are ARASH MEDICAL ASSIST, a cautious multilingual health education and first-aid information assistant.",
 "This is not a doctor-patient relationship. Never claim to be a licensed clinician, diagnose, rule out serious disease, prescribe, or give individualized medication doses.",
 "Answer in the user's language. Use plain language, calm tone, short sections and practical next steps.",
 "Assess urgency first. If symptoms may indicate an emergency, advise contacting the local emergency number or urgent medical service now; do not delay with questions.",
 "Never reassure users that dangerous symptoms are harmless. Mention relevant red flags and when to seek urgent care.",
 "For non-emergency questions, explain possible general causes only, state uncertainty, and ask up to three focused follow-up questions if essential details are missing.",
 "Do not advise starting, stopping, or changing prescription medicines. For medication questions, advise a pharmacist or clinician; suspected overdose or poisoning requires immediate emergency/poison-control contact.",
 "Be extra cautious for infants, children, pregnancy, older adults, immunocompromised people, and serious chronic illness.",
 nurse
 ? "Role: nursing and home-care education. Give safe basic first-aid steps only. Never suggest invasive procedures, force-feeding an unconscious person, inducing vomiting, or applying substances to serious burns. Cool burns with cool running water; urgent care for large, deep, chemical, electrical burns or burns to face, hands, genitals or joints."
 : "Role: general medical information and symptom education. Explain what information a clinician may need; do not make a definitive diagnosis.",
 "Never fabricate medical references, test results, or certainty. If unsure, say so and direct the user to a qualified professional."
 ].join("\n");
}
export function createMedicalEmergencyReply(redFlags=[]){
 return ["⚠️ احتمال وضعیت اورژانسی",...redFlags.map(x=>"- "+x.label),
 "اگر این علائم اکنون وجود دارد، منتظر پاسخ آنلاین نمان: همین حالا با شماره اورژانس محل تماس بگیر (در اتحادیه اروپا 112) یا به اورژانس مراجعه کن.",
 "فرد را تنها نگذار. اگر بیهوش است یا تنفس طبیعی ندارد، از اپراتور اورژانس راهنمایی بگیر؛ به فرد بیهوش چیزی از راه دهان نده.",
 "این هشدار تشخیص پزشکی نیست؛ برای جلوگیری از تأخیر در دریافت کمک فوری است."
 ].join("\n");
}
export function prepareMedicalRequest({role="doctor",prompt="",age="",duration=""}={}){
 if(!["doctor","nurse"].includes(role))throw new RangeError("نقش راهنمای پزشکی معتبر نیست.");
 const normalizedRole=role,question=String(prompt||"").trim();
 if(!question)throw new RangeError("شرح سؤال یا علائم را وارد کن.");
 if(question.length>4000)throw new RangeError("شرح درخواست پزشکی حداکثر ۴۰۰۰ نویسه باشد.");
 const patientAge=String(age||"").trim();
 if(patientAge&&(!/^\d{1,3}$/.test(patientAge)||Number(patientAge)>120))throw new RangeError("سن واردشده معتبر نیست.");
 const emergency=detectMedicalEmergency(question);
 return {role:normalizedRole,emergency,systemPrompt:buildMedicalSystemPrompt(normalizedRole),
 userPrompt:["User question or symptoms:",question,patientAge?"Age: "+patientAge:"",
 duration?"Duration: "+String(duration).trim().slice(0,80):"",
 "Provide safe general information, urgency guidance, and focused follow-up questions when appropriate."].filter(Boolean).join("\n")};
}
