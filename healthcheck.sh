#!/bin/bash
# Nela Server — health check: is everything alive?
set -uo pipefail
FAIL=0
ok()  { echo "OK    $1"; }
bad() { echo "DOWN  $1"; FAIL=1; }

curl -sf -m 3 -o /dev/null http://127.0.0.1:8080/healthz        && ok   "nginx (door)"          || bad "nginx :8080"
curl -sf -m 3 -o /dev/null http://127.0.0.1:29923/api/system    && ok   "panel"                 || bad "panel :29923"
pgrep -f "[p]anel-run.sh" >/dev/null                            && ok   "panel watchdog"         || bad "panel watchdog"
pgrep -f "[s]ukot-run.sh" >/dev/null                             && ok   "sukot supervisor"       || bad "sukot supervisor"
pgrep -x nginx >/dev/null                                        && ok   "nginx process"          || bad "nginx process"
pgrep -f "[b]ootstrap_server.py" >/dev/null                      && ok   "bootstrap (self-heal)"  || bad "bootstrap"
pgrep -f "[o]pt/pg-node/main" >/dev/null                         && ok   "node"                   || bad "node"
pgrep -x xray >/dev/null                                         && ok   "xray core"              || bad "xray core"
for p in 10001 10002 10003 10004 10005; do
  if (exec 3<>/dev/tcp/127.0.0.1/$p) 2>/dev/null; then
    exec 3>&- 2>/dev/null; ok "config port $p"
  else
    bad "config port $p"
  fi
done
exit $FAIL
