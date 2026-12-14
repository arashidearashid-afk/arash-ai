// ARASH MUSIC KNOWLEDGE LIBRARY
// Original structured metadata, not copyrighted recordings.
// Audio assets require verified licence, public-domain status, or user ownership/permission.
export const MUSIC_LIBRARY = {
  version: "1.0.0",
  sourcePolicy: "Audio assets require verified licence, public-domain status, or user ownership/permission.",
  genres: [
    { id: "pop", label: "پاپ", moods: ["شاد", "عاشقانه", "احساسی"], tempoBpm: [90, 130] },
    { id: "rock", label: "راک", moods: ["پر انرژی", "حماسی"], tempoBpm: [100, 160] },
    { id: "hiphop", label: "هیپ‌هاپ و رپ", moods: ["خیابانی", "روایی", "انرژی‌زا"], tempoBpm: [70, 110] },
    { id: "rap", label: "رپ", moods: ["روایی", "خیابانی", "انرژی‌زا"], tempoBpm: [70, 110] },
    { id: "choir", label: "موسیقی کرال", moods: ["گروهی", "حماسی", "مذهبی", "سینمایی"], tempoBpm: [60, 130] },
    { id: "electronic", label: "الکترونیک", moods: ["رقصی", "آینده‌نگر"], tempoBpm: [110, 150] },
    { id: "jazz", label: "جاز", moods: ["آرام", "بداهه‌محور"], tempoBpm: [70, 180] },
    { id: "classical", label: "کلاسیک", moods: ["دراماتیک", "ارکسترال"], tempoBpm: [50, 150] },
    { id: "folk", label: "فولک", moods: ["محلی", "روایی"], tempoBpm: [75, 135] },
    { id: "traditional-persian", label: "سنتی ایرانی", moods: ["اصیل", "عرفانی", "عاطفی"], tempoBpm: [55, 125] },
    { id: "rnb", label: "آر اند بی", moods: ["نرم", "عاشقانه"], tempoBpm: [60, 110] },
    { id: "cinematic", label: "سینمایی", moods: ["حماسی", "تعلیقی", "احساسی"], tempoBpm: [50, 140] }
  ],
  instruments: [
    { id: "piano", label: "پیانو", family: "کلاویه‌ای", roles: ["ملودی", "هارمونی", "آکورد"] },
    { id: "acoustic-guitar", label: "گیتار آکوستیک", family: "زهی", roles: ["ریتم", "آرپژ", "هارمونی"] },
    { id: "electric-guitar", label: "گیتار الکتریک", family: "زهی", roles: ["ریف", "ملودی", "قدرت"] },
    { id: "bass", label: "گیتار بیس", family: "زهی", roles: ["خط بیس", "پایه ریتم"] },
    { id: "drums", label: "درامز", family: "کوبه‌ای", roles: ["ضرب", "گروو", "انرژی"] },
    { id: "strings", label: "سازهای زهی ارکسترال", family: "زهی", roles: ["لایه احساسی", "اوج"] },
    { id: "violin", label: "ویولن", family: "زهی", roles: ["ملودی", "تزئین", "احساس"] },
    { id: "synth", label: "سینتی‌سایزر", family: "الکترونیک", roles: ["پد", "بیس", "ملودی"] },
    { id: "santur", label: "سنتور", family: "ایرانی", roles: ["ملودی", "آرپژ"] },
    { id: "tar", label: "تار", family: "ایرانی", roles: ["ملودی", "همراهی"] },
    { id: "ney", label: "نی", family: "ایرانی", roles: ["ملودی", "فضاسازی"] },
    { id: "daf", label: "دف", family: "کوبه‌ای ایرانی", roles: ["ضرب", "ریتم"] }
  ],
  supportedLanguages: [
    { id: "fa", label: "فارسی" }, { id: "en", label: "انگلیسی" }, { id: "ar", label: "عربی" },
    { id: "es", label: "اسپانیایی" }, { id: "fr", label: "فرانسوی" }, { id: "de", label: "آلمانی" },
    { id: "tr", label: "ترکی" }, { id: "hi", label: "هندی" }, { id: "zh", label: "چینی" },
    { id: "ja", label: "ژاپنی" }, { id: "ko", label: "کره‌ای" }, { id: "pt", label: "پرتغالی" },
    { id: "ru", label: "روسی" }, { id: "it", label: "ایتالیایی" }, { id: "both", label: "فارسی و انگلیسی" }
  ],
  vocalDirections: [
    { id: "male", label: "خواننده مرد مصنوعی", parameters: ["محدوده صوتی متناسب با ملودی", "بیان روشن", "اجرای طبیعی"] },
    { id: "female", label: "خواننده زن مصنوعی", parameters: ["محدوده صوتی متناسب با ملودی", "بیان روشن", "اجرای طبیعی"] },
    { id: "child", label: "صدای کودکانه مصنوعی", parameters: ["صدای مصنوعی کودکانه و متناسب با سن", "محتوای مناسب کودک", "بدون تقلید از کودک واقعی"] },
    { id: "duet", label: "دوئت زن و مرد", parameters: ["پاسخ‌وآواز", "هارمونی دوصدایی"] },
    { id: "choir", label: "گروه کر", parameters: ["هارمونی چندصدایی", "لایه‌بندی گروهی"] },
    { id: "instrumental", label: "بی‌کلام", parameters: ["بدون آواز"] }
  ],
  productionSections: ["intro", "verse", "pre-chorus", "chorus", "bridge", "outro"],
  moods: [
    { id: "happy", label: "شاد", energy: "high", harmony: "major-leaning", arrangement: "bright rhythm, lively percussion, uplifting hooks" },
    { id: "sad", label: "غمگین", energy: "low", harmony: "minor-leaning", arrangement: "sparse piano or strings, gentle dynamics, expressive melody" },
    { id: "romantic", label: "عاشقانه", energy: "low-to-medium", harmony: "warm", arrangement: "soft keys, warm bass, intimate vocal" },
    { id: "calm", label: "آرام", energy: "low", harmony: "open", arrangement: "ambient pads, light percussion, spacious mix" },
    { id: "epic", label: "حماسی", energy: "high", harmony: "strong", arrangement: "cinematic drums, orchestral layers, wide chorus" },
    { id: "dance", label: "رقصی", energy: "high", harmony: "bright", arrangement: "steady kick, dance bass, rhythmic synths" },
    { id: "hopeful", label: "امیدبخش", energy: "medium-to-high", harmony: "uplifting", arrangement: "rising layers, open chords, positive melodic contour" },
    { id: "mysterious", label: "مرموز", energy: "low-to-medium", harmony: "modal", arrangement: "dark textures, restrained percussion, tension" }
  ],
  mixProfiles: [
    { id: "balanced", label: "متعادل", target: "clear vocal, balanced instruments, controlled dynamics" },
    { id: "vocal-forward", label: "صدای خواننده جلوتر", target: "lead vocal clearly above accompaniment, controlled sibilance" },
    { id: "warm", label: "گرم و نرم", target: "gentle high frequencies, warm low mids, smooth compression" },
    { id: "punchy", label: "پرقدرت", target: "tight low end, punchy drums, controlled transients" },
    { id: "spacious", label: "فضادار و سینمایی", target: "wide stereo image, tasteful reverb, clear center vocal" }
  ],
  audioAssetRules: [
    "Store only user-owned, public-domain, or explicitly licensed audio.",
    "Record source URL, creator, licence identifier, permitted uses, and verification date.",
    "Do not clone an identifiable real singer voice without explicit consent.",
    "Do not scrape or store recordings from platforms without permission."
  ]
};
export function getMusicLibrary() { return MUSIC_LIBRARY; }
