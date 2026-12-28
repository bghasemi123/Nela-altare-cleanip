#!/bin/bash
# altare — PasarGuard panel deployment on a Docker-less proot container.
# Pulls the official image layers from Docker Hub (registry API, no docker CLI)
# and extracts exactly the pieces needed to run the panel natively:
#   - the /code layer (app + .venv + prebuilt dashboard)
#   - the python:3.14-slim runtime layer (/usr/local)
# Everything else (debian base layers, apt/ca-certificates layers) is skipped
# so the host system files are never touched.
set -euo pipefail

TAG="v5.6.0-amd64"
REPO="pasarguard/panel"
AUTH_URL="https://auth.docker.io/token?service=registry.docker.io&scope=repository:${REPO}:pull"
REG="https://registry-1.docker.io/v2/${REPO}"
WORK="/tmp/pasarguard-deploy"

mkdir -p "$WORK"

log() { echo "[$(date '+%F %T')] $*"; }

log "1/6 getting registry token..."
TOKEN=$(curl -sL "$AUTH_URL" | grep -oE '"token":"[^"]+"' | head -1 | cut -d'"' -f4)
[ -n "$TOKEN" ] || { echo "ERROR: no token"; exit 1; }

log "2/6 fetching manifest for $TAG..."
ACCEPT="Accept: application/vnd.docker.distribution.manifest.v2+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.oci.image.manifest.v1+json, application/vnd.oci.image.index.v1+json"
curl -sL -H "Authorization: Bearer $TOKEN" -H "$ACCEPT" "$REG/manifests/$TAG" -o "$WORK/manifest.json"
grep -q '"errors"' "$WORK/manifest.json" && { cat "$WORK/manifest.json"; exit 1; }

# If we got an index, resolve to the real image manifest (the one with the
# most layers; buildx attestation manifests also have "layers" but only one).
if grep -q '"manifests"' "$WORK/manifest.json"; then
  log "    manifest index received; resolving amd64 image manifest..."
  BEST_N=0
  for DGST in $(grep -oE '"digest"[[:space:]]*:[[:space:]]*"sha256:[a-f0-9]+"' "$WORK/manifest.json" | grep -oE 'sha256:[a-f0-9]+'); do
    curl -sL -H "Authorization: Bearer $TOKEN" -H "$ACCEPT" "$REG/manifests/$DGST" -o "$WORK/cand.json"
    N=$(grep -oE '"digest"[[:space:]]*:[[:space:]]*"sha256:[a-f0-9]+"' "$WORK/cand.json" | wc -l)
    log "      candidate $DGST -> $N digests"
    if [ "$N" -gt "$BEST_N" ]; then
      cp "$WORK/cand.json" "$WORK/manifest.json"
      BEST_N=$N
    fi
  done
  [ "$BEST_N" -gt 1 ] || { echo "ERROR: no usable image manifest in index"; exit 1; }
fi
grep -q '"layers"' "$WORK/manifest.json" || { echo "ERROR: no image manifest found"; exit 1; }

LAYER_DIGESTS=$(grep -oE '"digest"[[:space:]]*:[[:space:]]*"sha256:[a-f0-9]+"' "$WORK/manifest.json" | grep -oE 'sha256:[a-f0-9]+' | tail -n +2)
log "    image has $(echo "$LAYER_DIGESTS" | wc -l) layers"

log "3/6 downloading layers and extracting only what we need..."
mkdir -p /code /var/lib/pasarguard/templates /usr/local/bin
CODE_DONE=0
PY_DONE=0
for DGST in $LAYER_DIGESTS; do
  BLOB="$WORK/blob-$DGST.tar"
  curl -sL -H "Authorization: Bearer $TOKEN" "$REG/blobs/$DGST" -o "$BLOB"
  [ -s "$BLOB" ] || { log "    WARN: empty blob $DGST, skipping"; continue; }

  # NB: list the tar to a FILE first — piping tar into `grep -q` kills tar with
  # SIGPIPE on big layers and pipefail turns the match into a failure.
  tar -tf "$BLOB" > "$WORK/list.txt" 2>/dev/null || true

  # layer tar entries may be prefixed with "./" or not
  PREFIX=""
  if head -1 "$WORK/list.txt" | grep -q '^\./'; then PREFIX="./"; fi

  if grep -q "^${PREFIX}code/pyproject.toml" "$WORK/list.txt"; then
    log "    [extract] /code layer ($DGST)"
    tar -xf "$BLOB" -C / "${PREFIX}code"
    CODE_DONE=1
  elif grep -q "^${PREFIX}usr/local/bin/python3" "$WORK/list.txt"; then
    log "    [extract] python runtime layer ($DGST)"
    tar -xf "$BLOB" -C / "${PREFIX}usr/local"
    PY_DONE=1
  else
    log "    [skip]    other layer ($DGST)"
  fi
done

[ "$CODE_DONE" = "1" ] || { echo "ERROR: /code layer not found in image"; exit 1; }
[ "$PY_DONE" = "1" ] || { echo "ERROR: python runtime layer not found"; exit 1; }

log "4/6 sanity checks..."
[ -x /code/.venv/bin/python ] || { echo "ERROR: /code/.venv/bin/python missing"; exit 1; }
/code/.venv/bin/python --version

log "5/6 writing /code/.env and runner script..."
cat > /code/.env <<'EOF'
UVICORN_HOST = "0.0.0.0"
UVICORN_PORT = 29923
SQLALCHEMY_DATABASE_URL = "sqlite+aiosqlite:////var/lib/pasarguard/db.sqlite3"
CUSTOM_TEMPLATES_DIRECTORY = "/var/lib/pasarguard/templates/"
EOF

cat > /code/altare-run.sh <<'EOF'
#!/bin/bash
# altare — PasarGuard panel watchdog (no systemd inside this container)
cd /code
export PATH="/code/.venv/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LD_LIBRARY_PATH="/usr/local/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
mkdir -p /var/lib/pasarguard
while true; do
  python main.py >> /var/lib/pasarguard/panel.log 2>&1
  echo "[$(date '+%F %T')] main.py exited (code $?), restarting in 3s" >> /var/lib/pasarguard/panel.log
  sleep 3
done
EOF
chmod +x /code/altare-run.sh

# convenience CLI wrapper (same as the official image's /usr/bin/pasarguard-cli)
cat > /usr/local/bin/pasarguard-cli <<'EOF'
#!/bin/bash
cd /code
export PATH="/code/.venv/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LD_LIBRARY_PATH="/usr/local/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec python pasarguard-cli.py "$@"
EOF
chmod +x /usr/local/bin/pasarguard-cli

log "6/6 cleanup..."
rm -rf "$WORK"
log "DONE. Next: alembic migrations, then start /code/altare-run.sh"
