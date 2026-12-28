#!/bin/bash
# Nela Server — backup: everything that makes this panel THIS panel.
# Users (with their UUIDs and subscription tokens), config paths, certs, templates, settings.
# Restore on a new server with:  sudo bash install.sh --domain NEW --restore nela-backup-....tar.gz
set -euo pipefail
DATA=/var/lib/pasarguard
PY=/code/.venv/bin/python
[ -f "$DATA/db.sqlite3" ] || { echo "ERROR: no panel database found at $DATA"; exit 1; }

# checkpoint WAL into the main db file so the backup is complete
if [ -x "$PY" ]; then
  "$PY" - <<'PYEOF' 2>/dev/null || true
import sqlite3
con = sqlite3.connect("/var/lib/pasarguard/db.sqlite3", timeout=30)
con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
con.close()
PYEOF
fi

cd "$DATA"
OUT="/root/nela-backup-$(date '+%Y%m%d-%H%M%S').tar.gz"
ITEMS="db.sqlite3 paths.json inbounds.inc node_api_key node-certs domain templates"
tar czf "$OUT" $ITEMS 2>/dev/null || {
  # second try without optional items that may not exist yet
  tar czf "$OUT" db.sqlite3 paths.json
}
chmod 600 "$OUT"
echo "backup ready: $OUT  ($(du -h "$OUT" | cut -f1))"
echo "restore on a new server:"
echo "  sudo bash install.sh --domain YOUR_DOMAIN --restore $OUT"
