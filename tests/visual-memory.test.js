# راه‌اندازی رایگان حافظه تصویری ARASH در Cloudflare

این راهنما فقط برای اتصال فضای ذخیره‌سازی خصوصی لازم است. هیچ سرویس پولی یا AI metered فعال نمی‌شود.

## منابع لازم در پلن رایگان
- Worker فعلی: `arash-ai-api`
- D1 موجود: `arash-ai-db` با binding برابر `DB`
- یک KV namespace خصوصی با نام پیشنهادی `arash-visual-vault` و binding برابر `ASSET_VAULT`

## ساخت KV namespace
1. وارد Cloudflare Dashboard شو.
2. از منوی Storage & databases بخش **Workers KV** را باز کن.
3. روی **Create namespace** بزن و نام `arash-visual-vault` را وارد کن.
4. بعد از ساخت، به Workers & Pages برو و Worker با نام `arash-ai-api` را باز کن.
5. وارد **Settings → Variables and Secrets → KV Namespace Bindings** شو.
6. یک binding بساز: Variable name برابر `ASSET_VAULT` و namespace برابر `arash-visual-vault`.
7. Save کن. این کار هزینهٔ جداگانه‌ای ندارد در محدودهٔ سهمیهٔ رایگان Cloudflare؛ محدودیت‌های روزانهٔ KV همچنان اعمال می‌شوند.

## اعمال مهاجرت D1
در Cloudflare Dashboard، بخش **D1 → arash-ai-db → Console** را باز کن و محتوای فایل
`migrations/0002_visual_memory_model_registry.sql` را اجرا کن.
این مهاجرت فقط جدول‌های metadata را می‌سازد؛ بایت‌های تصویر و ماسک در KV خصوصی ذخیره می‌شوند.

## احراز هویت مدیر
Worker باید Secret با نام `ADMIN_PASSWORD` یا `OWNER_PANEL_PASSWORD` داشته باشد.
رمز را در کد سایت یا GitHub قرار نده. پنل از مدیر رمز را می‌گیرد و فقط برای درخواست HTTPS همان عملیات می‌فرستد.

## تست
پس از تنظیم binding و D1:
1. سایت ARASH را باز کن و دکمهٔ «حافظهٔ تصویری» را بزن.
2. رمز مدیر را وارد کن.
3. دکمهٔ «بررسی اتصال و آمادگی» باید وضعیت DB و فضای خصوصی را نشان دهد.
4. یک تصویر و ماسک PNG هم‌اندازه را آزمایشی ثبت کن.
5. نمونه باید ابتدا «در انتظار بررسی» باشد. فقط پس از تأیید مدیر وارد مجموعهٔ آموزش می‌شود.

## مرز قابلیت
- این مرحله ذخیرهٔ امن نمونه و مدیریت تأیید را فراهم می‌کند.
- هنوز مدل segmentation آموزش ندیده و checkpoint وجود ندارد.
- Clef 2 در مسیر بینایی فعلی فقط طبقه‌بندی محدود انجام می‌دهد؛ segmentation، depth و بازسازی 3D را انجام نمی‌دهد.
- آموزش واقعی segmentation به حداقل 100 جفت تصویر/ماسک، حداقل 10 نمونه ارزیابی و حداقل 20 نمونه در هر دسته نیاز دارد.
- GitHub Actions می‌تواند آزمون کد را رایگان اجرا کند، اما این آزمون‌ها آموزش مدل نیستند.
- تا وقتی checkpoint آموزش‌دیده و ارزیابی‌شده وجود نداشته باشد، اتصال inference به Blender فعال نمی‌شود.

test("visual class map rejects non-contiguous IDs and accepts a valid binary map", async () => {
  const invalid = await handleVisualMemoryAction(
    { action: "visual-class-map-save", classesJson: JSON.stringify({ background: 0, person: 2 }) },
    null,
    { DB: fakeDb(), ASSET_VAULT: {} }
  );
  assert.equal(invalid.status, 400);

  const valid = await handleVisualMemoryAction(
    { action: "visual-class-map-save", classesJson: JSON.stringify({ background: 0, subject: 1 }) },
    null,
    { DB: fakeDb(), ASSET_VAULT: {} }
  );
  assert.equal(valid.status, 200);
  assert.equal((await valid.json()).success, true);
});
