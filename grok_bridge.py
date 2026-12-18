#!/usr/bin/env python3
"""Grok bridge: the VPS Chief of Staff's line to the Grok Bot side (stdlib only).
Used through cosctl.py:
  cosctl.py grok-fetch '<json>' | --user H [--limit N] | --post-ids a,b | --query Q | --conversation-id ID
                       | --replies-to ID | --since T --until T --max-results N   [--dry-run] [--wait [--timeout S]]
  cosctl.py grok-ask <teammate> "<message>" [--waiting] [--wait [--timeout S]]
  cosctl.py grok-inbox [--wait <id> --timeout 300] [--show <id>] [--list]
  cosctl.py grok-cold-bundle [--target 30] [--max-age-h 12] [--max-api-reads 50] [--max-thread-candidates 75]
                       [--replies-per-thread 6] [--lanes FILE] [--extra-exclude FILE] [--followup FILE] [--dry-run]
                       [--wait [--timeout S]]
                       one cold_hunt_bundle request (Option B, docs/briefs/2026-12-14-option-b-cold-bundle.md)
  cosctl.py grok-request <id>          read one staged request back, read-only
  grok_bridge.py resolve <id>          the same resolver without cosctl
Read-only for X. It never posts, replies, likes or DMs, and the teammates it reaches don't either.
URL and token are read at run time from ~/.config/x-creation/grok_bridge_webhook_url and
grok_bridge_webhook_secret (mode 600, outside every repo); neither is ever printed, logged or put on a command line.
Results land in ~/cos-agent/inbox/grok/<id>.json as {id, kind, ok, fetched_at, query, data, error}.
An x_fetch or cold_hunt_bundle request is first written whole to state/grok-requests/<id>.json (mode 0400) and
then only its id is POSTed, so Grok always reads the complete request (docs/briefs/2026-12-15-bridge-id.md)."""
from __future__ import annotations

import json, math, os, re, secrets, stat, sys, time, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import grok_bundle_adapter

DIR = Path(__file__).resolve().parent
INBOX = DIR / "inbox" / "grok"
LOG = DIR / "state" / "grok-bridge-requests.jsonl"
CONF = Path(os.path.expanduser("~/.config/x-creation"))
MAX_PER_HOUR = 60
MAX_MESSAGE = 8000
TIMEOUT_S = 30
TEAMMATES = ["X Writer", "Copy Humanizer", "X Visual Studio", "X CMO", "X Researcher", "X Competitor Watch",
             "X Hook Lab", "X Idea Bank", "COO", "Chief of Staff"]
FETCH_KEYS = ("post_ids", "user", "query", "conversation_id", "replies_to", "since", "until", "max_results", "limit")
ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
# Cold hunt bundle (Option B). One request per hunt; the Grok routine fetches and applies Gate 1 in that run.
# Docs: docs/briefs/2026-12-14-option-b-cold-bundle.md (shared wire contract v1) and rules/cold-reply-search.md.
COLD_KIND = "cold_hunt_bundle"
COLD_LIMIT = 512  # whole X query string, the documented 512-character API limit
COLD_MAX_RESULTS = 100
COLD_REPLIES_MAX = 6  # cold_hunt_helper samples [:6] (helper line 780); greedy packer assumes no more
COLD_WATCH_GROUP_MAX = 10  # balanced watchlist search groups; larger groups crowd out their own terms
COLD_FILTERS = "-is:retweet -is:reply lang:en"
COLD_NEGATIVES = ('-"github repos" -"github repositories" -"github projects" -"ai tools" '
                  '-"open source tools" -"tools for"')
COLD_SUFFIX = " " + COLD_FILTERS + " " + COLD_NEGATIVES
COLD_BREAKOUT_LIST_ID = "2126784361575899343"  # rules/reply-bot/breakout-list.md, read as a List once
COLD_MANUAL_QUERY = "from:Ali_Homsi is:reply"
COLD_ALI_HANDLE = "Ali_Homsi"
COLD_OFF_NICHE_HANDLES = ["ai_screening", "ali_homsi", "armandaspuckus", "jbfinancebull", "offxaii"]
COLD_EXTRA_OFF_NICHE_HANDLES = ["chadappdev"]  # cold-only: idea_roster keeps its existing eligibility
COLD_WATCHLIST = DIR / "rules" / "competitors" / "watchlist.md"
COLD_LANES = DIR / "rules" / "reply-bot" / "lanes.json"
COLD_SNAPSHOT = DIR / "rules" / "reply-bot" / "cold-reply-exclusions-2026-12-06.json"
COLD_PUSHED = DIR / "state" / "cold-pushed-exclusions.json"
HANDLE_RE = re.compile(r"^[A-Za-z0-9_]{1,15}$")
TWEET_ID_RE = re.compile(r"^[0-9]{5,25}$")

# Request-by-id staging (Ali, Dec 15, 2026): the full request sits in a private immutable file, the wire gets an id.
REQ_DIR = DIR / "state" / "grok-requests"
REQ_ID_RE = re.compile(r"^vps-[A-Za-z0-9_-]{1,76}$")
STAGED_KINDS = ("x_fetch", COLD_KIND)
COLD_MAX_API_READS = 50  # default gate1 cap for one cold_hunt_bundle run (--max-api-reads overrides)
COLD_FOLLOWUP_SCHEMA = "vps.cold_followup.v1"
COLD_FOLLOWUP_BATCH = COLD_MAX_RESULTS  # post ids per followup.post_batches entry
COLD_THREAD_SUFFIX = " is:reply"
COLD_THREAD_TIERS = ((1, 5, 6), (6, 14, 3), (15, None, 1))  # replies low, high, per query
# Post ideation v2 raw acquisition (docs/briefs/2026-12-15-post-ideation-v2.md, section 1).
IDEA_PRIMARY_HANDLES = ("poteto", "bcherny", "karpathy", "0xMorlex", "Denche2005", "ryangrowthh",
                        "stanleybystan", "tobiadonadon_", "April_Wangtong")
IDEA_MIN_ACCOUNTS = 20
IDEA_GROUP_MAX = 10
IDEA_FORMAT_GROUPS = (
    ('"Grok Bot"', '"Grok agents"'),
    ('"AI agent workflow"', '"agent setup"'),
    ('"X growth"', '"small creators"'),
    ('"Claude Code"', '"coding agents"', "Codex"),
)
IDEA_POP_PRODUCTS = '("Grok Bot" OR "Claude Code" OR Codex OR "X growth")'
IDEA_POP_ACTIONS = '(launch OR audit OR update OR broken OR workflow)'
IDEA_POP_DEMO_MODELS = '(Astra OR "GPT-6.3" OR Claude OR Opus OR Gemini OR Grok OR Codex)'
IDEA_POP_DEMO_SIGNALS = '(demo OR viral OR insane OR wild OR tested)'
IDEA_POP_TREND_TOPICS = '(AI OR "vibe coding" OR "vibe coded" OR "AI agent" OR indie)'
IDEA_POP_TREND_SIGNALS = '(viral OR "going viral" OR "just dropped" OR insane)'
IDEA_LIST_KEY = "idea_list_01"
IDEA_VISUAL_KEY = "idea_visual_01"
IDEA_VISUAL_QUERY = '(builder OR "Grok Bot" OR "AI agent" OR "X growth") has:images'


def _read(name, conf=None):
    try:
        v = ((conf or CONF) / name).read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return v or None


def new_id(now=None):
    return "vps-" + (now or datetime.now()).strftime("%Y%m%dT%H%M%S") + "-" + secrets.token_hex(2)


def _recent_count(now_ts, log=None):
    log = log or LOG
    n = 0
    try:
        for line in log.read_text(encoding="utf-8").splitlines():
            try:
                if now_ts - json.loads(line).get("ts", 0) < 3600:
                    n += 1
            except ValueError:
                continue
    except OSError:
        pass
    return n


def _log(entry, log=None):
    log = log or LOG
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def send(payload, conf=None, opener=urllib.request.urlopen, log=None, now_ts=None, log_kind=None,
         req_dir=None):
    """POST one payload. Returns (ok, line). Never raises, never returns the URL or token.

    A full x_fetch or cold_hunt_bundle is never posted inline: it is routed to send_staged, which stages the whole
    request and puts only its id on the wire. The ID-only body send_staged then posts carries no kind, so this
    never recurses. log_kind lets a thin {"id": ...} body log the true request kind, so the log stays readable.
    """
    if isinstance(payload, dict) and payload.get("kind") in STAGED_KINDS:
        return send_staged(payload, conf=conf, opener=opener, log=log, now_ts=now_ts, req_dir=req_dir)
    now_ts = now_ts or time.time()
    url, token = _read("grok_bridge_webhook_url", conf), _read("grok_bridge_webhook_secret", conf)
    if not url or not token:
        return False, "grok bridge: not configured (~/.config/x-creation/grok_bridge_webhook_url / _secret)"
    n = _recent_count(now_ts, log)
    if n >= MAX_PER_HOUR:
        return False, f"grok bridge: rate guard, {n} requests in the last hour (max {MAX_PER_HOUR}); each one wakes a Grok run"
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Content-Type": "application/json", "Authorization": "Bearer " + token, "User-Agent": "cos-agent"})
    code, err = None, None
    try:
        with opener(req, timeout=TIMEOUT_S) as resp:
            code = resp.status
    except urllib.error.HTTPError as e:
        code = e.code
    except TimeoutError:
        err = "timeout"
    except Exception as e:  # noqa: BLE001 report the class only, its text can hold the URL
        err = type(e).__name__
    _log({"ts": now_ts, "at": datetime.fromtimestamp(now_ts).isoformat(timespec="seconds"), "id": payload.get("id"),
          "kind": log_kind or payload.get("kind"), "to": payload.get("to"), "http": code, "err": err}, log)
    if err:
        return False, f"grok bridge: POST failed ({err}) id={payload.get('id')}"
    if 200 <= code < 300:
        return True, f"grok bridge: POST accepted HTTP {code} id={payload.get('id')} -> {INBOX}/{payload.get('id')}.json"
    return False, f"grok bridge: POST rejected HTTP {code} id={payload.get('id')}"


def _staged_identity(payload):
    """(id, kind) for a request that may be staged. Refuses every other shape."""
    if not isinstance(payload, dict):
        raise ValueError("the request payload must be a JSON object")
    rid = payload.get("id")
    if not isinstance(rid, str) or not REQ_ID_RE.fullmatch(rid):
        raise ValueError("the request id is not a safe staged-request id")
    kind = payload.get("kind")
    if kind not in STAGED_KINDS:
        raise ValueError("only x_fetch and cold_hunt_bundle requests are staged")
    return rid, kind


def _open_req_dir(req_dir=None, create=False):
    """Open the private staged-request directory as a no-follow descriptor: (fd, path).

    The directory is resolved once per operation from that descriptor, and every file is then reached relative to
    it. A symlink, a non-directory, a directory owned by another user, or one readable by group/other is refused;
    create only ever makes a missing directory 0700, so a read never creates anything.
    """
    d = Path(req_dir) if req_dir is not None else REQ_DIR
    if create and not d.exists() and not d.is_symlink():
        try:
            d.mkdir(mode=0o700, parents=True, exist_ok=True)
        except OSError:
            raise ValueError("the staged-request directory could not be created")
    flags = (os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
             | getattr(os, "O_NONBLOCK", 0))
    try:
        fd = os.open(d, flags)
    except FileNotFoundError:
        raise ValueError("there is no staged-request directory")
    except OSError as e:
        raise ValueError(f"the staged-request directory cannot be opened ({type(e).__name__})")
    try:
        st = os.fstat(fd)
        if not stat.S_ISDIR(st.st_mode):
            raise ValueError("the staged-request path is not a directory")
        if st.st_uid != os.geteuid():
            raise ValueError("the staged-request directory is not owned by this user")
        if st.st_mode & 0o077:
            raise ValueError("the staged-request directory is not private (needs mode 0700)")
    except ValueError:
        os.close(fd)
        raise
    except OSError:
        os.close(fd)
        raise ValueError("the staged-request directory is not statable")
    return fd, d


