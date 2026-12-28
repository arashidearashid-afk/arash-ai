
"use strict";

/* =================================
   ARASH AI - Main Application
================================= */

const $ = (selector) => document.querySelector(selector);

const state = {
  currentPage: "home",
  busy: false,
  recognition: null,
  uploadedCharacter: null
};

const API_URL = "https://arash-ai-api.arashidearashid.workers.dev/api";

/* ---------- Navigation ---------- */

function showPage(pageName) {
  const target = document.querySelector(`#page-${pageName}`);
  if (!target) return;

  document.querySelectorAll(".page").forEach(page => {
    page.classList.remove("active");
  });

  target.classList.add("active");
  state.currentPage = pageName;

  document.querySelectorAll("[data-page]").forEach(button => {
    button.classList.toggle(
      "selected",
      button.dataset.page === pageName
    );
  });
}

document.querySelectorAll("[data-page]").forEach(button => {
  button.addEventListener("click", () => {
    showPage(button.dataset.page);
  });
});

document.querySelectorAll(".back-btn").forEach(button => {
  button.addEventListener("click", () => showPage("home"));
});

/* ---------- User name ---------- */

function loadUserName() {
  const savedName = localStorage.getItem("arash_display_name") || "";

  const profileName = $("#profileName");
  const nameInput = $("#userNameInput");

  if (profileName) {
    profileName.textContent = savedName || "کاربر مهمان";
  }

  if (nameInput) {
    nameInput.value = savedName;
  }
}

function saveUserName() {
  const input = $("#userNameInput");
  if (!input) return;

  const name = input.value.trim();

  if (!name) {
    alert("لطفاً نام خود را وارد کن.");
    return;
  }

  localStorage.setItem("arash_display_name", name);
  loadUserName();
  showAssistantNote("نام شما ذخیره شد.");
}

$("#saveNameButton")?.addEventListener("click", saveUserName);

/* ---------- Assistant status ---------- */

function showAssistantNote(message) {
  const note = $("#assistantNote");
  if (note) note.textContent = message;
}

function setAssistantStatus(message) {
  const status = $("#assistantStatus");
  if (status) status.textContent = message;
}

/* ---------- Text to speech ---------- */

function chooseVoice(language = "fa-IR") {
  if (!("speechSynthesis" in window)) return null;

  const voices = window.speechSynthesis.getVoices();

  return (
    voices.find(voice =>
      voice.lang.toLowerCase() === language.toLowerCase()
    ) ||
    voices.find(voice =>
      voice.lang.toLowerCase().startsWith(language.slice(0, 2).toLowerCase())
    ) ||
    voices[0] ||
    null
  );
}

function speakText(text, language = "fa-IR") {
  if (!("speechSynthesis" in window)) {
    showAssistantNote("مرورگر شما از پخش گفتار پشتیبانی نمی‌کند.");
    return;
  }

  window.speechSynthesis.cancel();

  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = language;

  const voice = chooseVoice(language);
  if (voice) utterance.voice = voice;

  utterance.rate = 0.94;
  utterance.pitch = 1.08;

  const avatar = $("#avatar");

  utterance.onstart = () => {
    avatar?.classList.add("speaking");
    setAssistantStatus("در حال صحبت...");
  };

  utterance.onend = () => {
    avatar?.classList.remove("speaking");
    setAssistantStatus("آماده گفتگو");
  };

  utterance.onerror = () => {
    avatar?.classList.remove("speaking");
    setAssistantStatus("آماده گفتگو");
  };

  window.speechSynthesis.speak(utterance);
}

/* ---------- Assistant greeting ---------- */

function greetUser() {
  const name = localStorage.getItem("arash_display_name") || "";

  const greeting = name
    ? `سلام ${name}، به دنیای آرش ای آی خوش آمدی. من آماده‌ام با تو گفتگو کنم.`
    : "سلام، به دنیای آرش ای آی خوش آمدی. برای شروع می‌توانی نامت را در بخش حساب کاربری ثبت کنی.";

  showAssistantNote(greeting);
  speakText(greeting, $("#languageSelect")?.value || "fa-IR");
}

$("#talkButton")?.addEventListener("click", greetUser);

/* ---------- Stop voice ---------- */

function stopVoice() {
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }

  if (state.recognition) {
    try {
      state.recognition.stop();
    } catch (_) {}
  }

  $("#avatar")?.classList.remove("speaking");
  setAssistantStatus("آماده گفتگو");
  showAssistantNote("گفتگو متوقف شد.");
}

