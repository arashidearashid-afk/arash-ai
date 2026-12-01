// ARASH AI - Main Application

const characters = document.querySelectorAll(".character");
const assistantStatus = document.getElementById("assistantStatus");
const avatarFace = document.getElementById("avatarFace");

// انتخاب شخصیت
characters.forEach(character => {
  character.addEventListener("click", () => {
    characters.forEach(item => item.classList.remove("active"));
    character.classList.add("active");

    const name = character.dataset.character;
    assistantStatus.textContent = name + " انتخاب شد";

    if (name !== "شخصیت من") {
      avatarFace.innerHTML = "<span>AI</span>";
      avatarFace.style.background = "";
    }
  });
});

// آپلود عکس شخصی
const uploadButton = document.getElementById("uploadButton");
const avatarUpload = document.getElementById("avatarUpload");

uploadButton.addEventListener("click", () => {
  avatarUpload.click();
});

avatarUpload.addEventListener("change", event => {
  const file = event.target.files[0];

  if (!file || !file.type.startsWith("image/")) {
    alert("لطفاً یک عکس معتبر انتخاب کن.");
    return;
  }

  const imageURL = URL.createObjectURL(file);

  avatarFace.innerHTML = "";
  avatarFace.style.background =
    `url("${imageURL}") center / cover no-repeat`;

  characters.forEach(item => item.classList.remove("active"));

  document
    .querySelector('[data-character="شخصیت من"]')
    .classList.add("active");

  assistantStatus.textContent = "عکس شخصیت تو انتخاب شد";
});

// انتخاب ابزارها
document.querySelectorAll(".tool-card").forEach(card => {
  card.addEventListener("click", () => {
    alert(
      "بخش " + card.dataset.tool +
      " در مرحله بعد به هوش مصنوعی متصل می‌شود."
    );
  });
});

// انتخاب زبان
document.getElementById("language").addEventListener("change", event => {
  assistantStatus.textContent =
    "زبان انتخاب‌شده: " + event.target.value;
});

// کنترل نمایشی موسیقی
const musicButton = document.getElementById("musicButton");

musicButton.addEventListener("click", () => {
  const enabled = musicButton.dataset.enabled === "true";

  musicButton.dataset.enabled = String(!enabled);
  musicButton.textContent = enabled ? "♫ موسیقی" : "♫ خاموش";
});

// ارسال پیام
const chatInput = document.getElementById("chatInput");
const sendButton = document.getElementById("sendButton");

async function sendMessage() {
  const message = chatInput.value.trim();

  if (!message) return;

  alert("اتصال گفتگوی هوشمند را در مرحله بعد فعال می‌کنیم.");
  chatInput.value = "";
}

sendButton.addEventListener("click", sendMessage);

chatInput.addEventListener("keydown", event => {
  if (event.key === "Enter") sendMessage();
});

// میکروفون
document.getElementById("micButton").addEventListener("click", () => {
  alert("میکروفون در مرحله اتصال سرویس گفتار فعال می‌شود.");
});
