<div align="center">

<img src="assets/logo.svg" width="96" alt="Nela">

<br>

<img src="assets/sukot-typing.svg" width="100%" alt="نِلا سرور">

<p>
<a href="https://t.me/SUKOT1344"><img src="https://img.shields.io/badge/Telegram-@SUKOT1344-2AABEE?style=for-the-badge&logo=telegram&logoColor=white&labelColor=070b16" alt="Telegram"></a>
<a href="https://github.com/PasarGuard/panel"><img src="https://img.shields.io/badge/Based_on-PasarGuard-67e8f9?style=for-the-badge&labelColor=070b16" alt="PasarGuard"></a>
<img src="https://img.shields.io/badge/Install-One_command-a78bfa?style=for-the-badge&labelColor=070b16" alt="One command">
<img src="https://img.shields.io/badge/Core-Xray-67e8f9?style=for-the-badge&labelColor=070b16" alt="Xray">
<img src="https://img.shields.io/badge/Version-1.0-a78bfa?style=for-the-badge&labelColor=070b16" alt="Version">
</p>

</div>

<div dir="rtl">

<br>

<div align="center">

### پنل پاسارگارد + سوکوت، روی هر سرور، با یک دستور

**نِلا سرور** همون تجربه‌ی آماده بودن سوکوت رو میاره روی هر سروری که بشه بهش SSH زد<br>
یک دستور نصب میزنی؛ پنل، هسته، نود، ۸ کانفیگ، گروه‌ها، قالب‌ها و نماینده همه خودشون ساخته میشن<br>
و دفعه‌ی بعد که سرور عوض کنی، با **یک بکاپ** همه‌چیز — کاربرها، کانفیگ‌ها و حتی لینک اشتراک‌ها — عیناً برمی‌گرده.

<br>

