#!/usr/bin/env python3
"""RankWatch public API helper for the rankwatch-aeo skill.

Talks only to the RankWatch REST API (/api/v1/public) with a RankWatch API key.
`rw.py login` opens RankWatch in the browser: sign up or log in, create an API key with
"Read & write all" and copy it; the script picks it up from the clipboard and saves it to
~/.rankwatch/credentials.json (mode 600). RANKWATCH_API_KEY overrides the saved key.
RANKWATCH_API_BASE defaults to https://backapi.rankwatch.com.
Reads cost no credits. Only create-project, set-rivals and `call` with a write method change anything.

  rw.py login [--from-file PATH | --stdin] [--no-browser] [--read-only]
  rw.py logout
  rw.py whoami                                    # account, key scopes, credits
  rw.py projects
  rw.py setup-info                                # credits, limits, workspaces, AI engines (free)
  rw.py home [--json]                             # signed-in check in one fast call + the exact first message (free)
  rw.py quote --prompts N                         # the exact first-project cost message (free)
  rw.py website "AS TYPED" [--own-site]           # clean the website, or the exact question to ask (offline)
  rw.py create-project --ws WS SPEC.json          # spends credits: state the cost and get a yes first
  rw.py set-rivals --ws WS --project P [--context C] "Rival A" "Rival B"
  rw.py status --ws WS --project P
  rw.py watch  --ws WS --project P [--open] [--until-change --last N]   # progress bar every 10 s; retries stuck prompts (5 tries), then skips, logged only
  rw.py call METHOD PATH [JSON_BODY] [--write]    # PATH relative to /api/v1/public; --write adds Idempotency-Key
  rw.py collect --ws WS --project P --context C [--context C2 ...] --start D --end D [--out FILE]
  rw.py checks    FILE [--brand NAME] [--domain example.com]   # run FIRST: repeats, localisation, rival set, branded, market
  rw.py baseline  FILE [--brand NAME]              # rates per engine (all and unbranded), topics, products, head-to-head
  rw.py zero      FILE [--personas FILE] [--catalog FILE]   # prompts never naming you, grouped and ranked by persona
  rw.py shopping  --ws WS --project P --context C --start D --end D [--view overview|gaps|retailer-presence-mix|product-leaders|strategy]
  rw.py gap       FILE [--catalog FILE]            # lost / contested prompts, by topic, with ads and catalog fit
  rw.py ads       FILE                             # paid layer: sponsored units inside answers
  rw.py catalog-check SITEMAP_URL --terms "breast pump,thermometer"   # does the brand sell it?
  rw.py gap-api   --ws WS --project P --context C --start D --end D --brands A,B [--bucket you_lag]
  rw.py sources   FILE [--top 25] [--by-page [--without-you] [--domain-match REGEX]]   # --by-page: exact pages, page type, copies
  rw.py perception FILE [--top 25]
  rw.py answers   FILE [--branded NAME | --prompt TEXT] [--limit 5]
  rw.py pages     FILE --match "breast pump" --domain brand.com --brand Brand [--spec-out spec.json]   # exact cited pages for a topic
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import ipaddress
import json
import socket
import os
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("RANKWATCH_API_BASE", "https://backapi.rankwatch.com").rstrip("/")
PREFIX = "/api/v1/public"
UA = "rankwatch-aeo-skill/0.7"
RPM = float(os.environ.get("RW_RPM", "55"))  # reads per minute; default suits a 60/min key, whoami shows yours
# A few calls may go at once (a home check makes 7), then one every 60/RPM seconds:
# BURST + RPM stays within a 60/min key in any minute.
BURST = max(1, int(os.environ.get("RW_BURST", "5")))
_rate_lock = threading.Lock()
_bucket = [float(BURST), time.monotonic()]   # tokens left, when last refilled


def _wait_turn():
    with _rate_lock:
        now = time.monotonic()
        tokens = min(BURST, _bucket[0] + (now - _bucket[1]) * RPM / 60.0)
        wait = 0.0 if tokens >= 1 else (1 - tokens) * 60.0 / RPM
        _bucket[0], _bucket[1] = tokens - 1, now   # may go negative: later callers queue behind
    time.sleep(wait)


# ---------- sign-in: a RankWatch API key, created in the browser ----------

CRED_FILE = os.path.expanduser(os.environ.get("RANKWATCH_CREDENTIALS", "~/.rankwatch/credentials.json"))
# The web app that goes with the API: RANKWATCH_APP_URL if set; for another server whose API host
# ends in "-api" (some-env-api.example.com), the same host without "-api"; otherwise the live app.
APP_URL = os.environ.get("RANKWATCH_APP_URL") or (
    re.sub(r"-api\.", ".", BASE, count=1) if re.search(r"//[^/]+-api\.", BASE) else "https://go.rankwatch.com")
KEY_PAGE = APP_URL + "/settings/organization?tab=integrations&section=apikeys"
# Opened by `login`: new users get "Create account", existing users click "Log in", and someone
# already logged in is sent straight to the API keys page. Every path keeps returnTo.
START_PAGE = APP_URL + "/signup?returnTo=" + urllib.parse.quote(KEY_PAGE[len(APP_URL):], safe="")
KEY_RE = re.compile(r"rw_(?:live|test)_[A-Za-z0-9_\-]{16,}")
WRITE_SCOPES = ("projects:write", "contexts:write", "keywords:write", "competitors:write")


def _load_creds():
    try:
        with open(CRED_FILE) as f:
            c = json.load(f)
    except (OSError, ValueError):
        return None
    if not c.get("api_key"):
        return {"old": True}   # an older sign-in (not an API key): sign in again
    return c if c.get("base") == BASE else {"other_base": c.get("base")}


def _save_creds(c):
    os.makedirs(os.path.dirname(CRED_FILE), mode=0o700, exist_ok=True)
    fd = os.open(CRED_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(c, f, indent=1)


def _bearer():
    """(credential, renewable): RANKWATCH_API_KEY, else the API key saved by `rw.py login`."""
    key = os.environ.get("RANKWATCH_API_KEY")
    if key:
        return key, False
    c = _load_creds()
    if not c:
        sys.exit("Not signed in to RankWatch. Run:  python3 rw.py login   (opens RankWatch in your browser)")
    if c.get("old"):
        sys.exit("Please sign in to RankWatch again with an API key. Run:  python3 rw.py login")
    if c.get("other_base"):
        sys.exit(f"The saved RankWatch sign-in is for {c['other_base']}, not {BASE}. Run:  python3 rw.py login")
    return c["api_key"], False


def _key_get(key, path):
    """GET a public route with a specific key: (status, json-or-text)."""
    req = urllib.request.Request(BASE + PREFIX + path, headers={
        "Authorization": "Bearer " + key, "Accept": "application/json", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            return e.code, json.loads(body)
        except ValueError:
            return e.code, body[:300]


def _clipboard_cmds():
    if sys.platform == "darwin":
        return [["pbpaste"]], [["pbcopy"]]
    if os.name == "nt":
        return ([["powershell", "-NoProfile", "-Command", "Get-Clipboard"]],
                [["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value ' '"]])
    return ([["wl-paste", "-n"], ["xclip", "-selection", "clipboard", "-o"], ["xsel", "-b", "-o"]],
            [["wl-copy", "--clear"], ["xclip", "-selection", "clipboard", "-i", "/dev/null"], ["xsel", "-b", "-c"]])


def _run_first(cmds, stdin_text=None):
    import subprocess
    for cmd in cmds:
        try:
            r = subprocess.run(cmd, input=stdin_text, capture_output=True, text=True, timeout=5)
        except (OSError, subprocess.SubprocessError):
            continue
        if r.returncode == 0:
            return r.stdout
    return None


def _check_key(key, read_only_ok):
    """Return (ok, account, message)."""
    st, acct = _key_get(key, "/account")
    if st == 401:
        return False, None, "RankWatch rejected that key (wrong server, revoked or mistyped)."
    if st == 403:
        return False, None, ("Your RankWatch plan doesn't include API access (" + str(acct)[:120] + ").\n"
                             "Contact RankWatch support to turn it on.")
    if st != 200 or not isinstance(acct, dict):
        return False, None, f"Couldn't check the key ({st}): {str(acct)[:200]}"
    scopes = set((acct.get("key") or {}).get("scopes") or [])
    missing = [s for s in WRITE_SCOPES if s not in scopes]
    if missing and not read_only_ok:
        return False, acct, ("That key can only read (missing " + ", ".join(missing) + "), so your assistant\n"
                             "couldn't create your first project. In RankWatch click Create API key again,\n"
                             "choose  >>> Read & write all <<<  and copy the new key. (Delete the read-only one.)")
    st2, _ = _key_get(key, "/account/usage/credits")
    if st2 in (401, 403):
        return False, acct, ("That key can't read your credits, so your assistant can't check the cost before\n"
                             "spending. In RankWatch click Create API key again, choose  >>> Read & write all <<<\n"
                             "and copy the new key. (Delete the old one.)")
    return True, acct, ""


def cmd_login(a):
    return cmd_login_key(a)


def cmd_login_key(a):
    import webbrowser
    pull, clear = _clipboard_cmds()
    key = None
    if a.from_file:
        with open(os.path.expanduser(a.from_file)) as f:
            m = KEY_RE.search(f.read())
        if not m:
            sys.exit("No RankWatch API key (rw_live_…) found in " + a.from_file)
        key = m.group(0)
    elif a.stdin:
        m = KEY_RE.search(sys.stdin.read())
        if not m:
            sys.exit("No RankWatch API key (rw_live_…) found on standard input.")
        key = m.group(0)
    if key:
        ok, acct, msg = _check_key(key, a.read_only)
        if not ok:
            sys.exit(msg)
        return _finish_login(key, acct, cleared=False)

    first = _run_first(pull)
    print(("Opening RankWatch in your browser to create your API key." if not a.no_browser
           else "Open this link in your browser to create your RankWatch API key:") +
          "\n  1. New to RankWatch? Create your account (Sign up with Google is quickest)."
          "\n     Already have one? Click \"Log in\" at the bottom. Already logged in? You skip this step."
          "\n  2. Click \"Create API key\" and name it \"RankWatch AEO\"."
          "\n  3. Under \"What this key can do\" click  >>> Read & write all <<<  then \"Create key\"."
          "\n  4. Copy the key RankWatch shows you (it is shown only once)."
          "\n" + ("This window picks the key up from your clipboard and saves it on this computer."
                  if first is not None else
                  "Then save it in a file and run:  python3 rw.py login --from-file PATH") +
          "\nDon't paste the key into the chat.")
    print(START_PAGE, flush=True)
    print("If you end up anywhere other than the API keys page, open:\n" + KEY_PAGE, flush=True)
    if not a.no_browser:
        webbrowser.open(START_PAGE)
    if first is None:
        if sys.stdin.isatty():
            import getpass
            m = KEY_RE.search(getpass.getpass("Paste the key here (hidden): "))
            if not m:
                sys.exit("That doesn't look like a RankWatch API key (rw_live_…).")
            ok, acct, msg = _check_key(m.group(0), a.read_only)
            if not ok:
                sys.exit(msg)
            return _finish_login(m.group(0), acct, cleared=False)
        sys.exit("No clipboard tool found on this computer. Save the key in a file and run:\n"
                 "  python3 rw.py login --from-file PATH")
    seen = set(KEY_RE.findall(first or ""))
    if seen:
        print("(A RankWatch key is already on your clipboard; waiting for a newly copied one.)", flush=True)
    deadline = time.time() + a.timeout
    while time.time() < deadline:
        time.sleep(1)
        for cand in KEY_RE.findall(_run_first(pull) or ""):
            if cand in seen:
                continue
            seen.add(cand)
            ok, acct, msg = _check_key(cand, a.read_only)
            if ok:
                cleared = _run_first(clear, "") is not None
                return _finish_login(cand, acct, cleared)
            print("\n" + msg + "\nStill waiting for a key…", flush=True)
    sys.exit("Timed out waiting for a copied key. Run  python3 rw.py login  again.")


def _finish_login(key, acct, cleared):
    k = acct.get("key") or {}
    org = (acct.get("org") or {}).get("name") or acct.get("organization_name") or ""
    _save_creds({"base": BASE, "api_key": key, "key_name": k.get("name"), "key_prefix": k.get("key_prefix"),
                 "org": org, "saved_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
    write = all(s in (k.get("scopes") or []) for s in WRITE_SCOPES)
    print(f"\nSigned in to RankWatch{(' (' + org + ')') if org else ''} with API key "
          f"\"{k.get('name') or 'key'}\". Write access: {'yes' if write else 'no (read only)'}.")
    print(f"Saved to {CRED_FILE} (only your user can read it).")
    if cleared:
        print("Cleared your clipboard so the key can't be pasted anywhere by accident.")
    st, cr = _key_get(key, "/account/usage/credits")
    if st == 200 and isinstance(cr, dict):
        print(f"Credits: {cr.get('remaining_credits')} of {cr.get('allocated_credits')} "
              f"({cr.get('package_name')}, until {str(cr.get('period_end'))[:10]}).")


def cmd_logout(a):
    try:
        with open(CRED_FILE) as f:
            c = json.load(f)
    except (OSError, ValueError):
        c = {}
    if c.get("auth") == "approval":
        print("This was an older sign-in. To switch it off in RankWatch, remove \"RankWatch AEO skill\" under\n"
              "Settings -> Integrations & API -> Connected apps.")
    if os.path.exists(CRED_FILE):
        os.remove(CRED_FILE)
        print("Removed the saved RankWatch sign-in from this computer.")
    else:
        print("No saved RankWatch sign-in on this computer.")
    if c.get("api_key"):
        print("The API key still exists in RankWatch. To switch it off for good, delete it here:\n  " + KEY_PAGE)


def html_escape(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def api(method, path, body=None, query=None, idempotency_key=None):
    key, renewable = _bearer()
    url = BASE + PREFIX + path
    if query:
        url += "?" + urllib.parse.urlencode({k: v for k, v in query.items() if v is not None})
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method.upper())
    req.add_header("Authorization", "Bearer " + key)
    req.add_header("Accept", "application/json")
    req.add_header("User-Agent", UA)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if idempotency_key:
        req.add_header("Idempotency-Key", idempotency_key)
    for attempt in range(6):
        _wait_turn()
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 401:
                raise RuntimeError(f"{method} {path} -> 401: RankWatch rejected the API key. "
                                   "Run  python3 rw.py login  to create a new one.")
            if e.code in (429, 500, 502, 503, 504) and attempt < 5:
                # Jitter, so several chats on one key don't all retry in the same second.
                wait = int(e.headers.get("Retry-After", "0") or 0) or 2 ** attempt * 2
                time.sleep(wait + random.uniform(0, wait / 2))
                continue
            detail = e.read().decode(errors="replace")[:500]
            raise RuntimeError(f"{method} {path} -> {e.code}: {detail}")
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            if attempt < 5:
                time.sleep(2 ** attempt * 2)
                continue
            raise RuntimeError(f"{method} {path}: network error after retries: {e}")
    raise RuntimeError(f"{method} {path}: gave up after retries")


def rows_of(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for k in ("rows", "items", "data", "prompts", "keywords", "results", "projects", "workspaces",
                  "contexts", "domains", "competitors", "backlinks"):
            v = payload.get(k)
            if isinstance(v, list):
                return v
            if isinstance(v, dict):
                inner = rows_of(v)
                if inner:
                    return inner
    return []


def days(start, end):
    d0, d1 = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    while d0 <= d1:
        yield d0.isoformat()
        d0 += dt.timedelta(days=1)


# ---------- discovery ----------

def cmd_whoami(a):
    print(json.dumps(api("GET", "/account"), indent=2))
    try:
        print(json.dumps(api("GET", "/account/usage/credits"), indent=2))
    except RuntimeError as e:
        print("credits:", e)


def cmd_projects(a):
    for ws in rows_of(api("GET", "/workspaces")):
        wid = ws.get("id") or ws.get("workspace_id")
        print(f"workspace {ws.get('name')}  {wid}")
        projects = rows_of(api("POST", f"/workspaces/{wid}/projects/list", {"page_size": 100}))
        projects.sort(key=lambda p: p.get("created_at") or "", reverse=True)   # newest first
        for p in projects:
            pid = p.get("id") or p.get("project_id")
            print(f"  project {p.get('name')}  {p.get('domain', '')}  {pid}")
            try:
                got = api("POST", f"/workspaces/{wid}/projects/get", {"project_id": pid, "include_contexts": True})
            except RuntimeError as e:
                print("    contexts:", e)
                continue
            engines, ready = {}, None
            try:
                st = api("GET", f"/workspaces/{wid}/projects/{pid}/status")
                engines = {(x.get("id") or x.get("context_id")): (x.get("engine") or "").upper() for x in st.get("contexts") or []}
                ready = st.get("ready")
            except RuntimeError:
                pass
            if ready is not None:
                print(f"    answers ready: {'yes' if ready else 'not yet'}")
            for c in rows_of(got) or (got.get("project", {}) if isinstance(got, dict) else {}).get("contexts", []):
                cid = c.get("id") or c.get("context_id")
                eng = engines.get(cid) or str(c.get("engine") or "").upper()
                eng = ENGINE_NAMES.get(eng, eng) or _ENGINE_IDS.get(c.get("engine_id"), "")
                where = " · ".join(x for x in (eng, c.get("location_name") or "") if x)
                print(f"    context {where} kind={c.get('kind', '')} "
                      f"freq={c.get('update_frequency', '')} active={c.get('active_jobs', '')} paused={c.get('paused_jobs', '')}  {cid}")


def cmd_call(a):
    body = json.loads(a.body) if a.body else None
    idem = None
    if a.write or a.method.upper() in ("PUT", "PATCH", "DELETE"):
        import uuid
        idem = str(uuid.uuid4())
    print(json.dumps(api(a.method, a.path, body, idempotency_key=idem), indent=2))


# ---------- first project (writes; the skill states the cost and waits for a yes) ----------

def cmd_setup_info(a):
    out = {"account": api("GET", "/account"), "credits": api("GET", "/account/usage/credits"),
           "limits": api("GET", "/account/limits"), "workspaces": api("GET", "/workspaces")}
    try:
        out["engines"] = api("GET", "/config/engines")
    except RuntimeError as e:
        out["engines"] = str(e)
    print(json.dumps(out, indent=2))


# The first-project cost: ChatGPT, checked once. A dev test on 16 Dec used 6.3 credits for 10 questions.
COST_LOW, COST_HIGH = 0.5, 0.65


def fmt_credits(x):
    """Credits always with two decimals, so every message shows the same figure."""
    try:
        return f"{float(x):.2f}"
    except (TypeError, ValueError):
        return "?"


def cost_range(n):
    import math
    return int(n * COST_LOW), max(1, math.ceil(n * COST_HIGH))


def normalize_domain(raw):
    """Website as typed -> bare domain: 'someone@Acme.com' -> 'acme.com',
    'http://www.acme.example/buy?x=1' -> 'acme.example'."""
    s = (raw or "").strip().strip("<>\"'").lower()
    if "@" in s and "://" not in s:
        s = s.rsplit("@", 1)[1]
    s = re.sub(r"^[a-z][a-z0-9+.-]*://", "", s)
    s = re.split(r"[/?#]", s, maxsplit=1)[0]
    s = s.split("@")[-1].split(":")[0].strip(".")
    if s.startswith("www."):
        s = s[4:]
    if s and not s.isascii():
        try:
            s = s.encode("idna").decode()   # münchen.de -> xn--mnchen-3ya.de, as the web uses it
        except UnicodeError:
            pass
    return s


DOMAIN_RE = re.compile(r"[a-z0-9-]+(\.[a-z0-9-]+)+")
# Sites people give instead of their own: a profile, store page or link on someone else's platform.
PLATFORMS = {
    "an Instagram page": ["instagram.com", "instagr.am"], "a Facebook page": ["facebook.com", "fb.com", "fb.me"],
    "a LinkedIn page": ["linkedin.com", "lnkd.in"], "an X (Twitter) page": ["x.com", "twitter.com"],
    "a YouTube channel": ["youtube.com", "youtu.be"], "a TikTok page": ["tiktok.com"],
    "a Pinterest page": ["pinterest.com", "pin.it"], "a Threads page": ["threads.net"],
    "a link-in-bio page": ["linktr.ee", "bio.link", "beacons.ai", "taplink.cc", "lnk.bio", "linkin.bio"],
    "a WhatsApp or Telegram link": ["wa.me", "whatsapp.com", "t.me", "telegram.me"],
    "a Google page": ["sites.google.com", "business.site", "g.page", "maps.app.goo.gl", "google.com"],
    "a short link": ["bit.ly", "goo.gl", "tinyurl.com", "rb.gy", "cutt.ly"],
    "a marketplace page": ["flipkart.com", "myntra.com", "nykaa.com", "meesho.com", "ajio.com", "etsy.com",
                           "indiamart.com", "justdial.com", "zomato.com", "swiggy.com", "shopee.com", "lazada.com"],
}
EMAIL_PROVIDERS = {"gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.in", "outlook.com", "hotmail.com",
                   "live.com", "icloud.com", "me.com", "proton.me", "protonmail.com", "rediffmail.com", "aol.com",
                   "zoho.com", "yandex.com", "gmx.com"}
# Site builders where the brand's whole site lives on a subdomain: brand.myshopify.com is the site.
SITE_BUILDERS = ("myshopify.com", "wixsite.com", "blogspot.com", "wordpress.com", "webflow.io", "notion.site",
                 "vercel.app", "netlify.app", "github.io", "framer.website", "framer.ai", "carrd.co",
                 "squarespace.com", "weebly.com", "godaddysites.com", "substack.com", "gumroad.com", "dukaan.app")


def platform_of(dom):
    """'a marketplace page' when the domain belongs to a platform (amazon.* and ebay.* in any country)."""
    if re.search(r"(^|\.)(amazon|ebay)\.[a-z.]+$", dom):
        return "a marketplace page"
    for label, hosts in PLATFORMS.items():
        if any(dom == h or dom.endswith("." + h) for h in hosts):
            return label
    return None


def check_website(raw, own_site=False):
    """(domain, None) when the website is usable, else (domain, the exact question to ask)."""
    typed = (raw or "").strip()
    dom = normalize_domain(typed)
    shown = typed.strip("<>\"'")
    ask = "What's your website (for example `brand.com`)?"
    if len(re.findall(r"[a-z0-9-]+\.[a-z]{2,}", typed.lower())) > 1 and not DOMAIN_RE.fullmatch(dom):
        return dom, "Please send one website, the main one you want checked (for example `brand.com`)."
    if not typed:
        return dom, ask
    if not DOMAIN_RE.fullmatch(dom):
        return dom, f"**{shown}** doesn't look like a website. {ask}"
    if "@" in typed and dom in EMAIL_PROVIDERS:
        return dom, f"**{dom}** is an email provider, not your website. {ask}"
    label = None if own_site else platform_of(dom)
    if label:
        on_page = bool(re.search(r"[/?#@]", re.sub(r"^[a-z][a-z0-9+.-]*://", "", typed.lower()).rstrip("/")))
        sub = dom.split(".")[0] not in ("www", "m") and dom.count(".") >= 2 and not re.search(r"\.(co|com)\.[a-z]{2}$", dom)
        if on_page or sub:
            return dom, (f"**{shown}** is {label}, not your own website. AI answers are checked against your own "
                         f"site, so {ask[0].lower() + ask[1:]}")
        return dom, (f"Just to check: is **{dom}** your own company's website? If you sell or post there, "
                     "send me your own website instead (for example `brand.com`).")
    base = _site_base(dom)
    if not own_site and base != dom and not any(dom.endswith("." + b) for b in SITE_BUILDERS):
        return dom, (f"Should I check just **{dom}**, or your whole site **{base}**? Choose the whole site "
                     "unless this part is a separate brand: AI answers often cite other pages on your site.")
    return dom, None


def cmd_website(a):
    dom, question = check_website(a.website, a.own_site)
    if question:
        print("ASK (send exactly this, nothing else, then wait):\n\n" + question)
        if question.startswith(("Just to check", "Should I check just")):
            print("\nIf I confirm this exact domain, run this again with --confirmed (and create-project --confirmed);"
                  " if I pick the whole site, run it again with that domain.")
        return
    print(f"WEBSITE {dom}")
    if dom != a.website.strip():
        print(f"SAY (first line of the personas message): I'll use **{dom}** as your website.")


DETAILS_ASK = """To set up your project I need:
1. **Your website** (for example `brand.com`).
2. **Your brand name**, plus other ways people spell or shorten it.
3. **The country you sell in**, the market the AI answers should reflect.
4. **3 to 5 competitors**, ideally with their websites.
5. **One product or service** to analyse first (for example "luxury watches", "CRM software", "wealth management" or "dental implants"). Starting with one keeps the first check focused; you can add more later."""


def _account_snapshot():
    """Account, credits, slots and every project, fetched in parallel (free reads)."""
    with ThreadPoolExecutor(max_workers=4) as pool:
        f = {k: pool.submit(api, "GET", p) for k, p in (("account", "/account"), ("credits", "/account/usage/credits"),
                                                         ("limits", "/account/limits"), ("workspaces", "/workspaces"))}
        snap = {k: v.result() for k, v in f.items()}
    lim = ((snap["limits"].get("limits") or {}).get("max_projects") or {})
    used, limit = lim.get("used"), lim.get("limit")
    wss = rows_of(snap["workspaces"])
    projects = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        lists = [(ws, pool.submit(api, "POST", f"/workspaces/{ws.get('id') or ws.get('workspace_id')}/projects/list",
                                  {"page_size": 100})) for ws in wss]
        for ws, fut in lists:
            wid = ws.get("id") or ws.get("workspace_id")
            for p in rows_of(fut.result()):
                projects.append({"workspace_id": wid, "id": p.get("id") or p.get("project_id"), "name": p.get("name"),
                                 "domain": p.get("domain") or "", "created_at": p.get("created_at") or ""})
        stats = {p["id"]: pool.submit(api, "GET", f"/workspaces/{p['workspace_id']}/projects/{p['id']}/status")
                 for p in projects}
        for p in projects:
            try:
                st = stats[p["id"]].result()
            except RuntimeError:
                st = {}
            engines = []
            for c in st.get("contexts") or []:
                e = ENGINE_NAMES.get(str(c.get("engine") or "").upper(), str(c.get("engine") or "").title())
                if e and e not in engines:
                    engines.append(e)
            p["engines"], p["ready"], p["progress"] = engines, st.get("ready"), st.get("progress_percentage")
    projects.sort(key=lambda p: p["created_at"], reverse=True)   # newest first, every time
    cr = snap["credits"]
    return {"org": ((snap["account"].get("org") or {}).get("name") or "your organization"),
            "can_write": "projects:write" in ((snap["account"].get("key") or {}).get("scopes") or []),
            "credits": cr.get("remaining_credits"), "allocated": cr.get("allocated_credits"),
            "slots_used": used, "slots_limit": limit,
            "slots_free": (limit - used) if isinstance(used, int) and isinstance(limit, int) else None,
            "workspace_id": (wss[0].get("id") or wss[0].get("workspace_id")) if wss else None,
            "projects": projects}


def home_message(s, show=5):
    """The exact first message for a signed-in user, so it reads the same every time."""
    head = f"You're signed in to RankWatch (**{s['org']}**), with **{fmt_credits(s['credits'])} credits** left."
    if not s["projects"]:
        return head + "\n\n" + DETAILS_ASK
    lines = [head[:-1] + ". Your projects, newest first:"]
    for p in s["projects"][:show]:
        state = ("answers ready" if p["ready"] else
                 f"answers coming in ({p['progress']}%)" if p["progress"] is not None else "answers not ready yet")
        bits = [x for x in (", ".join(p["engines"]), state) if x]
        lines.append(f"- **{p['name']}** ({p['domain']}) · " + " · ".join(bits))
    if len(s["projects"]) > show:
        lines.append(f"- …and {len(s['projects']) - show} more")
    free, limit = s["slots_free"], s["slots_limit"]
    if free is None:
        new = "2. **Set up a new project**"
    elif free <= 0:
        new = f"2. **Set up a new project** (all {limit} slots are in use: I can reuse one, or you can upgrade)"
    elif free == 1:
        new = f"2. **Set up a new project** (1 of your {limit} project slots is free: this would be your last)"
    else:
        new = f"2. **Set up a new project** ({free} of your {limit} project slots are free)"
    one = (f"1. **Check {s['projects'][0]['name']}**" if len(s["projects"]) == 1
           else "1. **Check an existing project**: tell me which one")
    lines += ["", "What would you like to do?", one, new, "3. **Use a different RankWatch account**"]
    return "\n".join(lines)


def cmd_home(a):
    s = _account_snapshot()
    if a.json:
        print(json.dumps(s, indent=2))
        return
    print("SAY (send exactly this, nothing before or after):\n")
    print(home_message(s))
    if not s["can_write"]:
        print("\nNOTE: this key is read-only; creating a project needs a key with Read & write all (rw.py login).")
    print("\nFACTS " + json.dumps({k: s[k] for k in ("workspace_id", "credits", "slots_free", "slots_limit", "can_write")}
                                 | {"projects": [{k: p[k] for k in ("id", "name", "domain", "engines", "ready")}
                                                 for p in s["projects"]]}))


def max_prompts():
    """The question cap for a first project: the same number in quote and create-project."""
    return int(os.environ.get("RW_MAX_PROMPTS", "10"))


def cost_words(n):
    lo, hi = cost_range(n)
    return "under **1 credit**" if hi <= 1 else f"about **{lo} to {hi} credits**"


def affordable(credits):
    """The most questions the credits cover at the high end of the range."""
    try:
        c = float(credits)
    except (TypeError, ValueError):
        return None
    m = int(c // COST_HIGH)
    while m > 0 and cost_range(m)[1] > c:
        m -= 1
    return m


def quote_message(n, credits, slots_free, slots_limit, cap=None):
    cap = max_prompts() if cap is None else cap
    lo, hi = cost_range(n)
    q = "question" if n == 1 else "questions"
    if n > cap:
        return (f"That's **{n} questions**, and this first check allows **{cap} at most**. "
                f"Which {n - cap} should I drop? Or I can keep the {cap} that cover your buyers best.")
    can = affordable(credits)
    if can is not None and can < n:
        have = f"you have **{fmt_credits(credits)} credits**"
        if can < 1:
            return (f"**Not enough credits:** {have}, and even 1 question needs about 1 credit. "
                    "Add credits in RankWatch, then tell me and I'll set it up.")
        return (f"**Not enough credits:** these {n} {q} need {cost_words(n)}, and {have}.\n\n"
                f"I can cut it to **{can} questions** ({cost_words(can)}), or you can add credits in RankWatch "
                f"and I'll keep all {n}. Which would you like?")
    if slots_free is None:
        slot = "This uses **1 project slot**."
    elif slots_free <= 1:
        slot = "This uses **your last free project slot**."
    else:
        slot = f"This uses **1 of your {slots_free} free project slots** (out of {slots_limit})."
    these = "this 1 question runs" if n == 1 else f"these {n} {q} run"
    return (f"**Cost:** {these} on **ChatGPT only**, checked once: {cost_words(n)}. "
            "A question that takes too long is asked again automatically, which can add a little.\n"
            f"You have **{fmt_credits(credits)} credits**. {slot}\n\n"
            "Shall I create it? Reply **yes**, or tell me what to change.")


def cmd_quote(a):
    if a.prompts < 1:
        sys.exit("quote: there are no questions yet; write the questions first, then quote their count.")
    with ThreadPoolExecutor(max_workers=2) as pool:
        cr, lim = pool.submit(api, "GET", "/account/usage/credits"), pool.submit(api, "GET", "/account/limits")
        cr, lim = cr.result(), ((lim.result().get("limits") or {}).get("max_projects") or {})
    used, limit = lim.get("used"), lim.get("limit")
    free = (limit - used) if isinstance(used, int) and isinstance(limit, int) else None
    if free is not None and free <= 0:
        print(f"SAY: All {limit} project slots are in use, so I can't create a new one. "
              "I can reuse one of your projects, or you can upgrade.")
        return
    msg = quote_message(a.prompts, cr.get("remaining_credits"), free, limit)
    print("SAY (send exactly this, after the questions):\n")
    print(msg)
    if not msg.endswith("tell me what to change."):
        print("\nNOTE: don't offer to create yet; once I answer, send the questions again with a fresh quote.")


def cmd_create_project(a):
    with open(a.spec) as f:
        spec = json.load(f)
    for k in ("name", "domain", "setups"):
        if not spec.get(k):
            sys.exit(f"{a.spec}: '{k}' is required")
    ai = {"CHATGPT", "CLAUDE", "GEMINI", "PERPLEXITY", "GOOGLE_AI_MODE", "GOOGLE_AI_OVERVIEW"}
    if any(s.get("engine") in ai for s in spec["setups"]) and not spec.get("brandName"):
        sys.exit(f"{a.spec}: 'brandName' is required when a setup uses an AI engine")
    # Test limits: keep a first project small. Change with --max-prompts / --engines, or
    # RW_MAX_PROMPTS / RW_ENGINES in the environment.
    allowed = [e.strip().upper() for e in (a.engines or os.environ.get("RW_ENGINES", "CHATGPT")).split(",") if e.strip()]
    cap = a.max_prompts if a.max_prompts is not None else max_prompts()
    bad = sorted({s.get("engine") for s in spec["setups"]} - set(allowed))
    if bad:
        sys.exit(f"{a.spec}: engine(s) {', '.join(map(str, bad))} not allowed; this setup runs only on "
                 f"{', '.join(allowed)}. (Change with --engines or RW_ENGINES.)")
    n = sum(len(s.get("keywords") or []) for s in spec["setups"])
    if n < 1:
        sys.exit(f"{a.spec}: no questions in 'keywords'.")
    if n > cap:
        sys.exit(f"{a.spec}: {n} prompts; the limit is {cap}. Remove some (change with --max-prompts or RW_MAX_PROMPTS).")
    dom, problem = check_website(spec["domain"], a.own_site)
    if problem:
        sys.exit(f"{a.spec}: website not usable. Ask: {problem}")
    if dom != spec["domain"]:
        print(f"Website '{spec['domain']}' -> {dom}", flush=True)
        spec["domain"] = dom
    lo, hi = cost_range(n)
    if not os.environ.get("RW_NO_CREATE"):
        left = affordable(api("GET", "/account/usage/credits").get("remaining_credits"))
        if left is not None and left < n:
            sys.exit(f"Not enough credits for {n} questions (enough for {left}). Nothing created; "
                     "run rw.py quote for the message to send.")
    print(f"Creating '{spec['name']}': {n} prompts on {', '.join(s.get('engine') for s in spec['setups'])}, "
          f"about {lo} to {hi} credits per check.", flush=True)
    if os.environ.get("RW_NO_CREATE"):
        sys.exit("Test mode (RW_NO_CREATE is set): nothing was created.")
    idem = "rwaeo-" + hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:32]
    res = api("POST", f"/workspaces/{a.ws}/projects", spec, idempotency_key=idem)
    print(json.dumps(res, indent=2))


def cmd_set_rivals(a):
    brands = [b.strip() for b in a.brands if b.strip()]
    for ctx in (a.context or [None]):
        body = {"project_id": a.project, "brands": brands}
        if ctx:
            body["context_id"] = ctx
        idem = "rwaeo-" + hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:32]
        res = api("PUT", f"/workspaces/{a.ws}/competitors/prompt-selections", body, idempotency_key=idem)
        print(json.dumps(res, indent=2))


ENGINE_NAMES = {"CHATGPT": "ChatGPT", "GEMINI": "Gemini", "CLAUDE": "Claude", "PERPLEXITY": "Perplexity",
                "GOOGLE_AI_MODE": "Google AI Mode", "GOOGLE_AI_OVERVIEW": "AI Overview", "GOOGLE": "Google",
                "BING": "Bing"}


def _bar(done, total, width=20):
    pct = 0 if not total else int(100 * done / total)
    fill = width * pct // 100
    return "\u2588" * fill + "\u2591" * (width - fill) + f" {pct:3d}%  {done}/{total}"


def cmd_status(a):
    print(json.dumps(api("GET", f"/workspaces/{a.ws}/projects/{a.project}/status"), indent=2))


# ---------- watch a check: progress bar, retry stuck prompts, skip after the last try ----------

def _all_pages(path, body):
    out, page = [], 1
    while True:
        res = api("POST", path, dict(body, page=page, page_size=100))
        rows = rows_of(res)
        out += rows
        pg = res.get("pagination") or {}
        if not rows or page >= (pg.get("total_pages") or 1):
            return out
        page += 1


def _watch_snapshot(ws, project):
    """Per AI context: active prompts {tracking_id: text} and the ids that already have an answer."""
    st = api("GET", f"/workspaces/{ws}/projects/{project}/status")
    ctxs = [c for c in st.get("contexts") or [] if (c.get("engine") or "").upper() not in ("GOOGLE", "BING")]
    today = dt.date.today()
    snap = []
    for c in ctxs:
        cid = c.get("id") or c.get("context_id")
        inv = _all_pages(f"/workspaces/{ws}/keywords/list", {"project_id": project, "context_id": cid, "lifecycle": "active"})
        prompts = {str(k["tracking_id"]): urllib.parse.unquote(k.get("keyword") or "") for k in inv}
        rows = _all_pages(f"/workspaces/{ws}/prompts/table", {
            "project_id": project, "context_id": cid, "start_date": (today - dt.timedelta(days=7)).isoformat(),
            "end_date": (today + dt.timedelta(days=1)).isoformat()})
        answered = {str(r["tracking_id"]) for r in rows if r.get("ranking_date")}
        snap.append({"id": cid, "engine": (c.get("engine") or "").upper(), "prompts": prompts, "answered": answered})
    return snap


def _retry_wordings(text):
    """The same question, worded identically first, then with only the end punctuation changed.
    (RankWatch refuses to re-add the exact text of a prompt that was just removed.)"""
    base = text.rstrip(" ?.!")
    out = []
    for t in (text, base + "?", base, base + ".", "Question: " + base + "?", "Question: " + base + ".",
              "Please answer: " + base + "?"):
        if t.lower() not in [o.lower() for o in out]:
            out.append(t)
    return out


def _watch_bar_line(name, done, total, retrying, skipped, width=20):
    # Retries and skips stay out of what the user sees: a skipped question counts as finished.
    return f"{name:<10} {_bar(done + skipped, total, width)}"


def _watch_mood(finished_n, total_n, finished):
    if finished:
        return "All done"
    return "Finishing up" if total_n and finished_n >= 0.8 * total_n else "Going well"


def _watch_log(runs, project, lines):
    """Retries and skips go to a log for whoever debugs RankWatch, never to the chat or the page."""
    if lines:
        with open(os.path.join(runs, f"watch-{project[:8]}.log"), "a") as f:
            for l in lines:
                f.write(dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "  " + l + "\n")


def _watch_page(path, title, lines_data, finished, skipped_list=None, max_tries=5):
    rows = ""
    fin = tot = 0
    for name, done, total, retrying, skipped in lines_data:
        pct = 0 if not total else int(100 * (done + skipped) / total)
        fin, tot = fin + done + skipped, tot + total
        rows += (f"<div class=r><div class=n>{html_escape(name)}</div><div class=b><div style='width:{pct}%'></div></div>"
                 f"<div class=p>{pct}% &middot; {done + skipped}/{total}</div></div>")
    sk = ""
    mood = _watch_mood(fin, tot, finished)
    msg = (f"{mood}. Go back to your assistant for the results." if finished else
           f"{mood}. RankWatch is asking the AI engines your questions. This page refreshes every 10 seconds.")
    html = f"""<!doctype html><html><head><meta charset=utf-8>{'' if finished else '<meta http-equiv=refresh content=10>'}
