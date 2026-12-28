"""Sukot bootstrap, PORTED FOR ANY SERVER (Nela Server package).

Adapted from the Sukot VPN-Panel bootstrap.py (v6.3, based on PasarGuard):
- panel base URL is the local PasarGuard on this server (127.0.0.1:29923, or PANEL_URL env)
- the domain comes from PUBLIC_DOMAIN (the Cloudflare-tunnel domain) or the saved domain file
- on a FRESH install the owner is created as admin/admin (Sukot flow, change it after first
  login); an existing owner is NEVER touched.
  Auth = an owner token minted directly through the panel's own code (no password).
- Railway multi-location / jinx key-password service are removed (single-server
  port), but the CLEAN-IP service is kept (same as the Sukot repo):
  GET /jinx-sub/<token>  -> /sub/<token>/jx-ip subscription with clean-IP configs
  POST /jinx/ip/*        -> clean IP lists (owner global list or personal lists)
  group "◈ Sukot Phantom" + its hosts appear by themselves when a list is saved. All config creation logic (inbounds, core, node, groups,
  hosts, templates, reseller role, settings, self-heal watcher) is unchanged.
Idempotent: safe on every boot.
"""
import base64, hashlib, hmac, json, os, re, secrets, sys, time, urllib.error, urllib.parse, urllib.request
import subprocess

BASE = os.getenv("PANEL_URL", "http://127.0.0.1:29923")
DATA = os.getenv("JINX_DATA", "/var/lib/pasarguard")
RUN = os.getenv("JINX_RUN", "/run/jinx")
PANEL_CODE = os.getenv("PANEL_CODE", "/code")
RESELLER_USER, RESELLER_PASS, RESELLER_GB = "reseller", "reseller", 50
OWNER_USER, OWNER_PASS = "admin", "admin"          # first-boot login (Sukot flow); change it after first login
MARKER = f"{DATA}/.owner_initialized"
CORE_NAME, NODE_NAME = "Sukot-Core", "Sukot-Core"
PRO_GROUP, STD_GROUP, IP_GROUP = "♛ Sukot Royal", "◆ Sukot Prime", "◈ Sukot Phantom"
TITLE = (os.getenv("CONFIG_TITLE") or "سوکوت | 𝐒𝐮𝐩𝐞𝐫 𝐒𝐮𝐤𝐨𝐭").strip()
GB = 1024 ** 3
DAY = 86400
DOMAIN_FILE = f"{DATA}/domain"

INBOUNDS = [
    # tag              proto     port  net            server path  fp         name            group
    ("JX-VLESS-WS-1", "vless",  10001, "ws",          "/ws/",     "chrome",  "𝗣𝗿𝗼",          "pro"),
    ("JX-VLESS-WS-2", "vless",  10002, "ws",          "/stream/", "firefox", "⚡ 𝗙𝗹𝗮𝘀𝗵",    "std"),
    ("JX-TROJAN-WS",  "trojan", 10003, "ws",          "/live/",   "safari",  "🔥 𝗙𝗶𝗿𝗲",     "std"),
    ("JX-VMESS-WS",   "vmess",  10004, "ws",          "/gw/",     "edge",    "💎 𝗗𝗶𝗮𝗺𝗼𝗻𝗱", "std"),
    ("JX-VLESS-HU",   "vless",  10005, "httpupgrade", "/cdn/",    "ios",     "🌙 𝗡𝗶𝗴𝗵𝘁",    "std"),
]
EARLY_DATA = "?ed=2560"
SHIELD = {"JX-VLESS-WS-1": "🛡 𝗣𝗿𝗼 𝗦𝗵𝗶𝗲𝗹𝗱", "JX-VLESS-WS-2": "🛡 𝗦𝗵𝗶𝗲𝗹𝗱", "JX-VLESS-HU": "🛡 𝗦𝗵𝗶𝗲𝗹𝗱 𝗡𝗶𝗴𝗵𝘁"}
SHIELD_MARK = "🛡"
FRAGMENT = {"xray": {"packets": "tlshello", "length": "100-200", "interval": "10-20"}}
IP_INBOUNDS = [(t + "-IP", pr, po + 10, n, pa, fp, nm, "ip") for (t, pr, po, n, pa, fp, nm, g) in INBOUNDS]
try:
    _P = json.load(open(f"{DATA}/paths.json"))
    INBOUNDS = [(t, pr, po, n, _P.get(t, pa), fp, nm, g) for (t, pr, po, n, pa, fp, nm, g) in INBOUNDS]
    IP_INBOUNDS = [(t, pr, po, n, _P[t], fp, nm, g) for (t, pr, po, n, pa, fp, nm, g) in IP_INBOUNDS if t in _P]
except Exception as _e:
    print("[bootstrap] paths.json missing, run genpaths.py first:", _e, flush=True); sys.exit(1)
