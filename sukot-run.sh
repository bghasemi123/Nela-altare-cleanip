#!/bin/bash
# Nela Server — Sukot supervisor: nginx + PasarGuard node + bootstrap (self-healing config maker).
# Started once with:  setsid nohup /usr/local/bin/sukot-run.sh </dev/null >>/var/lib/pasarguard/sukot.log 2>&1 &
# Stop with:          pkill -f "[s]ukot-run.sh"
set -uo pipefail
DATA=/var/lib/pasarguard
RUN=/run/jinx
PY=/code/.venv/bin/python
# domain priority: PUBLIC_DOMAIN env > saved domain file (written by install.sh --domain)
DOMAIN="${PUBLIC_DOMAIN:-$(cat "$DATA/domain" 2>/dev/null || true)}"
export PUBLIC_DOMAIN="$DOMAIN"

mkdir -p "$DATA/node-certs" /var/lib/pg-node "$RUN"
rm -f "$RUN"/*.pid

# ---- node secrets: generated once, kept on the volume ----
[ -s "$DATA/node_api_key" ] || "$PY" -c "import uuid;print(uuid.uuid4())" > "$DATA/node_api_key"
if [ ! -f "$DATA/node-certs/cert.pem" ] || [ ! -f "$DATA/node-certs/key.pem" ]; then
  openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 3650 \
    -keyout "$DATA/node-certs/key.pem" -out "$DATA/node-certs/cert.pem" -subj "/CN=jinx-node" \
    -addext "subjectAltName=IP:127.0.0.1,DNS:localhost" >/dev/null 2>&1
fi

# ---- config paths for this install (kept on the volume; preset from paths.preset.json) ----
cd /code && "$PY" /usr/local/bin/genpaths.py || exit 1

supervise() {   # supervise <name> <command...>
  local name="$1"; shift
  while true; do
    "$@" &
    echo $! > "$RUN/$name.pid"
    wait $!
    echo "[$(date '+%F %T')] [sukot] $name stopped (code $?), starting again in 3s"
    sleep 3
  done
}

run_nginx()  { exec nginx -g 'daemon off;' 2>&1; }
run_node()   { cd /opt/pg-node && SERVICE_PORT=62050 NODE_HOST=127.0.0.1 SERVICE_PROTOCOL=grpc \
                API_KEY="$(cat $DATA/node_api_key)" \
                SSL_CERT_FILE="$DATA/node-certs/cert.pem" SSL_KEY_FILE="$DATA/node-certs/key.pem" \
                XRAY_EXECUTABLE_PATH=/usr/local/bin/xray XRAY_ASSETS_PATH=/usr/local/share/xray \
                exec ./main 2>&1; }
run_boot()   { cd /code && JINX_DATA="$DATA" PUBLIC_DOMAIN="$DOMAIN" \
                exec "$PY" /usr/local/bin/bootstrap_server.py 2>&1; }

nginx -t 2>&1 || { echo "[sukot] nginx config test failed"; exit 1; }
supervise nginx run_nginx &
supervise node  run_node  &
supervise boot  run_boot  &
wait