$("#stopVoiceButton")?.addEventListener("click", stopVoice);

/* ---------- API request ---------- */

async function callAI(action, prompt, targetLanguage = "") {
  const response = await fetch(API_URL, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      action,
      prompt,
      targetLanguage
    })
  });

  let data;

  try {
    data = await response.json();
  } catch (_) {
    throw new Error("پاسخ سرور قابل خواندن نیست.");
  }

  if (!response.ok || data.success === false) {
    throw new Error(data.error || "ارتباط با هوش مصنوعی ناموفق بود.");
  }

  return data;
}

/* ---------- Chat ---------- */

function addChatBubble(message, type) {
  const log = $("#chatLog");
  if (!log) return;

  const bubble = document.createElement("div");
  bubble.className = `chat-bubble ${type}`;
  bubble.textContent = message;

  log.appendChild(bubble);
  log.scrollTop = log.scrollHeight;
}

async function sendChatMessage() {
  const input = $("#chatInput");
  if (!input || state.busy) return;

  const prompt = input.value.trim();
  if (!prompt) return;

  input.value = "";
  addChatBubble(prompt, "user");

  state.busy = true;
  setAssistantStatus("در حال فکر کردن...");

  try {
    const data = await callAI("chat", prompt);

    const answer =
      data.reply ||
      data.response ||
      data.result ||
      "پاسخی دریافت نشد.";

    addChatBubble(answer, "bot");
    speakText(answer, $("#languageSelect")?.value || "fa-IR");
  } catch (error) {
    addChatBubble(
      "خطا: " + error.message,
      "bot"
    );
    setAssistantStatus("خطا در ارتباط");
  } finally {
    state.busy = false;
  }
}

$("#chatSendButton")?.addEventListener("click", sendChatMessage);

$("#chatInput")?.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendChatMessage();
  }
});

/* ---------- Image generation ---------- */

async function generateImage() {
  const prompt = $("#imagePrompt")?.value.trim();
  const status = $("#imageStatus");
  const result = $("#imageResult");
  const button = $("#generateImageButton");

  if (!prompt) {
    if (status) status.textContent = "ابتدا توضیح تصویر را بنویس.";
    return;
  }

  if (button) button.disabled = true;
  if (status) status.textContent = "در حال ساخت تصویر...";

  if (result) result.textContent = "لطفاً منتظر بمان...";

  try {
    const data = await callAI("image", prompt);

    const imageSource =
      data.image ||
      data.imageUrl ||
      data.result;

    if (!imageSource) {
      throw new Error("تصویری از سرور دریافت نشد.");
    }

    if (result) {
      result.textContent = "";

      const image = document.createElement("img");
      image.alt = "تصویر ساخته‌شده توسط ARASH AI";
      image.src = imageSource;

      result.appendChild(image);
    }

    if (status) status.textContent = "ساخت تصویر تمام شد.";
  } catch (error) {
    if (status) status.textContent = "خطا: " + error.message;
    if (result) result.textContent = "ساخت تصویر انجام نشد.";
  } finally {
    if (button) button.disabled = false;
  }
}

$("#generateImageButton")?.addEventListener("click", generateImage);

/* ---------- Translation ---------- */

async function translateText() {
  const input = $("#translateInput");
  const language = $("#translateLanguage");
  const output = $("#translateOutput");
  const button = $("#translateButton");

  const prompt = input?.value.trim();

  if (!prompt) {
    if (output) output.textContent = "متنی برای ترجمه وارد کن.";
    return;
  }

  if (button) button.disabled = true;
  if (output) output.textContent = "در حال ترجمه...";

  try {
    const target = language?.value || "en";

    const data = await callAI("translate", prompt, target);

    output.textContent =
      data.reply ||
      data.translation ||
      data.result ||
      "ترجمه‌ای دریافت نشد.";
  } catch (error) {
    output.textContent = "خطا: " + error.message;
  } finally {
    if (button) button.disabled = false;
  }
}

$("#translateButton")?.addEventListener("click", translateText);

/* ---------- Character photo upload ---------- */