TEMPLATES = [
    ("◆ Prime · 10GB · 30 روز", 10, 30, ("std",), "10GB - 30 روز"),
    ("◆ Prime · 30GB · 30 روز", 30, 30, ("std",), "30GB - 30 روز"),
    ("◆ Prime · 50GB · 30 روز", 50, 30, ("std",), "50GB - 30 روز"),
    ("◆ Prime · 100GB · 30 روز", 100, 30, ("std",), "100GB - 30 روز"),
    ("◆ Prime · 200GB · 60 روز", 200, 60, ("std",), "200GB - 60 روز"),
    ("◆ Prime · نامحدود · 30 روز", 0, 30, ("std",), "نامحدود - 30 روز"),
    ("♛ Royal · 30GB · 30 روز", 30, 30, ("pro",), "Pro 30GB - 30 روز"),
    ("♛ Royal · 50GB · 30 روز", 50, 30, ("pro",), "Pro 50GB - 30 روز"),
    ("♛ Royal · 100GB · 30 روز", 100, 30, ("pro",), "Pro 100GB - 30 روز"),
    ("♛ Royal · نامحدود · 30 روز", 0, 30, ("pro",), "Pro نامحدود - 30 روز"),
    ("◈ Phantom · 50GB · 30 روز", 50, 30, ("std", "ip"), None),
    ("◈ Phantom · 100GB · 30 روز", 100, 30, ("std", "ip"), None),
    ("◈ Phantom · نامحدود · 30 روز", 0, 30, ("std", "ip"), None),
]
FIRST_USER = os.getenv("FIRST_USER", "sukot_user1")

TOKEN = None
CORE_ID = None
GIDS = {}
QUIET = {}

import threading
SETUP_LOCK = threading.RLock()
READY = {}

def log(*a): print("[bootstrap]", *a, flush=True)

