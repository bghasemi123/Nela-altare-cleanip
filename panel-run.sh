#!/bin/bash
# Nela Server — PasarGuard panel watchdog (no systemd required; works in containers and proot).
# Same logic as the official image start.sh: migrations once, then keep main.py alive.
# Started once with:  setsid nohup /usr/local/bin/panel-run.sh </dev/null >>/var/lib/pasarguard/panel.log 2>&1 &
# Stop with:          pkill -f "[p]anel-run.sh"
set -uo pipefail

cd /code
export PATH="/code/.venv/bin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LD_LIBRARY_PATH="/usr/local/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
mkdir -p /var/lib/pasarguard

echo "[$(date '+%F %T')] [panel] running database migrations..."
python -m alembic upgrade head
MIG=$?
if [ $MIG -ne 0 ]; then
  echo "[$(date '+%F %T')] [panel] FATAL: database migrations failed (exit $MIG)"
  exit 1
fi

while true; do
  python main.py
  echo "[$(date '+%F %T')] [panel] main.py exited (code $?), restarting in 3s"
  sleep 3
done