def stage_request(payload, req_dir=None):
    """Write the complete request once, private and immutable, and return its path. Never overwrites."""
    rid, _kind = _staged_identity(payload)
    try:
        data = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("the request cannot be encoded as JSON") from exc
    dir_fd, d = _open_req_dir(req_dir, create=True)
    name = rid + ".json"
    tmp = ".%s.%d.%s.tmp" % (rid, os.getpid(), secrets.token_hex(4))
    flags = (os.O_WRONLY | os.O_CREAT | os.O_EXCL
             | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    created = False
    try:
        try:
            os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
            raise ValueError(f"staged request {rid} already exists; refusing to overwrite")
        except FileNotFoundError:
            pass
        try:
            tfd = os.open(tmp, flags, 0o600, dir_fd=dir_fd)
            created = True
        except FileExistsError:
            raise ValueError("a temporary staged file already exists; refusing to overwrite")
        try:
            with os.fdopen(tfd, "wb") as f:
                tfd = -1
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
                os.fchmod(f.fileno(), 0o400)
        finally:
            if tfd >= 0:
                os.close(tfd)
        os.link(tmp, name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)  # no-clobber commit
    finally:
        if created:  # only a temp file this call actually made is ever removed
            try:
                os.unlink(tmp, dir_fd=dir_fd)
            except OSError:
                pass
        os.close(dir_fd)
    return d / name


def send_staged(payload, conf=None, opener=urllib.request.urlopen, log=None, now_ts=None,
                req_dir=None, sender=None):
    """Stage the full request, then POST only {"id": rid}. Never falls back to an inline body.

    With the real transport the config preflight and the hourly rate guard run BEFORE staging, so a refused call
    leaves no orphan file. A staging refusal sends nothing. sender is a test double for the transport.
    """
    try:
        rid, kind = _staged_identity(payload)
    except ValueError as e:
        return False, f"grok bridge: refused, {e}"
    now_ts = now_ts or time.time()
    if sender is None:
        url, token = _read("grok_bridge_webhook_url", conf), _read("grok_bridge_webhook_secret", conf)
        if not url or not token:
            return False, "grok bridge: not configured (~/.config/x-creation/grok_bridge_webhook_url / _secret)"
        n = _recent_count(now_ts, log)
        if n >= MAX_PER_HOUR:
            return False, (f"grok bridge: rate guard, {n} requests in the last hour (max {MAX_PER_HOUR}); "
                           "each one wakes a Grok run")
    try:
        path = stage_request(payload, req_dir)
    except ValueError as e:
        return False, f"grok bridge: refused to stage the request: {e}"
    except OSError as e:
        return False, f"grok bridge: could not stage the request ({type(e).__name__})"
    print(f"grok bridge: request staged {path}")
    body = {"id": rid}
    if sender is not None:
        return sender(body)
    return send(body, conf, opener, log, now_ts, log_kind=kind)


def read_staged_request(rid, req_dir=None):
    """Read one staged request by id. Read-only, no-follow, regular and private file only.

    Raises ValueError on a malformed id, a missing or non-private file, a symlink, bad JSON, a mismatched id
    or a kind that is never staged.
    """
    if not isinstance(rid, str) or not REQ_ID_RE.fullmatch(rid):
        raise ValueError("not a staged-request id")
    dir_fd, _d = _open_req_dir(req_dir, create=False)  # read-only: never creates a directory
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(rid + ".json", flags, dir_fd=dir_fd)
    except FileNotFoundError:
        os.close(dir_fd)
        raise ValueError("there is no staged request with that id")
    except OSError as e:
        os.close(dir_fd)
        raise ValueError(f"the staged request cannot be opened ({type(e).__name__})")
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError("the staged request is not a regular file")
        if st.st_uid != os.geteuid():
            raise ValueError("the staged request is not owned by this user")
        if st.st_mode & 0o077:
            raise ValueError("the staged request is not private (needs mode 0400)")
        with os.fdopen(fd, "r", encoding="utf-8") as f:
            fd = -1
            text = f.read()
    finally:
        if fd >= 0:
            os.close(fd)
        os.close(dir_fd)
    try:
        doc = json.loads(text)
    except ValueError:
        raise ValueError("the staged request is not valid JSON")
    if not isinstance(doc, dict) or doc.get("id") != rid:
        raise ValueError("the staged request does not match its id")
    if doc.get("kind") not in STAGED_KINDS:
        raise ValueError("the staged request kind is not a staged kind")
    return doc


def request_cmd(rest, req_dir=None):
    """cosctl.py grok-request <id>: print one staged request. 2 on bad args or id, 3 on a refused read."""
    if len(rest) != 1:
        print("usage: cosctl.py grok-request <id>   (or: grok_bridge.py resolve <id>)"); return 2
    rid = rest[0]
    if not isinstance(rid, str) or not REQ_ID_RE.fullmatch(rid):
        print("grok-request: refused, that is not a staged-request id"); return 2
    try:
        doc = read_staged_request(rid, req_dir)
    except ValueError as e:
        print(f"grok-request: {e}"); return 3
    print(json.dumps(doc, indent=1)); return 0


def result_path(i):
    return INBOX / (i + ".json")


def wait_result(i, timeout=300, poll=5):
    if not ID_RE.match(i):
        return None, "bad id"
    end = time.time() + timeout
    while True:
        p = result_path(i)
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8")), None
            except ValueError:
                pass  # half-written is impossible (temp + mv), but retry once anyway
        if time.time() >= end:
            return None, f"no result for {i} after {timeout}s (async; check again later with grok-inbox --wait {i})"
        time.sleep(poll)


def _flags(rest):
    """Split rest into (positional, {flag: value|True})."""
    pos, fl, i = [], {}, 0
    while i < len(rest):
        t = rest[i]
        if t.startswith("--"):
            k = t[2:]
            if k in ("waiting", "wait", "list", "dry-run") and not (k == "wait" and i + 1 < len(rest) and ID_RE.match(rest[i + 1]) and rest[i + 1].startswith("vps-")):
                fl[k] = True
            elif i + 1 < len(rest):
                fl[k] = rest[i + 1]; i += 1
            else:
                fl[k] = True
        else:
            pos.append(t)
        i += 1
    return pos, fl


def build_fetch(pos, fl):
    fetch = {}
    if pos and pos[0].lstrip().startswith("{"):
        try:
            fetch = json.loads(pos[0])
        except ValueError:
            return None, "grok-fetch: the JSON argument does not parse"
    elif pos and Path(pos[0]).is_file():
        try:
            fetch = json.loads(Path(pos[0]).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None, "grok-fetch: the file is not valid JSON"
    for k, v in fl.items():
        key = k.replace("-", "_")
        if key in FETCH_KEYS and v is not True:
            if key == "post_ids":
                v = [x for x in str(v).split(",") if x]
            elif key in ("max_results", "limit"):
                try:
                    v = int(v)
                except ValueError:
                    return None, f"grok-fetch: --{k} must be a number"
            fetch[key] = v
    if not isinstance(fetch, dict) or not fetch:
        return None, "usage: cosctl.py grok-fetch '<json>' | --user H --limit 3 | --post-ids a,b | --query Q | --conversation-id ID | --replies-to ID"
    return fetch, None


def _finish(ok, line, rid, fl):
    print(line)
    if not ok:
        return 2
    if fl.get("wait"):
        try:
            tmo = int(fl.get("timeout", 300))
        except (TypeError, ValueError):
            tmo = 300
        res, err = wait_result(rid, tmo)
        if err:
            print(err); return 3
        print(json.dumps(res, indent=1)[:6000])
    return 0


def fetch_cmd(rest):
    pos, fl = _flags(rest)
    dry = bool(fl.pop("dry-run", False))
    if dry and fl.get("wait"):
        print("grok-fetch: --dry-run and --wait cannot be combined (a dry run sends nothing)"); return 2
    fetch, err = build_fetch(pos, fl)
    if err:
        print(err); return 2
    rid = new_id()
    payload = {"id": rid, "kind": "x_fetch", "fetch": fetch}
    if dry:
        print(json.dumps(payload, indent=1)); return 0
    ok, line = send_staged(payload)
    return _finish(ok, line, rid, fl)


def ask_cmd(rest):
    pos, fl = _flags(rest)
    if len(pos) < 2:
        print('usage: cosctl.py grok-ask <teammate> "<message>" [--waiting] [--wait [--timeout S]]\nteammates: ' + ", ".join(TEAMMATES)); return 2
    to, msg = pos[0], " ".join(pos[1:]).strip()
    match = [t for t in TEAMMATES if t.lower() == to.lower()]
    if not match:
        print(f"grok-ask: unknown teammate {to!r}; use one of: " + ", ".join(TEAMMATES)); return 2
    if not msg or len(msg) > MAX_MESSAGE:
        print(f"grok-ask: message must be 1 to {MAX_MESSAGE} characters"); return 2
    rid = new_id()
    ok, line = send({"id": rid, "kind": "message", "to": match[0], "message": msg, "waiting": bool(fl.get("waiting"))})
    return _finish(ok, line, rid, fl)


def inbox_cmd(rest):
    pos, fl = _flags(rest)
    INBOX.mkdir(parents=True, exist_ok=True)
    wid = fl.get("wait") if isinstance(fl.get("wait"), str) else (pos[0] if pos and fl.get("wait") else None)
    if wid:
        try:
            tmo = int(fl.get("timeout", 300))
        except (TypeError, ValueError):
            tmo = 300
        res, err = wait_result(wid, tmo)
        if err:
            print(err); return 3
        print(json.dumps(res, indent=1)); return 0
    if fl.get("show"):
        p = result_path(str(fl["show"])) if ID_RE.match(str(fl["show"])) else None
        if not p or not p.exists():
            print("no such result"); return 3
        print(p.read_text(encoding="utf-8")); return 0
    files = sorted(INBOX.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        print("grok inbox: empty"); return 0
    for p in files[:30]:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            print(f"{p.stem}  kind={d.get('kind')} ok={d.get('ok')} fetched_at={d.get('fetched_at')} err={d.get('error')}")
        except ValueError:
            print(f"{p.stem}  (unreadable)")
    return 0


def _bundle_options(options):
    """Validate the numeric bundle options, keeping --target as local progress metadata only (never transmitted)."""
    o = dict(options or {})
    target = o.get("target", 30)
    if isinstance(target, bool) or not isinstance(target, int) or target < 1:
        raise ValueError("target must be a whole number of at least 1")
    maxt = o.get("max_thread_candidates", 75)
    if isinstance(maxt, bool) or not isinstance(maxt, int) or maxt < 1:
        raise ValueError("max thread candidates must be a whole number of at least 1")
    rpt = o.get("replies_per_thread", COLD_REPLIES_MAX)
    if isinstance(rpt, bool) or not isinstance(rpt, int) or not 1 <= rpt <= COLD_REPLIES_MAX:
        raise ValueError(f"replies per thread must be between 1 and {COLD_REPLIES_MAX}")
    age = o.get("max_age_h", 12)
    if isinstance(age, bool) or not isinstance(age, (int, float)) or not math.isfinite(float(age)) or age <= 0:
        raise ValueError("max age must be a positive finite number of hours")
    age = int(age) if float(age).is_integer() else float(age)
    reads = o.get("max_api_reads", COLD_MAX_API_READS)
    if isinstance(reads, bool) or not isinstance(reads, int) or reads < 1:
        raise ValueError("max api reads must be a whole number of at least 1")
    return {"target": target, "max_age_h": age, "max_thread_candidates": maxt, "replies_per_thread": rpt,
            "max_api_reads": reads}


def parse_watchlist(text):
    """Pure: the leading @handle roster of every watchlist bullet, deduped case-insensitively.

    Only the roster at the start of a bullet counts, so @grok and other mentions inside the prose are ignored.
    One bullet may carry several comma-separated handles (watchlist.md line 27). Sorted by lowercase, spelling kept.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("watchlist.md is empty")
    out, seen = [], set()
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith(("- ", "* ")):
            continue
        body = s[2:].strip()
        while body.startswith("@"):
            m = re.match(r"@([A-Za-z0-9_]{1,15})(?![A-Za-z0-9_])", body)
            if not m:
                break
            h = m.group(1)
            if h.lower() not in seen:
                seen.add(h.lower())
                out.append(h)
            rest = body[m.end():].lstrip(" ,")
            if not rest.startswith("@"):
                break
            body = rest
    if not out:
        raise ValueError("watchlist.md has no @handle bullet")
    return sorted(out, key=lambda h: h.lower())


def _strip_common_filters(query):
    """Remove only the repeated terminal `-is:retweet -is:reply lang:en`, leaving the clause intact."""
    s = str(query).strip()
    changed = True
    while changed and s:
        changed = False
        for t in ("lang:en", "-is:reply", "-is:retweet"):
            if s == t:
                s = ""; changed = True; break
            if s.endswith(" " + t):
                s = s[: -len(t) - 1].rstrip(); changed = True; break
    return s


def parse_lanes(lanes):
    """Pure: active lanes as (id, clauses) in stable priority-desc then file order; clauses keep their ANDs."""
    if not isinstance(lanes, list):
        raise ValueError("lanes.json must be a JSON array")
    rows, seen = [], set()
    for row in lanes:
        if not isinstance(row, dict):
            raise ValueError("lanes.json holds a row that is not an object")
        lid = row.get("id")
        if not isinstance(lid, str) or not lid.strip():
            raise ValueError("lanes.json holds a row without an id")
        lid = lid.strip()
        if lid in seen:
            raise ValueError(f"lanes.json repeats the lane id {lid!r}")
        seen.add(lid)
        if row.get("active") is not True:
            continue
        pr = row.get("priority")
        if pr is None:
            pr = 0
        if isinstance(pr, bool) or not isinstance(pr, (int, float)) or not math.isfinite(float(pr)):
            raise ValueError(f"lane {lid!r} has no usable priority")
        qs = row.get("queries")
        if not isinstance(qs, list) or not qs:
            raise ValueError(f"active lane {lid!r} has no queries")
        clauses = []
        for q in qs:
            if not isinstance(q, str) or not q.strip():
                raise ValueError(f"lane {lid!r} has an empty query")
            core = _strip_common_filters(q)
            if not core:
                raise ValueError(f"lane {lid!r} has a query that is only common filters")
            clauses.append(core)
        rows.append((pr, lid, clauses))
    if not rows:
        raise ValueError("lanes.json has no active lane")
    rows.sort(key=lambda r: -r[0])  # stable: ties keep file order
    return [(lid, clauses) for _, lid, clauses in rows]


def pack_queries(terms, suffix, wrap=True):
    """Pure greedy packer: wrap terms until the complete query would exceed 512 characters.

    Each returned string is `(t1 OR t2 ...)` plus the suffix. With wrap every term is parenthesized. A term that
    cannot fit alone is refused, never shortened; a term that overflows goes to the next group instead.
    """
    if not isinstance(terms, list):
        raise ValueError("query terms must be a list")
    clean = []
    for t in terms:
        if not isinstance(t, str) or not t.strip():
            raise ValueError("a query term is empty")
        clean.append(t.strip())
    if not clean:
        raise ValueError("there is nothing to pack")
    suffix = suffix or ""

    def group(parts):
        return "(" + " OR ".join(f"({p})" if wrap else p for p in parts) + ")" + suffix

    groups, cur = [], []
    for t in clean:
        if len(group(cur + [t])) <= COLD_LIMIT:
            cur.append(t)
            continue
        if not cur:
            raise ValueError(f"a term cannot fit in {COLD_LIMIT} characters: {t[:40]!r}")
        groups.append(cur)
        cur = [t]
        if len(group(cur)) > COLD_LIMIT:
            raise ValueError(f"a term cannot fit in {COLD_LIMIT} characters: {t[:40]!r}")
    if cur:
        groups.append(cur)
    return [group(g) for g in groups]


def _strict_tweet_id(raw):
    if isinstance(raw, bool) or not isinstance(raw, (int, str)):
        raise ValueError("a tweet id must be a string or an integer")
    s = str(raw).strip()
    if not TWEET_ID_RE.match(s):
        raise ValueError(f"{raw!r} is not a tweet id")
    return s


def _ids_from_snapshot(doc):
    ids = set()
    if isinstance(doc, dict):
        for v in doc.values():
            if isinstance(v, list):
                for x in v:
                    s = str(x).strip()
                    if s:
                        ids.add(s)
    elif isinstance(doc, list):
        for x in doc:
            s = str(x).strip()
            if s:
                ids.add(s)
    else:
        raise ValueError("the exclusion snapshot must be a JSON object or array")
    return ids


def _ids_from_pushed(doc):
    ids = set()
    if isinstance(doc, dict):
        entries = doc.get("entries")
        if isinstance(entries, list):
            for e in entries:
                if isinstance(e, dict):
                    tid = str(e.get("tweet_id") or "").strip()
                    if tid:
                        ids.add(tid)
        flat = doc.get("tweet_ids")
        if isinstance(flat, list):
            for t in flat:
                s = str(t or "").strip()
                if s:
                    ids.add(s)
    elif isinstance(doc, list):
        for e in doc:
            tid = str(e.get("tweet_id") or "").strip() if isinstance(e, dict) else str(e or "").strip()
            if tid:
                ids.add(tid)
    else:
        raise ValueError("the pushed-exclusions file must be a JSON object or array")
    return ids


def _ids_from_extra(doc):
    """Explicit input, so it must be one of the two documented forms and every id must be well formed."""
    ids = set()
    if isinstance(doc, list):
        for x in doc:
            if isinstance(x, (dict, list)):
                raise ValueError("an extra-exclude array must hold tweet ids")
            ids.add(_strict_tweet_id(x))
        return ids
    if not isinstance(doc, dict):
        raise ValueError("the extra-exclude file must be a JSON object or array")
    if "entries" in doc or "tweet_ids" in doc:
        for key in ("entries", "tweet_ids"):
            if not isinstance(doc.get(key, []), list):
                raise ValueError(f"extra-exclude {key} must be a list")
        for entry in doc.get("entries", []):
            ids.add(_strict_tweet_id(entry.get("tweet_id") if isinstance(entry, dict) else None))
        for tid in doc.get("tweet_ids", []):
            ids.add(_strict_tweet_id(tid))
        return ids
    for v in doc.values():
        if isinstance(v, list):
            for x in v:
                ids.add(_strict_tweet_id(x))
        elif isinstance(v, str) and TWEET_ID_RE.match(v.strip()):
            ids.add(v.strip())
        elif isinstance(v, int) and not isinstance(v, bool):
            ids.add(_strict_tweet_id(v))
    return ids


def bundle_exclude_ids(snapshot, pushed=None, extra=None):
    """Pure: lexical sorted unique union of the read-only snapshot, this machine's pushed list and the extra file."""
    ids = _ids_from_snapshot(snapshot)
    if pushed is not None:
        ids |= _ids_from_pushed(pushed)
    if extra is not None:
        ids |= _ids_from_extra(extra)
    return sorted(ids)


def _followup_ts(value):
    """Aware UTC datetime from an ISO timestamp. Never guesses a timezone, so a malformed value is refused."""
    if not isinstance(value, str):
        raise ValueError("a follow-up created_at is not a timestamp")
    s = value.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        raise ValueError("a follow-up created_at is malformed")
    if dt.tzinfo is None:
        raise ValueError("a follow-up created_at has no timezone")
    return dt.astimezone(timezone.utc)


def _followup_now(now):
    if now is None:
        return datetime.now(timezone.utc)
    if isinstance(now, datetime):
        return now if now.tzinfo else now.replace(tzinfo=timezone.utc)
    return _followup_ts(now)


def _followup_entries(doc, key, want_replies=False):
    """Strictly validated plan entries for one key. Entries are hints, so a bare id is accepted too."""
    rows = doc.get(key)
    if rows is None:
        return []
    if not isinstance(rows, list):
        raise ValueError(f"follow-up {key} must be a list")
    out = []
    for row in rows:
        if isinstance(row, dict):
            entry = {"id": _strict_tweet_id(row.get("id")), "created_at": row.get("created_at")}
            if want_replies:
                replies = row.get("replies")
                if replies is not None:
                    if isinstance(replies, bool) or not isinstance(replies, int) or replies < 0:
                        raise ValueError("a follow-up reply count is not a whole number")
                    entry["replies"] = replies
            src = row.get("source")
            if isinstance(src, str) and src.strip():
                entry["source"] = src.strip()
            if row.get("created_at") is not None:
                _followup_ts(row.get("created_at"))
        elif isinstance(row, (list, bool)) or row is None:
            raise ValueError(f"follow-up {key} holds an entry that is not a tweet id")
        else:
            entry = {"id": _strict_tweet_id(row)}
        out.append(entry)
    return out


def _thread_query(parent_ids):
    return "(" + " OR ".join("conversation_id:" + i for i in parent_ids) + ")" + COLD_THREAD_SUFFIX


def _pack_threads(ids, cap):
    """Greedy groups of at most cap ids whose whole query stays inside 512 characters."""
    groups, cur = [], []
    for tid in ids:
        trial = cur + [tid]
        if len(trial) <= cap and len(_thread_query(trial)) <= COLD_LIMIT:
            cur = trial
            continue
        if cur:
            groups.append(cur)
        cur = [tid]
        if len(_thread_query(cur)) > COLD_LIMIT:
            raise ValueError("a conversation id cannot fit a 512-character thread query")
    if cur:
        groups.append(cur)
    return groups


def plan_followup(followup_doc, exclude_ids=(), max_age_h=12, now=None):
    """Pure: turn a vps.cold_followup.v1 plan into the followup block for the next normal bundle.

    Drops ids already excluded or stale (age_h >= max_age_h when created_at is given), keeps plan order, unions the
    thread parents into the post batches (an unread thread still needs a fresh parent), and packs the threads into
    (conversation_id:A OR ...) is:reply queries under 512 characters. Returns {} when nothing survives.
    """
    if not isinstance(followup_doc, dict):
        raise ValueError("the follow-up file must be a JSON object")
    schema = followup_doc.get("schema")
    if schema is not None and schema != COLD_FOLLOWUP_SCHEMA:
        raise ValueError("the follow-up file has an unknown schema")
    if (isinstance(max_age_h, bool) or not isinstance(max_age_h, (int, float))
            or not math.isfinite(float(max_age_h)) or max_age_h <= 0):
        raise ValueError("max age must be a positive finite number of hours")
    excluded = {str(x).strip() for x in (exclude_ids or ())}
    posts = _followup_entries(followup_doc, "post_ids")
    threads = _followup_entries(followup_doc, "threads", want_replies=True)
    threads += _followup_entries(followup_doc, "thread_ids", want_replies=True)
    now_dt = _followup_now(now)

    def keep(entry):
        if entry["id"] in excluded:
            return False
        created = entry.get("created_at")
        if created is None:
            return True
        entry["age_h"] = (now_dt - _followup_ts(created)).total_seconds() / 3600.0
        return entry["age_h"] < float(max_age_h)

    post_ids, seen, source_by_id = [], set(), {}
    for entry in posts:
        if not keep(entry) or entry["id"] in seen:
            continue
        seen.add(entry["id"])
        post_ids.append(entry["id"])
        if entry.get("source"):
            source_by_id[entry["id"]] = entry["source"]
    kept_threads, thread_by_id = [], {}
    for entry in threads:
        if not keep(entry):
            continue
        tid = entry["id"]
        if tid not in seen:
            seen.add(tid)
            post_ids.append(tid)
        if entry.get("source"):
            source_by_id.setdefault(tid, entry["source"])
        prev = thread_by_id.get(tid)
        if prev is None:
            thread_by_id[tid] = entry
            kept_threads.append(entry)
            continue
        replies = entry.get("replies")
        if isinstance(replies, int) and (not isinstance(prev.get("replies"), int) or replies > prev["replies"]):
            prev["replies"] = replies  # first plan position wins, the largest known count decides the tier

    batches = []
    for n, at in enumerate(range(0, len(post_ids), COLD_FOLLOWUP_BATCH), 1):
        batches.append({"key": f"followup:posts:{n}", "source": "followup",
                        "post_ids": post_ids[at:at + COLD_FOLLOWUP_BATCH]})
    thread_queries = []
    for low, high, cap in COLD_THREAD_TIERS:
        tier = [e["id"] for e in kept_threads
                if isinstance(e.get("replies"), int) and e["replies"] >= low
                and (high is None or e["replies"] <= high)]
        if low == 1:  # 1 to 5 replies, and any thread whose reply count the plan did not carry
            tier += [e["id"] for e in kept_threads if not isinstance(e.get("replies"), int)]
        tier = list(dict.fromkeys(tier))
        for group in _pack_threads(tier, cap):
            thread_queries.append({"key": f"followup:thread:{len(thread_queries) + 1}", "parent_ids": group,
                                   "query": _thread_query(group), "max_results": COLD_MAX_RESULTS})
    block = {}
    if batches:
        block["post_batches"] = batches
    if source_by_id:
        block["source_by_id"] = source_by_id
    if thread_queries:
        block["thread_queries"] = thread_queries
    return block


def build_cold_bundle(rid, watchlist, lanes, exclude_ids, options, followup=None):
    """Pure: the shared wire contract v1 request (kind cold_hunt_bundle). No filesystem, no network, no secrets."""
    if not isinstance(rid, str) or not ID_RE.match(rid):
        raise ValueError("the request id is not a valid bundle id")
    opts = _bundle_options(options)
    if isinstance(watchlist, str):
        handles = parse_watchlist(watchlist)
    elif isinstance(watchlist, (list, tuple)):
        handles = [str(h).strip() for h in watchlist if str(h).strip()]
        if not handles:
            raise ValueError("the watchlist has no handle")
        for h in handles:
            if not HANDLE_RE.match(h):
                raise ValueError(f"{h!r} is not an X handle")
    else:
        raise ValueError("the watchlist must be text or a list of handles")
    if not isinstance(exclude_ids, (list, tuple, set)):
        raise ValueError("exclude ids must be a list")
    exclusions = sorted({str(x).strip() for x in exclude_ids if str(x).strip()})
    lane_rows = parse_lanes(lanes)
    discovery = [{"key": "breakout", "source": "breakout list", "list_id": COLD_BREAKOUT_LIST_ID,
                  "max_results": COLD_MAX_RESULTS}]
    # Balanced watchlist groups: ceil(N/10) contiguous slices in roster order, earlier slices one handle larger.
    group_count = -(-len(handles) // COLD_WATCH_GROUP_MAX)
    base, remainder = divmod(len(handles), group_count)
    n, pos = 0, 0
    for gi in range(group_count):
        size = base + (1 if gi < remainder else 0)
        slice_handles = handles[pos:pos + size]
        pos += size
        for group in pack_queries(["from:" + h for h in slice_handles], COLD_SUFFIX, wrap=False):
            n += 1
            discovery.append({"key": f"watch:{n}", "source": "watchlist.md", "query": group,
                              "max_results": COLD_MAX_RESULTS})
    for lid, clauses in lane_rows:
        for i, group in enumerate(pack_queries(clauses, COLD_SUFFIX, wrap=True), 1):
            discovery.append({"key": f"lane:{lid}:{i}", "source": f"lane:{lid}", "query": group,
                              "max_results": COLD_MAX_RESULTS})
    discovery.append({"key": "manual", "source": "manual", "query": COLD_MANUAL_QUERY,
                      "max_results": COLD_MAX_RESULTS})
    keys = [d["key"] for d in discovery]
    if len(set(keys)) != len(keys):
        raise ValueError("two discovery specs share one key")
    gate1 = {"max_age_h": opts["max_age_h"], "fresh_h": 3, "min_vph": 100, "min_eng": 2, "ratio": 0.3,
             "ratio_window_h": 6, "dead_age_h": 1, "dead_views": 100, "ali_handle": COLD_ALI_HANDLE,
             "off_niche_handles": list(COLD_OFF_NICHE_HANDLES) + list(COLD_EXTRA_OFF_NICHE_HANDLES),
             "max_thread_candidates": opts["max_thread_candidates"],
             "replies_per_thread": opts["replies_per_thread"],
             "max_api_reads": opts["max_api_reads"], "require_full_expansions": True}
    payload = {"id": rid, "kind": COLD_KIND, "discovery": discovery, "exclude_ids": exclusions, "gate1": gate1}
    fol = _clean_followup(followup)
    if fol:
        payload["followup"] = fol
    return payload


def _clean_followup(plan):
    """The followup block, attached only when it actually carries work. None when there is nothing to fetch."""
    if plan is None or plan == {}:
        return None
    if not isinstance(plan, dict):
        raise ValueError("the followup block is malformed")
    batches, queries, sources = plan.get("post_batches") or [], plan.get("thread_queries") or [], \
        plan.get("source_by_id") or {}
    if not isinstance(batches, list) or not isinstance(queries, list) or not isinstance(sources, dict):
        raise ValueError("the followup block is malformed")
    block = {}
    if batches:
        block["post_batches"] = batches
    if sources:
        block["source_by_id"] = sources
    if queries:
        block["thread_queries"] = queries
    return block or None


def _bundle_value(name, raw):
    """Strict command-local value parsing: plain decimal only, no abbreviation, no sign, no exponent."""
    if name == "max-age-h":
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", raw):
            return None, f"cold bundle: --{name} must be a positive number of hours"
        v = float(raw)
        if not math.isfinite(v) or v <= 0:
            return None, f"cold bundle: --{name} must be a positive number of hours"
        return (int(v) if v.is_integer() else v), None
    if not re.fullmatch(r"[0-9]+", raw):
        return None, f"cold bundle: --{name} must be a whole number"
    return int(raw), None


def _parse_bundle_args(rest):
    """Strict parser for grok-cold-bundle: no abbreviations, no stray words, no repeated flags."""
    allowed = ("target", "max-age-h", "max-api-reads", "max-thread-candidates", "replies-per-thread",
               "lanes", "extra-exclude", "followup", "dry-run", "wait", "timeout")
    spec = {"target": 30, "max_age_h": 12, "max_thread_candidates": 75,
            "replies_per_thread": COLD_REPLIES_MAX, "max_api_reads": COLD_MAX_API_READS,
            "lanes": None, "extra": None, "followup": None,
            "dry_run": False, "wait": False, "timeout": 300}
    seen = set()
    i = 0
    while i < len(rest):
        t = rest[i]
        if not isinstance(t, str) or not t.startswith("--"):
            return None, f"cold bundle: unexpected argument {t!r} (only --flags are accepted)"
        k = t[2:]
        if k not in allowed:
            return None, f"cold bundle: unknown option --{k}"
        if k in seen:
            return None, f"cold bundle: --{k} given more than once"
        seen.add(k)
        if k in ("dry-run", "wait"):
            spec[k.replace("-", "_")] = True
            i += 1
            continue
        if i + 1 >= len(rest) or str(rest[i + 1]).startswith("--"):
            return None, f"cold bundle: --{k} needs a value"
        raw = str(rest[i + 1])
        i += 2
        if k == "lanes":
            if not raw.strip():
                return None, "cold bundle: --lanes needs a nonempty file path"
            spec["lanes"] = raw
            continue
        if k == "extra-exclude":
            if not raw.strip():
                return None, "cold bundle: --extra-exclude needs a nonempty file path"
            spec["extra"] = raw
            continue
        if k == "followup":
            if not raw.strip():
                return None, "cold bundle: --followup needs a nonempty file path"
            spec["followup"] = raw
            continue
        v, err = _bundle_value(k, raw)
        if err:
            return None, err
        if k == "max-api-reads":
            if v < 1:
                return None, "cold bundle: --max-api-reads must be at least 1"
            spec["max_api_reads"] = v
        elif k == "target":
            if v < 1:
                return None, "cold bundle: --target must be at least 1"
            spec["target"] = v
        elif k == "max-age-h":
            spec["max_age_h"] = v
        elif k == "max-thread-candidates":
            if v < 1:
                return None, "cold bundle: --max-thread-candidates must be at least 1"
            spec["max_thread_candidates"] = v
        elif k == "replies-per-thread":
            if not 1 <= v <= COLD_REPLIES_MAX:
                return None, f"cold bundle: --replies-per-thread must be between 1 and {COLD_REPLIES_MAX}"
            spec["replies_per_thread"] = v
        elif k == "timeout":
            if v < 1:
                return None, "cold bundle: --timeout must be at least 1 second"
            spec["timeout"] = v
    if spec["dry_run"] and spec["wait"]:
        return None, "cold bundle: --dry-run and --wait cannot be combined (a dry run sends nothing)"
    if "timeout" in seen and not spec["wait"]:
        return None, "cold bundle: --timeout only applies with --wait"
    return spec, None


def _load_cold_inputs(watch_path=None, lanes_path=None, snapshot_path=None, pushed_path=None):
    """All filesystem reads for the bundle live here, so every parsing/building function above stays pure."""
    try:
        text = Path(watch_path or COLD_WATCHLIST).read_text(encoding="utf-8")
        lanes = json.loads(Path(lanes_path or COLD_LANES).read_text(encoding="utf-8"))
        snapshot = json.loads(Path(snapshot_path or COLD_SNAPSHOT).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, "cold bundle: a required local file is missing or unreadable (watchlist, lanes, or the exclusion snapshot)"
    pushed = None
    p = Path(pushed_path or COLD_PUSHED)
    if p.exists():
        try:
            pushed = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None, "cold bundle: state/cold-pushed-exclusions.json is unreadable; refusing rather than losing prior pushes"
    return {"watchlist": text, "lanes": lanes, "snapshot": snapshot, "pushed": pushed}, None


def _bundle_result_problem(res, rid):
    if not isinstance(res, dict):
        return "cold bundle: the result is not a JSON object"
    if res.get("id") != rid:
        return f"cold bundle: result id mismatch, expected {rid}"
    if res.get("kind") != COLD_KIND:
        return "cold bundle: result kind mismatch"
    if res.get("source") != "grokbot-x-api":
        return "cold bundle: result source is not grokbot-x-api"
    if res.get("ok") is not True:
        return "cold bundle: the run reported a failure"
    return None


def _bundle_parent_count(res):
    """Pure: count parents from a normalized list, raw parents.data, or top-level data (list or singleton)."""
    has_parents = "parents" in res
    has_data = "data" in res
    if has_parents and has_data:
        raise ValueError("parents and top-level data are both present (ambiguous collection)")
    if has_parents:
        parents = res.get("parents")
        if isinstance(parents, list):
            return len(parents)
        if not isinstance(parents, dict):
            raise ValueError("parents is neither a list nor a data envelope")
        if "data" not in parents:
            raise ValueError("parents envelope has no data")
        data = parents.get("data")
    elif has_data:
        data = res.get("data")
    else:
        raise ValueError("parents collection is missing")
    if isinstance(data, list):
        return len(data)
    if isinstance(data, dict):
        if not data:
            raise ValueError("parents data is an empty object")
        return 1
    raise ValueError("parents data is neither a list nor a single post object")


def _bundle_thread_count(res):
    """Pure: the response threads collection must be a JSON object (map), empty allowed."""
    threads = res.get("threads")
    if not isinstance(threads, dict):
        raise ValueError("threads collection is missing or not a map")
    return len(threads)


def cold_bundle_cmd(rest, watch_path=None, lanes_path=None, snapshot_path=None, pushed_path=None,
                    sender=None, waiter=None, req_dir=None):
    """cosctl.py grok-cold-bundle: build one cold_hunt_bundle request and send it once.

    Exit 0 on a dry run or an accepted live request, 2 on a usage error or a refused send, 3 on a --wait timeout
    or a failed/mismatched result. A dry run never reads ~/.config/x-creation, stages, sends, logs, waits or touches
    the inbox. A live request is staged whole, then only its id goes over the webhook.
    """
    spec, err = _parse_bundle_args(list(rest or []))
    if err:
        print(err); return 2
    effective_lanes = spec["lanes"] if spec["lanes"] else lanes_path
    inputs, err = _load_cold_inputs(watch_path, effective_lanes, snapshot_path, pushed_path)
    if err:
        print(err); return 2
    extra = None
    if spec["extra"]:
        try:
            extra = json.loads(Path(spec["extra"]).read_text(encoding="utf-8"))
            if extra is None:
                raise ValueError("null exclusion file")
        except (OSError, ValueError):
            print("cold bundle: --extra-exclude is missing, unreadable or not valid JSON"); return 2
    raw_followup = None
    if spec["followup"]:
        try:
            raw_followup = json.loads(Path(spec["followup"]).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            print("cold bundle: --followup is missing, unreadable or not valid JSON"); return 2
    try:
        exclude_ids = bundle_exclude_ids(inputs["snapshot"], inputs["pushed"], extra)
        rid = new_id()
        followup = (plan_followup(raw_followup, exclude_ids, spec["max_age_h"])
                    if spec["followup"] else None)
        payload = build_cold_bundle(rid, inputs["watchlist"], inputs["lanes"], exclude_ids, spec, followup)
    except ValueError as e:
        print(f"cold bundle: {e}"); return 2
    if spec["dry_run"]:
        print(json.dumps(payload, indent=1))
        disc = payload["discovery"]
        n_list = sum(1 for s in disc if s["key"] == "breakout")
        n_manual = sum(1 for s in disc if s["key"] == "manual")
        n_watch = sum(1 for s in disc if s["key"].startswith("watch:"))
        lanes_seen = {s["source"] for s in disc if s["source"].startswith("lane:")}
        n_lane = sum(1 for s in disc if s["source"].startswith("lane:"))
        fol = payload.get("followup") or {}
        n_fp = sum(len(b["post_ids"]) for b in fol.get("post_batches", []))
        n_ft = sum(len(q["parent_ids"]) for q in fol.get("thread_queries", []))
        print(f"cold bundle (dry run): {len(disc)} discovery specs "
              f"({n_list} list read, {n_watch} watchlist queries, {n_lane} queries across {len(lanes_seen)} lanes, "
              f"{n_manual} manual), {len(payload['exclude_ids'])} excluded ids, "
              f"max_api_reads {payload['gate1']['max_api_reads']}, target {spec['target']}",
              file=sys.stderr)
        if fol:
            print(f"cold bundle (dry run): follow-up {n_fp} post ids in {len(fol.get('post_batches', []))} batches, "
                  f"{n_ft} threads in {len(fol.get('thread_queries', []))} queries", file=sys.stderr)
        else:
            print("cold bundle (dry run): no follow-up ids retained", file=sys.stderr)
        return 0
    ok, line = send_staged(payload, sender=sender, req_dir=req_dir)
    print(line)
    if not ok:
        return 2
    if not spec["wait"]:
        return 0
    tmo = spec["timeout"]
    print(f"cold bundle: waiting up to {tmo}s for {rid} (the Grok run fetches and applies Gate 1; async)")
    res, err = (waiter or wait_result)(rid, tmo)
    if err:
        print(err); return 3
    try:
        res = grok_bundle_adapter.adapt_cold_bundle(res)
        problem = _bundle_result_problem(res, rid)
        if problem:
            print(problem); return 3
        n_parents = _bundle_parent_count(res)
        n_threads = _bundle_thread_count(res)
    except ValueError as e:
        print(f"cold bundle: bad result collection: {e}"); return 3
    stats = res.get("stats") if isinstance(res.get("stats"), dict) else {}
    print(f"cold bundle: ok id={rid} source={res.get('source')} fetched_at={res.get('fetched_at')} "
          f"x_reads_used={res.get('x_reads_used')} max_api_reads={spec['max_api_reads']} "
          f"parents={n_parents} threads={n_threads} stats={json.dumps(stats)}")
    try:
        used = int(res.get("x_reads_used"))
    except (TypeError, ValueError):
        used = None
    if used is not None and used > spec["max_api_reads"]:
        print(f"cold bundle: the run used {used} X reads, above the {spec['max_api_reads']} read cap")
    print(f"cold bundle: result file {result_path(rid)}")
    return 0


def idea_roster(watchlist: str) -> list[str]:
    """Pure: eligible leading watchlist handles with the primary builders prepended, casefold deduped."""
    handles = parse_watchlist(watchlist)
    excluded = {h.casefold() for h in COLD_OFF_NICHE_HANDLES}
    excluded.add(COLD_ALI_HANDLE.casefold())
    eligible, seen_eligible = [], set()
    for handle in handles:
        key = handle.casefold()
        if key in excluded or key in seen_eligible:
            continue
        seen_eligible.add(key)
        eligible.append(handle)
    if len(eligible) < IDEA_MIN_ACCOUNTS:
        raise ValueError(f"the watchlist has fewer than {IDEA_MIN_ACCOUNTS} eligible accounts")
    out, seen = [], set()
    for handle in list(IDEA_PRIMARY_HANDLES) + eligible:
        key = handle.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(handle)
    return out


def _idea_whole(name, value, low, high=None):
    if isinstance(value, bool) or not isinstance(value, int):
        if high is not None:
            raise ValueError(f"{name} must be a whole number between {low} and {high}")
        raise ValueError(f"{name} must be a positive whole number")
    if value < low or (high is not None and value > high):
        if high is not None:
            raise ValueError(f"{name} must be between {low} and {high}")
        raise ValueError(f"{name} must be at least {low}")
    return value


def _idea_z(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _idea_utc_now(now=None):
    return _followup_now(now).astimezone(timezone.utc)


def _idea_stamp(value):
    if not isinstance(value, str):
        return None
    s = value.strip()
    if not s or "T" not in s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None or dt.utcoffset() != timedelta(0):
        return None
    return _idea_z(dt)


def build_idea_bundle(rid: str, watchlist: str, *, days: int = 7, max_results: int = 50,
                      now: datetime | None = None) -> dict:
    """Pure: one x_fetch request collecting list, format, roster, popping and visual raw reads. No I/O."""
    if not isinstance(rid, str) or not REQ_ID_RE.fullmatch(rid):
        raise ValueError("the request id is not a valid bundle id")
    days = _idea_whole("days", days, 1, 7)
    max_results = _idea_whole("max_results", max_results, 10, 100)
    now_dt = _idea_utc_now(now)  # frozen once for every horizon in this request
    roster = idea_roster(watchlist)
    fetches = [{"key": IDEA_LIST_KEY, "list_id": COLD_BREAKOUT_LIST_ID, "max_results": max_results}]
    format_since = _idea_z(now_dt - timedelta(days=days))
    roster_since = _idea_z(now_dt - timedelta(days=min(days, 2)))
    pop_since = _idea_z(now_dt - timedelta(days=min(days, 1)))
    counter = 0
    for terms in IDEA_FORMAT_GROUPS:
        for query in pack_queries(list(terms), COLD_SUFFIX, wrap=False):
            counter += 1
            fetches.append({"key": "idea_format_%02d" % counter, "query": query,
                            "since": format_since, "max_results": max_results})
    counter = 0
    for at in range(0, len(roster), IDEA_GROUP_MAX):
        chunk = roster[at:at + IDEA_GROUP_MAX]
        for query in pack_queries(["from:" + h for h in chunk], COLD_SUFFIX, wrap=False):
            counter += 1
            fetches.append({"key": "idea_roster_%02d" % counter, "query": query,
                            "since": roster_since, "max_results": max_results})
    pop_specs = (
        ("idea_pop_01", IDEA_POP_PRODUCTS + " " + IDEA_POP_ACTIONS + COLD_SUFFIX),
        ("idea_pop_02", IDEA_POP_DEMO_MODELS + " " + IDEA_POP_DEMO_SIGNALS + " has:videos" + COLD_SUFFIX),
        ("idea_pop_03", IDEA_POP_TREND_TOPICS + " " + IDEA_POP_TREND_SIGNALS + COLD_SUFFIX),
    )
    for pop_key, pop_query in pop_specs:
        if len(pop_query) > COLD_LIMIT:
            raise ValueError(f"the popping query {pop_key} cannot fit in 512 characters")
        fetches.append({"key": pop_key, "query": pop_query, "since": pop_since,
                        "max_results": max_results})
    visual_query = IDEA_VISUAL_QUERY + COLD_SUFFIX
    if len(visual_query) > COLD_LIMIT:
        raise ValueError("the visual query cannot fit in 512 characters")
    fetches.append({"key": IDEA_VISUAL_KEY, "query": visual_query, "since": format_since,
                    "max_results": max_results})
    for entry in fetches:
        query = entry.get("query")
        if query is None:
            continue
        if len(query) > COLD_LIMIT:
            raise ValueError(f"the query {entry['key']} exceeds 512 characters")
        if "min_faves:" in query or "min_replies:" in query:
            raise ValueError(f"the query {entry['key']} uses an unsupported minimum filter")
    keys = [f["key"] for f in fetches]
    if len(keys) != len(set(keys)):
        raise ValueError("two idea fetch specs share one key")
    return {"id": rid, "kind": "x_fetch", "fetch": {"fetches": fetches}}


def _idea_option_value(name, raw, low, high=None):
    def _bad():
        if high is not None:
            return None, f"idea bundle: --{name} must be a whole number between {low} and {high}"
        return None, f"idea bundle: --{name} must be a positive whole number"
    if not isinstance(raw, str) or len(raw) > 16 or not re.fullmatch(r"[0-9]+", raw):
        return _bad()
    try:
        value = int(raw)
    except ValueError:
        return _bad()
    if value < low or (high is not None and value > high):
        if high is not None:
            return None, f"idea bundle: --{name} must be between {low} and {high}"
        return None, f"idea bundle: --{name} must be at least {low}"
    return value, None


def _parse_idea_args(rest):
    allowed = ("days", "max-results", "dry-run", "wait", "timeout")
    spec = {"days": 7, "max_results": 50, "dry_run": False, "wait": False, "timeout": 300}
    seen = set()
    i = 0
    while i < len(rest):
        token = rest[i]
        if not isinstance(token, str) or not token.startswith("--"):
            return None, f"idea bundle: unexpected argument {token!r} (only --flags are accepted)"
        name = token[2:]
        if name not in allowed:
            return None, f"idea bundle: unknown option --{name}"
        if name in seen:
            return None, f"idea bundle: --{name} given more than once"
        seen.add(name)
        if name in ("dry-run", "wait"):
            spec[name.replace("-", "_")] = True
            i += 1
            continue
        if i + 1 >= len(rest) or str(rest[i + 1]).startswith("--"):
            return None, f"idea bundle: --{name} needs a value"
        raw = str(rest[i + 1])
        i += 2
        if name == "days":
            value, err = _idea_option_value(name, raw, 1, 7)
        elif name == "max-results":
            value, err = _idea_option_value(name, raw, 10, 100)
        else:
            value, err = _idea_option_value(name, raw, 1)
        if err:
            return None, err
        if name == "days":
            spec["days"] = value
        elif name == "max-results":
            spec["max_results"] = value
        else:
            spec["timeout"] = value
    if spec["dry_run"] and spec["wait"]:
        return None, "idea bundle: --dry-run and --wait cannot be combined (a dry run sends nothing)"
    if "timeout" in seen and not spec["wait"]:
        return None, "idea bundle: --timeout only applies with --wait"
    return spec, None


def _idea_error_flag(value):
    """True when an error-ish field holds a real failure; empty placeholders are not failures."""
    if value is None or value is False or value == "":
        return False
    if isinstance(value, (list, tuple, dict)) and not value:
        return False
    return True


def _idea_nested_bad(value):
    """True when a nested payload dict carries an error shape or a non-true ok."""
    if "ok" in value and value.get("ok") is not True:
        return True
    for field in ("error", "errors"):
        if _idea_error_flag(value.get(field)):
            return True
    if "key_errors" in value:
        item = value.get("key_errors")
        if item is not None:
            if not isinstance(item, dict):
                return True
            if any(_idea_error_flag(entry) for entry in item.values()):
                return True
    return False


def _idea_list_ok(value):
    """True for a genuine empty list, or a list of clean dicts without error flags."""
    if not isinstance(value, list):
        return False
    for item in value:
        if not isinstance(item, dict) or _idea_nested_bad(item):
            return False
    return True


def _idea_payload_ok(value):
    """True for a genuine list or a paginated dict with a list under an allowlisted key."""
    if isinstance(value, list):
        return _idea_list_ok(value)
    if not isinstance(value, dict):
        return False
    if _idea_nested_bad(value):
        return False
    for field in ("data", "tweets", "items"):
        if field in value:
            return _idea_list_ok(value.get(field))
    return False


def _idea_collect_errors(res, keys=None):
    """Collect per-key failures from every supported error field; flag malformed shapes."""
    errors = {}
    malformed = False
    allowed = None if keys is None else set(keys)

    def record(key, value):
        nonlocal malformed
        if not isinstance(key, str) or not key:
            malformed = True
            return
        if allowed is not None and key not in allowed:
            malformed = True
            return
        if not _idea_error_flag(value):
            return
        if key not in errors:
            errors[key] = True

    for field in ("errors", "key_errors"):
        if field not in res:
            continue
        value = res.get(field)
        if not _idea_error_flag(value):
            continue
        if isinstance(value, dict):
            for key, item in value.items():
                record(key, item)
        else:
            malformed = True
    if "error" in res:
        top = res.get("error")
        if _idea_error_flag(top):
            if isinstance(top, dict):
                for key, item in top.items():
                    record(key, item)
            elif not isinstance(top, str):
                malformed = True
    return errors, malformed


def _idea_covered(data, errors, keys):
    missing = []
    errored = False
    for key in keys:
        if errors.get(key):
            errored = True
            missing.append(key)
            continue
        if key not in data:
            missing.append(key)
            continue
        value = data.get(key)
        if not _idea_payload_ok(value):
            if isinstance(value, dict) and _idea_nested_bad(value):
                errored = True
            elif isinstance(value, list) and any(
                    isinstance(item, dict) and _idea_nested_bad(item) for item in value):
                errored = True
            missing.append(key)
            continue
    return missing, errored


def _idea_result_check(res, rid, keys):
    keys = list(keys)
    if not isinstance(res, dict):
        return False, "the result is not a JSON object", keys, None
    try:
        json.dumps(res, allow_nan=False)
    except (TypeError, ValueError):
        return False, "result is not strict finite JSON", keys, None
    if res.get("id") != rid:
        return False, "result id mismatch", keys, None
    kind = res.get("kind")
    if kind is None and isinstance(res.get("results"), dict):
        kind = "x_fetch"
    if kind != "x_fetch":
        return False, "result kind mismatch", keys, None
    fetched = _idea_stamp(res.get("fetched_at"))
    if fetched is None:
        return False, "result fetched_at is missing or malformed", keys, None
    data = res.get("data") if isinstance(res.get("data"), dict) else res.get("results")
    errors, malformed = _idea_collect_errors(res, set(keys))
    if res.get("ok") is not True:
        if malformed:
            return False, "malformed error data", list(keys), fetched
        if isinstance(data, dict):
            missing, _errored = _idea_covered(data, errors, keys)
        else:
            missing = list(keys)
        return False, "the run reported a failure", missing, fetched
    if malformed:
        return False, "malformed error data", list(keys), fetched
    top_error = res.get("error")
    if isinstance(top_error, str) and top_error:
        return False, "the run reported a failure", list(keys), fetched
    if not isinstance(data, dict):
        return False, "result data is not keyed by requested keys", keys, fetched
    missing, errored = _idea_covered(data, errors, keys)
    if missing:
        if errored and len(missing) < len(keys):
            reason = "per-key errors and missing coverage"
        elif errored:
            reason = "per-key errors"
        else:
            reason = "missing coverage"
        return False, reason, missing, fetched
    return True, None, [], fetched


def _idea_reads_used(res):
    if not isinstance(res, dict):
        return None
    value = res.get("x_reads_used")
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _idea_send_status(ok, line) -> str:
    """Allowlisted send status derived from sender output; raw text is never echoed."""
    text = line if isinstance(line, str) else ""
    status = "accepted" if ok is True else "refused"
    if text.startswith("grok bridge: POST "):
        m = re.search(r"HTTP ([0-9]{3})", text)
        if m:
            code = int(m.group(1))
            if 100 <= code <= 599:
                status = ("accepted" if ok is True else "rejected") + f" HTTP {code}"
    return status


def _idea_wait_timeout(err) -> bool:
    """True only for an explicit timeout status or reason from the waiter."""
    if isinstance(err, TimeoutError):
        return True
    if isinstance(err, dict):
        err = err.get("reason", err.get("status", ""))
    if not isinstance(err, str):
        return False
    text = err.casefold()
    return "timeout" in text or "timed out" in text or "no result for" in text


def idea_bundle_cmd(rest: list[str], *, watch_path=None, sender=None, waiter=None, now=None) -> int:
    """cosctl.py grok-idea-bundle: build one staged x_fetch request and optionally wait for coverage."""
    spec, err = _parse_idea_args(list(rest or []))
    if err:
        print(err)
        return 2
    try:
        watchlist = Path(watch_path or COLD_WATCHLIST).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        print("idea bundle: the watchlist is missing or unreadable")
        return 2
    now_dt = _idea_utc_now(now)
    rid = new_id(now_dt)
    try:
        payload = build_idea_bundle(rid, watchlist, days=spec["days"], max_results=spec["max_results"],
                                    now=now_dt)
    except ValueError as exc:
        print(f"idea bundle: {exc}")
        return 2
    if spec["dry_run"]:
        print(json.dumps(payload, indent=1))
        return 0
    try:
        ok, line = send_staged(payload, sender=sender)
    except Exception:
        print(f"idea bundle: request refused id={rid}")
        return 2
    print(f"idea bundle: request {_idea_send_status(ok, line)} id={rid}")
    if ok is not True:
        return 2
    if not spec["wait"]:
        return 0
    keys = [f["key"] for f in payload["fetch"]["fetches"]]
    timeout = spec["timeout"]
    print(f"idea bundle: waiting up to {timeout}s for {rid}", file=sys.stderr)
    try:
        res, err = (waiter or wait_result)(rid, timeout)
    except TimeoutError:
        print(f"idea bundle: timeout, pending id={rid}; no result for {rid} after {timeout}s")
        return 3
    except Exception:
        missing_text = ", ".join(keys) if keys else "none"
        print(f"idea bundle: failed, the waiter failed; missing keys: {missing_text}; x_reads_used=null")
        return 1
    if err:
        if not _idea_wait_timeout(err):
            missing_text = ", ".join(keys) if keys else "none"
            print(f"idea bundle: failed, the waiter reported an error; missing keys: {missing_text}; x_reads_used=null")
            return 1
        print(f"idea bundle: timeout, pending id={rid}; no result for {rid} after {timeout}s")
        return 3
    passed, reason, missing, fetched = _idea_result_check(res, rid, keys)
    reads = _idea_reads_used(res)
    reads_text = "null" if reads is None else str(reads)
    if not passed:
        missing_text = ", ".join(missing) if missing else "none"
        print(f"idea bundle: failed, {reason}; missing keys: {missing_text}; x_reads_used={reads_text}")
        return 1
    print(f"idea bundle: ok id={rid} fetched_at={fetched} keys={len(keys)} x_reads_used={reads_text}")
    return 0


def selfcheck():
    import tempfile
    class R:  # fake response
        status = 202
        def __enter__(self): return self
        def __exit__(self, *a): return False
    with tempfile.TemporaryDirectory() as t:
        conf, log, reqs = Path(t) / "c", Path(t) / "log.jsonl", Path(t) / "reqs"
        conf.mkdir()
        assert send({"id": "x"}, conf, log=log, req_dir=reqs)[0] is False
        (conf / "grok_bridge_webhook_url").write_text("https://example.invalid/hook\n")
        (conf / "grok_bridge_webhook_secret").write_text("SECRET-TOKEN\n")
        seen = {}
        def op(req, timeout=0):
            seen["auth"] = req.get_header("Authorization"); seen["body"] = req.data; return R()
        staged = {"id": "vps-1", "kind": "x_fetch", "fetch": {"user": "Ali_Homsi", "limit": 3}}
        ok, line = send(staged, conf, opener=op, log=log, req_dir=reqs)
        assert ok and "202" in line and "SECRET" not in line and "example.invalid" not in line, line
        assert seen["auth"] == "Bearer SECRET-TOKEN", seen["auth"]
        assert json.loads(seen["body"]) == {"id": "vps-1"}, seen["body"]  # never the full request inline
        assert json.loads((reqs / "vps-1.json").read_text(encoding="utf-8")) == staged
        assert json.loads(log.read_text(encoding="utf-8").splitlines()[-1])["kind"] == "x_fetch"
        for _ in range(MAX_PER_HOUR):
            _log({"ts": time.time()}, log)
        assert send({"id": "y"}, conf, opener=op, log=log, req_dir=reqs)[0] is False
    assert build_fetch(["{\"user\": \"a\"}"], {})[0] == {"user": "a"}
    assert build_fetch([], {"post-ids": "1,2", "max-results": "3"})[0] == {"post_ids": ["1", "2"], "max_results": 3}
    assert _bundle_options({})["max_api_reads"] == COLD_MAX_API_READS == 50
    assert _bundle_options({"max_api_reads": 30})["max_api_reads"] == 30
    for bad in ({"max_api_reads": 0}, {"max_api_reads": -1}, {"max_api_reads": 1.5},
                {"max_api_reads": True}, {"max_api_reads": "50"}):
        try:
            _bundle_options(bad)
            raise AssertionError(f"max api reads accepted {bad!r}")
        except ValueError:
            pass
    for args, want in ((["--max-api-reads", "20"], 20), ([], 50), (["--max-api-reads", "1"], 1)):
        spec, err = _parse_bundle_args(args)
        assert err is None and spec["max_api_reads"] == want, (args, err, want)
    for bad_args in (["--max-api-reads", "0"], ["--max-api-reads", "1.5"], ["--max-api-reads"],
                     ["--max-api-reads", "x"], ["--followup", ""], ["--followup", "  "]):
        assert _parse_bundle_args(bad_args)[1], bad_args
    spec, err = _parse_bundle_args(["--followup", "plan.json"])
    assert err is None and spec["followup"] == "plan.json", (err, spec)
    _staging_selfcheck()
    _cold_bundle_selfcheck()
    _idea_bundle_selfcheck()
    print("grok_bridge selfcheck: OK")
    return 0


def _staging_selfcheck():
    """Offline checks for request staging, the thin webhook, the resolver and the follow-up plan.

    Everything lives in temp dirs behind a fake transport, so nothing touches state/ or the network.
    """
    import contextlib, io, tempfile
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        reqs, conf, log = root / "reqs", root / "conf", root / "log.jsonl"
        conf.mkdir()
        (conf / "grok_bridge_webhook_url").write_text("https://example.invalid/hook\n")
        (conf / "grok_bridge_webhook_secret").write_text("SECRET-TOKEN\n")
        bodies = []

        class Resp:
            status = 202
            def __enter__(self): return self
            def __exit__(self, *a): return False

        def opener(req, timeout=0):
            bodies.append(json.loads(req.data.decode("utf-8")))
            return Resp()

        def quiet(fn, *a, **kw):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                rc = fn(*a, **kw)
            return rc, out.getvalue()

        def run_staged(payload, **kw):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                res = send_staged(payload, **kw)
            return res, out.getvalue()

        # 1. Staging happens first, the wire gets only the id, and the file is private and whole.
        xf = {"id": "vps-20261215T120000-ab12", "kind": "x_fetch", "fetch": {"user": "Ali_Homsi"}}
        (ok, line), printed = run_staged(xf, conf=conf, opener=opener, log=log, req_dir=reqs)
        assert ok and "request staged" in printed and xf["id"] + ".json" in printed, (ok, line, printed)
        assert "SECRET" not in printed and "example.invalid" not in printed, printed
        assert bodies == [{"id": xf["id"]}], bodies
        ds = os.stat(reqs, follow_symlinks=False)
        assert stat.S_ISDIR(ds.st_mode) and not ds.st_mode & 0o077, oct(ds.st_mode)
        f = reqs / (xf["id"] + ".json")
        fs = os.stat(f, follow_symlinks=False)
        assert stat.S_ISREG(fs.st_mode) and not fs.st_mode & 0o077, oct(fs.st_mode)
        assert json.loads(f.read_text(encoding="utf-8")) == xf
        entry = json.loads(log.read_text(encoding="utf-8").splitlines()[-1])
        assert entry["kind"] == "x_fetch" and entry["id"] == xf["id"], entry

        # 2. A duplicate id refuses without overwriting and without a second send.
        (ok2, line2), _ = run_staged(xf, conf=conf, opener=opener, log=log, req_dir=reqs)
        assert ok2 is False and "already exists" in line2 and len(bodies) == 1, (ok2, line2, bodies)
        assert json.loads(f.read_text(encoding="utf-8")) == xf

        # 3. A cold_hunt_bundle is staged whole too, and the log still records the true kind.
        cold = {"id": "vps-20261215T120001-cd34", "kind": COLD_KIND,
                "discovery": [{"key": "breakout", "list_id": COLD_BREAKOUT_LIST_ID, "max_results": 100}],
                "exclude_ids": ["11111"], "gate1": {"max_api_reads": COLD_MAX_API_READS}}
        (ok3, _line3), _p3 = run_staged(cold, conf=conf, opener=opener, log=log, req_dir=reqs)
        assert ok3 and bodies[-1] == {"id": cold["id"]}, bodies
        assert json.loads((reqs / (cold["id"] + ".json")).read_text(encoding="utf-8")) == cold
        kinds = [json.loads(x)["kind"] for x in log.read_text(encoding="utf-8").splitlines() if x.strip()]
        assert kinds[:2] == ["x_fetch", COLD_KIND], kinds
        assert "SECRET" not in log.read_text(encoding="utf-8")

        # 3b. A direct send of a full staged kind routes to staging, so only the id goes on the wire.
        before = len(bodies)
        direct = {"id": "vps-20261215T12000e-4488", "kind": COLD_KIND, "discovery": [], "exclude_ids": [],
                  "gate1": {"max_api_reads": COLD_MAX_API_READS}}
        with contextlib.redirect_stdout(io.StringIO()):
            okd, _lined = send(direct, conf=conf, opener=opener, log=log, req_dir=reqs)
        assert okd and bodies[before:] == [{"id": direct["id"]}], bodies[before:]
        assert json.loads((reqs / (direct["id"] + ".json")).read_text(encoding="utf-8")) == direct
        msg = {"id": "vps-20261215T12000f-5599", "kind": "message", "to": "X Writer", "message": "hi",
               "waiting": False}
        with contextlib.redirect_stdout(io.StringIO()):
            okm, _linem = send(msg, conf=conf, opener=opener, log=log, req_dir=reqs)
        assert okm and bodies[-1] == msg, bodies[-1]  # a teammate message stays inline

        # 4. A staging failure sends nothing and never falls back to an inline body.
        not_a_dir = root / "notadir"
        not_a_dir.write_text("x", encoding="utf-8")
        before = len(bodies)
        (ok4, line4), _p4 = run_staged({"id": "vps-20261215T120002-ef56", "kind": "x_fetch", "fetch": {}},
                                       conf=conf, opener=opener, log=log, req_dir=not_a_dir)
        assert ok4 is False and len(bodies) == before and "stage" in line4, (ok4, line4)
        open_dir = root / "open"
        open_dir.mkdir(exist_ok=True)
        os.chmod(open_dir, 0o755)
        (ok5, _line5), _p5 = run_staged({"id": "vps-20261215T120003-aa77", "kind": "x_fetch", "fetch": {}},
                                        conf=conf, opener=opener, log=log, req_dir=open_dir)
        assert ok5 is False and len(bodies) == before and not list(open_dir.iterdir())
        (open_dir / (xf["id"] + ".json")).write_text(json.dumps(xf), encoding="utf-8")
        os.chmod(open_dir / (xf["id"] + ".json"), 0o400)
        try:
            read_staged_request(xf["id"], open_dir)
            raise AssertionError("resolver accepted a private file inside a 0755 directory")
        except ValueError:
            pass
        link = root / "linkdir"
        link.symlink_to(reqs)
        try:
            read_staged_request(xf["id"], link)
            raise AssertionError("resolver accepted a symlinked directory")
        except ValueError:
            pass
        (ok6, _line6), _p6 = run_staged({"id": "vps-20261215T120004-bb88", "kind": "x_fetch", "fetch": {}},
                                        conf=conf, opener=opener, log=log, req_dir=link)
        assert ok6 is False and len(bodies) == before

        # 5. A missing config or a spent rate guard refuses before staging, so no orphan file appears.
        empty_conf = root / "empty"
        empty_conf.mkdir()
        fresh = root / "reqs-nc"
        (ok7, _line7), _p7 = run_staged({"id": "vps-20261215T120005-cc11", "kind": "x_fetch", "fetch": {}},
                                        conf=empty_conf, opener=opener, log=log, req_dir=fresh)
        assert ok7 is False and not fresh.exists(), ok7
        hot = root / "hot.jsonl"
        hot.write_text("\n".join(json.dumps({"ts": time.time()}) for _ in range(MAX_PER_HOUR)) + "\n",
                       encoding="utf-8")
        fresh2 = root / "reqs-rate"
        (ok8, line8), _p8 = run_staged({"id": "vps-20261215T120006-dd22", "kind": "x_fetch", "fetch": {}},
                                       conf=conf, opener=opener, log=hot, req_dir=fresh2)
        assert ok8 is False and "rate guard" in line8 and not fresh2.exists(), (ok8, line8)

        # 6. Malformed or unstaged payload shapes are refused up front, with nothing written.
        for bad in ({"id": "vps-a.b", "kind": "x_fetch"}, {"id": "../x", "kind": "x_fetch"},
                    {"id": "vps-", "kind": "x_fetch"}, {"id": "msg-1", "kind": "x_fetch"},
                    {"id": "vps-ok", "kind": "message"}, {"id": "vps-20261215T120007-ee33"}, "nope"):
            (ok9, _line9), _p9 = run_staged(bad, conf=conf, opener=opener, log=log, req_dir=root / "reqs-bad")
            assert ok9 is False, bad
        assert not (root / "reqs-bad").exists()

        # 7. ask_cmd stays inline: it stages nothing and keeps its own kind.
        calls = []
        real_send = globals()["send"]
        def stub(payload, conf=None, opener=None, log=None, now_ts=None, log_kind=None):
            calls.append((payload, log_kind))
            return True, "grok bridge: POST accepted HTTP 202 id=" + str(payload.get("id"))
        globals()["send"] = stub
        try:
            staged_before = sorted(p.name for p in reqs.iterdir())
            quiet(ask_cmd, ["X Writer", "hello there"])
            assert len(calls) == 1 and calls[0][0]["kind"] == "message" and calls[0][1] is None, calls
            assert sorted(p.name for p in reqs.iterdir()) == staged_before
        finally:
            globals()["send"] = real_send

        # 8. A grok-fetch dry run prints the request and stages and sends nothing.
        def no_send(*a, **kw):
            raise AssertionError("a dry run must not send")
        real_staged = globals()["send_staged"]
        globals()["send_staged"] = no_send
        try:
            dry_reqs = root / "reqs-dry"
            rc, out = quiet(fetch_cmd, ["--dry-run", "--user", "Ali_Homsi", "--limit", "3"])
            assert rc == 0, rc
            dry = json.loads(out)
            assert dry["kind"] == "x_fetch" and dry["fetch"] == {"user": "Ali_Homsi", "limit": 3}, dry
            assert not dry_reqs.exists()
            assert quiet(fetch_cmd, ["--dry-run", "--wait"])[0] == 2
        finally:
            globals()["send_staged"] = real_staged

        # 9. The resolver reads one valid id and refuses traversal, dots, flags, symlinks and mismatches.
        assert read_staged_request(xf["id"], reqs) == xf
        bad_ids = ("../x", "vps-a.b", xf["id"] + ".json", "--show", "", "*", "vps-" + "a" * 77)
        for bad in bad_ids:
            try:
                read_staged_request(bad, reqs)
                raise AssertionError(f"resolver accepted {bad!r}")
            except ValueError:
                pass
        try:
            read_staged_request("vps-20261215T120009-zz99", reqs)
            raise AssertionError("resolver accepted a missing id")
        except ValueError:
            pass
        (reqs / "vps-20261215T12000a-ff44.json").symlink_to(f)
        try:
            read_staged_request("vps-20261215T12000a-ff44", reqs)
            raise AssertionError("resolver accepted a symlinked request")
        except ValueError:
            pass
        for name, doc in (("vps-20261215T12000b-1155", {"id": "vps-other", "kind": "x_fetch"}),
                          ("vps-20261215T12000c-2266", {"id": "vps-20261215T12000c-2266", "kind": "message"})):
            q = reqs / (name + ".json")
            q.write_text(json.dumps(doc), encoding="utf-8")
            os.chmod(q, 0o400)
            try:
                read_staged_request(name, reqs)
                raise AssertionError(f"resolver accepted {doc!r}")
            except ValueError:
                pass
        loose = reqs / "vps-20261215T12000d-3377.json"
        loose.write_text(json.dumps({"id": "vps-20261215T12000d-3377", "kind": "x_fetch"}), encoding="utf-8")
        os.chmod(loose, 0o644)
        try:
            read_staged_request("vps-20261215T12000d-3377", reqs)
            raise AssertionError("resolver accepted a world-readable request")
        except ValueError:
            pass

        # 10. request_cmd: 0 with the document, 2 on bad arguments or ids, 3 on a refused read.
        rc, out = quiet(request_cmd, [xf["id"]], req_dir=reqs)
        assert rc == 0 and json.loads(out) == xf, (rc, out)
        for bad_rest in ([], ["--show"], ["a", "b"], ["../x"], ["vps-a.b"], ["*"]):
            assert quiet(request_cmd, bad_rest, req_dir=reqs)[0] == 2, bad_rest
        assert quiet(request_cmd, ["vps-20261215T120009-zz99"], req_dir=reqs)[0] == 3

    # 11. The follow-up plan: exclusions, staleness, the thread union, batching and query packing.
    now = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)
    plan = {"schema": COLD_FOLLOWUP_SCHEMA, "source_bundle_id": "vps-20261215T113859-56c9",
            "created_at": "2026-12-15T10:45:37Z", "max_age_h": 12,
            "post_ids": [{"id": "70001", "source": "breakout list", "created_at": "2026-12-15T09:30:01Z",
                          "reasons": ["unresolved quote join"]},
                         {"id": "70003", "source": "watchlist.md", "created_at": "2026-12-14T01:00:00Z"},
                         {"id": "70004", "created_at": "2026-12-15T11:00:00Z"}],
            "threads": [{"id": "70002", "replies": 11, "created_at": "2026-12-15T09:30:01Z"},
                        {"id": "70001", "replies": 3, "created_at": "2026-12-15T09:30:01Z"},
                        {"id": "70005", "replies": 20, "created_at": "2026-12-15T09:30:01Z"},
                        {"id": "70006", "replies": 6, "created_at": "2026-12-15T09:30:01Z"}]}
    plan_snap = json.dumps(plan, sort_keys=True)
    block = plan_followup(plan, ["70004"], 12, now=now)
    assert json.dumps(plan, sort_keys=True) == plan_snap  # never mutates the plan
    assert block["post_batches"] == [{"key": "followup:posts:1", "source": "followup",
                                      "post_ids": ["70001", "70002", "70005", "70006"]}], block["post_batches"]
    assert block["source_by_id"] == {"70001": "breakout list"}, block["source_by_id"]
    q = block["thread_queries"]
    assert [x["key"] for x in q] == ["followup:thread:1", "followup:thread:2", "followup:thread:3"], q
    assert q[0]["query"] == "(conversation_id:70001) is:reply", q[0]
    assert q[1]["query"] == "(conversation_id:70002 OR conversation_id:70006) is:reply", q[1]
    assert q[2]["query"] == "(conversation_id:70005) is:reply", q[2]
    assert q[2]["parent_ids"] == ["70005"] and q[0]["max_results"] == COLD_MAX_RESULTS
    assert all(len(x["query"]) <= COLD_LIMIT for x in q)

    # 12. Exclusions and the age window both drop, and bare id lists are accepted.
    bare = {"schema": COLD_FOLLOWUP_SCHEMA, "post_ids": ["70001", "70002"], "thread_ids": ["70002", "70003"]}
    b = plan_followup(bare, ["70002"], 12, now=now)
    assert b["post_batches"][0]["post_ids"] == ["70001", "70003"], b
    assert b["thread_queries"][0]["parent_ids"] == ["70003"], b
    stale = {"schema": COLD_FOLLOWUP_SCHEMA, "post_ids": [{"id": "70001", "created_at": "2026-12-15T00:00:00Z"}]}
    assert plan_followup(stale, [], 12, now=now) == {}
    assert plan_followup({"schema": COLD_FOLLOWUP_SCHEMA}, [], 12, now=now) == {}

    # 13. More than 100 post ids chunk, and each thread tier holds its cap.
    big = {"schema": COLD_FOLLOWUP_SCHEMA, "post_ids": [str(80000 + i) for i in range(250)]}
    assert [len(x["post_ids"]) for x in plan_followup(big, [], 12, now=now)["post_batches"]] == [100, 100, 50]
    low = {"schema": COLD_FOLLOWUP_SCHEMA,
           "threads": [{"id": str(90000 + i), "replies": 2} for i in range(13)]}
    lq = plan_followup(low, [], 12, now=now)["thread_queries"]
    assert [len(x["parent_ids"]) for x in lq] == [6, 6, 1], lq
    mid = {"schema": COLD_FOLLOWUP_SCHEMA,
           "threads": [{"id": str(91000 + i), "replies": 9} for i in range(7)]}
    assert [len(x["parent_ids"]) for x in plan_followup(mid, [], 12, now=now)["thread_queries"]] == [3, 3, 1]
    high = {"schema": COLD_FOLLOWUP_SCHEMA,
            "threads": [{"id": str(92000 + i), "replies": 15} for i in range(3)]}
    assert [len(x["parent_ids"]) for x in plan_followup(high, [], 12, now=now)["thread_queries"]] == [1, 1, 1]
    unknown = {"schema": COLD_FOLLOWUP_SCHEMA, "threads": ["93001", "93002"]}
    assert plan_followup(unknown, [], 12, now=now)["thread_queries"][0]["parent_ids"] == ["93001", "93002"]

    # 13b. One parent listed twice, across threads and thread_ids, is queried once at its largest known count.
    twice = {"schema": COLD_FOLLOWUP_SCHEMA,
             "threads": [{"id": "94001", "replies": 1}, {"id": "94002", "replies": 2}],
             "thread_ids": [{"id": "94001", "replies": 20}, "94002"]}
    twice_block = plan_followup(twice, [], 12, now=now)
    assert twice_block["post_batches"][0]["post_ids"] == ["94001", "94002"], twice_block
    twice_q = twice_block["thread_queries"]
    assert [q["parent_ids"] for q in twice_q] == [["94002"], ["94001"]], twice_q
    flat = [i for q in twice_q for i in q["parent_ids"]]
    assert sorted(flat) == ["94001", "94002"], flat

    # 14. Malformed plans and timestamps are refused instead of guessed.
    for bad in ({"post_ids": "70001"}, {"threads": {}}, {"schema": "other.v1"},
                {"post_ids": [{"id": "abc"}]}, {"post_ids": [{"id": "70001", "created_at": "not-a-time"}]},
                {"post_ids": [{"id": "70001", "created_at": "2026-12-15T09:30:01"}]},
                {"threads": [{"id": "70001", "replies": -1}]},
                {"threads": [{"id": "70001", "replies": True}]},
                {"threads": [{"id": "70001", "replies": "4"}]}, ["not", "a", "dict"]):
        try:
            plan_followup(bad, [], 12, now=now)
            raise AssertionError(f"plan accepted {bad!r}")
        except ValueError:
            pass
    for bad_age in (0, -1, True, "12", float("nan")):
        try:
            plan_followup(plan, [], bad_age, now=now)
            raise AssertionError(f"max age accepted {bad_age!r}")
        except ValueError:
            pass

    # 15. The bundle attaches followup only when it carries work, and gate1 carries the read cap.
    lanes_fix = [{"id": "lane-a", "active": True, "priority": 1, "queries": ["\"a one\" lang:en"]}]
    plain = build_cold_bundle("vps-1", ["Alpha1"], lanes_fix, [], {})
    assert "followup" not in plain and plain["gate1"]["max_api_reads"] == 50
    assert "followup" not in build_cold_bundle("vps-1", ["Alpha1"], lanes_fix, [], {}, {})
    with_plan = build_cold_bundle("vps-1", ["Alpha1"], lanes_fix, [], {}, block)
    assert with_plan["followup"] == block, with_plan["followup"]
    assert list(with_plan["followup"]) == ["post_batches", "source_by_id", "thread_queries"]
    assert build_cold_bundle("vps-1", ["Alpha1"], lanes_fix, [], {"max_api_reads": 20})[
        "gate1"]["max_api_reads"] == 20
    try:
        build_cold_bundle("vps-1", ["Alpha1"], lanes_fix, [], {}, {"post_batches": "no"})
        raise AssertionError("a malformed followup block was accepted")
    except ValueError:
        pass


def _cold_bundle_selfcheck():
    """Offline cold-bundle checks: fixtures in a temp dir, a fake transport and a fake waiter. No network."""
    import contextlib, io, tempfile

    # 1. Watchlist: multi-handle bullet, prose mention ignored, case-insensitive dedupe, spelling preserved.
    watch_text = (
        "# Watchlist\n\n"
        "- @Alpha1 (1,000 followers): first bullet\n"
        "- @beta_2, @Gamma3, @delta4: five-handle style roster\n"
        "- sees @grok and @someone_else only in the prose, no roster\n"
        "- @alpha1 (dup of Alpha1, different case)\n"
        "- @Zulu9: last\n"
    )
    handles = parse_watchlist(watch_text)
    assert handles == ["Alpha1", "beta_2", "delta4", "Gamma3", "Zulu9"], handles

    # 2. Lanes: priority-desc with stable ties, paused lane absent, every active clause exactly once.
    lanes_fix = [
        {"id": "lane-b", "active": True, "priority": 9, "queries": ["\"b one\" -is:retweet -is:reply lang:en"]},
        {"id": "lane-a", "active": True, "priority": 9,
         "queries": ["\"a one\" -is:retweet -is:reply lang:en", "\"a two\" -is:retweet -is:reply lang:en"]},
        {"id": "lane-top", "active": True, "priority": 10, "queries": ["\"top one\" -is:retweet -is:reply lang:en"]},
        {"id": "lane-paused", "active": False, "priority": 10,
         "queries": ["\"paused one\" -is:retweet -is:reply lang:en"]},
    ]
    order = [lid for lid, _ in parse_lanes(lanes_fix)]
    assert order == ["lane-top", "lane-b", "lane-a"], order

    payload = build_cold_bundle("vps-20261214T120000-ab12", handles, lanes_fix, ["22222", "11111"],
                                {"target": 30, "max_age_h": 12})
    assert payload["kind"] == "cold_hunt_bundle" and payload["id"] == "vps-20261214T120000-ab12"
    assert payload["exclude_ids"] == ["11111", "22222"], payload["exclude_ids"]
    keys = [d["key"] for d in payload["discovery"]]
    assert keys[0] == "breakout" and keys[-1] == "manual" and len(set(keys)) == len(keys), keys
    assert payload["discovery"][0]["list_id"] == COLD_BREAKOUT_LIST_ID
    assert payload["discovery"][0].get("query") is None and "query" not in payload["discovery"][0]
    lane_specs = [d for d in payload["discovery"] if d["source"].startswith("lane:")]
    assert {d["source"] for d in lane_specs} == {"lane:lane-a", "lane:lane-b", "lane:lane-top"}, lane_specs
    blob = " ".join(d["query"] for d in payload["discovery"] if "query" in d)
    for clause in ('"a one"', '"a two"', '"b one"', '"top one"'):
        assert blob.count(clause) == 1, (clause, blob.count(clause))
    assert "paused one" not in blob
    for d in payload["discovery"]:
        if "query" in d:
            assert len(d["query"]) <= COLD_LIMIT, (len(d["query"]), d["key"])
        if d["key"] in ("watch:1", "lane:lane-a:1", "lane:lane-b:1", "lane:lane-top:1"):
            assert d["query"].endswith(COLD_SUFFIX), d["query"]
    manual = [d for d in payload["discovery"] if d["key"] == "manual"][0]
    assert manual["query"] == COLD_MANUAL_QUERY
    g = payload["gate1"]
    assert g["ali_handle"] == COLD_ALI_HANDLE and g["off_niche_handles"] == \
        list(COLD_OFF_NICHE_HANDLES) + list(COLD_EXTRA_OFF_NICHE_HANDLES)
    assert "chadappdev" in g["off_niche_handles"] and "chadappdev" not in COLD_OFF_NICHE_HANDLES
    assert g["max_age_h"] == 12 and g["require_full_expansions"] is True and g["replies_per_thread"] == 6
    assert g["max_api_reads"] == 50
    assert "target" not in g and "target" not in payload  # local progress metadata only
    assert "followup" not in payload

    # 2b. Balanced watchlist groups: ceil(N/10) contiguous slices in roster order, keys numbered from 1 across
    # splits, terms flattened back to the exact input order once, every query inside 512 with one suffix.
    def handles_for(count):
        return ["u" + str(i).zfill(14) for i in range(count)]  # 15 characters: the longest legal handle

    assert len(handles_for(1)[0]) == 15 and HANDLE_RE.match(handles_for(1)[0])
    reference = build_cold_bundle("vps-20261214T120000-ab12", ["Alpha1"], lanes_fix, [], {})
    for total, expected_sizes in ((1, [1]), (10, [10]), (11, [6, 5]), (103, [10] * 4 + [9] * 7)):
        roster = handles_for(total)
        grouped = build_cold_bundle("vps-20261214T120000-ab12", roster, lanes_fix, [], {})
        watch = [d for d in grouped["discovery"] if d["key"].startswith("watch:")]
        assert [d["key"] for d in watch] == ["watch:%d" % i for i in range(1, len(watch) + 1)], watch
        assert [d["query"].count("from:") for d in watch] == expected_sizes, (total, watch)
        assert all(d["source"] == "watchlist.md" and d["max_results"] == COLD_MAX_RESULTS for d in watch)
        flattened = []
        for d in watch:
            assert len(d["query"]) <= COLD_LIMIT, (total, d["key"], len(d["query"]))
            assert d["query"].endswith(COLD_SUFFIX) and d["query"].count(COLD_SUFFIX) == 1, d["query"]
            inner = d["query"][1:-(len(COLD_SUFFIX) + 1)]
            assert not any("(" in part for part in inner.split(" OR ")), d["query"]
            flattened.extend(part[len("from:"):] for part in inner.split(" OR "))
        assert flattened == roster, (total, flattened)
        assert len(set(flattened)) == len(roster)
        if total == 103:
            assert len(watch) == 11 and len(grouped["discovery"]) == 16, grouped["discovery"]
            assert [d for d in grouped["discovery"] if not d["key"].startswith("watch:")] == \
                [d for d in reference["discovery"] if not d["key"].startswith("watch:")]

    # 2c. Read ceilings: an explicit 110 thread ceiling rides inside the unchanged 50-read default; no target sent.
    hunts = build_cold_bundle("vps-20261214T120000-ab12", handles_for(103), lanes_fix, [],
                              {"max_thread_candidates": 110})
    assert hunts["gate1"]["max_thread_candidates"] == 110, hunts["gate1"]
    assert hunts["gate1"]["max_api_reads"] == 50, hunts["gate1"]
    assert "target" not in hunts and "target" not in hunts["gate1"]
    assert reference["gate1"]["max_thread_candidates"] == 75, reference["gate1"]
    assert "target" not in reference and "target" not in reference["gate1"]

    # 3. 512/513 character boundaries, and a term that has to wait for the next group.
    assert len(pack_queries(["a" * 510], "", wrap=False)[0]) == 512
    try:
        pack_queries(["a" * 511], "", wrap=False)
        raise AssertionError("a 513-character query was accepted")
    except ValueError:
        pass
    two = pack_queries(["x" * 300, "y" * 300], "", wrap=False)
    assert len(two) == 2 and two[0].startswith("(x") and two[1].startswith("(y"), two
    assert pack_queries(["t1", "t2"], "", wrap=True) == ["((t1) OR (t2))"]

    # 4. Exclusion union: snapshot values, entries, flat tweet_ids and the extra file, sorted lexically.
    snap_obj = {"ali_replied_parent_tweet_ids": [11111, 22222], "bot_cold_item_tweet_ids": ["33333"],
                "generated_at": "2026-12-06T17:01:14Z", "truncated": {"a": 1}}
    pushed_obj = {"updated_at": "x", "entries": [{"tweet_id": "44444", "author": "a"}],
                  "tweet_ids": ["44444", "55555"]}
    got = bundle_exclude_ids(snap_obj, pushed_obj, [66666, "77777"])
    assert got == ["11111", "22222", "33333", "44444", "55555", "66666", "77777"], got
    assert bundle_exclude_ids(snap_obj, None) == ["11111", "22222", "33333"]  # missing pushed file is fine
    assert bundle_exclude_ids(snap_obj, [900001], {"entries": [{"tweet_id": "88888"}]})[-1] == "900001"

    # 5. Malformed inputs are refused, never silently repaired.
    for bad in (lambda: parse_watchlist("no bullets at all"),
                lambda: bundle_exclude_ids("not a snapshot"),
                lambda: bundle_exclude_ids(snap_obj, None, [{"tweet_id": "1"}]),
                lambda: bundle_exclude_ids(snap_obj, None, ["not-an-id"]),
                lambda: bundle_exclude_ids(snap_obj, None, {"entries": [{}]}),
                lambda: bundle_exclude_ids(snap_obj, None, {"tweet_ids": [1234]}),
                lambda: parse_lanes({"id": "x"}),
                lambda: parse_lanes([{"id": "x", "active": True, "priority": 1, "queries": []}]),
                lambda: parse_lanes([{"id": "x", "active": False}, {"id": "x", "active": True,
                                                         "queries": ["q"]}]),
                lambda: build_cold_bundle("vps-1", [], lanes_fix, [], {}),
                lambda: build_cold_bundle("vps-1", ["ok", "bad handle"], lanes_fix, [], {}),
                lambda: build_cold_bundle("vps-1", handles, lanes_fix, [], {"replies_per_thread": 7}),
                lambda: build_cold_bundle("vps-1", handles, lanes_fix, [], {"max_age_h": 0})):
        try:
            bad()
        except ValueError:
            continue
        raise AssertionError("malformed input was accepted")

    # 6. The command: invalid arguments refused before any send, dry run side-effect free, one live send, wait checked.
    with tempfile.TemporaryDirectory() as t:
        wl, lj = Path(t) / "watchlist.md", Path(t) / "lanes.json"
        snap, pus = Path(t) / "snapshot.json", Path(t) / "pushed.json"
        exf = Path(t) / "extra.json"
        wl.write_text(watch_text, encoding="utf-8")
        lj.write_text(json.dumps(lanes_fix), encoding="utf-8")
        snap.write_text(json.dumps(snap_obj), encoding="utf-8")
        pus.write_text(json.dumps(pushed_obj), encoding="utf-8")
        exf.write_text(json.dumps(["12345"]), encoding="utf-8")
        paths = {"watch_path": wl, "lanes_path": lj, "snapshot_path": snap, "pushed_path": pus,
                 "req_dir": Path(t) / "reqs"}
        reqs = paths["req_dir"]
        sent = []
        real_new_id = globals()["new_id"]
        seq = []

        def fixed_id(now=None):  # deterministic ids so a repeated run never collides in the temp tree
            seq.append(1)
            return "vps-test-%04d" % len(seq)

        globals()["new_id"] = fixed_id

        def fake_send(payload):
            sent.append(payload)
            return True, f"grok bridge: POST accepted HTTP 202 id={payload.get('id')}"

        def run(args):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = cold_bundle_cmd(list(args), sender=fake_send, **paths)
            return rc, out.getvalue(), err.getvalue()

        bad_args = (["--target", "0"], ["--target", "1.5"], ["--target", "-1"], ["--nope"], ["stray"],
                    ["--dry-run", "--wait"], ["--timeout", "30"], ["--dry-run", "--dry-run"],
                    ["--max-age-h", "0"], ["--max-api-reads", "0"], ["--max-api-reads", "2.5"],
                    ["--replies-per-thread", "7"], ["--max-thread-candidates", "0"],
                    ["--target"], ["--extra-exclude", ""], ["--extra-exclude", "   "],
                    ["--extra-exclude", "/definitely/missing.json"], ["--followup", ""],
                    ["--followup", "/definitely/missing-plan.json"])
        for args in bad_args:
            rc, _, _ = run(args)
            assert rc == 2, (args, rc)
            assert not sent, args
        assert not reqs.exists(), "a refused call staged a request"

        rc, out, err = run(["--dry-run", "--target", "7", "--extra-exclude", str(exf)])
        assert rc == 0 and not sent, (rc, len(sent))
        dry = json.loads(out)
        assert dry["kind"] == "cold_hunt_bundle" and "12345" in dry["exclude_ids"], dry["exclude_ids"]
        assert "target 7" in err and "dry run" in err, err
        assert "max_api_reads 50" in err and "follow-up" in err, err
        assert dry["gate1"]["max_api_reads"] == 50 and "followup" not in dry
        assert not reqs.exists(), "a dry run staged a request"

        rc, out, _ = run([])
        assert rc == 0 and len(sent) == 1 and set(sent[0]) == {"id"}, (rc, sent)
        rid = sent[0]["id"]
        assert rid.startswith("vps-"), rid
        staged = json.loads((reqs / (rid + ".json")).read_text(encoding="utf-8"))
        assert staged["kind"] == COLD_KIND and staged["id"] == rid
        assert staged["exclude_ids"] == sorted({str(x) for x in staged["exclude_ids"]})
        assert read_staged_request(rid, reqs) == staged

        def ok_wait(rid, timeout):
            return {"id": rid, "kind": "cold_hunt_bundle", "ok": True, "source": "grokbot-x-api",
                    "fetched_at": "2026-12-14T12:00:00Z", "x_reads_used": 3, "stats": {"discovered": 2},
                    "parents": [], "threads": {}}, None

        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cold_bundle_cmd(["--wait", "--timeout", "5"], sender=fake_send, waiter=ok_wait, **paths)
        assert rc == 0 and "x_reads_used=3" in out.getvalue() and "waiting" in out.getvalue(), out.getvalue()
        assert "parents=0" in out.getvalue() and "threads=0" in out.getvalue(), out.getvalue()
        assert len(sent) == 2

        def run_wait(extra=None, source="grokbot-x-api", omit=(), err=None, raw_error=None,
                     id_value=None, kind=None):
            def waiter(rid, timeout):
                if err is not None:
                    return None, err.format(rid=rid)
                res = {"id": rid if id_value is None else id_value,
                       "kind": COLD_KIND if kind is None else kind,
                       "ok": raw_error is None, "source": source,
                       "fetched_at": "2026-12-14T12:00:00Z", "x_reads_used": 4, "stats": {}}
                if "threads" not in omit:
                    res["threads"] = {}
                if extra:
                    res.update(extra)
                for k in omit:
                    res.pop(k, None)
                if raw_error is not None:
                    res["error"] = raw_error
                return res, None
            before = len(sent)
            out2 = io.StringIO()
            with contextlib.redirect_stdout(out2):
                rc = cold_bundle_cmd(["--wait", "--timeout", "5"], sender=fake_send, waiter=waiter, **paths)
            assert len(sent) == before + 1, "wait never resubmits"
            return rc, out2.getvalue()

        # Every supported parent collection shape counts correctly (normalized list, raw parents.data,
        # top-level data, and list/singleton data), including empty collections.
        ok_shapes = [
            ({"parents": [{"id": "1"}, {"id": "2"}]}, 2),
            ({"parents": []}, 0),
            ({"parents": {"data": [{"id": "1"}]}}, 1),
            ({"parents": {"data": []}}, 0),
            ({"parents": {"data": {"id": "1"}, "includes": {}}}, 1),
            ({"data": [{"id": "1"}, {"id": "2"}, {"id": "3"}]}, 3),
            ({"data": []}, 0),
            ({"data": {"id": "1"}}, 1),
        ]
        for extra, expected in ok_shapes:
            rc, out3 = run_wait(extra=extra)
            assert rc == 0 and f"parents={expected}" in out3, (extra, rc, out3)

        # Missing, malformed or ambiguous collections are refused safely, never crashed or silently zeroed.
        for extra in ({}, {"parents": None}, {"parents": "nope"}, {"parents": {"includes": {}}},
                      {"parents": {"data": None}}, {"parents": [], "data": []}, {"data": None},
                      {"data": "nope"}, {"data": {}}, {"parents": [], "threads": None}):
            rc, out3 = run_wait(extra=extra)
            assert rc == 3 and "bad result collection" in out3, (extra, rc, out3)
        rc, out3 = run_wait(extra={"parents": []}, omit=("threads",))
        assert rc == 3 and "bad result collection" in out3, (rc, out3)

        # Exact source, id and kind are enforced; a failed run never dumps its raw error text.
        for src in (None, "", "monid", "burners-fallback", "grokbot-x-api "):
            rc, out3 = run_wait(extra={"parents": []}, source=src)
            assert rc == 3 and "source is not grokbot-x-api" in out3, (src, rc, out3)
        rc, out3 = run_wait(extra={"parents": []}, id_value="vps-other")
        assert rc == 3 and "id mismatch" in out3, (rc, out3)
        rc, out3 = run_wait(extra={"parents": []}, kind="x_fetch")
        assert rc == 3 and "kind mismatch" in out3, (rc, out3)
        rc, out3 = run_wait(extra={"parents": []}, raw_error="SECRET-RAW-ERROR")
        assert rc == 3 and "SECRET-RAW-ERROR" not in out3 and "reported a failure" in out3, (rc, out3)
        rc, out3 = run_wait(extra={"parents": []}, err="no result for {rid} after 5s")
        assert rc == 3 and "no result for" in out3, (rc, out3)

        # The Dec 15 raw shape goes through the adapter before anything is counted or checked.
        raw = {"id": None, "kind": COLD_KIND, "ok": True, "source": "grokbot-x-api",
               "fetched_at": "2026-12-15T11:38:59+00:00", "x_reads_used": 9, "stats": {"discovered": 2},
               "parents": {"data": [{"id": "70001", "_spec": "breakout",
                                     "created_at": "2026-12-15T09:30:01+00:00",
                                     "public_metrics": {"repost_count": 0, "impression_count": 100},
                                     "referenced_posts": [{"type": "quoted", "id": "80001"}]}],
                           "includes": {"posts": [{"id": "80001", "text": "quoted"}]}},
               "threads": {"70001": [{"id": "60001",
                                      "referenced_posts": [{"type": "replied_to", "id": "70001"}]}]},
               "manual_replies": [{"id": "90001",
                                   "referenced_posts": [{"type": "replied_to", "id": "70001"}]}]}

        def raw_waiter(rid, timeout, fetched_at=None, reads=None):
            doc = dict(raw)
            doc["id"] = rid
            if fetched_at is not None:
                doc["fetched_at"] = fetched_at
            if reads is not None:
                doc["x_reads_used"] = reads
            return doc, None

        out4 = io.StringIO()
        with contextlib.redirect_stdout(out4):
            rc = cold_bundle_cmd(["--wait", "--timeout", "5"], sender=fake_send,
                                 waiter=lambda rid, t: raw_waiter(rid, t), **paths)
        text = out4.getvalue()
        assert rc == 0 and "parents=1" in text and "threads=1" in text, (rc, text)
        assert "x_reads_used=9" in text and "max_api_reads=50" in text, text
        assert "fetched_at=2026-12-15T11:38:59Z" in text, text

        out5 = io.StringIO()
        with contextlib.redirect_stdout(out5):
            rc = cold_bundle_cmd(["--wait", "--timeout", "5"], sender=fake_send,
                                 waiter=lambda rid, t: raw_waiter(rid, t, fetched_at="2026-12-15T11:38:59+03:00"),
                                 **paths)
        assert rc == 3 and "bad result collection" in out5.getvalue(), (rc, out5.getvalue())

        # A run that spent more reads than the cap is reported, never hidden.
        out6 = io.StringIO()
        with contextlib.redirect_stdout(out6):
            rc = cold_bundle_cmd(["--wait", "--timeout", "5", "--max-api-reads", "50"], sender=fake_send,
                                 waiter=lambda rid, t: raw_waiter(rid, t, reads=70), **paths)
        assert rc == 0 and "above the 50 read cap" in out6.getvalue(), out6.getvalue()

        # --followup preplans the next normal bundle, and the dry run reports what it attached.
        stamp = datetime.now(timezone.utc).isoformat()
        plan_file = Path(t) / "plan.json"
        plan_file.write_text(json.dumps({
            "schema": COLD_FOLLOWUP_SCHEMA, "source_bundle_id": "vps-20261215T113859-56c9",
            "created_at": stamp, "max_age_h": 12,
            "post_ids": [{"id": "70001", "source": "breakout list", "created_at": stamp}],
            "threads": [{"id": "70002", "replies": 11, "created_at": stamp}]}), encoding="utf-8")
        before_fol = len(sent)
        rc, out, err = run(["--dry-run", "--followup", str(plan_file)])
        assert rc == 0 and len(sent) == before_fol, (rc, len(sent))
        dry2 = json.loads(out)
        assert dry2["followup"]["post_batches"][0]["post_ids"] == ["70001", "70002"], dry2["followup"]
        assert dry2["followup"]["source_by_id"] == {"70001": "breakout list"}, dry2["followup"]
        assert dry2["followup"]["thread_queries"][0]["parent_ids"] == ["70002"]
        assert "follow-up 2 post ids in 1 batches" in err, err
        plan_file.write_text("null", encoding="utf-8")
        rc, out, err = run(["--followup", str(plan_file)])
        assert rc == 2 and len(sent) == before_fol, (rc, len(sent))
        # --lanes overrides the lanes file cleanly from CLI and refuses missing/empty paths.
        alt_lanes = Path(t) / "alt-lanes.json"
        alt_lanes.write_text(json.dumps([
            {"id": "fast-lane-x", "active": True, "priority": 10,
             "queries": ['"coding agent" -is:retweet -is:reply lang:en']}]), encoding="utf-8")
        rc, out, err = run(["--dry-run", "--lanes", str(alt_lanes)])
        assert rc == 0 and len(sent) == before_fol, (rc, out, err)
        dry_lanes = json.loads(out)
        lane_keys = [s["key"] for s in dry_lanes["discovery"] if s["source"].startswith("lane:")]
        assert lane_keys == ["lane:fast-lane-x:1"], lane_keys
        rc, out, err = run(["--dry-run", "--lanes", str(Path(t) / "missing-lanes.json")])
        assert rc == 2 and "missing or unreadable" in out, (rc, out)
        rc, out, err = run(["--dry-run", "--lanes", "   "])
        assert rc == 2 and "--lanes needs a nonempty file path" in out, (rc, out)
        globals()["new_id"] = real_new_id


def _idea_bundle_selfcheck():
    """Offline checks for the idea roster, request builder and grok-idea-bundle command."""
    import contextlib, io, tempfile

    def watch_text(core, extras=True):
        lines = ["# Watchlist", ""]
        for i in range(core):
            lines.append(f"- @acct{i:02d}: niche account")
        if extras:
            for extra in ("Ali_Homsi", "armandaspuckus", "jbfinancebull", "offxaii",
                          "RYANGROWTHH", "0xmorlex", "tobiadonadon_"):
                lines.append(f"- @{extra}: excluded or duplicate")
        return "\n".join(lines) + "\n"

    full_text = watch_text(20, True)
    roster = idea_roster(full_text)
    assert roster[:len(IDEA_PRIMARY_HANDLES)] == list(IDEA_PRIMARY_HANDLES), roster[:12]
    assert len(roster) == len(IDEA_PRIMARY_HANDLES) + 20, roster
    folds = [h.casefold() for h in roster]
    assert len(folds) == len(set(folds)), "roster has a casefold duplicate"
    for excluded in list(COLD_OFF_NICHE_HANDLES) + [COLD_ALI_HANDLE]:
        assert excluded.casefold() not in folds, excluded
    assert "acct00" in roster and "acct19" in roster
    assert "ryangrowthh" in roster and "RYANGROWTHH" not in roster
    assert "0xMorlex" in roster and "0xmorlex" not in roster
    assert roster.count("tobiadonadon_") == 1
    for bad_watch in (watch_text(19, False), "no bullets here",
                      watch_text(19, False) + "- @Ali_Homsi: ali\n- @offxaii: off niche\n",
                      watch_text(19, False) + "- @ACCT00: duplicate of the first handle\n"):
        try:
            idea_roster(bad_watch)
            raise AssertionError("an invalid roster was accepted")
        except ValueError:
            pass

    fixed_now = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)
    fixed_rid = "vps-20261215T120000-ab12"
    payload = build_idea_bundle(fixed_rid, full_text, days=7, max_results=50, now=fixed_now)
    assert set(payload) == {"id", "kind", "fetch"}, payload.keys()
    assert payload["id"] == fixed_rid and payload["kind"] == "x_fetch"
    assert set(payload["fetch"]) == {"fetches"}
    fetches = payload["fetch"]["fetches"]
    all_keys = [entry["key"] for entry in fetches]
    assert len(all_keys) == len(set(all_keys)), all_keys
    list_specs = [entry for entry in fetches if entry["key"] == "idea_list_01"]
    visual_specs = [entry for entry in fetches if entry["key"] == "idea_visual_01"]
    assert len(list_specs) == 1 and len(visual_specs) == 1, (list_specs, visual_specs)
    list_spec = list_specs[0]
    assert set(list_spec) == {"key", "list_id", "max_results"}, list_spec
    assert list_spec["list_id"] == COLD_BREAKOUT_LIST_ID == "2126784361575899343", list_spec
    assert list_spec["max_results"] == 50 and "query" not in list_spec and "since" not in list_spec
    query_specs = [entry for entry in fetches if "query" in entry]
    assert len(query_specs) == len(fetches) - 1, query_specs
    for entry in query_specs:
        assert set(entry) == {"key", "query", "since", "max_results"}, entry
        assert entry["max_results"] == 50 and entry["since"].endswith("Z")
        assert len(entry["query"]) <= COLD_LIMIT, (entry["key"], len(entry["query"]))
        assert entry["query"].endswith(COLD_SUFFIX), entry["key"]
        assert "since:" not in entry["query"]
        assert "bookmark" not in entry["query"].lower() and "follower" not in entry["query"].lower()
        assert "min_faves:" not in entry["query"] and "min_replies:" not in entry["query"], entry["key"]
    assert COLD_SUFFIX.count('-\"') == 6
    format_specs = [f for f in fetches if f["key"].startswith("idea_format_")]
    roster_specs = [f for f in fetches if f["key"].startswith("idea_roster_")]
    pop_specs = [f for f in fetches if f["key"].startswith("idea_pop_")]
    visual_spec = visual_specs[0]
    assert visual_spec["query"] == IDEA_VISUAL_QUERY + COLD_SUFFIX, visual_spec["query"]
    assert "has:images" in visual_spec["query"]
    for term in ("builder", '"Grok Bot"', '"AI agent"', '"X growth"'):
        assert term in visual_spec["query"], (term, visual_spec["query"])
    assert visual_spec["query"].count(COLD_SUFFIX) == 1, visual_spec["query"]
    assert visual_spec["since"] == format_specs[0]["since"], (visual_spec, format_specs[0])
    assert [f["key"] for f in format_specs] == ["idea_format_01", "idea_format_02",
                                                "idea_format_03", "idea_format_04"]
    assert fetches[:5] == [list_spec] + format_specs
    want_format = [
        '("Grok Bot" OR "Grok agents")' + COLD_SUFFIX,
        '("AI agent workflow" OR "agent setup")' + COLD_SUFFIX,
        '("X growth" OR "small creators")' + COLD_SUFFIX,
        '("Claude Code" OR "coding agents" OR Codex)' + COLD_SUFFIX,
    ]
    assert [f["query"] for f in format_specs] == want_format
    assert all(f["since"] == "2026-12-08T12:00:00Z" for f in format_specs)
    assert [f["key"] for f in roster_specs] == [f"idea_roster_{i:02d}" for i in range(1, len(roster_specs) + 1)]
    assert len(roster_specs) == 3, roster_specs
    assert all(f["since"] == "2026-12-13T12:00:00Z" for f in roster_specs)
    flat, counts = [], []
    for entry in roster_specs:
        inner = entry["query"][1:-(len(COLD_SUFFIX) + 1)]
        parts = inner.split(" OR ")
        counts.append(len(parts))
        assert len(parts) <= IDEA_GROUP_MAX
        for part in parts:
            assert part.startswith("from:"), part
            flat.append(part[5:])
    assert counts == [10, 10, 9], counts
    assert flat == roster, flat
    assert [f["key"] for f in pop_specs] == ["idea_pop_01", "idea_pop_02", "idea_pop_03"]
    assert pop_specs[0]["query"] == ('("Grok Bot" OR "Claude Code" OR Codex OR "X growth") '
                                     '(launch OR audit OR update OR broken OR workflow)' + COLD_SUFFIX)
    assert pop_specs[1]["query"] == (IDEA_POP_DEMO_MODELS + " " + IDEA_POP_DEMO_SIGNALS
                                     + " has:videos" + COLD_SUFFIX)
    assert "has:videos" in pop_specs[1]["query"] and "Astra" in pop_specs[1]["query"]
    assert pop_specs[2]["query"] == IDEA_POP_TREND_TOPICS + " " + IDEA_POP_TREND_SIGNALS + COLD_SUFFIX
    assert all(f["since"] == "2026-12-14T12:00:00Z" for f in pop_specs)
    assert [f["key"] for f in fetches] == (["idea_list_01"]
                                           + [f["key"] for f in format_specs]
                                           + [f["key"] for f in roster_specs]
                                           + [f["key"] for f in pop_specs]
                                           + ["idea_visual_01"])

    for days_v, results_v in ((1, 10), (3, 25), (7, 100)):
        b = build_idea_bundle(fixed_rid, full_text, days=days_v, max_results=results_v, now=fixed_now)
        for entry in b["fetch"]["fetches"]:
            assert entry["max_results"] == results_v
            if entry["key"] == "idea_list_01":
                assert "query" not in entry and "since" not in entry, entry
                continue
            if entry["key"].startswith("idea_format_") or entry["key"] == "idea_visual_01":
                want = _idea_z(fixed_now - timedelta(days=days_v))
            elif entry["key"].startswith("idea_roster_"):
                want = _idea_z(fixed_now - timedelta(days=min(days_v, 2)))
            else:
                want = _idea_z(fixed_now - timedelta(days=min(days_v, 1)))
            assert entry["since"] == want, (days_v, entry["key"], entry["since"], want)

    for kwargs in ({"days": 0}, {"days": 8}, {"days": -1}, {"days": True}, {"days": 1.5},
                   {"days": "7"}, {"max_results": 9}, {"max_results": 101},
                   {"max_results": True}, {"max_results": "50"}, {"max_results": 10.0}):
        try:
            build_idea_bundle(fixed_rid, full_text, now=fixed_now, **kwargs)
            raise AssertionError(f"invalid build option accepted: {kwargs!r}")
        except ValueError:
            pass
    for bad_rid in ("", "../x", "msg-1", "vps-a b", None):
        try:
            build_idea_bundle(bad_rid, full_text, now=fixed_now)
            raise AssertionError(f"invalid request id accepted: {bad_rid!r}")
        except ValueError:
            pass

    real_suffix = globals()["COLD_SUFFIX"]
    try:
        globals()["COLD_SUFFIX"] = " " + "z" * 390
        over = build_idea_bundle(fixed_rid, full_text, days=2, max_results=25, now=fixed_now)
        over_fetches = over["fetch"]["fetches"]
        over_suffix = globals()["COLD_SUFFIX"]
        over_queries = [f for f in over_fetches if "query" in f]
        assert all(len(f["query"]) <= COLD_LIMIT for f in over_queries)
        assert all(f["query"].endswith(over_suffix) for f in over_queries)
        assert len([f for f in over_fetches if f["key"] == "idea_list_01"]) == 1
        assert len([f for f in over_fetches if f["key"] == "idea_visual_01"]) == 1
        over_roster = [f for f in over_fetches if f["key"].startswith("idea_roster_")]
        assert len(over_roster) > 3, len(over_roster)
        flat2 = []
        for entry in over_roster:
            inner = entry["query"][1:-(len(over_suffix) + 1)]
            parts = inner.split(" OR ")
            assert 1 <= len(parts) <= IDEA_GROUP_MAX
            assert all(part.startswith("from:") for part in parts)
            flat2.extend(part[5:] for part in parts)
        assert flat2 == roster
        long_handle = "abcdefghijklmno"
        assert len(long_handle) == 15
        long_text = full_text + f"- @{long_handle}: long handle\n"
        globals()["COLD_SUFFIX"] = " " + "q" * 490
        try:
            build_idea_bundle(fixed_rid, long_text, days=2, max_results=25, now=fixed_now)
            raise AssertionError("an unsplittable roster term was accepted")
        except ValueError as exc:
            assert "cannot fit" in str(exc), exc
    finally:
        globals()["COLD_SUFFIX"] = real_suffix

    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        wl = root / "watchlist.md"
        wl.write_text(full_text, encoding="utf-8")
        req_dir = root / "reqs"
        real_req_dir = globals()["REQ_DIR"]
        real_new_id = globals()["new_id"]
        ids_seen = []

        def fixed_new_id(now=None):
            ids_seen.append(now)
            return "vps-20261215T120000-%04d" % len(ids_seen)

        globals()["REQ_DIR"] = req_dir
        globals()["new_id"] = fixed_new_id

        def no_send(*a, **kw):
            raise AssertionError("unexpected send")

        def run(args, **kw):
            out, err = io.StringIO(), io.StringIO()
            opts = {"watch_path": wl, "now": fixed_now, "sender": no_send}
            opts.update(kw)
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = idea_bundle_cmd(list(args), **opts)
            return rc, out.getvalue(), err.getvalue()

        try:
            bad_args = (
                ["--days", "0"], ["--days", "8"], ["--days", "-1"], ["--days", "1.5"],
                ["--days", "x"], ["--days"], ["--days", "7", "--days", "7"],
                ["--max-results", "9"], ["--max-results", "101"], ["--max-results", "0"],
                ["--max-results", "x"], ["--max-results"], ["--max-results", "50.0"],
                ["--nope"], ["--nope", "1"], ["stray"], ["-x"],
                ["--dry-run", "--wait"], ["--wait", "--dry-run"], ["--timeout", "30"],
                ["--wait", "--timeout", "0"], ["--wait", "--timeout", "x"],
                ["--wait", "--timeout", "-5"], ["--wait", "--timeout"],
                ["--dry-run", "--dry-run"], ["--wait", "--wait"],
            )
            for args in bad_args:
                rc, out, err = run(args)
                assert rc == 2, (args, rc, out, err)
                assert not req_dir.exists(), "a refused call staged a request"
            assert not ids_seen, "a refused call built an id"

            rc, out, err = run(["--dry-run", "--days", "3", "--max-results", "25"])
            assert rc == 0 and err == "", (rc, err)
            assert not req_dir.exists(), "a dry run staged or created the request directory"
            dry_payload = json.loads(out)
            assert set(dry_payload) == {"id", "kind", "fetch"}
            assert dry_payload["id"] == "vps-20261215T120000-0001", dry_payload["id"]
            assert ids_seen[-1] == fixed_now, (ids_seen[-1], fixed_now)
            expected_dry = build_idea_bundle(dry_payload["id"], full_text, days=3, max_results=25,
                                             now=fixed_now)
            assert dry_payload == expected_dry
            assert out == json.dumps(expected_dry, indent=1) + "\n"
            assert "grok bridge" not in out and "SECRET" not in out

            sent = []

            def fake_send(body):
                sent.append(body)
                return True, f"grok bridge: POST accepted HTTP 202 id={body.get('id')}"

            rc, out, err = run(["--days", "7", "--max-results", "50"], sender=fake_send)
            assert rc == 0 and len(sent) == 1, (rc, len(sent), out, err)
            body = sent[0]
            assert list(body) == ["id"] and set(body) == {"id"}, body
            live_id = body["id"]
            assert live_id.startswith("vps-20261215T120000-"), live_id
            assert live_id in out
            staged_path = req_dir / (live_id + ".json")
            assert staged_path.is_file()
            assert json.loads(staged_path.read_text(encoding="utf-8")) == build_idea_bundle(
                live_id, full_text, days=7, max_results=50, now=fixed_now)
            st = os.stat(staged_path, follow_symlinks=False)
            assert not st.st_mode & 0o077
            assert "SECRET" not in out + err and "~/.config" not in out + err

            def refuse_send(body):
                return False, f"grok bridge: POST rejected HTTP 500 id={body.get('id')}"

            def no_wait(rid, timeout):
                raise AssertionError("a refused send must not wait")

            rc, out, err = run(["--wait", "--timeout", "11"], sender=refuse_send, waiter=no_wait)
            assert rc == 2 and "HTTP 500" in out and "staged" in out, (rc, out, err)

            keys = [f["key"] for f in build_idea_bundle(
                "vps-20261215T120000-0000", full_text, days=7, max_results=50,
                now=fixed_now)["fetch"]["fetches"]]
            assert "idea_list_01" in keys and "idea_visual_01" in keys, keys

            def make_res(rid, **changes):
                res = {"id": rid, "kind": "x_fetch", "ok": True,
                       "fetched_at": "2026-12-15T12:00:05+00:00",
                       "data": {k: [] for k in keys}, "x_reads_used": 7,
                       "raw": "SECRET-RAW-DUMP"}
                res.update(changes)
                return res

            calls = []

            def waiter_empty(rid, timeout):
                calls.append((rid, timeout))
                return make_res(rid), None

            before = len(sent)
            rc, out, err = run(["--wait", "--timeout", "12"], sender=fake_send,
                               waiter=waiter_empty)
            assert rc == 0, (rc, out, err)
            assert len(sent) == before + 1 and len(calls) == 1
            sent_id = sent[-1]["id"]
            assert calls[0] == (sent_id, 12), calls
            assert f"ok id={sent_id}" in out
            assert "fetched_at=2026-12-15T12:00:05Z" in out
            assert f"keys={len(keys)}" in out and "x_reads_used=7" in out
            assert "SECRET-RAW-DUMP" not in out + err
            assert f"waiting up to 12s for {sent_id}" in err

            def waiter_null(rid, timeout):
                return make_res(rid, data={k: [{"id": "1"}] for k in keys}, x_reads_used=True), None

            rc, out, err = run(["--wait", "--timeout", "5"], sender=fake_send, waiter=waiter_null)
            assert rc == 0 and "x_reads_used=null" in out, (rc, out)
            assert f"x_reads_used={len(keys)}" not in out

            def waiter_timeout(rid, timeout):
                return None, f"no result for {rid} after {timeout}s"

            before = len(sent)
            rc, out, err = run(["--wait", "--timeout", "9"], sender=fake_send,
                               waiter=waiter_timeout)
            pending_id = sent[-1]["id"]
            assert rc == 3 and len(sent) == before + 1
            assert f"pending id={pending_id}" in out and "no result for" in out, out

            def wait_with(fn):
                def waiter(rid, timeout):
                    return fn(rid), None
                return run(["--wait", "--timeout", "5"], sender=fake_send, waiter=waiter)

            rc, out, err = wait_with(
                lambda rid: make_res(rid, ok=False, data=None, error="SECRET-RAW-ERROR"))
            assert rc == 1 and "reported a failure" in out and "missing keys:" in out
            assert keys[0] in out and "SECRET-RAW-ERROR" not in out + err

            partial = {k: [] for k in keys[:-1]}
            rc, out, err = wait_with(lambda rid: make_res(rid, data=partial, x_reads_used=4))
            assert rc == 1 and "missing coverage" in out and keys[-1] in out
            assert "x_reads_used=4" in out

            missing_list = {k: [] for k in keys if k != "idea_list_01"}
            rc, out, err = wait_with(lambda rid: make_res(rid, data=missing_list, x_reads_used=3))
            assert rc == 1 and "missing coverage" in out and "idea_list_01" in out
            assert "x_reads_used=3" in out

            rc, out, err = wait_with(
                lambda rid: make_res(rid, errors={keys[1]: "RAW-ERROR-TEXT"}))
            assert rc == 1 and "per-key errors" in out and keys[1] in out
            assert "RAW-ERROR-TEXT" not in out + err

            nested = {k: [] for k in keys}
            nested[keys[2]] = {"error": "RAW-NESTED-SECRET"}
            rc, out, err = wait_with(lambda rid: make_res(rid, data=nested))
            assert rc == 1 and keys[2] in out and "RAW-NESTED-SECRET" not in out + err

            none_data = {k: [] for k in keys}
            none_data[keys[3]] = None
            rc, out, err = wait_with(lambda rid: make_res(rid, data=none_data))
            assert rc == 1 and keys[3] in out

            none_item = {k: [] for k in keys}
            none_item[keys[1]] = [None]
            rc, out, err = wait_with(lambda rid: make_res(rid, data=none_item))
            assert rc == 1 and keys[1] in out

            error_item = {k: [] for k in keys}
            error_item[keys[2]] = [{"error": "failed"}]
            rc, out, err = wait_with(lambda rid: make_res(rid, data=error_item))
            assert rc == 1 and keys[2] in out

            empty_payload = {k: [] for k in keys}
            empty_payload[keys[1]] = {}
            rc, out, err = wait_with(lambda rid: make_res(rid, data=empty_payload))
            assert rc == 1 and "missing coverage" in out and keys[1] in out

            rc, out, err = wait_with(lambda rid: make_res(rid, data=None))
            assert rc == 1 and "not keyed" in out

            rc, out, err = wait_with(
                lambda rid: make_res(rid, data=[], key_errors={"k": "failed"}))
            assert rc == 1 and "malformed error data" in out

            rc, out, err = wait_with(
                lambda rid: make_res(rid, errors={keys[0]: "failed"},
                                     key_errors={keys[0]: None}))
            assert rc == 1 and "per-key errors" in out and keys[0] in out

            rc, out, err = wait_with(
                lambda rid: make_res(rid, error={"message": "failed"}))
            assert rc == 1 and "malformed error data" in out and "message" not in out

            rc, out, err = wait_with(lambda rid: make_res(rid, error="RAW-CONTRADICTORY-ERROR"))
            assert rc == 1 and "reported a failure" in out and keys[0] in out
            assert "RAW-CONTRADICTORY-ERROR" not in out + err

            rc, out, err = wait_with(lambda rid: make_res(rid, key_errors=["failed"]))
            assert rc == 1 and "malformed error data" in out

            rc, out, err = wait_with(lambda rid: make_res(rid, x_reads_used=float("nan")))
            assert rc == 1 and "strict finite JSON" in out

            rc, out, err = wait_with(lambda rid: make_res(rid, id="vps-other"))
            assert rc == 1 and "id mismatch" in out

            rc, out, err = wait_with(lambda rid: make_res(rid, kind="cold_hunt_bundle"))
            assert rc == 1 and "kind mismatch" in out

            rc, out, err = wait_with(lambda rid: make_res(rid, fetched_at="not-a-time"))
            assert rc == 1 and "fetched_at" in out

            rc, out, err = wait_with(lambda rid: make_res(rid, fetched_at="2026-12-15T12:00:05+03:00"))
            assert rc == 1 and "fetched_at" in out

            rc, out, err = wait_with(lambda rid: make_res(rid, data=[]))
            assert rc == 1 and "not keyed" in out

            def list_waiter(rid, timeout):
                return [rid], None

            rc, out, err = run(["--wait", "--timeout", "5"], sender=fake_send, waiter=list_waiter)
            assert rc == 1 and "not a JSON object" in out

            def waiter_raise(rid, timeout):
                raise RuntimeError("SECRET-WAITER-FAILURE")

            rc, out, err = run(["--wait", "--timeout", "5"], sender=fake_send,
                               waiter=waiter_raise)
            assert rc == 1 and "failed" in out
            assert "SECRET-WAITER-FAILURE" not in out + err

            def waiter_error(rid, timeout):
                return None, "SECRET-REMOTE-ERROR"

            rc, out, err = run(["--wait", "--timeout", "5"], sender=fake_send,
                               waiter=waiter_error)
            assert rc == 1 and "failed" in out
            assert "SECRET-REMOTE-ERROR" not in out + err

            small_wl = root / "small.md"
            small_wl.write_text("\n".join(f"- @acct{i:02d}: x" for i in range(19)) + "\n",
                                encoding="utf-8")
            before_files = sorted(p.name for p in req_dir.iterdir()) if req_dir.exists() else []
            rc, out, err = run([], watch_path=small_wl)
            assert rc == 2 and "fewer than 20 eligible accounts" in out, (rc, out)
            after_files = sorted(p.name for p in req_dir.iterdir()) if req_dir.exists() else []
            assert after_files == before_files

            rc, out, err = run([], watch_path=root / "missing.md")
            assert rc == 2 and "watchlist" in out

            bad_utf8 = root / "bad-utf8.md"
            bad_utf8.write_bytes(b"\xff\xfe\x00bad")
            before_files = sorted(p.name for p in req_dir.iterdir()) if req_dir.exists() else []
            rc, out, err = run([], watch_path=bad_utf8)
            assert rc == 2 and "watchlist" in out, (rc, out)
            after_files = sorted(p.name for p in req_dir.iterdir()) if req_dir.exists() else []
            assert after_files == before_files
        finally:
            globals()["new_id"] = real_new_id
            globals()["REQ_DIR"] = real_req_dir


def main(argv):
    """grok_bridge.py resolve <id> | --selfcheck. Import stays side-effect free for cosctl.py."""
    if argv == ["--selfcheck"]:
        return selfcheck()
    if argv and argv[0] == "resolve":
        return request_cmd(argv[1:])
    sys.stderr.write("usage: grok_bridge.py resolve <id> | --selfcheck\n")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