# ---------------- domain: env only (the Cloudflare-tunnel domain) ----------------
def _valid_domain(d):
    d = (d or "").strip().lower().rstrip(".")
    return d if re.fullmatch(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+", d) else ""

def get_domain():
    env = next((d for d in (_valid_domain(os.getenv(k)) for k in ("PUBLIC_DOMAIN",)) if d), "")
    if env: return env
    try: return _valid_domain(open(DOMAIN_FILE).read())
    except Exception: return ""
    return ""

def location(region, override=""):
    o = (override or "").strip()
    if o:
        parts = o.split(None, 1)
        if len(parts) == 2 and not parts[0].isalnum(): return parts[0], parts[1]
        return "🌐", o
    return "🌐", "سرور"

MY_LOC = location("", os.getenv("JINX_LOCATION"))
_GLOBAL = object()

def req(method, path, body=None, form=False, ok=(200, 201, 204), token=_GLOBAL):
    url = BASE + path
    headers = {"Accept": "application/json"}
    data = None
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode(); headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode(); headers["Content-Type"] = "application/json"
    tok = TOKEN if token is _GLOBAL else token
    if tok: headers["Authorization"] = f"Bearer {tok}"
    r = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            raw = resp.read().decode()
            try: return resp.status, json.loads(raw) if raw.strip() else None
            except ValueError: return resp.status, raw
    except urllib.error.HTTPError as e:
        txt = e.read().decode(errors="ignore")
        try: return e.code, json.loads(txt)
        except Exception: return e.code, txt

def must(method, path, body=None):
    code, res = req(method, path, body)
    if code == 401:
        login(); code, res = req(method, path, body)
    if code not in (200, 201, 204):
        raise RuntimeError(f"{method} {path} -> {code}: {res}")
    return res

def as_list(res, key):
    if isinstance(res, list): return res
    if isinstance(res, dict): return res.get(key) or []
    return []

def wait_panel():
    for _ in range(180):
        try:
            code, _ = req("GET", "/api/system")
            if code in (200, 401, 403): return
        except Exception: pass
        time.sleep(2)
    raise RuntimeError("panel did not come up")

TEMP_KEY_PY = """
import asyncio
from app.db.base import GetDB
from app.db.crud.temp_key import create_temp_key
async def main():
    async with GetDB() as db:
        k = await create_temp_key(db)
        print("KEY=" + k.key)
asyncio.run(main())
"""

def temp_key():
    out = subprocess.run([sys.executable, "-c", TEMP_KEY_PY], cwd=PANEL_CODE, capture_output=True, text=True, timeout=60)
    for line in out.stdout.splitlines():
        if line.startswith("KEY="): return line[4:].strip()
    raise RuntimeError(f"temp key failed: {out.stderr[-500:]}")

ADMIN_PW_PY = """
import asyncio, sys
from app.db.base import GetDB
from app.db.crud.admin import get_owner, get_admin
from app.models.admin import _hash_password_sync
async def main():
    mode, user, pw = sys.argv[1], sys.argv[2], sys.argv[3]
    async with GetDB() as db:
        if mode == "owner":
            o = await get_owner(db)
        else:
            o = await get_admin(db, user, load_users=False, load_usage_logs=False)
        if o is None:
            print("MISSING"); return
        o.username = user
        o.hashed_password = _hash_password_sync(pw)
        await db.commit()
        print("OK")
asyncio.run(main())
"""

def write_password(mode, user, pw):
    out = subprocess.run([sys.executable, "-c", ADMIN_PW_PY, mode, user, pw], cwd=PANEL_CODE,
                         capture_output=True, text=True, timeout=90)
    ok = out.stdout.strip().splitlines()[-1:] == ["OK"]
    if not ok: log(f"password write ({mode} {user}) failed:", (out.stdout + out.stderr)[-400:])
    return ok

def strong_tmp():
    return "Jx" + secrets.token_hex(8) + "Aa9!Zz7"

TOKEN_PY = """
import asyncio
from app.db.base import GetDB
from app.db.crud.admin import get_owner
from app.utils.jwt import create_admin_token
async def main():
    async with GetDB() as db:
        o = await get_owner(db)
        if o is None:
            print("NOOWNER"); return
        try:   # new PasarGuard: DB admin tokens are bound to the password hash
            tok = await create_admin_token(o.id, o.username, o.hashed_password)
        except TypeError:   # older panel versions take only (id, username)
            tok = await create_admin_token(o.id, o.username)
        print("TOKEN=" + tok)
asyncio.run(main())
"""

def owner_token():
    out = subprocess.run([sys.executable, "-c", TOKEN_PY], cwd=PANEL_CODE, capture_output=True, text=True, timeout=60)
    for line in out.stdout.splitlines():
        if line.startswith("TOKEN="): return line[6:].strip()
        if line.strip() == "NOOWNER": return None
    raise RuntimeError(f"token failed: {(out.stdout + out.stderr)[-400:]}")

def ensure_owner():
    """FRESH install: create the owner as admin/admin (Sukot flow) only if it is missing.
    An existing owner is NEVER touched: after the first login the password is YOURS."""
    if owner_token() is not None: return
    code, res = req("POST", "/api/setup/owner", {"key": temp_key(), "username": "sukotowner", "password": strong_tmp()}, token=None)
    if code not in (200, 201, 409):
        log(f"owner create failed {code}: {res}"); return
    if write_password("owner", OWNER_USER, OWNER_PASS):
        try: open(MARKER, "w").write(str(int(time.time())))
        except Exception: pass
        log("owner ready:", OWNER_USER, "/", OWNER_PASS, "(first boot — change it after login)")

def login():
    global TOKEN
    ensure_owner()
    for _ in range(30):
        tok = owner_token()
        if tok:
            TOKEN = tok; return
        time.sleep(3)
    raise RuntimeError("could not get an owner token")

def inbound(tag, proto, port, net, path):
    path = "/" + (path or "").lstrip("/")
    stream = {"network": net, "security": "none", "sockopt": {"tcpNoDelay": True}}
    if net == "ws": stream["wsSettings"] = {"path": path, "heartbeatPeriod": 30}
    elif net == "httpupgrade": stream["httpupgradeSettings"] = {"path": path}
    elif net == "xhttp": stream["xhttpSettings"] = {"path": path, "mode": "auto"}
    settings = {"clients": []}
    if proto == "vless": settings["decryption"] = "none"
    return {"tag": tag, "listen": "127.0.0.1", "port": port, "protocol": proto,
            "settings": settings, "streamSettings": stream,
            "sniffing": {"enabled": True, "destOverride": ["http", "tls", "quic"], "routeOnly": True}}

PING_DOMAINS = ["full:www.gstatic.com", "full:connectivitycheck.gstatic.com", "full:www.google.com",
                "full:clients3.google.com", "full:connectivitycheck.android.com", "full:cp.cloudflare.com"]

CORE_CONFIG = {
    "log": {"loglevel": "warning"},
    "dns": {"servers": ["1.1.1.1", "8.8.8.8", "localhost"], "queryStrategy": "UseIPv4"},
    "inbounds": [inbound(*i[:5]) for i in INBOUNDS + IP_INBOUNDS],
    "outbounds": [
        {"protocol": "freedom", "tag": "DIRECT", "settings": {"domainStrategy": "UseIPv4"},
         "streamSettings": {"sockopt": {"tcpNoDelay": True, "tcpKeepAliveIdle": 30, "tcpKeepAliveInterval": 15}}},
        {"protocol": "blackhole", "tag": "BLOCK"},
        {"protocol": "freedom", "tag": "PING", "settings": {"redirect": "127.0.0.1:8099"}},
    ],
    "routing": {"domainStrategy": "AsIs", "rules": [
        {"type": "field", "domain": PING_DOMAINS, "port": "80", "outboundTag": "PING"},
        {"type": "field", "ip": ["geoip:private"], "outboundTag": "BLOCK"},
        {"type": "field", "protocol": ["bittorrent"], "outboundTag": "BLOCK"},
        {"type": "field", "network": "udp", "port": "443", "outboundTag": "BLOCK"},
    ]},
    "policy": {"levels": {"0": {"handshake": 4, "connIdle": 300, "uplinkOnly": 2, "downlinkOnly": 5, "bufferSize": 512}}},
}

def ensure_core():
    cores = as_list(must("GET", "/api/cores"), "cores")
    for c in cores:
        if c.get("name") in (CORE_NAME, "jinx-core", "JinX-Core"):
            if c.get("name") == CORE_NAME and c.get("config") == CORE_CONFIG:
                log("core ok (unchanged)", c["id"]); return c["id"]
            body = {"name": CORE_NAME, "config": CORE_CONFIG, "exclude_inbound_tags": [], "fallbacks_inbound_tags": []}
            code, res = req("PUT", f"/api/core/{c['id']}?restart_nodes=true", body)
            if code not in (200, 201):
                code, res = req("PUT", f"/api/core/{c['id']}?restart_nodes=false", body)
            log("core updated" if code in (200, 201) else f"core update failed {code}: {res}", c["id"])
            return c["id"]
    c = must("POST", "/api/core", {"name": CORE_NAME, "config": CORE_CONFIG,
                                    "exclude_inbound_tags": [], "fallbacks_inbound_tags": []})
    log("core created", c["id"]); return c["id"]

def _node_body(name, address, port, core_id):
    return {"name": name, "address": address, "port": int(port), "usage_coefficient": 1,
            "connection_type": "grpc", "server_ca": open(f"{DATA}/node-certs/cert.pem").read().strip(),
            "keep_alive": 60, "core_config_id": core_id, "api_key": open(f"{DATA}/node_api_key").read().strip()}

def _upsert_node(name, body, aliases=()):
    for n in as_list(must("GET", "/api/nodes"), "nodes"):
        if n.get("name") in (name,) + tuple(aliases):
            same = all(n.get(k) == body[k] for k in ("name", "address", "port", "core_config_id"))
            if not same or n.get("server_ca", body["server_ca"]) != body["server_ca"]:
                must("PUT", f"/api/node/{n['id']}", body); return "updated"
            return "ok"
    must("POST", "/api/node", body); return "created"

def ensure_node(core_id):
    log("node", _upsert_node(NODE_NAME, _node_body(NODE_NAME, "127.0.0.1", 62050, core_id), ("jinx-local", "JinX-Core")))

def clean_ip_on():
    try:
        import cleanip
        g = cleanip.load("global") or {}
        return bool(g.get("ips")) and bool(IP_INBOUNDS)
    except Exception: return False

def ensure_groups():
    want = {"pro": (PRO_GROUP, [i[0] for i in INBOUNDS if i[7] == "pro"]),
            "std": (STD_GROUP, [i[0] for i in INBOUNDS if i[7] == "std"])}
    groups = as_list(must("GET", "/api/groups"), "groups")
    by_name = {g.get("name"): g for g in groups}
    if IP_GROUP in by_name or clean_ip_on():
        want["ip"] = (IP_GROUP, [i[0] for i in IP_INBOUNDS])
    ids = {}
    for key, (name, tags) in want.items():
        g = by_name.get(name)
        if g:
            if g.get("name") != name or sorted(g.get("inbound_tags") or []) != sorted(tags):
                must("PUT", f"/api/group/{g['id']}", {"name": name, "inbound_tags": tags})
                log("group ready:", name)
            ids[key] = g["id"]
        else:
            if not tags: continue
            g = must("POST", "/api/group", {"name": name, "inbound_tags": tags}); ids[key] = g["id"]
            log("group created:", name, f"({len(tags)} config)")
    return ids

def _norm(v):
    if isinstance(v, list): return [str(x).lower() for x in v]
    if v is None: return None
    if isinstance(v, bool): return v
    return [str(v).lower()] if isinstance(v, str) and "," not in v else str(v).lower()

def _addr(h):
    a = h.get("address")
    if isinstance(a, list): a = a[0] if a else ""
    return str(a or "").lower()

SHIELD_OFF = {}

def _differs(cur, want):
    if isinstance(want, dict):
        if not isinstance(cur, dict): return True
        return any(_differs(cur.get(k), v) for k, v in want.items())
    return _norm(cur) != _norm(want)

def _is_shield(h):
    return SHIELD_MARK in str(h.get("remark") or "")

def _put_shield(existing, tag, d, body):
    mine = [h for h in existing if h.get("inbound_tag") == tag and _addr(h) == d and _is_shield(h)]
    for extra in mine[1:]: req("DELETE", f"/api/host/{extra['id']}")
    if mine:
        cur = mine[0]
        if not any(_differs(cur.get(k), v) for k, v in body.items()): return 0
        code, res = req("PUT", f"/api/host/{cur['id']}", {**body, "id": cur["id"]})
    else:
        code, res = req("POST", "/api/host/", body)
    if code in (200, 201): return 1
    if code not in (400, 422): return 0
    SHIELD_OFF["v"] = True
    log("Shield configs skipped: this panel version does not take fragment settings", code)
    if mine: req("DELETE", f"/api/host/{mine[0]['id']}")
    return 0

def ensure_hosts():
    dom = get_domain()
    if not dom:
        log("WAITING for a domain: set PUBLIC_DOMAIN in the run script")
        return
    flag, loc = MY_LOC
    existing = as_list(must("GET", "/api/hosts"), "hosts")
    wanted, changed, prio = set(), 0, 0
    for idx, (tag, proto, port, net, path, fp, name, grp) in enumerate(INBOUNDS):
        prio += 1
        wanted.add((tag, dom))
        remark = f"{flag} {name} · {loc} | {TITLE}" if flag != "🌐" else f"{name} | {TITLE}"
        body = {"remark": remark, "allowinsecure": False, "address": [dom], "inbound_tag": tag,
                "port": 443, "sni": [dom], "host": [dom], "path": path + EARLY_DATA, "security": "tls",
                "alpn": ["http/1.1"], "fingerprint": fp, "priority": prio, "is_disabled": False}
        mine = [h for h in existing if h.get("inbound_tag") == tag and _addr(h) == dom and not _is_shield(h)]
        if mine:
            cur = mine[0]
            if any(_norm(cur.get(k)) != _norm(v) for k, v in body.items()):
                must("PUT", f"/api/host/{cur['id']}", {**body, "id": cur["id"]}); changed += 1
            for extra in mine[1:]:
                req("DELETE", f"/api/host/{extra['id']}")
        else:
            must("POST", "/api/host/", body); changed += 1
    for tag, proto, port, net, path, fp, name, grp in INBOUNDS:
        if tag not in SHIELD or SHIELD_OFF.get("v"): continue
        prio += 1
        sname = SHIELD[tag]
        remark = f"{flag} {sname} · {loc} | {TITLE}" if flag != "🌐" else f"{sname} | {TITLE}"
        body = {"remark": remark, "allowinsecure": False, "address": [dom], "inbound_tag": tag,
                "port": 443, "sni": [dom], "host": [dom], "path": path + EARLY_DATA, "security": "tls",
                "alpn": ["http/1.1"], "fingerprint": "chrome", "priority": prio, "is_disabled": False,
                "fragment_settings": FRAGMENT}
        changed += _put_shield(existing, tag, dom, body)
    # clean IP group: the 5 twins, one host per IP (address = IP, SNI/Host = panel domain)
    try:
        import cleanip
        g = cleanip.load("global") or {}
    except Exception: g = {}
    if dom and g.get("ips") and IP_INBOUNDS:
        per = max(1, min(10, int(g.get("per") or 2)))
        for n, x in enumerate(g["ips"][:per], 1):
            fl = cleanip.flag(x.get("cc")); cname = x.get("fa") or ""
            for idx, (tag, proto, port, net, path, fp, name, grp) in enumerate(IP_INBOUNDS):
                prio += 1
                wanted.add((tag, x["ip"].lower()))
                remark = f"{fl + ' ' if fl else ''}◈ {name}{' · ' + cname if cname else ''} · IP{n} | {TITLE}"
                body = {"remark": remark, "allowinsecure": False, "address": [x["ip"]], "inbound_tag": tag,
                        "port": int(x["port"]), "sni": [dom], "host": [dom], "path": path + EARLY_DATA, "security": "tls",
                        "alpn": ["http/1.1"], "fingerprint": fp, "priority": prio, "is_disabled": False}
                mine = [h for h in existing if h.get("inbound_tag") == tag and _addr(h) == x["ip"].lower()]
                if mine:
                    if any(_norm(mine[0].get(k)) != _norm(v) for k, v in body.items()):
                        must("PUT", f"/api/host/{mine[0]['id']}", {**body, "id": mine[0]["id"]}); changed += 1
                    for extra in mine[1:]: req("DELETE", f"/api/host/{extra['id']}")
                else:
                    must("POST", "/api/host/", body); changed += 1
    for h in existing:
        if str(h.get("inbound_tag") or "").startswith("JX-") and ((h.get("inbound_tag"), _addr(h)) not in wanted
                or (_is_shield(h) and (SHIELD_OFF.get("v") or h.get("inbound_tag") not in SHIELD))):
            req("DELETE", f"/api/host/{h['id']}"); changed += 1
    if changed or not QUIET.get("hosts"):
        log(f"{len(INBOUNDS) + (0 if SHIELD_OFF.get('v') else len(SHIELD))} configs ready on:", dom)
        QUIET["hosts"] = True
    if QUIET.get("settings_for") != dom:
        ensure_settings(dom)

def ensure_settings(dom=None):
    dom = dom or get_domain()
    if not dom: return
    code, s = req("GET", "/api/settings")
    if code != 200 or not isinstance(s, dict) or "subscription" not in s:
        log("settings endpoint not as expected, skipped"); return
    sub = s["subscription"]
    want = {"url_prefix": f"https://{dom}", "profile_title": TITLE, "update_interval": 12}
    if all(sub.get(k) == v for k, v in want.items()):
        QUIET["settings_for"] = dom; return
    sub.update(want)
    code, res = req("PUT", "/api/settings", {"subscription": sub})
    if code in (200, 201): QUIET["settings_for"] = dom
    log("subscription settings", "ok" if code in (200, 201) else f"skipped ({code})")

RESELLER_ROLE = "نماینده"

def ensure_reseller_role(gids):
    own = {"scope": 1}
    role = {
        "name": RESELLER_ROLE,
        "permissions": {
            "users": {"create": own, "read": own, "read_simple": own, "update": own, "delete": own,
                      "reset_usage": own, "revoke_sub": own, "activate_next_plan": own},
            "templates": {"read": True, "read_simple": True},
            "groups": {"read_simple": True},
            "system": {"read": True},
            "settings": {"read_general": True},
        },
        "access": {"require_template": True, "allowed_group_ids": sorted(gids.values())},
        "disabled_when_limited": True,
    }
    base = "/api/admin-role"
    code, res = req("GET", base + "s")
    if code != 200: log("reseller role endpoint not found, skipped"); return
    mine = [r for r in as_list(res, "roles") if r.get("name") == RESELLER_ROLE]
    if mine:
        acc = mine[0].get("access") or {}
        if sorted(acc.get("allowed_group_ids") or []) != role["access"]["allowed_group_ids"] \
                or acc.get("require_template") is not True:
            req("PUT", f"{base}/{mine[0]['id']}", {"access": role["access"]})
        log("reseller role ready"); return
    code, res = req("POST", base, role)
    log("reseller role created" if code in (200, 201) else f"reseller role failed {code}: {res}")

def role_id_by_name(name):
    code, res = req("GET", "/api/admin-roles")
    for r in as_list(res, "roles") if code == 200 else []:
        if r.get("name") == name: return r["id"]
    return None

def ensure_demo_reseller():
    if os.getenv("DEMO_RESELLER", "on").lower() in ("off", "false", "0", "no"):
        return
    RESELLER_MARKER = f"{DATA}/.reseller_initialized"
    if os.path.exists(RESELLER_MARKER): return
    rid = role_id_by_name(RESELLER_ROLE)
    if not rid: log("demo reseller skipped (no role)"); return
    code, _ = req("POST", "/api/admin/token", {"username": RESELLER_USER, "password": RESELLER_PASS}, form=True, token=None)
    if code == 200: open(RESELLER_MARKER, "w").write("1"); return
    code, res = req("POST", "/api/admin", {"username": RESELLER_USER, "password": strong_tmp(),
                                           "role_id": rid, "data_limit": RESELLER_GB * GB,
                                           "profile_title": TITLE})
    if code in (200, 201):
        if write_password("user", RESELLER_USER, RESELLER_PASS):
            open(RESELLER_MARKER, "w").write("1"); log("demo reseller ready:", RESELLER_USER)
    elif code == 409:
        open(RESELLER_MARKER, "w").write("1")
    else:
        log(f"demo reseller failed {code}: {res}")

def ensure_templates(gids):
    have = {t.get("name"): t for t in as_list(must("GET", "/api/user_templates"), "templates")}
    for name, gb, days, grps, old in TEMPLATES:
        if any(g not in gids for g in grps): continue
        gid = [gids[g] for g in grps]
        body = {"name": name, "data_limit": gb * GB, "expire_duration": days * DAY, "group_ids": gid,
                "status": "active", "data_limit_reset_strategy": "no_reset"}
        cur = have.get(name) or (have.get(old) if old else None)
        if cur:
            if cur.get("name") != name or sorted(cur.get("group_ids") or []) != sorted(gid):
                req("PUT", f"/api/user_template/{cur['id']}", body)
        else:
            must("POST", "/api/user_template", body)
    log("user templates ready")

def remove_demo_user():
    code, u = req("GET", f"/api/user/{FIRST_USER}")
    if code == 200 and isinstance(u, dict) and (u.get("note") or "") == "auto-created":
        c, _ = req("DELETE", f"/api/user/{FIRST_USER}")
        log("removed old test user", FIRST_USER) if c == (200, 204) else log(f"could not remove {FIRST_USER}: {c}")

def attach_orphans(gids):
    code, res = req("GET", "/api/users?no_group=true&limit=200")
    if code == 401:
        login(); code, res = req("GET", "/api/users?no_group=true&limit=200")
    if code != 200: return
    for u in as_list(res, "users"):
        if u.get("group_ids"): continue
        c, r = req("PUT", f"/api/user/{u['username']}", {"group_ids": [gids["std"]]})
        log(f"no group picked for {u['username']} -> {STD_GROUP}" if c == 200 else f"attach {u['username']} failed {c}: {r}")

def heal_node(state):
    code, res = req("GET", "/api/nodes")
    if code == 401: login(); code, res = req("GET", "/api/nodes")
    if code != 200: return
    for n in as_list(res, "nodes"):
        name = n.get("name") or ""
        if name != NODE_NAME: continue
        st = str(n.get("status") or "")
        if st in ("connected", "disabled"):
            state[name] = 0; continue
        state[name] = state.get(name, 0) + 1
        if state[name] >= 2:
            log(f"{name} status '{st}' -> auto-reconnect")
            c, _ = req("POST", f"/api/node/{n['id']}/reconnect")
            if c not in (200, 204):
                if name == NODE_NAME:
                    c, _ = req("POST", f"/api/core/{n.get('core_config_id')}/restart")
                if c not in (200, 204):
                    try:
                        if name == NODE_NAME: body = _node_body(NODE_NAME, "127.0.0.1", 62050, n.get("core_config_id"))
                        must("PUT", f"/api/node/{n['id']}", body)
                    except Exception as e: log("node reconnect failed:", e)
            state[name] = 0

def tune_db():
    import sqlite3
    db = f"{DATA}/db.sqlite3"
    if not os.path.exists(db): return
    try:
        con = sqlite3.connect(db, timeout=30)
        mode = con.execute("PRAGMA journal_mode").fetchone()[0]
        if mode.lower() != "wal":
            con.execute("PRAGMA journal_mode=WAL"); log("database: WAL mode on")
        con.execute("PRAGMA wal_checkpoint(PASSIVE)")
        con.close()
    except Exception as e: log("database tune:", e)

def step(name, fn, *a):
    try: return fn(*a)
    except Exception as e: log(f"{name} failed: {e}")

def ip_places():
    """other live locations for the clean IP matcher: none on this single-server port"""
    return []

def apply_clean_ip():
    """owner saved / removed the clean IP list: group, templates, reseller access and hosts follow right away"""
    with SETUP_LOCK:
      try:
        new = ensure_groups()
        fresh = set(new) - set(GIDS); GIDS.update(new)
        if fresh: ensure_templates(GIDS); ensure_reseller_role(GIDS)
        ensure_hosts()
      except Exception as e: log("clean IP apply:", e)


def watch(gids):
    log("watcher on: auto-attach users, self-heal cores, hosts, groups, settings")
    state, i = {}, 0
    def regroup():
        new = ensure_groups()
        if new:
            fresh = set(new) - set(gids)
            gids.update(new)
            if fresh:     # the clean IP group just appeared: templates + reseller access follow
                step("templates", ensure_templates, gids); step("reseller role", ensure_reseller_role, gids)
    while True:
        for job, every in ((lambda: attach_orphans(gids), 1), (ensure_hosts, 2),
                           (lambda: heal_node(state), 4), (regroup, 4), (tune_db, 240)):
            if i % every == 0:
                try:
                    with SETUP_LOCK: job()
                except Exception as e: log("self-heal:", e)
        i += 1
        time.sleep(15)

# ---------------- clean IP service (same as the Sukot repo) ----------------
# POST /jinx/ip/{get,test,job,save,remove,retest,clear} -> clean IP lists (token = personal, owner = for everyone)
# GET  /jinx-sub/<token> -> /sub/<token>/jx-ip : the subscription with clean IP configs
# auth for the global list: the panel login token (Bearer) or {"username","password"} of the owner
import cleanip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
_attempts = {}

def _client_ip(h, fallback):
    # chain = [what the phone sent..., real phone IP (added by the Cloudflare edge), edge IP (added by our nginx)]
    # the entry before the last one cannot be faked by the phone, so limits cannot be dodged with a fake header
    xff = [x.strip() for x in (h.get("X-Forwarded-For") or "").split(",") if x.strip()]
    real = xff[-2] if len(xff) >= 2 else (xff[0] if xff else "")
    return (real or h.get("X-Real-IP") or fallback or "?")[:45]

class KeyHandler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, body):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        path = self.path.split("?")[0]
        if path.startswith("/jinx-sub/"):
            token = urllib.parse.unquote(path[len("/jinx-sub/"):].strip("/"))
            try: code, hdr, body = cleanip.build_sub(token, self.headers.get("User-Agent", ""))
            except Exception as e: log("clean IP sub:", e); code, hdr, body = 502, {}, b"try again"
            self.send_response(code)
            for k, v in hdr.items(): self.send_header(k, v)
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body); return
        self._send(404, {"detail": "not found"})

    def _ip(self, path, body, ip):
        """clean IP: personal list (auth = subscription token) or the owner's list for everyone"""
        act = path.rsplit("/", 1)[-1]
        token = str(body.get("token") or "")
        if token:
            if not cleanip.valid_token(token): return self._send(404, {"detail": "لینک اشتراک معتبر نیست"})
            scope = cleanip.scope_of(token)
        else:
            me, bad = self._owner(body, ip)
            if bad: return self._send(bad[0], {"detail": bad[1], **bad[2]})
            scope = "global"
        if act == "get":
            g = cleanip.load("global") or {}
            out = {"mine": cleanip.summary(scope), "domain": get_domain(), "group": IP_GROUP, "title": TITLE,
                   "sample": INBOUNDS[0][6] if INBOUNDS else "Pro", "places": [{"flag": p[2], "loc": p[3], "cc": p[1]} for p in ip_places()],
                   "global": len(g.get("ips") or []) if (scope == "global" or g.get("share", True)) else 0}
            return self._send(200, out)
        if act == "test":
            now = time.time(); hist = [t for t in _attempts.get("ip" + ip, []) if now - t < 600]
            if len(hist) >= 8: return self._send(429, {"detail": "زیاد تست گرفتی، چند دقیقه صبر کن"})
            hist.append(now); _attempts["ip" + ip] = hist
            jid, err = cleanip.start_job(scope, str(body.get("text") or ""))
            if err: return self._send(400, {"detail": err})
            return self._send(200, {"job": jid, "total": cleanip.JOBS[jid]["total"]})
        if act == "job":
            st = cleanip.job_status(scope, str(body.get("job") or ""))
            return self._send(200, st) if st else self._send(404, {"detail": "تست پیدا نشد، دوباره فایل رو بده"})
        if act == "save":
            # only IPs this server really tested OK (latest test of this list, or already in the list) can be saved
            ok = {}
            for j in list(cleanip.JOBS.values()):
                if j["scope"] == scope and j["done"]:
                    for x in j["results"]: ok[(x["ip"], int(x["port"]))] = x
            for x in (cleanip.load(scope) or {}).get("ips", []): ok.setdefault((x["ip"], int(x["port"])), x)
            want = []
            for x in body.get("ips") or []:
                try: k = (str(x.get("ip")), int(x.get("port") or 443))
                except Exception: continue
                if k in ok and ok[k] not in want: want.append(ok[k])
            if not want: return self._send(400, {"detail": "اول آی‌پی‌ها رو تست کن، فقط آی‌پی‌های سالم ذخیره می‌شون"})
            d = cleanip.save(scope, want, str(body.get("mode") or "both"), body.get("per") or 2,
                             body.get("share") if scope == "global" else None)
            log(f"clean IP list saved ({'owner, for everyone' if scope == 'global' else 'personal'}): {len(d['ips'])} IPs")
            if scope == "global": threading.Thread(target=apply_clean_ip, daemon=True).start()
            return self._send(200, {"ok": True, "mine": cleanip.summary(scope), "group": IP_GROUP if scope == "global" else None})
        if act == "remove":
            try: m = cleanip.remove_one(scope, str(body.get("ip") or ""), int(body.get("port") or 443))
            except Exception: return self._send(400, {"detail": "آی‌پی درست نیست"})
            if scope == "global": threading.Thread(target=apply_clean_ip, daemon=True).start()
            return self._send(200, {"ok": True, "mine": m})
        if act == "retest":
            now = time.time(); hist = [t for t in _attempts.get("rt" + ip, []) if now - t < 300]
            if len(hist) >= 6: return self._send(429, {"detail": "چند دقیقه صبر کن و دوباره بررسی کن"})
            hist.append(now); _attempts["rt" + ip] = hist
            changed = cleanip.retest(scope, True)
            if changed and scope == "global": threading.Thread(target=apply_clean_ip, daemon=True).start()
            return self._send(200, {"ok": True, "changed": changed, "mine": cleanip.summary(scope)})
        if act == "clear":
            cleanip.clear(scope)
            if scope == "global": threading.Thread(target=apply_clean_ip, daemon=True).start()
            return self._send(200, {"ok": True, "mine": {"count": 0}})
        return self._send(404, {"detail": "not found"})

    def _owner(self, body, ip):
        """returns (owner_dict, None) or (None, (code, message, extra))"""
        now = time.time(); hist = [t for t in _attempts.get(ip, []) if now - t < 600]; _attempts[ip] = hist
        allf = [t for t in _attempts.get("*", []) if now - t < 600]; _attempts["*"] = allf
        if len(allf) >= 40 and not (self.headers.get("Authorization", "").lower().startswith("bearer ") and not body.get("username")):
            return None, (429, "تلاش اشتباه زیاد بود، ۱۰ دقیقه دیگه امتحان کن", {"wait_min": 10})   # many IPs guessing together
        if len(hist) >= 5:
            wait = int(600 - (now - hist[0])) // 60 + 1
            return None, (429, f"تلاش زیاد بود، {wait} دقیقه دیگه امتحان کن", {"wait_min": wait})
        auth = self.headers.get("Authorization", "")
        if auth.lower().startswith("bearer ") and not body.get("username"):
            token = auth[7:].strip()                     # already logged in to the panel
        else:
            u, p = str(body.get("username", ""))[:64], str(body.get("password", ""))[:128]
            if not u or not p: return None, (401, "یوزر و رمز مالک رو وارد کن", {"need_login": True})
            code, res = req_anon("POST", "/api/admin/token", {"username": u, "password": p}, form=True)
            if code != 200:
                hist.append(now); allf.append(now)
                left = max(0, 5 - len(hist))
                return None, (401, "یوزر یا رمز اشتباهه" + (f" ({left} تلاش دیگه)" if left else ""), {"left": left, "need_login": True})
            token = res["access_token"]
        code, me = req_anon("GET", "/api/admin", token=token)
        if code != 200: return None, (401, "دوباره وارد پنل شو", {"need_login": True})
        if not ((me or {}).get("role") or {}).get("is_owner"):
            return None, (403, "فقط مالک پنل به این بخش دسترسی داره", {})
        return me, None

    def do_POST(self):
        path = self.path.split("?")[0].rstrip("/")
        if not path.startswith("/jinx/ip/"):
            return self._send(404, {"detail": "not found"})
        try: body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 700000)) or b"{}") or {}
        except Exception: body = {}
        if not isinstance(body, dict): body = {}
        ip = _client_ip(self.headers, self.client_address[0])
        return self._ip(path, body, ip)

