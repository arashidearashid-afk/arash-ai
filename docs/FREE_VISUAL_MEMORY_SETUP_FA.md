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
4. در پنل، نقشهٔ کلاس‌ها را ذخیره کن؛ نمونهٔ ساده برای شروع: `{"background":0,"subject":1}`. ماسک باید PNG خاکستری ۸ بیتی باشد و مقدار پیکسل‌ها دقیقاً شناسه‌های همین نقشه باشند (پس‌زمینه صفر). سپس یک تصویر و ماسک PNG هم‌اندازه را آزمایشی ثبت کن.
5. نمونه باید ابتدا «در انتظار بررسی» باشد. فقط پس از تأیید مدیر وارد مجموعهٔ آموزش می‌شود.

## اجرای آموزش رایگان روی GitHub Actions
1. در مخزن GitHub به **Settings → Secrets and variables → Actions** برو.
2. یک Repository secret با نام `ARASH_ADMIN_PASSWORD` بساز و همان رمز مدیر Worker را در آن وارد کن؛ رمز را در گفتگو یا کد قرار نده.
3. در صورت نیاز یک Repository variable با نام `ARASH_ADMIN_API_URL` و مقدار آدرس Worker به‌همراه `/admin-api` بساز.
4. بعد از آماده‌شدن مجموعه داده، به تب **Actions** برو و workflow با نام **ARASH free vision segmentation training** را انتخاب کن.
5. برای شروع ۱ یا ۳ epoch و حالت from-scratch را انتخاب کن. اجرا روی CPU رایگان GitHub runner است؛ GPU تضمین‌شده ندارد و ممکن است طول بکشد.
6. اگر آموزش و ارزیابی موفق شود، فایل ONNX به‌صورت مدل «ارزیابی‌شده / در انتظار تأیید مدیر» در registry خصوصی ثبت می‌شود.
7. در پنل «حافظهٔ تصویری» → «مدیریت مدل‌های آموزش‌دیده»، معیار mIoU را بررسی کن و فقط در صورت رضایت مدل را تأیید کن. پس از تأیید، بخش اجرای مدل در مرورگر از ONNX Runtime Web استفاده می‌کند.

## مرز قابلیت
- این مرحله ذخیرهٔ امن نمونه و مدیریت تأیید را فراهم می‌کند.
- هنوز مدل segmentation آموزش ندیده و checkpoint وجود ندارد.
- Clef 2 در مسیر بینایی فعلی فقط طبقه‌بندی محدود انجام می‌دهد؛ segmentation، depth و بازسازی 3D را انجام نمی‌دهد.
- آموزش واقعی segmentation به نقشهٔ کلاس‌های معتبر و حداقل 100 جفت تصویر/ماسک، حداقل 10 نمونه ارزیابی و حداقل 20 نمونه در هر دسته نیاز دارد.
- GitHub Actions می‌تواند آزمون کد را رایگان اجرا کند، اما این آزمون‌ها آموزش مدل نیستند.
- آموزش CPU رایگان است اما کندتر از GPU خواهد بود؛ اجرای workflow قبل از رسیدن به آستانه داده، عمداً متوقف می‌شود.
- ONNX Runtime Web در مرورگر از مدل تأییدشده استفاده می‌کند؛ این مرحله هنوز بازسازی سه‌بعدی حجمی، عمق واقعی یا ریگ خودکار تولید نمی‌کند.

## اتصال خروجی بینایی به Blender
پس از تأیید یک مدل segmentation:
1. در پنل، تصویر را انتخاب کن و «تحلیل و ساخت ماسک» را بزن؛ inference داخل مرورگر اجرا می‌شود.
2. ماسک PNG و فایل JSON کلاس‌ها را دریافت کن.
3. در Blender، فایل‌های mask و classes را کنار هم قرار بده و اسکریپت `tools/blender/vision_mask_to_2_5d.py` را اجرا کن:
   `blender -b --python tools/blender/vision_mask_to_2_5d.py -- --mask mask.png --classes arash-vision-classes.json --output arash-vision-cutout.blend`
4. خروجی یک صحنهٔ لایه‌ای ۲٫۵بعدی با حرکت دوربین ساده است؛ مدل از یک تصویر عمق واقعی، پشت اجسام یا ریگ اسکلتی را حدس نمی‌زند.
