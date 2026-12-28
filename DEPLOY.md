# DEPLOY — مسیر سریع استقرار (برای ادمین / دستیار)

هدف: پنل پاسارگارد + سوکوت روی هر سرور جدید در **کمتر از ۱۰ دقیقه**، بدون هیچ کار تکراری.

## چک‌لیست ورودی (قبل از شروع بپرس / بردار)

| نیاز | نمونه |
|---|---|
| SSH سرور | `ssh root@HOST -p PORT` (رمز یا کلید) |
| دامنه متصل به اکانت کلودفلر | `panel.example.com` |
| توکن تانل کلودفلر (اختیاری، از Zero Trust → Tunnels → Configure) | `eyJ...` |
| بکاپ قبلی (اختیاری، برای مهاجرت) | `nela-backup-*.tar.gz` |

## استقرار — ۴ فرمان

```bash
# 1) ریپو را روی سرور بگذار (آدرس ریپوی خودت را بگذار)
git clone https://github.com/bghasemi123/REPO.git nela && cd nela
#   (یا زیپ را آپلود و: unzip nela-server.zip && cd nela-server)

# 2) نصب کامل: پنل + نود + Xray + nginx + سوکوت + ۸ کانفیگ
sudo bash install.sh --domain panel.example.com
#   مهاجرت از سرور قبلی؟ اضافه کن:  --restore nela-backup-*.tar.gz

# 3) تانل (روی همین سرور)
bash tunnel.sh run --token 'TUNNEL_TOKEN'
#   سپس در داشبورد کلودفلر → Tunnels → Public Hostname:
#   hostname = دامنه, Service = HTTP://127.0.0.1:8080

# 4) تأیید
bash healthcheck.sh
curl -s https://panel.example.com/healthz      # باید ok بدهد
```

## جریان بعد از نصب

- اولین ورود: `admin` / `admin` → فوراً از منوی پنل رمز را عوض کن (Owner access با `pasarguard-cli generate-temp-key` هم می‌شود).
- نماینده نمونه: `reseller` / `reseller`
- ۸ کانفیگ ظرف ~۱ دقیقه بعد از پاسخ‌دادن دامنه خودکار ساخته می‌شوند (bootstrap هر ۱۵ ثانیه چک می‌کند).
- صفحه اشتراک هر کاربر از پنل: Users → کاربر → Subscription Link. مرورگر = صفحه Orbit، اپ = base64 با ۸ کانفیگ.

## نکات فنی (what's inside)

- پنل: `pasarguard/panel:v5.6.0-amd64` از Docker Hub با Registry API (بدون docker) → `/code`، پورت 29923، دیتابیس `/var/lib/pasarguard/db.sqlite3`
- نود: `pasarguard/node:latest` → `/opt/pg-node/main` (gRPC 127.0.0.1:62050) + Xray → `/usr/local/bin/xray`
- nginx: `127.0.0.1:8080` — در واحد: پنل (`/`) + مسیرهای کانفیگ (`inbounds.inc`) + `/healthz`
- مسیرهای کانفیگ: `paths.preset.json` (پیش‌فرض مشترک؛ با `--random-paths` تصادفی)
- bootstrap: ساخت/نگهداری هسته Sukot-Core، نود، گروه‌های Royal/Prime، ۸ کانفیگ، ۱۳ قالب، نقش نماینده، تنظیمات اشتراک
- سرویس‌ها بدون systemd: `panel-run.sh` و `sukot-run.sh` با setsid/nohup (بعد از ری‌استارت کل سرور، هر دو را دوباره اجرا کن)

## آیپی تمیز (Clean IP)
- لینک کاربر: `https://دامنه/sub/<token>/jx-ip` (همان ساب + `jx-ip`)
- مدیریت لیست مالک: صفحه‌ی اشتراک هر کاربر یا `POST /jinx/ip/{get,test,job,save,remove,retest,clear}` با لاگین مالک
- لیست خالی؟ گروه Phantom و کانفیگ‌ها مخفی می‌مانند؛ بعد از ذخیره‌ی اولین لیست خودکار ساخته می‌شوند (bootstrap واچ‌دار است)
- فایل‌ها: `/usr/local/bin/cleanip.py` + سرویس داخل bootstrap روی 127.0.0.1:8100 + دو location در nginx

## مدیریت روزمره

```bash
bash healthcheck.sh                                        # وضعیت همه‌چیز
tail -50 /var/lib/pasarguard/panel.log                     # لاگ پنل
tail -50 /var/lib/pasarguard/sukot.log                     # لاگ nginx/node/bootstrap
bash backup.sh                                             # بکاپ کامل → /root/nela-backup-*.tar.gz
pkill -f "[s]ukot-run.sh"; pkill -f "[p]anel-run.sh"       # توقف کامل
# اجرا: setsid nohup /usr/local/bin/panel-run.sh </dev/null >>/var/lib/pasarguard/panel.log 2>&1 &
#       setsid nohup /usr/local/bin/sukot-run.sh </dev/null >>/var/lib/pasarguard/sukot.log 2>&1 &
```

## رفع اشکال سریع

| علامت | علت رایج | کار |
|---|---|---|
| `install.sh` می‌میرد روی دانلود | اینترنت سرور به Docker Hub | دوباره اجرا کن (از همان‌جا ادامه می‌دهد، چون قبلی‌ها skip می‌شوند) |
| پنل بالا نیامد | migration خطا | `tail -50 /var/lib/pasarguard/panel.log` |
| دامنه Error 1000 | رکورد A به IP کلودفلر | در DNS فقط CNAME → `<tunnel-id>.cfargotunnel.com` بماند (Proxied) |
| دامنه 502/صفحه صبر | پنل در حال ری‌استارت | چند ثانیه صبر کن؛ اگر ماند → healthcheck |
| کانفیگ وصل نمی‌شود | Service تانل اشتباه | Public Hostname باید `HTTP://127.0.0.1:8080` باشد |
| 403 برای اسکریپت‌های پایتون | Bot Fight Mode کلودفلر | طبیعی است؛ اپ‌های واقعی و مرورگر رد می‌شوند |