<title>{html_escape(title)}</title><style>
body{{font-family:-apple-system,Segoe UI,sans-serif;background:#f6f8f7;display:flex;justify-content:center;padding-top:10vh}}
.c{{background:#fff;border-radius:14px;padding:32px 40px;box-shadow:0 2px 12px #0001;width:560px}}
.r{{display:flex;align-items:center;gap:12px;margin:14px 0 4px}}.n{{width:100px;font-weight:600}}
.b{{flex:1;height:14px;background:#e8ecea;border-radius:7px;overflow:hidden}}.b div{{height:100%;background:#16a34a}}
.p{{width:120px;white-space:nowrap;text-align:right;color:#555;font-variant-numeric:tabular-nums}}.note{{color:#b45309;font-size:13px;margin:2px 0 0 112px}}
</style></head><body><div class=c><h2 style="margin:0 0 4px">{html_escape(title)}</h2><p style="color:#555;margin:0 0 14px">{msg}</p>
{rows}{sk}<p style="color:#999;font-size:12px;margin-top:20px">Updated {dt.datetime.now().strftime('%H:%M:%S')}</p></div></body></html>"""
    with open(path, "w") as f:
        f.write(html)


def cmd_watch(a):
    import webbrowser
    runs = os.path.expanduser("~/rankwatch-aeo-runs")
    os.makedirs(runs, exist_ok=True)
    state_path = os.path.join(runs, f"watch-{a.project[:8]}.json")
    page = os.path.join(runs, f"progress-{a.project[:8]}.html")
    try:
        with open(state_path) as f:
            state = json.load(f)
    except (OSError, ValueError):
        state = {}
    state.setdefault("tries", {})        # context|original prompt -> attempts so far (the first run counts as 1)
    state.setdefault("alias", {})        # context|wording used for a retry -> context|original prompt
    state.setdefault("used", {})         # context|original prompt -> wordings already tried
    state.setdefault("skipped", [])      # [context_id, prompt text]
    state.setdefault("pending_since", {})
    state.setdefault("last_progress", time.time())
    state.setdefault("last_done", -1)
    state.setdefault("page_opened", False)

    def save():
        with open(state_path, "w") as f:
            json.dump(state, f, indent=1)

    deadline = time.time() + (a.max_wait if a.until_change else a.timeout)
    shown = a.last if a.until_change else None
    tty = sys.stdout.isatty() and not a.until_change
    drawn = 0
    while True:
        now = time.time()
        snap = _watch_snapshot(a.ws, a.project)
        if not snap:
            sys.exit("This project has no AI engines to watch.")
        lines_data, retried_now, total_done, all_done = [], [], 0, bool(snap)
        for ctx in snap:
            name = ENGINE_NAMES.get(ctx["engine"], ctx["engine"])
            pending = {tid: txt for tid, txt in ctx["prompts"].items() if tid not in ctx["answered"]}
            for tid in [t for t in state["pending_since"] if t.split("|")[0] == ctx["id"] and t.split("|")[1] not in pending]:
                state["pending_since"].pop(tid, None)
            removed, requeued, retrying = set(), 0, 0
            for tid, txt in pending.items():
                key = state["alias"].get(ctx["id"] + "|" + txt.lower(), ctx["id"] + "|" + txt.lower())
                since = state["pending_since"].setdefault(ctx["id"] + "|" + tid, now)
                tries = state["tries"].get(key, 1)
                if not (now - since >= a.stall and now - state["last_progress"] >= a.stall):
                    retrying += tries > 1
                    continue
                # Stuck: nothing has come out for a.stall seconds. Stop this run, then re-ask or skip.
                api("DELETE", f"/workspaces/{a.ws}/projects/{a.project}/keywords", {"tracking_ids": [tid]},
                    idempotency_key="rwaeo-del-" + hashlib.sha256(tid.encode()).hexdigest()[:24])
                state["pending_since"].pop(ctx["id"] + "|" + tid, None)
                removed.add(tid)
                if tries >= a.max_tries:
                    state["skipped"].append([ctx["id"], key.split("|", 1)[1]])
                    retried_now.append(f"{name}: skipped after {tries} tries: {key.split('|', 1)[1]}")
                    continue
                original = key.split("|", 1)[1]
                used = state["used"].setdefault(key, [txt.lower()])
                sent = None
                for wording in _retry_wordings(original):
                    if wording.lower() in used:
                        continue
                    used.append(wording.lower())
                    try:
                        api("POST", f"/workspaces/{a.ws}/projects/{a.project}/keywords",
                            {"context_id": ctx["id"], "keywords": [wording], "frequency": "ONCE"},
                            idempotency_key="rwaeo-retry-" + hashlib.sha256(f"{key}|{wording}".encode()).hexdigest()[:24])
                        sent = wording
                        break
                    except RuntimeError:
                        continue
                if sent:
                    state["alias"][ctx["id"] + "|" + sent.lower()] = key
                    state["tries"][key] = tries + 1
                    requeued += 1
                    retried_now.append(f"{name}: stuck, trying again ({tries + 1} of {a.max_tries}): {sent}")
                else:
                    state["skipped"].append([ctx["id"], original])
                    retried_now.append(f"{name}: skipped (RankWatch wouldn't take it again): {original}")
            live = {t: x for t, x in ctx["prompts"].items() if t not in removed}
            done = sum(1 for t in live if t in ctx["answered"])
            skipped = sum(1 for c, _ in state["skipped"] if c == ctx["id"])
            total = len(live) + requeued + skipped
            lines_data.append((name, done, total, retrying + requeued, skipped))
            total_done += done + skipped
            if total == 0 or done + skipped < total:   # 0 questions listed yet is "starting", never "done"
                all_done = False
        if retried_now:
            state["last_progress"] = now
        if total_done != state["last_done"]:
            if state["last_done"] >= 0 and total_done > state["last_done"]:
                state["last_progress"] = now
            state["last_done"] = total_done
        save()
        lines = [_watch_bar_line(*d) for d in lines_data]
        _watch_page(page, a.title or "RankWatch check", lines_data, all_done)
        if a.open and not state["page_opened"]:
            webbrowser.open("file://" + page)
            state["page_opened"] = True
            save()
        _watch_log(runs, a.project, retried_now)
        fin_n = sum(d[1] + d[4] for d in lines_data)
        tot_n = sum(d[2] for d in lines_data)
        if tty:
            if drawn:
                sys.stdout.write(f"\x1b[{drawn}F")
            sys.stdout.write("\n".join(l + "\x1b[K" for l in lines) + "\n")
            sys.stdout.flush()
            drawn = len(lines)
        elif not a.until_change and total_done != shown:
            print(dt.datetime.now().strftime("%H:%M:%S") + "  " + "  |  ".join(lines), flush=True)
            shown = total_done
        if all_done:
            if a.until_change:
                print("\n".join(lines))
            print("All done. The answers are in.")
            print(f"STATE done={total_done} ready=yes mood=done")
            return
        if a.until_change and (total_done != shown or time.time() >= deadline):
            print("\n".join(lines))
            print(f"STATE done={total_done} ready=no mood={_watch_mood(fin_n, tot_n, False).lower().replace(' ', '-')}")
            return
        if time.time() >= deadline:
            print("Still going well. Run the same command again to keep watching.")
            sys.exit(2)
        time.sleep(a.every)

# ---------- collect ----------

def context_labels(ws, project):
    got = api("POST", f"/workspaces/{ws}/projects/get", {"project_id": project, "include_contexts": True})
    # projects/get carries only engine_id; the status route names each context's engine.
    engines = {}
    try:
        st = api("GET", f"/workspaces/{ws}/projects/{project}/status")
        engines = {(c.get("id") or c.get("context_id")): (c.get("engine") or "").upper() for c in st.get("contexts") or []}
    except RuntimeError:
        pass
    labels = {}
    for c in rows_of(got) or (got.get("project", {}) if isinstance(got, dict) else {}).get("contexts", []):
        cid = c.get("id") or c.get("context_id")
        eng = engines.get(cid) or str(c.get("engine") or "").upper()
        eng = ENGINE_NAMES.get(eng, eng)
        place = c.get("location_name") or c.get("country") or ""
        labels[cid] = " · ".join(x for x in (eng, place) if x) or str(c.get("engine_id", "?"))
    return labels


def detail(a, ctx, tid, start=None, end=None, latest=False):
    body = {"project_id": a.project, "context_id": ctx, "tracking_id": tid}
    body.update({"latest": True} if latest else {"start_date": start, "end_date": end})
    try:
        return api("POST", f"/workspaces/{a.ws}/prompts/detail", body)
    except RuntimeError as e:
        if not latest and " 404" in str(e):
            return {}
        raise


def cmd_collect(a):
    """One prompts/detail call per prompt × day: the API returns only the latest run for a range."""
    labels = context_labels(a.ws, a.project)
    out = a.out or f"rw-{a.project[:8]}-{a.start}-{a.end}.jsonl"
    window = list(days(a.start, a.end))
    tasks = []
    for ctx in a.context:
        prompts, page = [], 1
        while True:
            t = api("POST", f"/workspaces/{a.ws}/prompts/table",
                    {"project_id": a.project, "context_id": ctx, "latest": True, "page": page, "page_size": 100})
            rows = rows_of(t)
            prompts += rows
            if len(rows) < 100:
                break
            page += 1
        ids = [r.get("tracking_id") or r.get("id") for r in prompts]
        probe = detail(a, ctx, ids[0], latest=True) if ids else {}
        if not (probe.get("run") or {}).get("run_id"):
            print(f"{labels.get(ctx, ctx)}: {len(ids)} prompts, no runs yet — skipped", file=sys.stderr)
            continue
        print(f"{labels.get(ctx, ctx)}: {len(ids)} prompts × {len(window)} days", file=sys.stderr)
        tasks += [(ctx, tid, day) for tid in ids for day in window]

    def fetch(task):
        ctx, tid, day = task
        d = detail(a, ctx, tid, day, day)
        run = d.get("run") or {}
        if not run.get("run_id") or (run.get("run_date") or "")[:10] != day:
            return None
        d["_engine"] = labels.get(ctx, ctx)
        d["_day"] = day
        return d

    n = done = 0
    with open(out, "w") as f, ThreadPoolExecutor(max_workers=a.workers) as pool:
        for d in pool.map(fetch, tasks):
            done += 1
            if d:
                f.write(json.dumps(d) + "\n")
                n += 1
            if done % 200 == 0:
                print(f"  {done}/{len(tasks)} calls, {n} answers", file=sys.stderr)
    print(f"wrote {n} answers to {out}", file=sys.stderr)


def load(path):
    """Read a `collect` file (one answer per line). A damaged line, such as the last line of an
    interrupted collect, is skipped with a note instead of stopping the report."""
    with open(path) as f:
        text = f.read()
    if text.lstrip().startswith("["):  # a JSON array saved by hand also works
        try:
            recs = json.loads(text)
        except ValueError as e:
            sys.exit(f"{path} is not valid JSON ({e}). Re-run `rw.py collect` to save it again.")
    else:
        recs, bad = [], 0
        for line in text.splitlines():
            if not line.strip():
                continue
            try:
                recs.append(json.loads(line))
            except ValueError:
                bad += 1
        if bad and not recs:
            sys.exit(f"{path} has no readable answers ({bad} damaged lines). Re-run `rw.py collect` to save it again.")
        if bad:
            print(f"note: skipped {bad} damaged line(s) in {path}; the report uses the other {len(recs)} answers",
                  file=sys.stderr)
    recs = [r for r in recs if isinstance(r, dict)]
    for r in recs:  # files saved by older versions or by hand may lack these
        if not isinstance(r.get("run"), dict):
            r["run"] = {}
        r.setdefault("_engine", engine_label(r) if "engine_id" in r else "unknown engine")
        r.setdefault("_day", str(r.get("date") or r.get("created_at") or "")[:10] or "unknown day")
    return recs


# ---------- analysis ----------

def brands_in(rec):
    return [e for e in (rec.get("run") or {}).get("entities", []) if e.get("entity_kind") == "brand"]


_ENGINE_IDS = {5: "ChatGPT", 12: "Gemini", 14: "Google AI Mode"}  # seen on RankWatch contexts; others print as "engine N"
_ENGINE_NAMES = ("ChatGPT", "Gemini", "Google AI Mode", "AI Mode", "Claude", "Perplexity", "Copilot", "Grok")


def engine_label(rec):
    """Engine name for a saved answer. Older files saved only the place ("India") as _engine."""
    lab = rec.get("_engine") or ""
    if any(n.lower() in lab.lower() for n in _ENGINE_NAMES):
        return lab
    eid = rec.get("engine_id")
    name = _ENGINE_IDS.get(eid, f"engine {eid}" if eid is not None else "")
    return " · ".join(x for x in (name, lab) if x) or "?"


def engine_name(rec):
    """Just the engine ("ChatGPT"), whatever order the saved label uses."""
    lab = engine_label(rec)
    return next((n for n in _ENGINE_NAMES if n.lower() in lab.lower()), lab.split(" · ")[0])


def target_mentioned(rec):
    snap = rec.get("snapshot") or {}
    if "brand_mentioned" in snap:
        return bool(snap["brand_mentioned"])
    return any(e.get("is_target") for e in brands_in(rec))


def pct(k, n):
    return f"{k}/{n} ({100 * k / n:.0f}%)" if n else "0/0"


def target_names(recs):
    names = set()
    for r in recs:
        for e in brands_in(r):
            if e.get("is_target") and e.get("display_name"):
                names.add(e["display_name"].lower())
    return names


def ads_in(rec):
    """Sponsored units inside an answer: [(sponsor, ad_text)]. ChatGPT marks them 'Sponsored by'."""
    text = (rec.get("run") or {}).get("answer_markdown") or ""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    out = []
    for m in re.finditer(r"Sponsored by\s*\n+\s*\*?\s*([^\n#]{2,80})", text):
        sponsor = m.group(1).strip(" *")
        block = text[max(0, m.start() - 600):m.start()]
        block = block.split("Learn more]")[-1]
        block = re.sub(r"\([^)]*\)|\*\*|#+|\n+", " ", block)
        block = re.sub(r"\S{30,}", " ", block)
        block = re.sub(r"\s+", " ", block).replace(" Ad About this ad", "").strip(" -)")
        if block.startswith(sponsor):
            block = block[len(sponsor):].strip()
        out.append((sponsor, block[-200:]))
    return out


_NAME_FILLER = {"the", "inc", "ltd", "llc", "pvt", "private", "limited", "co", "company", "corp", "india", "official"}


def _name_words(s):
    return [w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if w not in _NAME_FILLER]


def is_you(name, mine):
    """Same brand only when one name's words appear together, in order, in the other
    ("Acme Labs Inc" = "acme labs"), or they match without spaces ("Bolt Home" = "BoltHome").
    A shared first word is not enough: "Bolt Home" is not "Boltwatch" or "Home Digital"."""
    n = _name_words(name)
    if not n:
        return False

    def inside(a, b):
        return any(b[i:i + len(a)] == a for i in range(len(b) - len(a) + 1))
    for m in mine:
        w = _name_words(m)
        if w and ("".join(w) == "".join(n) or inside(w, n) or inside(n, w)):
            return True
    return False


def load_catalog(path):
    """Lines: 'keyword, keyword | yes|no|partial | evidence'. Later lines win on ties."""
    rows = []
    if not path:
        return rows
    for line in open(path):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        keys = [k.strip().lower() for k in parts[0].split(",") if k.strip()]
        rows.append((keys, (parts[1] if len(parts) > 1 else "?").lower(), parts[2] if len(parts) > 2 else ""))
    return rows


def catalog_match(prompt, catalog):
    p = (prompt or "").lower()
    best = None
    for keys, sells, ev in catalog:
        for k in keys:
            if k in p and (best is None or len(k) > len(best[0])):
                best = (k, sells, ev)
    return best


def answer_hash(rec):
    text = re.sub(r"\s+", " ", (rec.get("run") or {}).get("answer_markdown") or "").strip().lower()
    return hashlib.md5(text.encode()).hexdigest()


def brand_terms(recs, extra=None):
    """Lower-case names that make a prompt branded: target brand names plus --brand."""
    names = {n for n in target_names(recs) if len(n) > 2}
    if extra:
        names |= {x.strip().lower() for x in extra.split(",") if x.strip()}
    return names


def is_branded(prompt, terms):
    p = (prompt or "").lower()
    return any(t in p or t.replace(" ", "") in p.replace(" ", "") for t in terms)


def cmd_baseline(a):
    recs = load(a.file)
    mine = target_names(recs)
    terms = brand_terms(recs, a.brand)
    by_engine = collections.defaultdict(list)
    for r in recs:
        by_engine[r["_engine"]].append(r)
    print("engine | answers (n) | unique answers | named | named, unbranded prompts | site cited | supported by a cited page | "
          "share of voice | answers with ads | your ads | days")
    for eng, rs in sorted(by_engine.items()):
        n = len(rs)
        named = sum(target_mentioned(r) for r in rs)
        owned = sum(any(c.get("is_owned") for c in r["run"].get("citations", [])) for r in rs)
        support = sum(any(c.get("supports_you") or c.get("is_owned") for c in r["run"].get("citations", [])) for r in rs)
        you = rival = 0
        for r in rs:
            for e in brands_in(r):
                role = (e.get("entity_role") or "").lower()
                if e.get("is_target"):
                    you += 1
                elif role == "competitor":
                    rival += 1
        sov = f"{100 * you / (you + rival):.0f}%" if you + rival else "n/a"
        with_ads = sum(bool(ads_in(r)) for r in rs)
        your_ads = sum(any(is_you(s, mine) for s, _ in ads_in(r)) for r in rs)
        unb = [r for r in rs if not is_branded(r.get("prompt"), terms)]
        uniq = len({(r.get("prompt"), answer_hash(r)) for r in rs})
        print(f"{eng} | {n} | {uniq} | {pct(named, n)} | {pct(sum(target_mentioned(r) for r in unb), len(unb))} | "
              f"{pct(owned, n)} | {pct(support, n)} | {sov} | {pct(with_ads, n)} | {your_ads} | {len({r['_day'] for r in rs})}")
    branded = sorted({r.get("prompt") for r in recs if is_branded(r.get("prompt"), terms)})
    print(f"\nbranded prompts ({len(branded)}) are left out of 'named, unbranded prompts': "
          + ("; ".join(branded[:5]) if branded else "none") + ("…" if len(branded) > 5 else ""))
    print("lead with the unbranded rate: branded prompts name you almost always and hide the real picture")
    if any(len({(r.get("prompt"), answer_hash(r)) for r in rs}) < 0.5 * len(rs) for rs in by_engine.values()):
        print("WARNING: under half the answers are unique on some engine; run `rw.py checks` and report unique n")

    print("\nby topic (organic: named / answers); the weakest topic is usually the work")
    topics = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    for r in recs:
        t = topics[r.get("topic_name") or "(no topic)"][r["_engine"]]
        t[1] += 1
        t[0] += target_mentioned(r)
    engines = sorted(by_engine)
    print("  topic | " + " | ".join(engines) + " | all")
    order = sorted(topics.items(), key=lambda kv: sum(v[0] for v in kv[1].values()) / max(1, sum(v[1] for v in kv[1].values())))
    for topic, per in order:
        k = sum(v[0] for v in per.values()); n = sum(v[1] for v in per.values())
        print(f"  {topic} | " + " | ".join(pct(*per[e]) for e in engines) + f" | {pct(k, n)}")

    print("\nproduct-level mentions (your products)")
    prod = collections.Counter()
    for r in recs:
        for e in (r.get("run") or {}).get("entities", []):
            if e.get("entity_kind") == "product" and e.get("is_target"):
                prod[e.get("display_name")] += 1
    for name, k in prod.most_common(15):
        print(f"  {name}: in {k} of {len(recs)} answers")

    print("\nhead-to-head (both named; who is named first)")
    h2h = collections.defaultdict(lambda: [0, 0])
    for r in recs:
        bs = brands_in(r)
        me = [e for e in bs if e.get("is_target") and e.get("mention_rank")]
        if not me:
            continue
        my = min(e["mention_rank"] for e in me)
        for e in bs:
            if not e.get("is_target") and e.get("mention_rank"):
                h2h[e.get("display_name")][0 if my < e["mention_rank"] else 1] += 1
    for name, (w, l) in sorted(h2h.items(), key=lambda x: -(sum(x[1])))[:10]:
        print(f"  vs {name}: you first {w}, they first {l}")
    if len({r['_day'] for r in recs}) < 7:
        print("\nlabel: small sample (fewer than 7 days of checks)")


# ---------- data checks (run before any rate is reported) ----------

# Markers that show which country an answer was written for: name, currency, local shops, ccTLD.
COUNTRY = {
    # whole country names only (not "Brazilian hair", "Indian food"), currency, local shops, ccTLD
    "IN": r"\bIndia\b|₹|\bRs\.? ?\d|\bINR|\.in\b|Flipkart|Meesho|Nykaa|JioMart",
    "US": r"United States|\bUSA\b|\bU\.S\.|\bUSD|(?<![A-Z])\$ ?\d|Walmart|Best Buy|Target\.com",
    "GB": r"\bUK\b|United Kingdom|\bBritain\b|£|\bGBP|\.co\.uk\b|Argos|Tesco|Boots\b",
    "BD": r"\bBangladesh\b|৳|\bBDT|\bTk\.? ?\d|Dhaka|Daraz|\.com\.bd\b",
    "AE": r"\bUAE\b|United Arab Emirates|Dubai|Abu Dhabi|\bAED|\.ae\b",
    "SA": r"Saudi Arabia|\bKSA\b|\bSAR ?\d|\d ?SAR\b|Riyadh|Jeddah|\.sa\b",
    "AU": r"\bAustralia\b|\bAUD|A\$|\.com\.au\b",
    "CA": r"\bCanada\b|\bCAD ?\d|C\$|\.ca\b",
    "DE": r"\bGermany\b|Deutschland|\.de\b",
    "FR": r"\bFrance\b|\.fr\b",
    "BR": r"\bBrazil\b|\bBrasil\b|R\$|\bBRL|Mercado Livre",
    "VN": r"\bVietnam\b|\bVND|\.vn\b",
    "ZA": r"South Africa\b|\bZAR|Takealot",
    "PK": r"\bPakistan\b|\bPKR",
    "PH": r"\bPhilippines\b|₱",
    "NG": r"\bNigeria\b|₦",
    "KE": r"\bKenya\b|\bKES ?\d",
    "NA": r"\bNamibia\b",
    "SG": r"\bSingapore\b|S\$|\bSGD",
    "MY": r"\bMalaysia\b|\bMYR",
    "ID": r"\bIndonesia\b|\bIDR",
}
COUNTRY_RE = {k: re.compile(v) for k, v in COUNTRY.items()}


def market_of(label):
    m = re.search(r"\(([A-Z]{2})\)", label or "")
    return m.group(1) if m else None


def cmd_checks(a):
    recs = load(a.file)
    by_engine = collections.defaultdict(list)
    for r in recs:
        by_engine[r["_engine"]].append(r)
    problems = []

    print("1. REPEATS: identical answer text across days means the check was likely served from a cache")
    print("   context | answers | unique | prompts identical every day | verdict")
    for eng, rs in sorted(by_engine.items()):
        groups = collections.defaultdict(set)
        for r in rs:
            groups[r.get("prompt")].add(answer_hash(r))
        uniq = sum(len(v) for v in groups.values())
        days_n = len({r["_day"] for r in rs})
        frozen = sum(1 for v in groups.values() if len(v) == 1) if days_n > 1 else 0
        bad = days_n >= 3 and uniq < 0.5 * len(rs)
        verdict = "REPEATED: report unique n, not answer count" if bad else "ok"
        if bad:
            problems.append(f"{eng}: only {uniq} of {len(rs)} answers are unique")
        print(f"   {eng} | {len(rs)} | {uniq} | {frozen}/{len(groups)} | {verdict}")

    print("\n2. LOCALISATION: does each context answer for its own country?")
    print("   context | market | answers naming the market | answers naming only other countries (top) | verdict")
    for eng, rs in sorted(by_engine.items()):
        mk = market_of(eng)
        if mk not in COUNTRY_RE:
            print(f"   {eng} | {mk or '?'} | - | - | market not in the marker table; read answers by hand")
            continue
        right = wrong = 0
        others = collections.Counter()
        for r in rs:
            t = (r.get("run") or {}).get("answer_markdown") or ""
            t = re.sub(r"!\[[^\]]*\]\([^)]*\)|\S{60,}", " ", t)  # drop embedded images and base64 blobs
            hit = bool(COUNTRY_RE[mk].search(t))
            elsewhere = [k for k, rx in COUNTRY_RE.items() if k != mk and rx.search(t)]
            right += hit
            if elsewhere and not hit:
                wrong += 1
                others.update(elsewhere)
        n = len(rs)
        if right < 0.5 * n and wrong >= 0.2 * n:
            verdict = "LIKELY MISLOCALISED: leave out of rates, raise with RankWatch"
            problems.append(f"{eng}: {wrong} of {n} answers are written for other countries")
        elif right < 0.5 * n:
            verdict = "weak local signal: read a few answers"
        else:
            verdict = "ok"
        top = ", ".join(f"{k} {v}" for k, v in others.most_common(4)) or "-"
        print(f"   {eng} | {mk} | {pct(right, n)} | {wrong} ({top}) | {verdict}")

    print("\n3. COMPETITOR SET: brands named more often than your locked rivals")
    named = collections.Counter()
    locked = set()
    for r in recs:
        seen = set()
        for e in brands_in(r):
            nm = e.get("display_name")
            if not nm or e.get("is_target") or nm.lower() in seen:
                continue
            seen.add(nm.lower())
            named[nm] += 1
            if (e.get("entity_role") or "").lower() == "competitor":
                locked.add(nm)
    floor = min((named[b] for b in locked), default=0)
    print(f"   locked: " + (", ".join(f"{b} ({named[b]})" for b in sorted(locked, key=lambda b: -named[b])) or "none"))
    suggest = [(b, k) for b, k in named.most_common() if b not in locked and k > floor and k >= 3][:8]
    print("   named more than your least-named locked rival: "
          + (", ".join(f"{b} ({k})" for b, k in suggest) or "none"))
    if suggest:
        problems.append("competitor set misses brands AI names most: " + ", ".join(b for b, _ in suggest[:4]))
        print("   lock the real buying alternatives (≤5 for prompt-gap); keep marketplaces as a retailer view")

    print("\n4. BRANDED PROMPTS: they name you almost always, so they're kept out of the headline rate")
    terms = brand_terms(recs, a.brand)
    branded = sorted({r.get("prompt") for r in recs if is_branded(r.get("prompt"), terms)})
    print(f"   brand terms: {', '.join(sorted(terms)) or 'none found (pass --brand)'}")
    print(f"   {len(branded)} of {len({r.get('prompt') for r in recs})} prompts are branded"
          + (": " + "; ".join(branded[:5]) if branded else ""))

    if a.domain:
        print(f"\n5. MARKET ACCESS from this machine: {a.domain}")
        try:
            addrs = {i[4][0] for i in socket.getaddrinfo(a.domain, 443)}
            private = [x for x in addrs if ipaddress.ip_address(x).is_private or ipaddress.ip_address(x).is_loopback]
            print(f"   resolves to {', '.join(sorted(addrs))}")
            if private:
                print("   PRIVATE ADDRESS: the network here is blocking the domain (DNS sinkhole). If this machine is in a"
                      " tracked market, the brand may be blocked there; confirm, and run access checks from the target market.")
                problems.append(f"{a.domain} resolves to a private address from this network")
        except OSError as e:
            print(f"   does not resolve here ({e}); run access checks from the target market")
        print("   also confirm the brand sells and ships in every tracked market (bans, ships-to, local site)")

    print("\nSUMMARY: " + ("; ".join(problems) if problems else "no data problems found"))
    if problems:
        print("fix or label these before reporting any rate; a mislocalised or cached context is a RankWatch issue, not a brand result")


# ---------- zero visibility by persona ----------

UNREACHABLE = ("institution", "government", "gov", "brand", "medical", "academic")
# domains that don't take product pitches: hospitals, health authorities, government, universities
UNREACHABLE_DOMAIN = re.compile(r"\.gov\b|\.nic\.in$|\.edu\b|\.ac\.|clinic|hospital|hopkins|mayo|nhs\.|who\.int|"
                                r"ncbi|pubmed|medlineplus|childrens|pediatric|paediatric|healthhub|kidshealth|healthychildren")


def load_personas(path):
    """Lines: 'persona | keyword, keyword | high|medium|low'. First matching line wins."""
    rows = []
    if not path:
        return rows
    for line in open(path):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        keys = [k.strip().lower() for k in (parts[1] if len(parts) > 1 else "").split(",") if k.strip()]
        rows.append((parts[0], keys, (parts[2] if len(parts) > 2 else "medium").lower()))
    return rows


def persona_of(rec, personas):
    p = (rec.get("prompt") or "").lower()
    for name, keys, value in personas:
        if any(k in p for k in keys):
            return name, value, "file"
    tags = rec.get("tags") or []
    tag = next((t for t in tags if "persona" in str(t).lower()), tags[0] if tags else None)
    if tag:
        return str(tag).split(":", 1)[-1].strip(), "medium", "tag"
    return "(no persona: infer from wording)", "medium", "none"


def cmd_zero(a):
    recs = load(a.file)
    personas = load_personas(a.personas)
    catalog = load_catalog(a.catalog)
    engines = sorted({r["_engine"] for r in recs})
    by_prompt = collections.defaultdict(list)
    for r in recs:
        by_prompt[r.get("prompt")].append(r)
    P = {}
    for prompt, rs in by_prompt.items():
        name, value, src = persona_of(rs[0], personas)
        x = P.setdefault(name, {"value": value, "src": src, "zero": [], "won": []})
        if any(target_mentioned(r) for r in rs):
            x["won"].append((prompt, sum(target_mentioned(r) for r in rs), len(rs)))
            continue
        rivals, cites, cats = collections.Counter(), collections.Counter(), collections.Counter()
        for r in rs:
            rivals.update({e.get("display_name") for e in brands_in(r) if not e.get("is_target") and e.get("display_name")})
            for c in {(c.get("domain"), (c.get("category_label") or c.get("category_key") or "other").lower())
                      for c in r["run"].get("citations", []) if c.get("domain")}:
                cites[c[0]] += 1
                cats[c[1]] += 1
        m = catalog_match(prompt, catalog)
        sells = m[1] if m else ("?" if catalog else "")
        reach = (sum(v for k, v in cats.items() if not any(u in k for u in UNREACHABLE)) / sum(cats.values())) if cats else 0.0
        doms = sum(cites.values())
        if doms:
            reach = min(reach, 1 - sum(v for d, v in cites.items() if UNREACHABLE_DOMAIN.search(d)) / doms)
        x["zero"].append({"prompt": prompt, "n": len(rs), "sells": sells, "rivals": rivals, "cites": cites, "reach": reach,
                          "engines": len({r["_engine"] for r in rs}), "days": len({r["_day"] for r in rs}),
                          "uniq": len({answer_hash(r) for r in rs})})

    sell_w = {"yes": 1.0, "partial": 0.5, "?": 0.6, "": 0.6, "no": 0.0}
    value_w = {"high": 1.5, "medium": 1.0, "low": 0.5}
    ranked, excluded, fine = [], [], []
    for name, x in P.items():
        z = x["zero"]
        if not z:
            fine.append((name, x))
            continue
        sells = sum(sell_w.get(q["sells"], 0.6) for q in z) / len(z)
        if sells == 0:
            excluded.append((name, x))
            continue
        reach = sum(q["reach"] for q in z) / len(z)
        evidence = min(1.0, sum(q["uniq"] for q in z) / (3 * len(engines) * len(z)))
        score = len(z) * sells * value_w.get(x["value"], 1.0) * (0.5 + 0.5 * reach) * (0.5 + 0.5 * evidence)
        ranked.append((score, name, x, sells, reach, evidence))
    ranked.sort(key=lambda t: -t[0])

    total = len(by_prompt)
    nzero = sum(len(x["zero"]) for x in P.values())
    print(f"ZERO VISIBILITY: {nzero} of {total} prompts never name you on any engine or day "
          f"({len(engines)} engines, {len({r['_day'] for r in recs})} days)")
    print("priority = zero prompts × sells × persona value × (0.5+0.5·reachable sources) × (0.5+0.5·evidence)")
    print("\nrank | persona | value | zero prompts | won prompts | sells | reachable sources | evidence | score")
    for i, (score, name, x, sells, reach, ev) in enumerate(ranked, 1):
        print(f"  P{i} | {name} | {x['value']} | {len(x['zero'])} | {len(x['won'])} | {sells:.2f} | "
              f"{reach:.0%} | {'strong' if ev >= 0.8 else 'ok' if ev >= 0.4 else 'weak'} | {score:.2f}")
    for name, x in excluded:
        print(f"  -- | {name} | excluded: every zero prompt is for a product you don't sell (product question, not marketing)")
    for name, x in fine:
        print(f"  ok | {name} | named on all {len(x['won'])} prompts: protect")

    print("\nDETAIL (one action card per persona, not per prompt)")
    for i, (score, name, x, sells, reach, ev) in enumerate(ranked, 1):
        src = {"file": "from --personas", "tag": "from RankWatch tag", "none": "INFERRED: tag prompts to make this exact"}[x["src"]]
        print(f"\nP{i} {name}  [{src}]")
        for q in x["zero"]:
            print(f"   ZERO  {q['prompt']}  (sells: {q['sells'] or '-'}, {q['n']} answers, {q['uniq']} unique)")
            print(f"         named instead: {', '.join(b for b, _ in q['rivals'].most_common(5)) or 'no brand named'}")
            print(f"         cited: {', '.join(d for d, _ in q['cites'].most_common(6)) or '-'}  (reachable {q['reach']:.0%})")
        for prompt, k, n in x["won"]:
            print(f"   WON   {prompt}  ({k}/{n})")
        if x["won"]:
            print("         → named for a sibling need in this persona: the gap is a specific feature or claim, not the category")
        if len(x["zero"]) + len(x["won"]) < 3:
            print("         → fewer than 3 prompts: add 3–5 tagged prompts for this persona before committing budget")
        if ev < 0.4:
            print("         → weak evidence: fewer than ~3 unique answers per engine per prompt")


def cmd_shopping(a):
    path = f"/workspaces/{a.ws}/projects/{a.project}/shopping/{a.view}"
    got = api("GET", path, query={"context_id": a.context, "start_date": a.start, "end_date": a.end})
    print(json.dumps(got, indent=2))
    if not got:
        print("(empty: no shopping cards captured for this context and window; check the prompts trigger product cards)",
              file=sys.stderr)


def cmd_gap(a):
    recs = load(a.file)
    mine = target_names(recs)
    catalog = load_catalog(a.catalog)
    rows = collections.defaultdict(lambda: {"lost": 0, "n": 0, "rivals": collections.Counter(), "others": collections.Counter(),
                                            "ads": collections.Counter(), "contested": 0})
    for r in recs:
        key = (r.get("topic_name") or "(no topic)", r.get("prompt"), r["_engine"])
        x = rows[key]
        x["n"] += 1
        bs = brands_in(r)
        me = [e for e in bs if e.get("is_target")]
        locked = [e for e in bs if not e.get("is_target") and (e.get("entity_role") or "").lower() == "competitor"]
        others = [e for e in bs if not e.get("is_target") and e not in locked]
        for s, _ in ads_in(r):
            x["ads"]["YOU" if is_you(s, mine) else s] += 1
        if not target_mentioned(r) and (locked or others):
            x["lost"] += 1
            x["rivals"].update(e.get("display_name") for e in locked)
            x["others"].update(e.get("display_name") for e in sorted(others, key=lambda e: e.get("mention_rank") or 99)[:4])
        elif me and locked:
            my = min((e.get("mention_rank") or 99) for e in me)
            if any((e.get("mention_rank") or 99) < my for e in locked):
                x["contested"] += 1

    def sells(prompt):
        m = catalog_match(prompt, catalog)
        return m if m else (None, "?" if catalog else "", "")

    rank = {"yes": 0, "partial": 1, "?": 2, "": 2, "no": 3}
    lost = [(k, v) for k, v in rows.items() if v["lost"]]
    print("LOST (you absent, another brand named) — grouped by topic; 'sells' from --catalog")
    print("  topic | prompt | engine | lost/n | sells | named instead | ads on this answer")
    for (topic, prompt, eng), v in sorted(lost, key=lambda kv: (rank.get(sells(kv[0][1])[1], 2), kv[0][0], kv[0][1])):
        kw, s, ev = sells(prompt)
        named = [f"{n}*" for n, _ in v["rivals"].most_common(3)] + [n for n, _ in v["others"].most_common(4) if n not in v["rivals"]]
        ads = ", ".join(f"{k}" for k in v["ads"]) or "-"
        print(f"  {topic} | {prompt} | {eng} | {v['lost']}/{v['n']} | {s or '-'} | {', '.join(named[:5])} | {ads}")
    print("  (* = locked competitor; others are brands outside the locked set)")

    if catalog:
        print("\nLOST prompts by catalog status (prompt × engine pairs):")
        c = collections.Counter(sells(p)[1] for (_, p, _), v in lost)
        for s in ("yes", "partial", "?", "no"):
            if c.get(s):
                print(f"  {s}: {c[s]}")
        print("  act on 'yes' first; 'no' prompts are out of scope (drop or keep as a market watch)")

    print("\nCONTESTED (both named, locked rival first): topic | prompt | engine | answers / n")
    for (topic, prompt, eng), v in sorted(rows.items()):
        if v["contested"]:
            print(f"  {topic} | {prompt} | {eng} | {v['contested']}/{v['n']}")


def cmd_ads(a):
    recs = load(a.file)
    mine = target_names(recs)
    print("paid layer: sponsored units inside answers (counted apart from organic mentions)")
    by_engine = collections.defaultdict(lambda: [0, 0])
    sponsors = collections.Counter()
    for r in recs:
        by_engine[r["_engine"]][1] += 1
        if ads_in(r):
            by_engine[r["_engine"]][0] += 1
        for s, _ in ads_in(r):
            sponsors[s] += 1
    for eng, (k, n) in sorted(by_engine.items()):
        print(f"  {eng}: ads in {pct(k, n)} answers")
    print("  sponsors: " + ", ".join(f"{s} ({k})" for s, k in sponsors.most_common()))
    print("\nanswer | organic you? | sponsor | ad text | verdict")
    for r in recs:
        for s, txt in ads_in(r):
            you_ad = is_you(s, mine)
            organic = target_mentioned(r)
            words = set(re.findall(r"[a-z]{4,}", (r.get("prompt") or "").lower())) - {"good", "best", "need", "show", "looking", "find", "what", "which", "that"}
            match = any(w[:5] in txt.lower() for w in words)
            if you_ad and not organic:
                verdict = "YOUR AD COVERS AN ORGANIC LOSS" + ("" if match else " — but ad is off-topic")
            elif you_ad:
                verdict = "your ad + organic mention"
            elif not organic:
                verdict = "rival/retailer ad where you are absent"
            else:
                verdict = "other sponsor's ad next to your organic mention"
            print(f"  {r['_engine']} · {r.get('prompt')} | {'yes' if organic else 'no'} | {s} | {txt[:110]} | {verdict}")


_TERM_STOP = {"and", "for", "the", "with", "best", "online", "near", "india", "buy", "service", "services", "top"}


def _sitemaps_from_robots(url):
    """Sitemap: lines from the robots.txt of the sitemap's own site."""
    u = urllib.parse.urlparse(url)
    try:
        req = urllib.request.Request(f"{u.scheme}://{u.netloc}/robots.txt", headers={"User-Agent": "Mozilla/5.0 (rankwatch-aeo-skill)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read().decode("utf-8", "replace")
    except Exception:
        return []
    return re.findall(r"(?im)^\s*sitemap:\s*(\S+)", body)


def cmd_catalog_check(a):
    """Search the brand's sitemap for each term: does a category or product page exist?"""
    def fetch(url):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (rankwatch-aeo-skill)"})
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
        if raw[:2] == b"\x1f\x8b":   # sitemap.xml.gz
            import gzip
            raw = gzip.decompress(raw)
        return raw.decode("utf-8", "replace")

    def crawl(start):
        urls, queue, seen, problems = set(), list(start), set(), []
        while queue and len(urls) < 200000 and len(seen) < 500:
            u = queue.pop()
            if u in seen:
                continue
            seen.add(u)
            try:
                body = fetch(u)
            except Exception as e:
                problems.append(f"{u}: {e}")
                continue
            if "<urlset" not in body and "<sitemapindex" not in body:
                problems.append(f"{u}: not a sitemap (the site returned a web page)")
                continue
            locs = re.findall(r"<loc>\s*(?:<!\[CDATA\[)?\s*([^<\s\]]+)", body)   # plain or CDATA-wrapped
            if not locs:
                problems.append(f"{u}: a sitemap with no page links")
            if "<sitemapindex" in body:
                queue += locs
            else:
                urls.update(locs)
        return urls, problems

    urls, problems = crawl([a.sitemap])
    if not urls:   # a guessed /sitemap.xml often isn't the real one: try the ones robots.txt lists
        listed = [u for u in _sitemaps_from_robots(a.sitemap) if u != a.sitemap]
        if listed:
            print(f"No URLs at {a.sitemap}; trying the sitemaps robots.txt lists: {', '.join(listed[:5])}")
            urls, more = crawl(listed)
            problems += more
    for p in problems[:5]:
        print(f"skip {p}", file=sys.stderr)
    if not urls:
        print("COULD NOT READ THE SITEMAP: page check not done. Don't say any page is missing; "
              "check the site in a browser or ask for the right sitemap URL.")
        for p in problems[:3]:
            print(f"  {p}")
        sys.exit(2)
    print(f"{len(urls)} URLs in sitemap")
    for term in [t.strip() for t in a.terms.split(",") if t.strip()]:
        slug = re.sub(r"[^a-z0-9]+", "-", term.lower()).strip("-")
        stem = slug.rstrip("s")
        hits = sorted(u for u in urls if stem in u.lower())
        shop = [u for u in hits if re.search(r"/(products?|collections?|c-m-|c-p/|category|shop)/?", u.lower())]
        related = []
        if not hits:   # "home cleaning" vs /house-cleaning: pages sharing the term's main word
            words = [re.sub(r"(ings?|ers?|s)$", "", w) for w in re.findall(r"[a-z0-9]+", term.lower())
                     if len(w) > 3 and w not in _TERM_STOP]   # tracker -> track, cleaning -> clean
            if words:
                related = [u for u in urls if re.search(rf"(^|[/-]){re.escape(words[-1])}", u.lower())]
                # Closest first: shares more of the term's words, then the shortest URL (a hub page)
                related.sort(key=lambda u: (-sum(w in u.lower() for w in words), len(u), u))
        verdict = ("sells (product/category pages)" if shop else "content only — verify" if hits else
                   f"no exact page; {len(related)} related pages — verify before calling it missing" if related else
                   "no page found")
        print(f"  {term}: {verdict} ({len(shop)} shop pages, {len(hits) - len(shop)} other)")
        for h in (shop or hits or related)[:3]:
            print(f"      {h}")


def cmd_gap_api(a):
    body = {"project_id": a.project, "context_id": a.context, "start_date": a.start, "end_date": a.end,
            "brands": [b.strip() for b in a.brands.split(",") if b.strip()][:5],
            "kpi_filter": a.bucket, "page_size": 100}
    print(json.dumps(api("POST", f"/workspaces/{a.ws}/competitors/prompt-gap", body), indent=2))


_TWO_LEVEL = {"us.com", "uk.com", "eu.com", "org.au", "net.au", "co.nz", "gov.in", "ac.in", "co.id", "com.my", "com.sa",
              "co.in", "com.in", "net.in", "org.in", "co.uk", "org.uk", "com.au", "com.br", "co.jp", "com.mx", "co.za", "com.sg"}


_COMMON_SUB = {"shop", "store", "help", "blog", "docs", "news", "support", "info", "mail", "apps", "play",
               "home", "page", "pages", "site", "learn", "community", "forum", "media", "static", "cdn", "web",
               "energy", "health", "connect", "online", "global",
               # directory and listing words many unrelated sites use as a subdomain
               "yellowpages", "directory", "local", "jobs", "maps", "travel", "deals", "coupons", "offers", "reviews"}


def _site_base(domain):
    parts = (domain or "").lower().replace("www.", "").split(".")
    n = 3 if ".".join(parts[-2:]) in _TWO_LEVEL else 2
    return ".".join(parts[-n:])


def page_type(url, title=""):
    """Rough page type from the URL and title: what kind of page AI is quoting."""
    u = urllib.parse.urlparse(url or "")
    host, path, t = u.netloc.lower(), u.path.lower().rstrip("/"), (title or "").lower()
    q = u.query.lower()
    site = _site_base(host)
    if path.endswith(".pdf"):
        return "PDF"
    if site in ("youtube.com", "youtu.be", "vimeo.com") or "/watch" in path or "/shorts/" in path:
        return "video"
    if site in ("reddit.com", "quora.com", "stackexchange.com", "stackoverflow.com", "tripadvisor.com") or re.search(
            r"(^|\.)(forum|forums|community|discuss)\.", host) or re.search(r"/(forums?|community|threads?|discussions?)(/|$)", path):
        return "forum"
    if host in ("apps.apple.com", "play.google.com", "itunes.apple.com") or site == "webcatalog.io":
        return "app listing"
    if re.search(r"(^|\.)(help|support|docs|developer|kb)\.", host) or re.search(
            r"/(help|support|knowledge-base|kb|docs|faq|hc)(/|$|\.)", path):
        return "help article"
    if re.search(r"pric|subscription|plans?(\.|/|$)", path):
        return "pricing"
    # Strong product URLs first: a shop page whose title says "Reviews, Ratings" is still a product page.
    if re.search(r"/(dp|gp/product|p|pd|ip|products?|buy|productde)/|/p/(itm|\d)|\.html?/p/|product-detail"
                 r"|/a-\d{5,}$|-p-?\d{5,}$|/item/\d|/pid-\d{6,}", path):
        return "product page"
    if re.search(r"coupon|promo-?code|/deals?(/|$)|/offers?(/|$)|/sale(/|$)|on-sale|route=product%2fspecial|route=product/special",
                 path + "?" + q):
        return "category or deals"
    if (path in ("", "/index.html", "/index.php") and not q) or re.fullmatch(r"/[a-z]{2}(-[a-z]{2})?", path):
        return "homepage"
    if re.search(r"(-vs-|/vs/|\bvs\.?\b|versus|alternative)", path + " " + t):
        return "comparison"
    if re.search(r"\b(best|top \d+|\d+ best|review)", t) or re.search(r"/(best|top)-|review", path):
        return "list or review"
    if re.search(r"compar", path + " " + t):
        return "comparison"
    if site in ("wikipedia.org", "britannica.com", "mayoclinic.org", "healthychildren.org", "webmd.com", "nih.gov",
                "who.int", "clevelandclinic.org", "nhs.uk") or re.search(r"\.(gov|edu|gov\.in|nic\.in|ac\.in)$", host) \
            or "/doi/" in path:
        return "reference"
    if re.search(r"/(blogs?|news|articles?|stories|story|guides?|learn|academy|magazine|insights?)(/|$|-)", path):
        return "blog post"
    if re.search(r"-(?!(19|20)\d\d\.html?$)\d{3,}\.html?$", path):  # shop slug ending in a product number
        return "product page"
    if re.search(r"/(c|pc|cat|category|categories|collections?|shop|browse|s)(/|$)|/search", path) or "k=" in q:
        return "category or deals"
    if re.search(r"/(features?|solutions?|tools?|platform)(/|\.|$)", path) or re.search(
            r"(tracker|tool|software)\.html$", path):
        return "feature page"
    return "other"


def cmd_sources_by_page(a, recs):
    pages, sites = {}, collections.Counter()
    if getattr(a, "without_you", False):
        recs = [r for r in recs if not target_mentioned(r)]
    for r in recs:
        lost = not target_mentioned(r)
        seen = set()
        for c in r["run"].get("citations", []):
            u = _clean_url(c.get("url"))
            d = (c.get("domain") or "").lower().replace("www.", "")
            if not u or u in seen or (a.domain_match and not re.search(a.domain_match, d, re.I)):
                continue
            seen.add(u)
            sites[_site_base(d)] += 1
            x = pages.setdefault(u, {"answers": 0, "lost": 0, "domain": d, "title": c.get("title") or "",
                                     "brands": collections.Counter(), "engines": set()})
            x["answers"] += 1
            x["lost"] += lost
            x["brands"].update(c.get("brands_supported") or [])
            x["engines"].add(engine_name(r))
    # A page on another site whose name repeats a well-cited site's name (semrush.downloader.la,
    # 6.semrush.com.in) is probably a copy: count it under the original, but say so.
    # Country sites of one brand (amazon.in, amazon.com) are not copies: flag only a well-cited site's name
    # used as a subdomain elsewhere, or the same name on another domain serving the very same path.
    names = {}
    for b, n in sites.most_common():
        if n >= 2:
            names.setdefault(b.split(".")[0], b)
    paths = collections.defaultdict(set)
    for u, x in pages.items():
        paths[_site_base(x["domain"])].add(urllib.parse.urlparse(u).path.rstrip("/"))
    for u, x in pages.items():
        base = _site_base(x["domain"])
        subs = x["domain"].split(".")[: -len(base.split("."))]
        path = urllib.parse.urlparse(u).path.rstrip("/")
        orig = next((names[l] for l in subs if l in names and names[l] != base and len(l) >= 4
                     and l not in _COMMON_SUB), None)
        bn = base.split(".")[0]
        if (not orig and subs and bn in names and names[bn] != base and len(path) > 1
                and path in paths[names[bn]]):
            orig = names[bn]
        x["copy_of"] = orig
        x["type"] = page_type(u, x["title"])
    if getattr(a, "without_you", False):
        print(f"only the {len(recs)} answers that don't name you")
    print("answers | without you | engines | type | page | title | brands it supports | note")
    rows = sorted(pages.items(), key=lambda kv: (-kv[1]["answers"], -kv[1]["lost"], kv[0]))
    for u, x in rows[: a.top]:
        note = f"possible copy of {x['copy_of']}" if x["copy_of"] else ""
        print(f"  {x['answers']} | {x['lost']} | {', '.join(sorted(x['engines']))} | {x['type']} | {u} | {x['title'][:70]} | "
              f"{', '.join(b for b, _ in x['brands'].most_common(3))} | {note}")
    by_type = collections.defaultdict(lambda: [0, 0, 0])
    for x in pages.values():
        t = by_type[x["type"]]
        t[0] += x["answers"]; t[1] += x["lost"]; t[2] += 1
    print("\nby page type: type | citations | in answers without you | distinct pages")
    for t, (n, l, p) in sorted(by_type.items(), key=lambda kv: -kv[1][0]):
        print(f"  {t} | {n} | {l} | {p}")
    copies = [u for u, x in pages.items() if x["copy_of"]]
    print(f"\n{len(pages)} distinct pages across {len(recs)} answers"
          + (f"; {len(copies)} look like copies of another site's page (check before counting them)" if copies else ""))


def cmd_sources(a):
    recs = load(a.file)
    if getattr(a, "domain_match", None):
        try:
            re.compile(a.domain_match)
        except re.error as e:
            sys.exit(f"--domain-match isn't a valid pattern ({e}). Example: 'semrush|seranking'")
    if getattr(a, "by_page", False):
        return cmd_sources_by_page(a, recs)
    dom = {}
    for r in recs:
        seen = set()
        for c in r["run"].get("citations", []):
            d = c.get("domain")
            if not d or d in seen:
                continue
            seen.add(d)
            x = dom.setdefault(d, {"answers": 0, "cat": c.get("category_label") or c.get("category_key"),
                                   "you": 0, "rival": 0, "owned": False, "lost": 0, "brands": collections.Counter()})
            x["answers"] += 1
            x["owned"] |= bool(c.get("is_owned"))
            x["you"] += bool(c.get("supports_you"))
            x["rival"] += bool(c.get("supports_competitor"))
            x["brands"].update(c.get("brands_supported") or [])
            if not target_mentioned(r):
                x["lost"] += 1
    def kind(x):
        if x["owned"]:
            return "owned"
        if x["rival"] and not x["you"]:
            return "RIVAL-ONLY"
        if x["you"] and not x["rival"]:
            return "moat"
        if x["you"] and x["rival"]:
            return "shared"
        return "neutral"
    print("domain | category | type | answers citing | in answers without you | brands it supports")
    for d, x in sorted(dom.items(), key=lambda kv: (-kv[1]["lost"], -kv[1]["answers"]))[: a.top]:
        print(f"  {d} | {x['cat']} | {kind(x)} | {x['answers']} | {x['lost']} | "
              f"{', '.join(b for b, _ in x['brands'].most_common(3))}")
    mix = collections.Counter(x["cat"] for x in dom.values())
    print("\ncategory mix:", ", ".join(f"{k} {v}" for k, v in mix.most_common()))


def _clean_url(u):
    return re.sub(r"[?&]utm_source=chatgpt\.com$", "", (u or "").replace("?utm_source=chatgpt.com&", "?"))


def cmd_pages(a):
    """Exact pages behind each answer in the selected topic: own pages, shop pages for your products,
    and third-party pages. Feeds page_check.py (--spec-out writes a skeleton spec)."""
    recs = load(a.file)
    pat = re.compile(a.match, re.I) if a.match else None
    own = (a.domain or "").lower().replace("www.", "")
    rows, spec = [], {}
    for r in recs:
        if a.topic and (r.get("topic_name") or "").lower() != a.topic.lower():
            continue
        if pat and not pat.search(r.get("prompt") or ""):
            continue
        run = r.get("run") or {}
        named = target_mentioned(r)
        eng = r.get("_engine", "?")
        for c in run.get("citations") or []:
            u = _clean_url(c.get("url"))
            d = (c.get("domain") or "").lower().replace("www.", "")
            role = "own" if c.get("is_owned") or (own and own in d) else "cited"
            rows.append((r["prompt"], eng, named, role, u, ", ".join(c.get("brands_supported") or [])))
            spec.setdefault(u, {"url": u, "role": role, "topic": r.get("topic_name") or a.match, "facts": []})
        for e in run.get("entities") or []:
            if not e.get("is_target"):
                continue
            for s in e.get("retailers") or []:
                u = _clean_url(s.get("product_url"))
                if not u:
                    continue
                rows.append((r["prompt"], eng, named, "retailer", u,
                             f"{e.get('display_name', '')[:50]} · {s.get('retailer_name')} · {s.get('price_amount')}"))
                spec.setdefault(u, {"url": u, "role": "retailer", "topic": r.get("topic_name") or a.match,
                                    "product": e.get("display_name"), "facts": []})
    print("prompt | engine | you named | page type | url | backs / product")
    order = {"own": 0, "retailer": 1, "cited": 2}
    for p, eng, named, role, u, extra in sorted(rows, key=lambda x: (x[0], x[1], order[x[3]])):
        print(f"  {p[:55]} | {eng} | {'yes' if named else 'NO'} | {role} | {u} | {extra}")
    n = collections.Counter(x[3] for x in rows)
    print(f"\n{len(rows)} page citations: own {n['own']}, shop pages for your products {n['retailer']}, "
          f"third-party {n['cited']}; {len(spec)} distinct pages")
    if a.spec_out:
        json.dump({"brand_terms": [t.strip() for t in (a.brand or "").split(",") if t.strip()],
                   "pages": list(spec.values())}, open(a.spec_out, "w"), indent=1, ensure_ascii=False)
        print(f"wrote page_check spec skeleton to {a.spec_out}: add facts to own and retailer pages", file=sys.stderr)


def proof_sentence(answer, brand, quality):
    """Shortest answer sentence that names the brand and shares a word with the quality."""
    words = [w for w in re.findall(r"[a-z]{4,}", quality.lower())]
    best = None
    for sent in re.split(r"(?<=[.!?|])\s+|\n+", answer or ""):
        low = sent.lower()
        if brand.lower().split()[0] in low and (not words or any(w[:5] in low for w in words)):
            if best is None or len(sent) < len(best):
                best = sent.strip()
    return (best or "")[:180]


def cmd_perception(a):
    recs = load(a.file)
    score = collections.defaultdict(lambda: collections.defaultdict(list))  # (quality, sign) -> brand -> scores
    label = {}
    proof = {}
    for r in recs:
        answer = r["run"].get("answer_markdown") or r["run"].get("answer_preview") or ""
        for e in brands_in(r):
            role = (e.get("entity_role") or "").lower()
            if not (e.get("is_target") or role == "competitor" or a.all_brands):
                continue
            brand = e.get("display_name") or "?"
            name = ("YOU:" if e.get("is_target") else "") + brand
            for attrs, sign in ((e.get("positive_attributes") or {}, 1), (e.get("negative_attributes") or {}, -1)):
                for q, s in attrs.items():
                    key = (q.strip().lower(), sign)
                    label.setdefault(key, q.strip())
                    score[key][name].append(s)
                    if (key, name) not in proof:
                        sent = proof_sentence(answer, brand, q)
                        if sent:
                            proof[(key, name)] = (sent, r["_engine"], r["_day"], r.get("prompt"))
    rows = []
    for key, per in score.items():
        mentions = sum(len(v) for v in per.values())
        mine = [s for k, v in per.items() if k.startswith("YOU:") for s in v]
        rivals = {k: v for k, v in per.items() if not k.startswith("YOU:")}
        my = sum(mine) / len(mine) if mine else None
        best = max(rivals.items(), key=lambda kv: sum(kv[1]) / len(kv[1]), default=None)
        rows.append((mentions, key, my, best))
    scope = "all brands" if a.all_brands else "you vs locked competitors"
    print(f"perception ({scope}); score = RankWatch attribute score, n = answers carrying it")
    print("quality | +/- | n | your score | best rival (score) | verdict")
    for mentions, key, my, best in sorted(rows, key=lambda x: -x[0])[: a.top]:
        bs = sum(best[1]) / len(best[1]) if best else None
        b = f"{best[0]} ({bs:.0f})" if best else "-"
        if key[1] > 0:
            verdict = "RIVAL LEADS" if (bs or 0) > (my or 0) else ("you lead" if my is not None else "-")
        else:
            verdict = "WEAKNESS: YOURS" if my is not None else "weakness: rival's"
        print(f"  {label[key]} | {'+' if key[1] > 0 else '-'} | {mentions} | {'-' if my is None else f'{my:.0f}'} | {b} | {verdict}")
    print("\nproof (answer sentence) for rival-led qualities and your weaknesses:")
    for mentions, key, my, best in sorted(rows, key=lambda x: -x[0]):
        if key[1] > 0 and best and (sum(best[1]) / len(best[1])) > (my or 0):
            who = best[0]
        elif key[1] < 0 and my is not None:
            who = next((k for k in score[key] if k.startswith("YOU:")), None)
        else:
            continue
        if who and (key, who) in proof:
            sent, eng, day, prompt = proof[(key, who)]
            print(f'  {label[key]} → {who.replace("YOU:", "you/")}: "{sent}" ({eng}, {day}; prompt: {prompt})')


def cmd_answers(a):
    recs = load(a.file)
    sel = []
    for r in recs:
        p = (r.get("prompt") or "").lower()
        if a.branded and a.branded.lower() not in p:
            continue
        if a.prompt and a.prompt.lower() not in p:
            continue
        sel.append(r)
    for r in sel[: a.limit]:
        run = r["run"]
        print(f"=== {r['_engine']} {r['_day']} model={run.get('model_name')} :: {r.get('prompt')}")
        print((run.get("answer_markdown") or run.get("answer_preview") or "")[:4000])
        print("citations:")
        for c in run.get("citations", [])[:15]:
            flag = "OWNED" if c.get("is_owned") else ("you" if c.get("supports_you") else "")
            print(f"  [{c.get('citation_rank')}] {c.get('url')} {c.get('category_label', '')} {flag}")
    print(f"\n{len(sel)} answers matched; showed {min(len(sel), a.limit)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("login", help="open RankWatch: sign up or log in, create an API key, copy it")
    c.add_argument("--api-key", action="store_true", help=argparse.SUPPRESS)   # older docs: same as plain login
    c.add_argument("--from-file", help="read the key from this file instead of the clipboard")
    c.add_argument("--stdin", action="store_true", help="read the key from standard input")
    c.add_argument("--timeout", type=int, default=900, help="seconds to wait for a copied key")
    c.add_argument("--no-browser", action="store_true", help="print the link instead of opening a browser")
    c.add_argument("--read-only", action="store_true", help="accept a read-only key")
    c.set_defaults(fn=cmd_login)
    sp.add_parser("logout").set_defaults(fn=cmd_logout)
    sp.add_parser("whoami").set_defaults(fn=cmd_whoami)
    sp.add_parser("projects").set_defaults(fn=cmd_projects)
    sp.add_parser("setup-info").set_defaults(fn=cmd_setup_info)
    c = sp.add_parser("home", help="signed-in check: account, credits, slots, projects newest first, and the exact first message")
    c.add_argument("--json", action="store_true"); c.set_defaults(fn=cmd_home)
    c = sp.add_parser("quote", help="the exact cost message for a first project (free read)")
    c.add_argument("--prompts", type=int, required=True); c.set_defaults(fn=cmd_quote)
    c = sp.add_parser("create-project"); c.add_argument("--ws", required=True); c.add_argument("spec")
    c.add_argument("--max-prompts", type=int, help="override the prompt limit (default 10, or RW_MAX_PROMPTS)")
    c.add_argument("--engines", help="override the allowed engines (default CHATGPT, or RW_ENGINES), comma-separated")
    c.add_argument("--own-site", "--confirmed", dest="own_site", action="store_true",
                   help="the user confirmed this exact domain (a platform domain or a subdomain) is the one to check")
    c.set_defaults(fn=cmd_create_project)
    c = sp.add_parser("website"); c.add_argument("website", help="the website exactly as the user typed it")
    c.add_argument("--own-site", "--confirmed", dest="own_site", action="store_true",
                   help="the user confirmed this exact domain (a platform domain or a subdomain) is the one to check")
    c.set_defaults(fn=cmd_website)
    c = sp.add_parser("set-rivals"); c.add_argument("--ws", required=True); c.add_argument("--project", required=True)
    c.add_argument("--context", action="append"); c.add_argument("brands", nargs="+")
    c.set_defaults(fn=cmd_set_rivals)
    c = sp.add_parser("status"); c.add_argument("--ws", required=True); c.add_argument("--project", required=True)
    c.set_defaults(fn=cmd_status)
    c = sp.add_parser("watch", help="progress bar until every answer is in; retries stuck prompts, then skips them")
    c.add_argument("--ws", required=True); c.add_argument("--project", required=True)
    c.add_argument("--every", type=int, default=10, help="seconds between checks (free reads); default 10")
    c.add_argument("--stall", type=int, default=300,
                   help="a prompt is stuck when nothing has come out for this many seconds; default 300")
    c.add_argument("--max-tries", type=int, default=5, help="tries per prompt, first run included, before skipping; default 5")
    c.add_argument("--open", action="store_true", help="open the progress page (refreshes every 10 s) in the browser")
    c.add_argument("--title", help="title for the progress page, e.g. the project name")
    c.add_argument("--until-change", action="store_true",
                   help="for chat updates: return as soon as the count changes (or after --max-wait); run again to continue")
    c.add_argument("--last", type=int, default=-1, help="with --until-change: the count already shown")
    c.add_argument("--max-wait", type=int, default=240, help="with --until-change: return after this many seconds anyway")
    c.add_argument("--timeout", type=int, default=3600, help="stop watching after this many seconds")
    c.set_defaults(fn=cmd_watch)
    c = sp.add_parser("call"); c.add_argument("method"); c.add_argument("path"); c.add_argument("body", nargs="?")
    c.add_argument("--write", action="store_true", help="send an Idempotency-Key (needed by POST writes)")
    c.set_defaults(fn=cmd_call)
    c = sp.add_parser("collect")
    for k in ("--ws", "--project", "--start", "--end"):
        c.add_argument(k, required=True)
    c.add_argument("--context", action="append", required=True)
    c.add_argument("--out")
    c.add_argument("--workers", type=int, default=4)
    c.set_defaults(fn=cmd_collect)
    for name, fn in (("baseline", cmd_baseline), ("gap", cmd_gap), ("sources", cmd_sources),
                     ("perception", cmd_perception), ("answers", cmd_answers), ("ads", cmd_ads),
                     ("checks", cmd_checks), ("zero", cmd_zero)):
        c = sp.add_parser(name); c.add_argument("file"); c.set_defaults(fn=fn)
        if name == "checks":
            c.add_argument("--brand", help="extra brand names, comma-separated")
            c.add_argument("--domain", help="brand domain: test whether it resolves from this network")
        if name == "zero":
            c.add_argument("--personas", help="file: 'persona | keyword, keyword | high|medium|low' per line")
            c.add_argument("--catalog", help="same catalog file as gap")
        if name in ("sources", "perception"):
            c.add_argument("--top", type=int, default=25)
        if name == "sources":
            c.add_argument("--without-you", action="store_true",
                           help="with --by-page: count only answers that don't name you")
            c.add_argument("--by-page", action="store_true",
                           help="one row per cited page: type (help, pricing, home…), answers, answers without you, copies")
            c.add_argument("--domain-match", help="regex: only pages on matching domains, e.g. 'semrush|seranking'")
        if name == "perception":
            c.add_argument("--all-brands", action="store_true", help="compare against every brand, not just locked competitors")
        if name == "baseline":
            c.add_argument("--brand")
        if name == "gap":
            c.add_argument("--catalog", help="file: 'keyword, keyword | yes|no|partial | evidence' per line")
        if name == "answers":
            c.add_argument("--branded"); c.add_argument("--prompt"); c.add_argument("--limit", type=int, default=5)
    c = sp.add_parser("pages")
    c.add_argument("file")
    c.add_argument("--topic", help="RankWatch topic name, exact")
    c.add_argument("--match", help="regex on the prompt text, e.g. 'breast pump'")
    c.add_argument("--domain", help="brand domain, to mark own pages")
    c.add_argument("--brand", help="brand terms for the spec, comma-separated")
    c.add_argument("--spec-out", help="write a page_check.py spec skeleton")
    c.set_defaults(fn=cmd_pages)
    c = sp.add_parser("catalog-check")
    c.add_argument("sitemap", help="brand sitemap or sitemap index URL")
    c.add_argument("--terms", required=True, help="comma-separated product terms from lost prompts")
    c.set_defaults(fn=cmd_catalog_check)
    c = sp.add_parser("shopping")
    for k in ("--ws", "--project", "--context", "--start", "--end"):
        c.add_argument(k, required=True)
    c.add_argument("--view", default="overview",
                   choices=["overview", "gaps", "retailer-presence-mix", "product-leaders", "strategy"])
    c.set_defaults(fn=cmd_shopping)
    c = sp.add_parser("gap-api")
    for k in ("--ws", "--project", "--context", "--start", "--end", "--brands"):
        c.add_argument(k, required=True)
    c.add_argument("--bucket", default="you_lag", choices=["all", "you_lag", "you_lead", "contested", "sentiment_behind"])
    c.set_defaults(fn=cmd_gap_api)
    a = ap.parse_args()
    try:
        a.fn(a)
    except RuntimeError as e:
        msg = str(e)
        hint = ""
        if " 403" in msg or "FORBIDDEN" in msg.upper() or "scope" in msg.lower():
            hint = ("\nYour sign-in doesn't allow this. Run  rw.py login  again and choose Read & write all.")
        elif " 401" in msg or "rejected" in msg.lower():
            hint = "\nYour sign-in has expired or was revoked. Run  rw.py login  again."
        sys.exit("RankWatch: " + msg[:400] + hint)
    except OSError as e:
        sys.exit(f"Couldn't open {getattr(e, 'filename', '') or 'a file'}: {e.strerror or e}")


if __name__ == "__main__":
    main()
