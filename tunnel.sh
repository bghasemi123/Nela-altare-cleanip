#!/bin/bash
# Nela Server — Cloudflare tunnel helper (connector runs on THIS server).
#
#   bash tunnel.sh run --token 'eyJ...'      install (if needed) + run the connector
#   bash tunnel.sh stop                      stop the connector
#   bash tunnel.sh log                       last 30 lines of the connector log
#
# In the Cloudflare dashboard (one.dash.cloudflare.com -> Zero Trust -> Networks ->
# Tunnels -> your tunnel -> Public Hostname) set:
#     hostname: YOUR_DOMAIN          service:  HTTP://127.0.0.1:8080
# The connector must run on the same server as the panel (127.0.0.1 is local).
set -euo pipefail
LOG=/var/lib/pasarguard/cf-tunnel.log
TOKEN=""
CMD="${1:-help}"

case "$CMD" in
  run)
    shift
    for a in "$@"; do case "$a" in --token) ;; *) TOKEN="$a";; esac; done
    [ -n "$TOKEN" ] || { echo "usage: bash tunnel.sh run --token 'YOUR_TUNNEL_TOKEN'"; exit 1; }
    if ! command -v cloudflared >/dev/null 2>&1; then
      echo "[tunnel] installing cloudflared..."
      if command -v dpkg >/dev/null 2>&1; then
        curl -fsSL -o /tmp/cf.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb \
          && dpkg -i /tmp/cf.deb && rm -f /tmp/cf.deb
      else
        curl -fsSL -o /usr/local/bin/cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 \
          && chmod +x /usr/local/bin/cloudflared
      fi
      command -v cloudflared >/dev/null 2>&1 || { echo "[tunnel] install failed — download it manually"; exit 1; }
    fi
    echo "[tunnel] starting connector... (expect 4 'Registered tunnel connection' lines)"
    setsid nohup cloudflared tunnel run --no-autoupdate --token "$TOKEN" </dev/null >>"$LOG" 2>&1 &
    sleep 6
    tail -5 "$LOG" || true
    echo "[tunnel] running (log: $LOG)"
    ;;
  stop)
    pkill -f "[t]unnel run" 2>/dev/null || true
    echo "[tunnel] stopped"
    ;;
  log)  tail -30 "$LOG" 2>/dev/null || echo "no log yet" ;;
  *)
    grep '^#' "$0" | head -12
    ;;
esac