$("#characterUpload")?.addEventListener("change", event => {
  const file = event.target.files?.[0];
  if (!file) return;

  if (!file.type.startsWith("image/")) {
    showAssistantNote("لطفاً یک فایل تصویری انتخاب کن.");
    return;
  }

  if (state.uploadedCharacter) {
    URL.revokeObjectURL(state.uploadedCharacter);
  }

  state.uploadedCharacter = URL.createObjectURL(file);

  const avatar = $("#avatar");

  if (avatar) {
    avatar.style.backgroundImage = `url("${state.uploadedCharacter}")`;
    avatar.style.backgroundSize = "cover";
    avatar.style.backgroundPosition = "center";
  }

  showAssistantNote("تصویر انتخاب شد. برای استفاده واقعی از آن به‌عنوان آواتار، قابلیت جداگانه لازم است.");
});

/* ---------- Background music ---------- */

const backgroundMusic = $("#backgroundMusic");
const musicButton = $("#musicButton");

musicButton?.addEventListener("click", async () => {
  if (!backgroundMusic) {
    showAssistantNote("پخش‌کننده موسیقی در صفحه پیدا نشد.");
    return;
  }

  if (backgroundMusic.paused) {
    try {
      await backgroundMusic.play();
      musicButton.textContent = "توقف موسیقی";
    } catch (_) {
      showAssistantNote("فایل موسیقی پیدا نشد یا پخش آن ممکن نیست. فایل background.mp3 را در پوشه public/assets قرار بده.");
    }
  } else {
    backgroundMusic.pause();
    musicButton.textContent = "پخش موسیقی";
  }
});

/* ---------- Speech recognition ---------- */

function startListening() {
  const SpeechRecognition =
    window.SpeechRecognition ||
    window.webkitSpeechRecognition;

  if (!SpeechRecognition) {
    showAssistantNote("تشخیص گفتار در این مرورگر پشتیبانی نمی‌شود.");
    return;
  }

  const recognition = new SpeechRecognition();
  recognition.lang = $("#languageSelect")?.value || "fa-IR";
  recognition.interimResults = false;
  recognition.continuous = false;

  state.recognition = recognition;

  recognition.onstart = () => {
    setAssistantStatus("در حال شنیدن...");
    showAssistantNote("صحبت کن، دارم گوش می‌دهم.");
  };

  recognition.onresult = event => {
    const transcript = event.results?.[0]?.[0]?.transcript;

    if (transcript) {
      const input = $("#chatInput");

      if (input) {
        input.value = transcript;
        showPage("chat");
        sendChatMessage();
      }
    }
  };

  recognition.onerror = () => {
    setAssistantStatus("تشخیص صدا ناموفق بود.");
  };

  recognition.onend = () => {
    if (state.recognition === recognition) {
      state.recognition = null;
    }
  };

  try {
    recognition.start();
  } catch (_) {
    showAssistantNote("برای شروع دوباره، چند لحظه صبر کن.");
  }
}

/* ---------- Language selection ---------- */

$("#languageSelect")?.addEventListener("change", () => {
  const language = $("#languageSelect").value;
  showAssistantNote("زبان گفتار انتخاب شد: " + language);
});

/* ---------- Initialize ---------- */

loadUserName();
showPage("home");
setAssistantStatus("آماده گفتگو");

if ("speechSynthesis" in window) {
  window.speechSynthesis.onvoiceschanged = () => {
    window.speechSynthesis.getVoices();
  };
}

console.log("ARASH AI loaded.");
  


/* ---------- 3D character studio entry ---------- */
(function addCharacterStudioEntry() {
  if (document.getElementById("arashCharacterStudioLink")) return;
  const link = document.createElement("a");
  link.id = "arashCharacterStudioLink";
  link.href = "./character-studio.html";
  link.textContent = "استودیوی شخصیت سه‌بعدی";
  link.setAttribute("aria-label", "باز کردن استودیوی شخصیت سه‌بعدی آرش");
  Object.assign(link.style, {
    position: "fixed",
    right: "12px",
    bottom: "max(12px, env(safe-area-inset-bottom))",
    zIndex: "45",
    display: "block",
    padding: "11px 15px",
    border: "1px solid #54dcff",
    borderRadius: "18px",
    color: "#fff",
    background: "linear-gradient(135deg, rgba(91,35,150,.96), rgba(15,54,94,.96))",
    boxShadow: "0 0 16px rgba(70,190,255,.55)",
    font: "bold 12px Tahoma,Arial,sans-serif",
    textDecoration: "none"
  });
  document.body.appendChild(link);
})();