[**شروع نصب**](#install) &nbsp;·&nbsp; [**کانفیگ‌ها**](#configs) &nbsp;·&nbsp; [**مهاجرت بدون دوباره‌کاری**](#migrate) &nbsp;·&nbsp; [**سؤال‌ها**](#faq) &nbsp;·&nbsp; [**کانال تلگرام**](https://t.me/SUKOT1344)

</div>

<br>

<img src="assets/sukot-line.svg" width="100%" alt="">

<a name="why"></a>

## چرا نِلا سرور؟

> نصب معمولی پاسارگارد یعنی: نصب دستی پنل، نصب دستی نود، ساخت دستی هسته و اینباند‌ها، تنظیم nginx و تانل و بعد یک‌یک‌یک ساختن کانفیگ‌ها. نِلا سرور همه‌ی این رو **یک دستور** می‌کنه و دفعه‌ی بعد هم هیچی از اول ساخته نمی‌شه.

<table>
<tr>
<td width="50%" valign="top">

#### بدون دوباره‌کاری
همه‌ی مراحلِ تست‌شده‌ی همین پنل، داخل یک نصاب جمع شده. سرور جدید + یک دستور = پنل آماده.

</td>
<td width="50%" valign="top">

#### مهاجرت با یک فایل
`backup.sh` یک فایل می‌سازه که روی سرور بعدی **همه‌چیز** رو برمی‌گردونه — حتی UUID کاربرها، پس لینک هیچ‌کس نمی‌شکنه.

</td>
</tr>
<tr>
<td width="50%" valign="top">

#### بدون داکر، بدون دردسر
پنل و نود مستقیم از ایمیج‌های رسمی Docker Hub بیرون کشیده می‌شن — روی سرور‌هایی که داکر ندارن یا نمی‌تونن داشته باشن هم کار می‌کنه.

</td>
<td width="50%" valign="top">

#### خوددرمان
سوپروایزر نگهبان سرویس‌هاست و bootstrap هر ۱۵ ثانیه همه‌چیز رو چک و درست می‌کنه. نود افتاد، خودش وصل می‌شه؛ کاربر بی‌گروه ماند، خودش وصلش می‌کنه.

</td>
</tr>
<tr>
<td width="50%" valign="top">

#### بدون systemd
همه‌چیز با نگهدارنده‌های سبک خودش اجرا می‌شه — روی VPS عادی و روی کانتینر‌های بدون systemd یکسان کار می‌کنه.

</td>
<td width="50%" valign="top">

#### ساختار سوکوت، عیناً
همون ۸ کانفیگ، همون گروه‌ها، همون قالب‌ها، همون صفحه‌ی اشتراک Orbit و همون نقش نماینده — چون همون کده‌ی تست‌شده‌ی سوکوته.

</td>
</tr>
</table>

<br>

### نِلا در برابر نصب دستی

| | نصب دستی | **نِلا سرور** |
| :-- | :--: | :--: |
| نصب پنل + هسته + نود + nginx | جدا جدا، دستی | **یک دستور** |
| ساخت کانفیگ و گروه و قالب | دستی | **خودکار** |
| جریان مالک و نماینده | دستی | **خودکار** |
| تعمیر خودکار بخش خراب | ندارد | **سوپروایزر + bootstrap** |
| انتقال به سرور جدید | از صفر | **یک بکاپ، یک ری‌استور** |
| وابستگی به داکر | لازم | **لازم نیست** |
| زمان نصب | ۳۰ دقیقه تا چند ساعت | **حدود ۵ دقیقه** |

<img src="assets/sukot-line.svg" width="100%" alt="">

<a name="flow"></a>

## مسیر یک اتصال

<img src="assets/sukot-flow.svg" width="100%" alt="مسیر اتصال">

اتصال کاربر از TLS کلودفلر روی پورت 443 وارد می‌شه، به nginx روی همون سرور می‌رسه، nginx مسیر کانفیگ رو تشخیص می‌ده و بدون بافر و بدون مکث می‌بردش به هسته‌ی Xray — و هسته با کمترین تأخیر بیرونش می‌فرسته. پنل، اشتراک‌ها و API از همون در و با همون دامنه سرویس می‌شن.

<img src="assets/sukot-line.svg" width="100%" alt="">

<a name="features"></a>

## ویژگی‌ها

<details open>
<summary><b>مناسب همه‌ی شهرها و اپراتورها</b></summary>

<br>

- **کانفیگ‌های Shield:** همون کانفیگ‌ها با تکه‌تکه شدن دست‌دادن TLS، برای اپراتورهایی که دامنه رو کند یا بسته می‌کنن.
- **پینگ سریع:** تست پینگ اپ‌ها همون روی سرور جواب می‌گیره و عدد واقعی فاصله‌ی گوشی تا سرور نشون داده می‌شه.
- **بدون QUIC:** یوتیوب، اینستاگرام و مرورگرها مستقیم روی TCP میرن که داخل تونل خیلی سریع‌تره.
- **اتصال زنده روی موبایل:** سرور هر ۳۰ ثانیه به اتصال سر می‌زنه تا اپراتور وسط کار قطعش نکنه.
- **صبور روی اینترنت ضعیف:** زمان دست‌دادن بیشتر، تا کانفیگ روی شبکه‌ی ضعیف زود قطع نشه.
- **DNS سبک:** بدون درخواست اضافه برای هر اتصال، سایت‌ها زودتر باز می‌شن.

</details>

<details>
<summary><b>راه‌اندازی خودکار</b></summary>

<br>

- ساخت خودکار **هسته‌ی Sukot-Core** و **نود داخلی** روی همون سرور
- **۵ کانفیگ اصلی** و **۳ کانفیگ Shield** روی دامنه‌ی شما، پورت 443 و TLS
- **گروه Sukot Royal / Sukot Prime** و قالب‌های آماده‌ی کاربر از ۱۰ گیگ تا نامحدود
- تنظیم خودکار **لینک اشتراک** (`https://دامنه`) و عنوان پروفایل
- نقش **نماینده** با دسترسی محدود به کاربرهای خودش، به‌همراه یک نماینده‌ی نمونه
- کاربرهای بدون گروه خودکار به گروه کانفیگ‌ها وصل می‌شن
- **مالک اولیه admin/admin** که بعد از اولین ورود خودت عوضش می‌کنی

</details>

<details>
<summary><b>قدرت و پایداری</b></summary>

<br>

- دیتابیس در حالت **WAL**: خوندن و نوشتن هم‌زمان، بدون قفل شدن موقع شلوغی
- nginx آماده‌ی **هزاران اتصال هم‌زمان**
- **نگهدارنده‌ی هر بخش جدا:** افتادن یک سرویس یعنی ری‌استارت همون سرویس، نه قطع شدن همه‌چیز
- bootstrap **هر ۱۵ ثانیه**: نود قطع شد خودش ری‌کانکت می‌شه، کانفیگ‌ها با تنظیمات هماهنگ می‌مونن
- صفحه‌ی جایگزین 502 موقع (ری)استارت پنل، تا اپ اشتراک اشتباه نکنه
- `healthcheck.sh` با یک نگاه می‌گه همه‌چیز زنده‌ست یا نه

</details>

<details>
<summary><b>صفحه‌ی اشتراک کاربر</b></summary>

<br>

- طراحی **Sukot Orbit**: کره‌ی نقطه‌ای سه‌بعدی و اتصال با یک لمس
- **تشخیص خودکار** گوشی و کامپیوتر، با چیدمان جدا برای هر کدوم
- حجم باقی‌مانده و شمارش معکوس زنده‌ی انقضا
- **اتصال با یک لمس** به اپ‌ها و لینک دانلود برای اندروید، آیفون و کامپیوتر
- لیست سرورها با QR و کپی

</details>

<img src="assets/sukot-line.svg" width="100%" alt="">

<a name="configs"></a>

## کانفیگ‌ها

| نام | پروتکل | انتقال | اثرانگشت | گروه |
| :-- | :-- | :-- | :-- | :-- |
| **Pro** | VLESS | WebSocket | Chrome | Sukot Royal |
| **Flash** | VLESS | WebSocket | Firefox | Sukot Prime |
| **Fire** | Trojan | WebSocket | Safari | Sukot Prime |
| **Diamond** | VMess | WebSocket | Edge | Sukot Prime |
| **Night** | VLESS | HTTPUpgrade | iOS | Sukot Prime |
| **Pro Shield** | VLESS | WebSocket + فرگمنت | Chrome | Sukot Royal |
| **Shield** | VLESS | WebSocket + فرگمنت | Chrome | Sukot Prime |
| **Shield Night** | VLESS | HTTPUpgrade + فرگمنت | Chrome | Sukot Prime |

> همه روی پورت 443 با TLS، مسیر اختصاصی برای هر نصب و early data (`?ed=2560`) برای یک رفت‌وبرگشت کمتر. مسیرهای پیش‌فرض همه‌ی نصب‌های نِلا یکی‌ست، پس با ری‌استور بکاپ لینک‌ها عیناً کار می‌کنن.

**اپ‌های سازگار:** v2rayNG · v2rayN · Hiddify · V2Box · Streisand · NekoBox · Happ · Clash Meta · sing-box

<img src="assets/sukot-line.svg" width="100%" alt="">

<a name="cleanip"></a>

## آیپی تمیز (Clean IP)

اگه کاربرا «وصل می‌شن ولی صفحه‌ای باز نمی‌شه»، معمولاً آیپی لبه‌ی کلودفلرِ دامنه تورل یا محدود شده. ماژول آیپی تمیز سوکوت (همان `cleanip.py` ریپوی اصلی) اینجا هم هست:

- **لینک ساب آیپی تمیز:** همان لینک اشتراک + `jx-ip` در انتها → `https://دامنه/sub/<token>/jx-ip` — هر کانفیگ روی بهترین آیپی‌ها (با پرچم کشور در نام) + کانفیگ‌های اصلی. لینک اصلی هیچ‌وقت دست نمی‌خوره.
- **صفحه‌ی اشتراک:** بخش «آیپی تمیز» توی صفحه‌ی هر کاربر بازه — کلید روشن/خاموش، تست و ذخیره‌ی لیست شخصی (خروجی CloudflareSpeedTest یا هر اسکنر).
- **لیست مالک برای همه:** با لاگین مالک، فایل آیپی بدید؛ سرور هر آیپی را واقعاً تست می‌کند (TLS با SNI دامنه + healthz + هندشیک WebSocket روی مسیر کانفیگ) و فقط سالم‌ها ذخیره می‌شوند. هر ۲ ساعت کل لیست و هر ۱۰ دقیقه آیپی‌های در استفاده دوباره چک می‌شوند؛ آیپیِ مرده دو بار = حذف و جایگزین خودکار.
- **گروه ◈ Sukot Phantom:** به‌محض ذخیره‌ی لیست، خودش ساخته می‌شود — ۵ کانفیگ دوقلو روی آیپی‌های برتر + ۳ قالب کاربر (50GB/100GB/نامحدود).

```bash
# تست و ذخیره از ترمینال (با توکن لاگین مالک):
curl -s -H "Authorization: Bearer $TOKEN" -d '{"text":"104.17.1.1\n104.17.1.2"}' \
  -H "Content-Type: application/json" -X POST https://دامنه/jinx/ip/test
# سپس job → save (مثل صفحه‌ی اشتراک)
```

<img src="assets/sukot-line.svg" width="100%" alt="">

<a name="guard"></a>

## نگهبان‌ها

<img src="assets/sukot-guard.svg" width="100%" alt="نگهبان‌ها">

| نگهبان | کاری که می‌کنه |
| :-- | :-- |
| **سوپروایزر** | nginx و نود و bootstrap رو زنده نگه می‌داره؛ هر کدوم بیفته، فقط همون ری‌استارت می‌شه |
| **Watchdog پنل** | پنل رو زیر نظر داره و اگه جواب نده، دوباره بالا می‌آوردش |
| **Bootstrap** | هر ۱۵ ثانیه: ری‌کانکت نود، هماهنگ‌کردن کانفیگ‌ها، وصل‌کردن کاربرهای بی‌گروه |
| **درِ واحد** | nginx هم برای پنل جواب می‌ده هم برای ۸ مسیر کانفیگ — یک دامنه، همه‌چیز |

> وضعیت همه رو با `bash healthcheck.sh` ببین.

<img src="assets/sukot-line.svg" width="100%" alt="">

<a name="install"></a>

## نصب، در کمتر از ۱۰ دقیقه

<table>
<tr><td width="70" align="center"><h3>۱</h3></td><td>یه سرور اوبونتو/دبیان با دسترسی root بگیر (VPS یا کانتینر — داکر لازم نیست). دامنه‌ات رو هم به اکانت کلودفلر بیار.</td></tr>
<tr><td align="center"><h3>۲</h3></td><td>این ریپو رو روی سرور بذار (آدرس ریپوی خودت رو بگذار):<br><code>git clone https://github.com/bghasemi123/REPO.git nela && cd nela</code><br>یا فایل زیپ رو باز کن: <code>unzip nela-server.zip && cd nela-server</code></td></tr>
<tr><td align="center"><h3>۳</h3></td><td>نصب کامل با یک دستور (دامنه‌ی خودت رو بذار):<br><code>sudo bash install.sh --domain panel.example.com</code></td></tr>
<tr><td align="center"><h3>۴</h3></td><td>تانل کلودفلر رو وصل کن (اگه تانل داری فقط توکنش رو بده):<br><code>bash tunnel.sh run --token 'TUNNEL_TOKEN'</code><br>و در داشبورد کلودفلر → تانل → Public Hostname: <b>hostname = دامنه‌ات، Service = <code>HTTP://127.0.0.1:8080</code></b></td></tr>
<tr><td align="center"><h3>۵</h3></td><td>دامنه رو باز کن: <code>https://panel.example.com</code> — با <b>admin / admin</b> وارد شو و بلافاصله رمز رو عوض کن. ۸ کانفیگ ظرف یک دقیقه خودشون ساخته می‌شن.</td></tr>
</table>

### بعد از نصب

| | |
| :-- | :-- |
| **پنل مدیریت** | `https://YOUR_DOMAIN/` |
| **ورود اول** | نام کاربری `admin` و رمز `admin` |
| **نماینده‌ی نمونه** | نام کاربری `reseller` و رمز `reseller` |
| **وضعیت سرور** | `bash healthcheck.sh` |

> **مهم:** بعد از اولین ورود، از منوی پنل گزینه‌ی **تغییر رمز** رو بزن و رمز قوی بذار.

<img src="assets/sukot-line.svg" width="100%" alt="">

<a name="migrate"></a>

## مهاجرت به سرور جدید، بدون دوباره‌کاری

همه‌ی هویت پنل — کاربرها با همون UUID‌ها و توکن‌های اشتراک، مسیر کانفیگ‌ها، گواهی‌ها و قالب‌ها — در یک فایل بکاپ زندگی می‌کنه:

```bash
# روی سرور فعلی:
bash backup.sh          # → /root/nela-backup-....tar.gz

# روی سرور جدید (همون دامنه، بدون تغییر لینک‌ها):
sudo bash install.sh --domain YOUR_DOMAIN --restore nela-backup-....tar.gz
```

بعد از ری‌استور، تانل رو به سرور جدید وصل کن (همون Public Hostname سابق) — کاربرها حتی نمی‌فهمن سرور عوض شده.

<br>

<details>
<summary><b>متغیرها و گزینه‌های install.sh</b></summary>

<br>

| گزینه / متغیر | پیش‌فرض | توضیح |
| :-- | :-- | :-- |
| `--domain` (الزامی) | — | دامنه‌ای که تانل بهش وصل می‌شه |
| `--restore FILE` | — | برگردوندن بکاپ (نصب روی دیتای قبلی) |
| `--random-paths` | خاموش | مسیرهای تصادفی به‌جای مسیرهای پیش‌فرض مشترک |
| `CONFIG_TITLE` | `سوکوت \| 𝐒𝐮𝐩𝐞𝐫 𝐒𝐮𝐤𝐨𝐭` | متنی که کنار اسم کانفیگ‌ها میاد |
| `DEMO_RESELLER` | `on` | برای نساختن نماینده‌ی نمونه بذار `off` |

</details>

<details>
<summary><b>فایل‌های پروژه</b></summary>

<br>

| فایل | کار |
| :-- | :-- |
| `install.sh` | نصب کامل با یک دستور (پنل + نود + Xray + nginx + سوکوت) |
| `deploy_panel.sh` | دانلود پنل پاسارگارد از Docker Hub، بدون داکر |
| `deploy_node.sh` | دانلود نود پاسارگارد و Xray از Docker Hub، بدون داکر |
| `panel-run.sh` | نگهدارنده‌ی پنل: مایگریشن + ری‌استارت خودکار |
| `sukot-run.sh` | سوپروایزر: nginx + نود + bootstrap |
| `bootstrap_server.py` | راه‌اندازی خودکار و خودترمیمی (کانفیگ‌ها، گروه‌ها، قالب‌ها) |
| `cleanip.py` | ماژول آیپی تمیز: تست واقعی آیپی‌ها + ساب‌لینک `jx-ip` |
| `genpaths.py` · `paths.preset.json` | مسیرهای کانفیگ‌ها (پیش‌فرض مشترک بین نصب‌ها) |
| `nginx.conf.template` · `ws.inc` | تنظیمات nginx و اتصال‌های WebSocket |
| `templates/subscription/index.html` | صفحه‌ی اشتراک کاربرها (Sukot Orbit) |
| `tunnel.sh` | وصل‌کردن تانل کلودفلر با یک دستور |
| `backup.sh` | بکاپ کامل: کاربرها، کانفیگ‌ها، گواهی‌ها، قالب‌ها |
| `healthcheck.sh` | بررسی سلامت همه‌ی بخش‌ها |
| `jinx-wait.html` | جایگزین خطای 502 موقع ری‌استارت پنل |
| `assets/*.svg` | تصاویر همین صفحه |

</details>

<img src="assets/sukot-line.svg" width="100%" alt="">

<a name="faq"></a>

## سؤال‌های رایج

<details>
<summary><b>یک چیزی کار نمی‌کنه، از کجا بفهمم؟</b></summary>
<br>
<code>bash healthcheck.sh</code> رو بزن. می‌بینی کدوم بخش پایینه؛ سوپروایزر و bootstrap خودشون درستش می‌کنن. لاگ کامل: <code>tail -50 /var/lib/pasarguard/sukot.log</code>
</details>

<details>
<summary><b>کانفیگ‌ها ساخته نشدن؟</b></summary>
<br>
مطمئن شو دامنه از تانل به <code>127.0.0.1:8080</code> وصل شده و یک بار دامنه رو باز کنی. کانفیگ‌ها ظرف یک دقیقه خودشون می‌آن.
</details>

<details>
<summary><b>روی یک اپراتور کانفیگ جواب نمی‌ده؟</b></summary>
<br>
کانفیگ‌های <b>Shield</b> رو امتحان کن — برای همین ساخته شدن.
</details>

<details>
<summary><b>رمز رو یادم رفته؟</b></summary>
<br>
روی سرور بزن: <code>pasarguard-cli generate-temp-key</code> — با کلید ۵ دقیقه‌ای، از صفحه‌ی ورود گزینه‌ی <b>Owner access</b> پسورد جدید بذار.
</details>

<details>
<summary><b>با ری‌استارت سرور همه‌چیز می‌پره؟</b></summary>
<br>
نه. دیتابیس و مسیرها روی <code>/var/lib/pasarguard</code> هستن. فقط بعد از ری‌استارت کل سرور، دو فرمان بالا آوردن:<br>
<code>setsid nohup /usr/local/bin/panel-run.sh &lt;/dev/null &gt;&gt;/var/lib/pasarguard/panel.log 2&gt;&amp;1 &amp;</code><br>
<code>setsid nohup /usr/local/bin/sukot-run.sh &lt;/dev/null &gt;&gt;/var/lib/pasarguard/sukot.log 2&gt;&amp;1 &amp;</code>
</details>

<details>
<summary><b>داکر لازمه؟</b></summary>
<br>
نه. پنل و نود از Docker Hub دانلود می‌شن ولی مستقیم و بدون داکر اجرا می‌شن — روی سرور‌هایی که داکر ندارن هم کار می‌کنه.
</details>

<br>

<a name="channel"></a>

<a href="https://t.me/SUKOT1344"><img src="assets/sukot-channel.svg" width="100%" alt="کانال تلگرام"></a>

<div align="center">

آپدیت‌ها، سرورهای جدید و آموزش‌ها، همیشه اول توی کانال

<a href="https://t.me/SUKOT1344"><img src="https://img.shields.io/badge/عضویت_در_کانال-SUKOT1344-2AABEE?style=for-the-badge&logo=telegram&logoColor=white&labelColor=070b16" alt="عضویت در کانال"></a>

<br><br>

اگه نِلا سرور به کارت اومد، با یک **Star** حمایتش کن.

<br>

بر پایه‌ی پروژه‌ی متن‌باز [PasarGuard](https://github.com/PasarGuard/panel) و الگوی [Sukot](https://t.me/SUKOT1344). از تیم پاسارگارد ممنونیم.

<br>

<img src="assets/logo.svg" width="56" alt="Nela">

<sub>نِلا سرور &nbsp;·&nbsp; پنل آماده روی هر سرور &nbsp;·&nbsp; برای اینترنت آزاد</sub>

</div>

</div>