def req_anon(method, path, body=None, form=False, token=None):
    return req(method, path, body, form=form, token=token)  # thread-safe: never touches the global token

def _login_works(user, pw):
    """the panel's own login: 200 means the password really works"""
    try:
        code, res = req_anon("POST", "/api/admin/token", {"username": user, "password": pw}, form=True)
        return code == 200 and bool((res or {}).get("access_token"))
    except Exception as e:
        log("password check:", e); return False

def start_key_service():
    cleanip.init(get_domain, log, get_places=ip_places, on_change=lambda: threading.Thread(target=apply_clean_ip, daemon=True).start())
    srv = ThreadingHTTPServer(("127.0.0.1", 8100), KeyHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    log("clean IP service ready: /sub/<token>/jx-ip + /jinx/ip/* (owner tools)")

def main():
    global CORE_ID
    log(f"Nela Server | domain: {get_domain() or 'NOT SET'}")
    wait_panel(); login()
    step("key service", start_key_service)
    CORE_ID = ensure_core()
    time.sleep(2)
    step("node", ensure_node, CORE_ID)
    gid = None
    for _ in range(20):
        gid = step("groups", ensure_groups)
        if gid: break
        time.sleep(3)
    if not gid: raise RuntimeError("groups could not be created")
    GIDS.update(gid); gid = GIDS
    step("database", tune_db)
    step("hosts", ensure_hosts)
    step("templates", ensure_templates, gid)
    step("reseller role", ensure_reseller_role, gid)
    step("demo reseller", ensure_demo_reseller)
    step("clean users", remove_demo_user)
    dom = get_domain()
    try: open(f"{DATA}/.setup_done", "w").write(str(int(time.time())))
    except Exception: pass
    log("DONE ->", f"https://{dom}/dashboard/" if dom else "set PUBLIC_DOMAIN, configs appear by themselves")
    watch(gid)

if __name__ == "__main__":
    try: main()
    except Exception as e: log("FATAL", e); sys.exit(1)
