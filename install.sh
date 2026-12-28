#!/bin/bash
# ============================================================================
#  Nela Server — نصب کامل پنل پاسارگارد + سوکوت روی هر سرور، با یک دستور
#  PasarGuard Panel v5.6.0 + Sukot (8 configs, self-healing) on any server.
#
#  Usage:
#    sudo bash install.sh --domain YOUR_DOMAIN
#    sudo bash install.sh --domain YOUR_DOMAIN --restore nela-backup-....tar.gz
#    sudo bash install.sh --domain YOUR_DOMAIN --random-paths      # مسیرهای تازه به‌جای مسیرهای پیش‌فرض
#
#  What it installs (all downloaded from official Docker Hub images, no Docker needed):
#    /code                  PasarGuard Panel v5.6.0   (official image pasarguard/panel)
#    /opt/pg-node + xray    PasarGuard node + Xray   (official image pasarguard/node)
#    nginx on 127.0.0.1:8080  panel + 8 config paths behind one door
#    panel on 127.0.0.1:29923  with watchdog (no systemd needed)
#    bootstrap              creates core, node, 8 configs, groups, templates, reseller
#
#  After install: connect your domain via a Cloudflare tunnel to 127.0.0.1:8080
#  (see tunnel.sh), then open https://YOUR_DOMAIN/ and log in admin/admin.
# ============================================================================
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
DATA=/var/lib/pasarguard
DOMAIN=""
RESTORE=""
RANDOM_PATHS=0

log()  { echo -e "\033[1;36m[$(date '+%H:%M:%S')]\033[0m $*"; }
die()  { echo -e "\033[1;31m[ERROR]\033[0m $*" >&2; exit 1; }

# ---------------- parse arguments ----------------
while [ $# -gt 0 ]; do
  case "$1" in
    --domain|-d)   DOMAIN="${2:-}"; shift 2 ;;
    --restore|-r)  RESTORE="${2:-}"; shift 2 ;;
    --random-paths) RANDOM_PATHS=1; shift ;;
    -h|--help)     grep '^#' "$0" | head -20; exit 0 ;;
    *) die "unknown option: $1" ;;
  esac
done
[ -n "$DOMAIN" ] || die "usage: sudo bash install.sh --domain YOUR_DOMAIN [--restore backup.tar.gz]"
echo "$DOMAIN" | grep -qiE '^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$' \
  || die "--domain must be a plain domain like panel.example.com (no https://, no trailing /)"

log "================ Nela Server — $DOMAIN ================"

# ---------------- 1. preflight ----------------
log "1/9 preflight checks..."
[ "$(id -u)" = "0" ] || die "run as root (sudo)"
for tool in curl tar openssl; do
  command -v "$tool" >/dev/null || die "missing tool: $tool (install it and re-run)"
done
if ! command -v nginx >/dev/null; then
  log "    installing nginx..."
  apt-get update -qq && apt-get install -y -qq nginx >/dev/null 2>&1 || die "could not install nginx"
fi
command -v nginx >/dev/null || die "nginx not available"

# ---------------- 2. optional restore (zero-re-work migration) ----------------
if [ -n "$RESTORE" ]; then
  [ -f "$RESTORE" ] || die "backup file not found: $RESTORE"
  log "2/9 restoring backup $RESTORE (users, configs, paths, templates come with it)..."
  mkdir -p "$DATA"
  tar xzf "$RESTORE" -C "$DATA"
  [ -f "$DATA/db.sqlite3" ] || die "backup has no db.sqlite3 — not a Nela backup?"
  [ -f "$DATA/domain" ] && [ -z "$(cat "$DATA/domain" 2>/dev/null)" ] && echo "$DOMAIN" > "$DATA/domain"
fi

# ---------------- 3. panel (official image, no Docker) ----------------
if [ -x /code/.venv/bin/python ]; then
  log "3/9 panel already present, skipping download"
else
  log "3/9 downloading PasarGuard Panel v5.6.0 from Docker Hub (no Docker needed)..."
  bash "$SRC/deploy_panel.sh"
fi

# ---------------- 4. node + xray (official image, no Docker) ----------------
if [ -x /opt/pg-node/main ] && [ -x /usr/local/bin/xray ]; then
  log "4/9 node + xray already present, skipping download"
else
  log "4/9 downloading PasarGuard node + Xray core from Docker Hub..."
  bash "$SRC/deploy_node.sh"
fi

