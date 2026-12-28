#!/bin/bash
# altare — PasarGuard node + Xray core deployment (Docker-less, same technique as deploy_panel.sh).
# Pulls the official pasarguard/node:latest image layers from Docker Hub (registry API)
# and extracts:
#   - /app/main                     -> /opt/pg-node/main   (PasarGuard node, Go binary)
#   - /usr/local/bin/xray           -> /usr/local/bin/xray (Xray core, Go binary)
#   - /usr/local/share/xray/*.dat   -> /usr/local/share/xray (geoip/geosite)
set -euo pipefail

TAG="latest"
REPO="pasarguard/node"
AUTH_URL="https://auth.docker.io/token?service=registry.docker.io&scope=repository:${REPO}:pull"
REG="https://registry-1.docker.io/v2/${REPO}"
WORK="/tmp/pasarguard-node-deploy"

mkdir -p "$WORK"
log() { echo "[$(date '+%F %T')] $*"; }

log "1/5 getting registry token..."
TOKEN=$(curl -sL "$AUTH_URL" | grep -oE '"token":"[^"]+"' | head -1 | cut -d'"' -f4)
[ -n "$TOKEN" ] || { echo "ERROR: no token"; exit 1; }

log "2/5 fetching manifest for $TAG..."
ACCEPT="Accept: application/vnd.docker.distribution.manifest.v2+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.oci.image.manifest.v1+json, application/vnd.oci.image.index.v1+json"
curl -sL -H "Authorization: Bearer $TOKEN" -H "$ACCEPT" "$REG/manifests/$TAG" -o "$WORK/manifest.json"
grep -q '"errors"' "$WORK/manifest.json" && { cat "$WORK/manifest.json"; exit 1; }

if grep -q '"manifests"' "$WORK/manifest.json"; then
  log "    manifest index received; resolving amd64 image manifest..."
  BEST_N=0
  for DGST in $(grep -oE '"digest"[[:space:]]*:[[:space:]]*"sha256:[a-f0-9]+"' "$WORK/manifest.json" | grep -oE 'sha256:[a-f0-9]+'); do
    curl -sL -H "Authorization: Bearer $TOKEN" -H "$ACCEPT" "$REG/manifests/$DGST" -o "$WORK/cand.json"
    N=$(grep -oE '"digest"[[:space:]]*:[[:space:]]*"sha256:[a-f0-9]+"' "$WORK/cand.json" | wc -l)
    log "      candidate $DGST -> $N digests"
    if [ "$N" -gt "$BEST_N" ]; then cp "$WORK/cand.json" "$WORK/manifest.json"; BEST_N=$N; fi
  done
  [ "$BEST_N" -gt 1 ] || { echo "ERROR: no usable image manifest in index"; exit 1; }
fi
grep -q '"layers"' "$WORK/manifest.json" || { echo "ERROR: no image manifest found"; exit 1; }

LAYER_DIGESTS=$(grep -oE '"digest"[[:space:]]*:[[:space:]]*"sha256:[a-f0-9]+"' "$WORK/manifest.json" | grep -oE 'sha256:[a-f0-9]+' | tail -n +2)
log "    image has $(echo "$LAYER_DIGESTS" | wc -l) layers"

log "3/5 downloading layers, extracting node + xray..."
mkdir -p /opt/pg-node /usr/local/bin /usr/local/share/xray /var/lib/pg-node
NODE_DONE=0; XRAY_DONE=0; ASSETS_DONE=0
for DGST in $LAYER_DIGESTS; do
  BLOB="$WORK/blob-$DGST.tar"
  curl -sL -H "Authorization: Bearer $TOKEN" "$REG/blobs/$DGST" -o "$BLOB"
  [ -s "$BLOB" ] || { log "    WARN: empty blob $DGST, skipping"; continue; }
  tar -tf "$BLOB" > "$WORK/list.txt" 2>/dev/null || true
  PREFIX=""
  if head -1 "$WORK/list.txt" | grep -q '^\./'; then PREFIX="./"; fi

  if grep -q "^${PREFIX}app/main$" "$WORK/list.txt"; then
    log "    [extract] node binary ($DGST)"
    tar -xf "$BLOB" -C / "${PREFIX}app"
    cp /app/main /opt/pg-node/main && rm -rf /app
    chmod +x /opt/pg-node/main
    NODE_DONE=1
  elif grep -q "^${PREFIX}usr/local/bin/xray$" "$WORK/list.txt"; then
    log "    [extract] xray binary ($DGST)"
    tar -xf "$BLOB" -C / "${PREFIX}usr/local/bin" 2>/dev/null || tar -xf "$BLOB" -C / "${PREFIX}usr/local"
    chmod +x /usr/local/bin/xray
    XRAY_DONE=1
    # the same layer usually carries the geo assets too
    if grep -q "^${PREFIX}usr/local/share/xray/" "$WORK/list.txt"; then
      log "    [extract] xray geo assets"
      tar -xf "$BLOB" -C / "${PREFIX}usr/local/share"
      ASSETS_DONE=1
    fi
  else
    log "    [skip]    other layer ($DGST)"
  fi
done

[ "$NODE_DONE" = "1" ] || { echo "ERROR: node binary layer not found"; exit 1; }
[ "$XRAY_DONE" = "1" ] || { echo "ERROR: xray binary layer not found"; exit 1; }
[ "$ASSETS_DONE" = "1" ] || echo "WARN: geo assets not found (node may download them itself)"

log "4/5 sanity checks..."
/opt/pg-node/main --help >/dev/null 2>&1 || true
/usr/local/bin/xray version | head -2 || { echo "ERROR: xray binary unusable"; exit 1; }

log "5/5 cleanup..."
rm -rf "$WORK"
log "DONE. node=/opt/pg-node/main xray=/usr/local/bin/xray assets=/usr/local/share/xray"
