(() => {
  const role = document.body.dataset.medicalRole;
  const config = role === "doctor"
    ? { title: "دکتر هوشمند آرش", subtitle: "راهنمای اطلاعات عمومی پزشکی", accent: "#6bdcff", greeting: "سؤالت دربارهٔ علائم، سلامت یا اطلاعات پزشکی را بنویس." }
    : { title: "پرستار هوشمند آرش", subtitle: "راهنمای مراقبت و کمک‌های اولیه", accent: "#ff83c8", greeting: "برای مراقبت عمومی، کمک‌های اولیه یا مراقبت روزمره سؤال کن." };
  const form = document.getElementById("medicalForm");
  const prompt = document.getElementById("medicalPrompt");
  const result = document.getElementById("medicalResult");
  const submit = document.getElementById("medicalSubmit");
  const status = document.getElementById("medicalStatus");
  document.title = config.title + " | ARASH AI";
  document.documentElement.style.setProperty("--medical-accent", config.accent);
  document.getElementById("medicalTitle").textContent = config.title;
  document.getElementById("medicalSubtitle").textContent = config.subtitle;
  document.getElementById("medicalGreeting").textContent = config.greeting;
  form.addEventListener("submit", async event => {
    event.preventDefault();
    const question = prompt.value.trim();
    if (!question) { status.textContent = "لطفاً سؤال یا توضیحت را بنویس."; prompt.focus(); return; }
    submit.disabled = true;
    status.textContent = "در حال دریافت پاسخ امن از موتور پزشکی آرش…";
    result.textContent = "";
    try {
      const response = await fetch("https://arash-ai-api.arashidearashid.workers.dev/api", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action: "medical-assist",
          role,
          prompt: question,
          age: document.getElementById("medicalAge").value,
          duration: document.getElementById("medicalDuration").value.trim()
        })
      });
      const data = await response.json();
      if (!response.ok || data.success === false) throw new Error(data.error || "ارتباط با موتور پزشکی ناموفق بود.");
      result.textContent = (data.reply || "پاسخی دریافت نشد.") + (data.safetyNote ? "\n\n" + data.safetyNote : "");
      status.textContent = data.triage === "red-flag-detected" ? "هشدار: نشانهٔ نیازمند رسیدگی فوری شناسایی شد." : "پاسخ دریافت شد؛ توصیه‌های ایمنی را بخوان.";
    } catch (error) {
      status.textContent = "خطا در دریافت پاسخ";
      result.textContent = error.message || "لطفاً بعداً دوباره تلاش کن.";
    } finally { submit.disabled = false; }
  });
  document.getElementById("medicalClear").addEventListener("click", () => {
    form.reset(); result.textContent = ""; status.textContent = "فرم پاک شد."; prompt.focus();
  });
})();