# ---------------- 5. panel env + runner ----------------
log "5/9 writing panel configuration..."
cat > /code/.env <<'EOF'
UVICORN_HOST = "0.0.0.0"
UVICORN_PORT = 29923
SQLALCHEMY_DATABASE_URL = "sqlite+aiosqlite:////var/lib/pasarguard/db.sqlite3"
CUSTOM_TEMPLATES_DIRECTORY = "/var/lib/pasarguard/templates/"
UVICORN_PROXY_HEADERS = "True"
UVICORN_FORWARDED_ALLOW_IPS = "127.0.0.1"
EOF
install -m 755 "$SRC/panel-run.sh"   /usr/local/bin/panel-run.sh
install -m 755 "$SRC/sukot-run.sh"   /usr/local/bin/sukot-run.sh
install -m 755 "$SRC/genpaths.py"    /usr/local/bin/genpaths.py
install -m 755 "$SRC/bootstrap_server.py" /usr/local/bin/bootstrap_server.py
install -m 755 "$SRC/cleanip.py"       /usr/local/bin/cleanip.py
mkdir -p "$DATA/templates/subscription" /etc/nginx/jinx /run/jinx

# ---------------- 6. config paths (deterministic by default) ----------------
log "6/9 config paths..."
if [ ! -f "$DATA/paths.json" ]; then
  if [ "$RANDOM_PATHS" = "1" ]; then
    log "    generating fresh random paths"
  else
    log "    using the standard preset paths (same config URLs as the Nela panel)"
    install -m 644 "$SRC/paths.preset.json" "$DATA/paths.json"
  fi
fi
echo "$DOMAIN" > "$DATA/domain"

# ---------------- 7. nginx ----------------
log "7/9 nginx..."
install -m 644 "$SRC/nginx.conf.template" /etc/nginx/nginx.conf
install -m 644 "$SRC/ws.inc"        /etc/nginx/ws.inc
install -m 644 "$SRC/jinx-wait.html" /etc/nginx/jinx/jinx-wait.html
( cd /code && .venv/bin/python /usr/local/bin/genpaths.py ) || die "genpaths failed"
nginx -t 2>&1 || die "nginx config test failed"
# stop the distro's default nginx service (if any) so only ours runs
systemctl stop nginx >/dev/null 2>&1 || true
systemctl disable nginx >/dev/null 2>&1 || true
pkill -x nginx 2>/dev/null || true
sleep 1

# ---------------- 8. subscription page (Sukot Orbit) ----------------
log "8/9 subscription page (Sukot Orbit)..."
if [ ! -f "$DATA/templates/subscription/index.html" ]; then
  install -m 644 "$SRC/templates/subscription/index.html" "$DATA/templates/subscription/index.html"
fi

# ---------------- 9. start everything ----------------
log "9/9 starting services..."
pkill -f "[p]anel-run.sh" 2>/dev/null || true
pkill -f "[s]ukot-run.sh" 2>/dev/null || true
sleep 1
setsid nohup /usr/local/bin/panel-run.sh </dev/null >>"$DATA/panel.log" 2>&1 &
log "    panel starting (migrations first)..."
for i in $(seq 1 90); do
  code=$(curl -s -o /dev/null -w '%{http_code}' -m 3 http://127.0.0.1:29923/api/system || true)
  [ -n "$code" ] && [ "$code" != "000" ] && break
  sleep 2
done
code=$(curl -s -o /dev/null -w '%{http_code}' -m 3 http://127.0.0.1:29923/api/system || true)
[ -n "$code" ] && [ "$code" != "000" ] || die "panel did not come up — check tail -50 $DATA/panel.log"

setsid nohup /usr/local/bin/sukot-run.sh </dev/null >>"$DATA/sukot.log" 2>&1 &
for i in $(seq 1 45); do
  curl -sf -o /dev/null -m 3 http://127.0.0.1:8080/healthz && break
  sleep 2
done
curl -sf -m 3 http://127.0.0.1:8080/healthz >/dev/null || die "nginx/healthz did not come up — check tail -50 $DATA/sukot.log"

echo
log "================ DONE ============================"
echo
if [ -n "$RESTORE" ]; then
  echo "  Restored from backup — your previous users, configs and login are back."
else
  echo "  First login:  admin / admin   — CHANGE IT after login!"
fi
echo
echo "  Panel (local):        http://127.0.0.1:8080  (nginx: panel + 8 configs)"
echo "  Public domain:       https://$DOMAIN   (after the tunnel is connected)"
echo "  Demo reseller:        reseller / reseller"
echo
echo "  Next step: connect the domain with a Cloudflare tunnel:"
echo "    bash tunnel.sh run --token 'YOUR_TUNNEL_TOKEN'"
echo "  and in the Cloudflare dashboard set the tunnel's Public Hostname service to:"
echo "    HTTP://127.0.0.1:8080"
echo
echo "  The 8 configs appear by themselves within ~1 minute after the domain answers."
echo "  Logs: tail -f $DATA/panel.log $DATA/sukot.log"
echo
