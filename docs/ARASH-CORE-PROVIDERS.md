# اتصال ارائه‌دهنده‌های متنی به ARASH CORE

این قابلیت در شاخه آزمایشی `arash-core-provider-foundation` اضافه شده و هنوز روی سایت اصلی اعمال نشده است.

## ترتیب خودکار موتور

1. Groq، اگر `GROQ_API_KEY` تنظیم شده باشد.
2. سرویس سازگار با قالب OpenAI، اگر تنظیمات آن کامل و معتبر باشند.
3. Cloudflare Workers AI از طریق binding با نام `AI`.

اگر یک سرویس خطا بدهد، موتور به ارائه‌دهنده بعدیِ پیکربندی‌شده می‌رود. سهمیه‌ها و محدودیت‌های هر سرویس مستقل‌اند؛ این کد سهمیه رایگان حساب‌های مختلف را با هم ادغام نمی‌کند.

## گزینه آزمایشی: SambaNova Cloud

- ثبت‌نام/ورود: https://cloud.sambanova.ai
- مستندات محدودیت‌ها: https://docs.sambanova.ai/docs/en/models/rate-limits
- راهنمای سازگاری OpenAI: https://docs.sambanova.ai/docs/en/features/openai-compatibility
- نشانی API پیشنهادی: `https://api.sambanova.ai/v1/chat/completions`
- مدل پیشنهادی برای تست: `gpt-oss-120b`

**نکته مهم:** مستندات محدودیت SambaNova از Free Tier در حالتِ نداشتن روش پرداخت نام می‌برد و برای بعضی مدل‌ها ۲۰ درخواست در روز را ذکر می‌کند؛ اما صفحه پلن‌ها می‌گوید برای اجرای درخواست باید روش پرداخت اضافه و اعتبار خریداری شود. بنابراین بدون آزمایش واقعی حساب، نمی‌توانیم تضمین کنیم ثبت‌نام و کلید API بدون کارت فعال می‌شود. مستندات همچنین مدل‌ها را Preview و مناسب ارزیابی/توسعه معرفی می‌کنند، نه استفاده عملیاتی. فعلاً آن را فقط برای تست نگه می‌داریم.

## تنظیم سرویس سازگار

در Cloudflare Dashboard و بخش Worker مربوط به `arash-ai-api`، قسمت Settings → Variables and Secrets، این مقادیر را اضافه کن:

- `ARASH_COMPAT_BASE_URL`: نشانی کامل endpoint چت، با مسیر `/chat/completions`.
- `ARASH_COMPAT_API_KEY`: کلید سرویس؛ حتماً به‌صورت Secret.
- `ARASH_COMPAT_MODEL`: شناسه دقیق مدلی که سرویس در اختیارت گذاشته است.
- `ARASH_COMPAT_PROVIDER`: نام نمایشی اختیاری برای وضعیت موتور.

برای SambaNova مقادیر پیشنهادی بالا را وارد کن. میزبان‌های مجاز فعلی عبارت‌اند از:

- `api.cerebras.ai`
- `api.together.xyz`
- `api.sambanova.ai`
- `api.deepseek.com`
- `api.mistral.ai`
- `openrouter.ai`

کلید را در فایل‌های GitHub، کد مرورگر یا پیام عمومی قرار نده. رایگان بودن، دسترس‌پذیری و مقدار سهمیه هر سرویس به شرایط حساب همان سرویس بستگی دارد.

## بررسی وضعیت

پس از ادغام، تنظیم Secrets و استقرار Worker، مسیر زیر وضعیت ارائه‌دهنده اصلی و جایگزین را بدون اجرای مدل نشان می‌دهد:

`https://arash-ai-api.arashidearashid.workers.dev/core-status`

این شاخه هنوز آزمایشی است و پیش از استفاده عملیاتی باید کلید واقعی و پاسخ API آزمایش شود.
