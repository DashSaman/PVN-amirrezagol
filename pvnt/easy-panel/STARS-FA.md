# بررسی ۶۸ پروژهٔ دیگر برای پنل پیوی نتورک

در ۳۰ دسامبر ۲۰۲۶ به وقت تهران، راهنماهای این ۶۸ مخزن عمومی را در کنار [۵۵ پروژهٔ بررسی قبلی](ECOSYSTEM-FA.md) مرور کردیم. جمع دو فهرست ۱۲۳ نام مخزن یکتاست. جست‌وجو به انگلیسی، چینی و روسی انجام شد. ابزارهای پایش، هویت و توازن بار برای سنجش امکانات مدیریتی هم در فهرست هستند. همهٔ این پروژه‌ها رقیب مستقیم یک تونل نیستند.

ستاره‌ها از فیلد `stargazers_count` در [API گیت‌هاب](https://docs.github.com/en/rest/repos/repos#get-a-repository) در زمان بررسی آمده‌اند و تغییر می‌کنند. در این دور ۲۴ مخزن بیش از ۱۰ هزار ستاره داشتند. [frp](https://github.com/fatedier/frp) با ۱۱۱٬۳۴۶ ستاره در دور قبلی بود و دوباره شمرده نشد. هر پیوند به راهنمای پروژه می‌رود. ستون آخر برداشت طراحی ماست. نصب، ممیزی کامل کد و آزمون کارایی این ۶۸ محصول انجام نشده است.

## نتیجهٔ قابل استفاده

برای پیوی نتورک، معیار اول این است که در خرابی مسیر چه بر سر اتصال کاربر می‌آید. اولویت و تأخیر برای انتخاب مسیر تازه، سقف تغییر و بازگشت برای مهار نوسان، و آزمون جداگانهٔ تحویل تکراری برای بررسی تداوم اتصال به کار رفتند. [جدول هاشم](HASHEM-FA.md) مشخص می‌کند کدام قابلیت‌ها هنوز در آزمایشگاه‌اند. برای مقایسهٔ واقعی، هسته، ماشین، مسیر شبکه، زمان و بار باید یکسان باشند.

|ردیف|مخزن و سند|ستاره|موضوع بررسی|پیشنهاد برای پیوی نتورک|
|---:|---|---:|---|---|
|1|[louislam/uptime-kuma](https://github.com/louislam/uptime-kuma/blob/master/README.md)|96064|پایش دسترس‌پذیری و سابقه رخدادها|کارت‌ها باید زمان آخرین نمونه و تعداد شکست‌ها را نشان دهند.|
|2|[caddyserver/caddy](https://github.com/caddyserver/caddy/blob/master/README.md)|80601|وب‌سرور و HTTPS خودکار|صدور گواهی را از انتخاب مسیر و احراز هویت مدیر جدا نگه داریم.|
|3|[prometheus/prometheus](https://github.com/prometheus/prometheus/blob/main/README.md)|68530|مدل سری زمانی و شاخص‌های قابل پرس‌وجو|تعداد تعویض و خطای بررسی را با نام‌های ثابت و بدون شناسه مشتری نگه داریم.|
|4|[traefik/traefik](https://github.com/traefik/traefik/blob/master/README.md)|66241|کشف پویای سرویس و پروکسی معکوس|مقصد تازه فقط پس از اثبات مالکیت وارد فهرست شود.|
|5|[MHSanaei/3x-ui](https://github.com/MHSanaei/3x-ui/blob/main/README.md)|52386|پنل چندکاربره با مدیریت ورودی‌ها|ظرفیت، مدت اعتبار و مصرف هر ورودی باید یکجا دیده شود.|
|6|[Kong/kong](https://github.com/Kong/kong/blob/master/README.md)|44579|درگاه API و افزونه‌های سیاست‌گذاری|تصمیم مجوز عملیات باید در سرور گرفته شود.|
|7|[GyulyVGC/sniffnet](https://github.com/GyulyVGC/sniffnet/blob/main/README.md)|44388|نمای بصری ترافیک|انیمیشن با اتصال واقعی همگام باشد و امکان توقف داشته باشد.|
|8|[XTLS/Xray-core](https://github.com/XTLS/Xray-core/blob/main/README.md)|43787|هستهٔ چندپروتکلی Xray|ورودی مستقل را از تنظیمات سرویس موجود جدا نگه داریم.|
|9|[v2fly/v2ray-core](https://github.com/v2fly/v2ray-core/blob/master/README.md)|34886|هسته و پیکربندی چندمسیره|سازگاری پروتکل را پیش از نمایش گزینهٔ قابل انتخاب بررسی کنیم.|
|10|[nginx/nginx](https://github.com/nginx/nginx/blob/master/README.md)|34746|پروکسی و سرویس‌دهی در سطح وب|تصمیم مسیریابی لایهٔ کاربرد را با سلامت اتصال TCP یکی نگیریم.|
|11|[trailofbits/algo](https://github.com/trailofbits/algo/blob/main/README.md)|30592|استقرار خودکار روی میزبان‌های گوناگون|پیش‌نیازها پیش از نوشتن روی میزبان بررسی شوند.|
|12|[envoyproxy/envoy](https://github.com/envoyproxy/envoy/blob/main/README.md)|29480|پروکسی سرویس و کنترل ترافیک|تخلیهٔ اتصال‌ها پیش از حذف مقصد لازم است.|
|13|[hwdsl2/setup-ipsec-vpn](https://github.com/hwdsl2/setup-ipsec-vpn/blob/master/README.md)|29450|راه‌اندازی خودکار سرور IPsec|نصب یک‌خطی باید خطای وابستگی را روشن گزارش کند.|
|14|[cloudflare/pingora](https://github.com/cloudflare/pingora/blob/main/README.md)|28628|چارچوب ساخت پروکسی در Rust|کارایی لایهٔ انتقال را مستقل از مرورگر بسنجیم.|
|15|[goauthentik/authentik](https://github.com/goauthentik/authentik/blob/main/README.md)|26839|ارائه‌دهندهٔ هویت و ورود یکپارچه|مدیران چندنقشی به طراحی مجوز جدا نیاز دارند.|
|16|[nginx-proxy/nginx-proxy](https://github.com/nginx-proxy/nginx-proxy/blob/main/README.md)|19966|ساخت خودکار پیکربندی از کانتینرها|کشف خودکار سرور به‌تنهایی مجوز تغییر مسیر نمی‌دهد.|
|17|[apache/apisix](https://github.com/apache/apisix/blob/master/README.md)|17489|درگاه API با قواعد پویا|تغییر سیاست بدون بازنویسی پورت‌های قبلی اجرا شود.|
|18|[skywind3000/kcp](https://github.com/skywind3000/kcp/blob/master/README.md)|16997|انتقال مطمئن روی UDP|کیفیت زیر بار افت بسته باید با هزینهٔ ارسال مجدد سنجیده شود.|
|19|[amnezia-vpn/amnezia-client](https://github.com/amnezia-vpn/amnezia-client/blob/dev/README.md)|16690|کلاینت چندسکویی با انتخاب روش اتصال|مدیر قبل از نصب تفاوت روش‌ها را به زبان ساده ببیند.|
|20|[EasyTier/EasyTier](https://github.com/EasyTier/EasyTier/blob/main/README.md)|16103|شبکهٔ مجازی با ایجاد ارتباط بین همتاها|نقشهٔ شبکه باید مسیر واقعی و مسیر جایگزین را تفکیک کند.|
|21|[OpenVPN/openvpn](https://github.com/OpenVPN/openvpn/blob/master/README)|15049|پیاده‌سازی VPN با تنظیمات و گواهی|چرخهٔ اعتبار هویت میزبان را از سلامت مسیر جدا کنیم.|
|22|[SoftEtherVPN/SoftEtherVPN](https://github.com/SoftEtherVPN/SoftEtherVPN/blob/master/README.md)|13953|چند روش VPN در یک محصول|آداپتورهای جدید باید ماتریس سازگاری و آزمون جدا داشته باشند.|
|23|[angristan/wireguard-install](https://github.com/angristan/wireguard-install/blob/master/README.md)|11525|نصاب WireGuard و مدیریت کاربر|اجرای دوبارهٔ نصب‌کننده باید به مدیریت نصب فعلی برسد.|
|24|[TykTechnologies/tyk](https://github.com/TykTechnologies/tyk/blob/master/README.md)|10922|دروازه API و کنترل مصرف|محدودیت کاربر باید با واحد و رفتار پس از اتمام اعتبار تعریف شود.|
|25|[gdy666/lucky](https://github.com/gdy666/lucky/blob/master/README.md)|8502|مدیریت وب شبکهٔ شخصی و DDNS|مالکیت رکورد DNS و عمر کش را در راهنمای کلاستر مشخص کنیم.|
|26|[metallb/metallb](https://github.com/metallb/metallb/blob/main/README.md)|8450|توازن بار برای کلاستر Kubernetes روی سخت‌افزار شخصی|مالکیت نشانی ورودی، مسئله‌ای جدا از انتخاب خروجی است.|
|27|[pivpn/pivpn](https://github.com/pivpn/pivpn/blob/master/README.md)|8089|مدیریت VPN با فرمان‌های ساده|منوی کوتاه همراه با وضعیت و راهنمای بازیابی لازم است.|
|28|[mullvad/mullvadvpn-app](https://github.com/mullvad/mullvadvpn-app/blob/main/README.md)|7984|کلاینت رومیزی و موبایل با وضعیت اتصال|قطع، اتصال مجدد و خروج از دسترس توضیح متمایز لازم دارند.|
|29|[telepresenceio/telepresence](https://github.com/telepresenceio/telepresence/blob/release/v2/README.md)|7344|محیط توسعه متصل به سرویس‌های Kubernetes|آزمایش سرویس باید از جریان واقعی کاربران جدا بماند.|
|30|[fabiolb/fabio](https://github.com/fabiolb/fabio/blob/master/README.md)|7344|اتصال توازن بار به فهرست سرویس‌ها|تغییر عضویت نباید به بازنویسی دستی تک‌تک ورودی‌ها نیاز داشته باشد.|
|31|[cloudflare/boringtun](https://github.com/cloudflare/boringtun/blob/master/README.md)|7317|پیاده‌سازی WireGuard در فضای کاربر|هزینهٔ مسیر فضای کاربر را جدا از قابلیت هسته گزارش کنیم.|
|32|[agrinman/tunnelto](https://github.com/agrinman/tunnelto/blob/master/README.md)|7181|ارائهٔ سرویس توسعهٔ محلی از یک تونل|محلی یا عمومی بودن هر پورت باید قبل از تأیید دیده شود.|
|33|[haproxy/haproxy](https://github.com/haproxy/haproxy/blob/master/README.md)|7085|پروکسی و توازن بار TCP و HTTP|کمترین اتصال، اولویت و نوبت‌گردشی کاربردهای متفاوت دارند.|
|34|[ntop/n2n](https://github.com/ntop/n2n/blob/dev/README.md)|7080|شبکهٔ مجازی همتا به همتا|دسترس‌پذیری نقطه مرکزی را مستقل از هر عضو آزمایش کنیم.|
|35|[zabbix/zabbix](https://github.com/zabbix/zabbix/blob/master/README.md)|6731|پایش زیرساخت و اعلان رویداد|هشدار تکراری باید جمع‌بندی شود و بازیابی هم ثبت شود.|
|36|[bfenetworks/bfe](https://github.com/bfenetworks/bfe/blob/develop/README.md)|6279|توازن بار و پردازش ترافیک در Go|معیار سلامت مقصد و میزان استفادهٔ آن را جدا نشان دهیم.|
|37|[windtf/wireproxy](https://github.com/windtf/wireproxy/blob/master/README.md)|5986|ارائهٔ رابط پروکسی روی اتصال WireGuard|ورودی محلی به تغییر مسیر پیش‌فرض سیستم نیاز ندارد.|
|38|[easegress-io/easegress](https://github.com/easegress-io/easegress/blob/main/README.md)|5868|درگاه ترافیک با خط پردازش قابل تنظیم|ترتیب کنترل دسترسی، سهمیه و انتخاب مسیر مهم است.|
|39|[ffay/lanproxy](https://github.com/ffay/lanproxy/blob/master/README.md)|5840|انتقال سرویس شبکه داخلی به یک نقطهٔ دسترسی|صاحب ورودی و مقصد باید برای مدیر روشن باشند.|
|40|[tobychui/zoraxy](https://github.com/tobychui/zoraxy/blob/main/README.md)|5636|پروکسی معکوس با مدیریت وب|انتخاب مقصد، بررسی و ویرایش باید در یک گردش کوتاه باشند.|
|41|[ngoduykhanh/wireguard-ui](https://github.com/ngoduykhanh/wireguard-ui/blob/master/README.md)|5161|مدیریت همتاهای WireGuard از وب|ثبت تغییر و اعمال آن را قابل تفکیک کنیم.|
|42|[pomerium/pomerium](https://github.com/pomerium/pomerium/blob/main/README.md)|5156|پروکسی مبتنی بر هویت|نقش مشاهده‌گر نیازی به دسترسی استقرار ندارد.|
|43|[Nyr/wireguard-install](https://github.com/Nyr/wireguard-install/blob/master/README.md)|4932|راه‌اندازی و مدیریت کاربر WireGuard|حذف فقط با شناسه و مالکیت اثبات‌شده انجام شود.|
|44|[octelium/octelium](https://github.com/octelium/octelium/blob/main/README.md)|4310|دسترسی امن خودمیزبان به سرویس‌ها|جداسازی حساب مدیر از هویت سمت داده ضرورت دارد.|
|45|[nadoo/glider](https://github.com/nadoo/glider/blob/main/README.md)|3714|پروکسی چندپروتکلی با مسیرهای بالادست|آزمون مقصد قبل از ارسال درخواست و رفتار هنگام شکست باید مشخص باشند.|
|46|[abhinavsingh/proxy.py](https://github.com/abhinavsingh/proxy.py/blob/develop/README.md)|3565|چارچوب پروکسی قابل توسعهٔ پایتون|هزینهٔ رشته و حافظه در اتصال هم‌زمان باید محدود بماند.|
|47|[vnt-dev/vnt](https://github.com/vnt-dev/vnt/blob/main/README.md)|3311|شبکهٔ محلی مجازی میان چند دستگاه|نوع ارتباط مستقیم و واسط در نقشه گم نشود.|
|48|[iqiyi/dpvs](https://github.com/iqiyi/dpvs/blob/master/README.md)|3253|توازن بار لایه چهار مبتنی بر DPDK|نتیجهٔ سخت‌افزار ویژه را نباید به VPS تعمیم داد.|
|49|[kube-vip/kube-vip](https://github.com/kube-vip/kube-vip/blob/main/README.md)|3032|نشانی مجازی و توازن بار کلاستر|خرابی خود کنترل‌کننده به مسیر ورودی مستقل نیاز دارد.|
|50|[webserver-llc/angie](https://github.com/webserver-llc/angie/blob/master/README.rst)|2653|وب‌سرور Angie با ریشهٔ NGINX|قبل از مهاجرت باید ماژول‌ها و سازگاری تنظیمات بررسی شوند.|
|51|[openp2p-cn/openp2p](https://github.com/openp2p-cn/openp2p/blob/master/README.md)|2058|ارتباط خصوصی P2P میان دستگاه‌ها|مسیر جایگزین و وابستگی به واسط را ثبت کنیم.|
|52|[yyyar/gobetween](https://github.com/yyyar/gobetween/blob/master/README.md)|1991|توازن بار سبک با وضعیت نگهداری مشخص|پیش از وابستگی فنی به یک پروژه، وضعیت نگهداری آن را بررسی کنیم.|
|53|[FastTunnel/FastTunnel](https://github.com/FastTunnel/FastTunnel/blob/v3/README.md)|1744|تونل معکوس و انتشار سرویس محلی|ویزارد باید نقش هر دو سمت را مشخص کند.|
|54|[bivlked/amneziawg-installer](https://github.com/bivlked/amneziawg-installer/blob/main/README.md)|1727|نصب خودکار روی Ubuntu و Debian با راهنمای روسی و انگلیسی|پیش‌بررسی نسخهٔ هسته باید پیام قابل‌فهم بدهد.|
|55|[snltty/linker](https://github.com/snltty/linker/blob/master/README.md)|1569|شبکه‌سازی و مدیریت اتصال میان دستگاه‌ها|افزودن عضو و انتخاب مسیر دو کار مجزا باشند.|
|56|[tmoonlight/NSmartProxy](https://github.com/tmoonlight/NSmartProxy/blob/master/README.md)|1392|دسترسی به سرویس داخلی با معماری کلاینت و سرور|شمارهٔ پورت و سرویس مقصد را در یک صفحه مرور کنیم.|
|57|[opengnb/opengnb](https://github.com/opengnb/opengnb/blob/master/README.md)|1210|شبکهٔ مجازی با هشدار عدم سازگاری نسخه‌ها|نسخهٔ دو سر پیش از فعال‌سازی باید تطبیق داده شود.|
|58|[djylb/nps](https://github.com/djylb/nps/blob/master/README.md)|1169|پروکسی معکوس با رابط وب و مدیریت NAT|سرور، تونل و ورودی در مدل اطلاعاتی جدا باشند.|
|59|[Dushnilin/tachyon](https://github.com/Dushnilin/tachyon/blob/main/README.md)|943|هماهنگی ترافیک و اعمال سیاست‌های انتخاب مسیر|نتیجهٔ تصمیم مسیریابی و علت تغییر باید قابل پیگیری باشد.|
|60|[hoaxisr/awg-manager](https://github.com/hoaxisr/awg-manager/blob/develop/README.md)|938|مدیریت وب تونل روی روترهای Keenetic|گزینه‌های آزمایشی باید از قابلیت‌های آماده جدا شوند.|
|61|[ZeroDream-CN/SakuraPanel](https://github.com/ZeroDream-CN/SakuraPanel/blob/master/README.md)|914|پنل وب برای سرویس تونل با مراحل نصب دستی|وابستگی پنهان را در مرحلهٔ بررسی نصب نمایش دهیم.|
|62|[dromara/neutrino-proxy](https://github.com/dromara/neutrino-proxy/blob/master/README.md)|707|سامانهٔ جاوا و Netty برای دسترسی به شبکه داخلی|ظرفیت هر اتصال باید در بودجهٔ منابع مشخص باشد.|
|63|[zxc-rv/XKeen-UI](https://github.com/zxc-rv/XKeen-UI/blob/main/README.md)|516|رابط سبک مدیریت سرویس روی روتر|ارسال فایل‌های سنگین و درخواست پس‌زمینه در تب پنهان را کم کنیم.|
|64|[mozaroc/3x-ui-pro](https://github.com/mozaroc/3x-ui-pro/blob/main/README.md)|363|نصب پنل همراه TLS و عیب‌یابی شبکه|خرابی دامنه، گواهی و پورت باید سه تشخیص متفاوت داشته باشد.|
|65|[BEDOLAGA-DEV/bedolaga-cabinet](https://github.com/BEDOLAGA-DEV/bedolaga-cabinet/blob/main/README.md)|322|حساب مشتری چندزبانه و واکنش‌گرا|درگاه مشتری باید از دسترسی مدیریت سرور جدا شود.|
|66|[yanisplugg/yptun](https://github.com/yanisplugg/yptun/blob/main/README.md)|298|کلاینت چندپروتکلی روی سیستم‌عامل‌های مختلف|نام روش انتقال باید در کنار پشتیبانی هر سکو دیده شود.|
|67|[Ground-Zerro/Phobos](https://github.com/Ground-Zerro/Phobos/blob/main/README.md)|238|مدیریت وب سرور WireGuard با راهنمای دوزبانه|راهنمای راه‌اندازی و مدیریت همتا باید کنار عملیات باشد.|
|68|[pumbaX/awg-multi-script](https://github.com/pumbaX/awg-multi-script/blob/main/README.md)|192|ابزار مدیریت از کنسول و پیام‌رسان|مدیریت از راه دور به کنترل نقش و ثبت رویداد پیش از فعال‌سازی نیاز دارد.|
