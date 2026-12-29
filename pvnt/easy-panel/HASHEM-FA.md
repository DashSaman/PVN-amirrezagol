# امکانات هاشم و وضعیت پیوی نتورک Community

مبنای مقایسه، [راهنمای اصلی هاشم](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/README.md#hashem-pro)، [نصب‌کننده](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/install.sh)، راهنمای عملیات و ۲۰ راهنمای دیگر در بازبینی `9a7cd6702ffd` است. در [فهرست API](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/API.md) تعداد ۱۸۵ سطر عملیات با روش درخواست ثبت شده که شامل ۱۸ مورد کلاستر و ۲۶ مورد peer است. تعداد سطر، معیار کیفیت نیست. مستندات و مواد عمومی بررسی شدند. کد داخلی منتشرنشده، سرویس مجوز فروشنده و عملکرد میدانی نسخه پولی قابل تأیید نبودند.

[گزارش تکمیلی ۶۸ پروژهٔ پرستاره و تخصصی](STARS-FA.md) · [آزمون‌ها و محدودیت‌های سوییچ مسیر](LANES-FA.md)

## تصمیم محصول

در پیوی نتورک Community امکانات موجود بدون پرداخت یا تماس با سرور فروش فعال‌اند. تعریف امکانات در سمت سرور و در [edition.py](portable/edition.py) است. محدودیت‌های ۱ تا ۴ خروجی در راه‌اندازی و لزوم متفاوت بودن دستگاه‌ها به ساختار فنی مربوط‌اند. همهٔ عملیات ساخت به احراز هویت، تطبیق اثر انگشت و پیش‌بررسی نیاز دارند. برای نسخهٔ تجاری آینده، اطلاعات پلن باید در سرور اعتبارسنجی شود و تغییر آن فقط روی درخواست جدید اثر بگذارد. صورت‌حساب، درگاه پرداخت و فعال‌سازی تجاری هنوز وجود ندارند.

## امکانات معرفی‌شده در بخش Pro و مادام‌العمر هاشم

|امکان در هاشم|وضعیت پیوی نتورک|فاصله یا محدودیت|
|---|---|---|
|[چند تونل](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/NODES.md)|موجود|محدودیت تجاری تک‌تونل نداریم. ترکیب تکراری دو سرور با همان طرح قبلی باز می‌شود.|
|[Backhaul](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/ENGINES.md)|ارائه نشده|هسته مستقل RC.16 استفاده می‌شود و نصب‌کنندهٔ Backhaul در بسته نیست.|
|[Xray](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/XRAY_TUNNEL.md)|ارائه نشده|هیچ سرویس، پورت یا تنظیمات قبلی Xray بازنویسی نمی‌شود.|
|[Bagher](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/ENGINES.md)|ارائه نشده|سازگاری با قالب همتاها و موتور هاشم پیاده‌سازی نشده است.|
|[Raket](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/RAKET.md)|ارائه نشده|اجرای موتور جداگانه یا انتقال تنظیمات آن در دسترس نیست.|
|[Sarab یا سراب](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/SARAB.md)|بخشی و مستقل|برای هر ورودی تا هشت مسیر و در TCP محلی انتقال با splice داریم. آزمون دو مسیرهٔ محلی روی یک جریان باز اجرا می‌شود. پروتکل سراب، حفظ IP مبدأ و مهاجرت جریان موجود روی WAN پیاده نشده‌اند.|
|[Spoof](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/ENGINES.md)|خارج از دامنه|جعل مبدأ در این نسخه عرضه نمی‌شود.|
|[پیوند GRE و خانواده IPv6](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/IPV6_GRE_FORWARD.md)|ارائه نشده|راه‌اندازی کنونی از IPv4 استفاده می‌کند و پیکربندی شبکه میزبان را عوض نمی‌کند.|
|[حد سرعت و حجم](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/OPERATIONS.md)|بخشی|حد سرعت برای هر جهت هر اتصال، حجم و سقف هم‌زمانی برای هر ورودی مستقل وجود دارد. مصرف در حافظه است و سقف حجم ورود بعدی را می‌بندد.|
|[مشتری و تمدید پلن](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/CUSTOMERS.md)|بخشی|نام مشتری، انقضا و تمدید مهلت هر ورودی با حفظ شمارنده و تاریخچه وجود دارد. چند ورودی مشتری حساب مشترک ندارند. صورتحساب و پرداخت پیاده نشده‌اند.|
|[کلاستر چند خروجی](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/CLUSTER.md)|بخشی|اولویت و تقسیم وزنی در کلاستر خروجی، کمترین اتصال و انتخاب نوبتی در ورودی محلی فعال‌اند. چسبندگی بر پایهٔ هویت مشتری وجود ندارد.|
|[کلاستر چند ایران](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/CLUSTER_TUTORIAL.md)|بخشی|درگاه مستقل، آزمون پشتیبان و اولویت عضو وجود دارد. نیازمند کنترل‌کننده بیرونی و مسیر دسترسی سالم است. قطع فیزیکی ممکن است نشست موجود را قطع کند.|
|[Autopilot](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/AUTOPILOT.md)|بخشی|انتخاب خودکار میان تونل‌های تأییدشده برای اتصال بعدی، زمان سکوت UTC، سقف جابه‌جایی اختیاری در ۲۴ ساعت و تاریخچه وجود دارد. نصب یا تغییر دوطرفهٔ موتور در زمان خرابی انجام نمی‌شود.|
|[آزمون مسیر](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/TROUBLESHOOTING.md)|بخشی|سلامت، RTT، جیتر و آزمون سبک مسیر پشتیبانی می‌شود. کل ماتریس حامل‌های دیگر اجرا نمی‌شود.|
|[عیب‌یابی](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/ERROR_CODES.md)|بخشی|سلامت فرایند، ۶۰ بررسی اخیر به‌صورت آماری، ۳۲ تغییر مسیر و خروجی تشخیصی JSON موجودند. MTU و هشدار بیرونی همهٔ نودها نداریم.|
|[تنظیم عملکرد](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/OPERATIONS.md)|بخشی|محدودیت CPU و RAM در سطح سرویس است. تنظیم سراسری کرنل و تغییر پورت‌های دیگر انجام نمی‌شود.|
|[Watchdog](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/OPERATIONS.md)|بخشی|بازیابی خود سرویس پنل هنگام خطا، خروجی پشتیبان رمزگذاری‌شده و بررسی صحت آن. هشدار بیرونی و تعمیر خودکار کل ناوگان در دسترس نیست.|
|[Benchmark](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/OPERATIONS.md)|بخشی|سنجش سبک مسیر وجود دارد. آزمایش اشباع، رتبه‌بندی همهٔ موتورها و ادعای سرعت تضمینی نداریم.|
|[ربات تلگرام](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/TELEGRAM_BOT.md)|ارائه نشده|اختیار مدیریت سرور از طریق پیام‌رسان فعال نیست.|
|[ساخت کانفیگ و دانلود مستقیم، مادام‌العمر](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/DIRECT_DOWNLOAD.md)|ارائه نشده|محصول فعلی اشتراک یا فایل مشتری عمومی صادر نمی‌کند.|

## بررسی پنل، بهره‌برداری و عرضه

- **مدیریت سرورها** · از [گردش کار Nodes](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/NODES.md) برای مقایسه استفاده شد. انتخاب آدرس از طرح قبلی و ساخت دو سمت از مرورگر فراهم است. نصب عامل مستقل نگهداری در هر میزبان و به‌روزرسانی دسته‌ای نداریم.
- **امنیت** · در [راهنمای استقرار](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/DEPLOYMENT.md) و [API](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/API.md) تنظیمات HTTPS، نشست و تأیید دومرحله‌ای آمده است. Community فعلاً با SSH و آدرس محلی، Argon2id، کنترل میزبان، مبدأ و نشست و ثبت محدود رویداد کار می‌کند. ورود دومرحله‌ای اختیاری از منوی محلی ریشه فعال می‌شود. نسخه عمومی پنل روی اینترنت باز نمی‌شود. به نقش‌های جدا و ثبت رویداد مقاوم در برابر تغییر نیاز داریم.
- **نصب و بازیابی** · در [عملیات هاشم](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/OPERATIONS.md) بازگشت از به‌روزرسانی و ترمینال توضیح داده شده است. در Community، هش بسته و امضای هسته بررسی می‌شوند. نسخهٔ قبلی با اجرای دوباره بازنویسی نمی‌شود. پنل امضای انتشار مستقل ندارد. پشتیبان از محتوای طرح‌های ذخیره‌شده است و بازگردانی خودکار روی تولید ندارد.
- **کارایی** · مدل انتخاب مسیر فرایند انتقال داده را در آزمون‌های محدود جدا می‌سنجد. هر آزمایش تطبیقی باید روی سخت‌افزار، مقصد، زمان، حجم، نوع بار و شرایط شبکه برابر انجام شود. نتایج لوپ‌بک، نمرهٔ WAN یا مدرک برتری بر رقیب نیستند.
- **مدل تجاری** · شرایط [مجوز هاشم](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/LICENSE_SERVICE.md) متعلق به همان محصول است. هیچ کلید یا فایل اجرایی آن در پیوی نتورک استفاده نشده است. صدور پلن‌های تجاری پیوی نتورک در آینده نیازمند قرارداد مستقل، اعتبارسنجی، مهلت آفلاین و آزمون مهاجرت است.
- **گسترش جهانی** · [افزونه NX](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/NX_ADDON.md)، [راهنمای IPv6](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/IPV6.md)، [راهنمای حمل FRP](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/FRP_TUNNELS_GUIDE.md) و [راهنمای عیب‌یابی](https://github.com/pdnczone/hashem-panel/blob/9a7cd6702ffd6629d009e0546cca67277db77a9a/docs/TROUBLESHOOTING.md) بررسی شدند. نصب آزمایشی فعلی تنها برای لینوکس x86_64 است. رابط چندزبانه کامل، ARM64، بازیابی خودکار و مستندات عملیات بین‌المللی هنوز نیاز به کار دارند.
