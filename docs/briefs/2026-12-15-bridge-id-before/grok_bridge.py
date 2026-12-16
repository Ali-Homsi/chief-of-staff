#!/usr/bin/env python3
"""Grok bridge: the VPS Chief of Staff's line to the Grok Bot side (stdlib only).
Used through cosctl.py:
  cosctl.py grok-fetch '<json>' | --user H [--limit N] | --post-ids a,b | --query Q | --conversation-id ID
                       | --replies-to ID | --since T --until T --max-results N   [--wait [--timeout S]]
  cosctl.py grok-ask <teammate> "<message>" [--waiting] [--wait [--timeout S]]
  cosctl.py grok-inbox [--wait <id> --timeout 300] [--show <id>] [--list]
  cosctl.py grok-cold-bundle [--target 30] [--max-age-h 12] [--max-thread-candidates 75]
                       [--replies-per-thread 6] [--extra-exclude FILE] [--dry-run] [--wait [--timeout S]]
                       one cold_hunt_bundle request (Option B, docs/briefs/2026-12-14-option-b-cold-bundle.md)
Read-only for X. It never posts, replies, likes or DMs, and the teammates it reaches don't either.
URL and token are read at run time from ~/.config/x-creation/grok_bridge_webhook_url and
grok_bridge_webhook_secret (mode 600, outside every repo); neither is ever printed, logged or put on a command line.
Results land in ~/cos-agent/inbox/grok/<id>.json as {id, kind, ok, fetched_at, query, data, error}."""
import json, math, os, re, secrets, sys, time, urllib.error, urllib.request
from datetime import datetime
from pathlib import Path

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
COLD_FILTERS = "-is:retweet -is:reply lang:en"
COLD_NEGATIVES = ('-"github repos" -"github repositories" -"github projects" -"ai tools" '
                  '-"open source tools" -"tools for"')
COLD_SUFFIX = " " + COLD_FILTERS + " " + COLD_NEGATIVES
COLD_BREAKOUT_LIST_ID = "2126784361575899343"  # rules/reply-bot/breakout-list.md, read as a List once
COLD_MANUAL_QUERY = "from:Ali_Homsi is:reply"
COLD_ALI_HANDLE = "Ali_Homsi"
COLD_OFF_NICHE_HANDLES = ["ali_homsi", "armandaspuckus", "jbfinancebull", "offxaii"]
COLD_WATCHLIST = DIR / "rules" / "competitors" / "watchlist.md"
COLD_LANES = DIR / "rules" / "reply-bot" / "lanes.json"
COLD_SNAPSHOT = DIR / "rules" / "reply-bot" / "cold-reply-exclusions-2026-12-06.json"
COLD_PUSHED = DIR / "state" / "cold-pushed-exclusions.json"
HANDLE_RE = re.compile(r"^[A-Za-z0-9_]{1,15}$")
TWEET_ID_RE = re.compile(r"^[0-9]{5,25}$")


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


def send(payload, conf=None, opener=urllib.request.urlopen, log=None, now_ts=None):
    """POST one payload. Returns (ok, line). Never raises, never returns the URL or token."""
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
          "kind": payload.get("kind"), "to": payload.get("to"), "http": code, "err": err}, log)
    if err:
        return False, f"grok bridge: POST failed ({err}) id={payload.get('id')}"
    if 200 <= code < 300:
        return True, f"grok bridge: POST accepted HTTP {code} id={payload.get('id')} -> {INBOX}/{payload.get('id')}.json"
    return False, f"grok bridge: POST rejected HTTP {code} id={payload.get('id')}"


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
            if k in ("waiting", "wait", "list") and not (k == "wait" and i + 1 < len(rest) and ID_RE.match(rest[i + 1]) and rest[i + 1].startswith("vps-")):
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
    fetch, err = build_fetch(pos, fl)
    if err:
        print(err); return 2
    rid = new_id()
    ok, line = send({"id": rid, "kind": "x_fetch", "fetch": fetch})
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
    return {"target": target, "max_age_h": age, "max_thread_candidates": maxt, "replies_per_thread": rpt}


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


def build_cold_bundle(rid, watchlist, lanes, exclude_ids, options):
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
    n = 0
    for group in pack_queries(["from:" + h for h in handles], COLD_SUFFIX, wrap=False):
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
             "off_niche_handles": list(COLD_OFF_NICHE_HANDLES),
             "max_thread_candidates": opts["max_thread_candidates"],
             "replies_per_thread": opts["replies_per_thread"], "require_full_expansions": True}
    return {"id": rid, "kind": COLD_KIND, "discovery": discovery, "exclude_ids": exclusions, "gate1": gate1}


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
    allowed = ("target", "max-age-h", "max-thread-candidates", "replies-per-thread", "extra-exclude",
               "dry-run", "wait", "timeout")
    spec = {"target": 30, "max_age_h": 12, "max_thread_candidates": 75,
            "replies_per_thread": COLD_REPLIES_MAX, "extra": None,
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
        if k == "extra-exclude":
            if not raw.strip():
                return None, "cold bundle: --extra-exclude needs a nonempty file path"
            spec["extra"] = raw
            continue
        v, err = _bundle_value(k, raw)
        if err:
            return None, err
        if k == "target":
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
                    sender=None, waiter=None):
    """cosctl.py grok-cold-bundle: build one cold_hunt_bundle request and send it once.

    Exit 0 on a dry run or an accepted live request, 2 on a usage error or a refused send, 3 on a --wait timeout
    or a failed/mismatched result. A dry run never reads ~/.config/x-creation, sends, logs, waits or touches the inbox.
    """
    spec, err = _parse_bundle_args(list(rest or []))
    if err:
        print(err); return 2
    inputs, err = _load_cold_inputs(watch_path, lanes_path, snapshot_path, pushed_path)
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
    try:
        exclude_ids = bundle_exclude_ids(inputs["snapshot"], inputs["pushed"], extra)
        rid = new_id()
        payload = build_cold_bundle(rid, inputs["watchlist"], inputs["lanes"], exclude_ids, spec)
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
        print(f"cold bundle (dry run): {len(disc)} discovery specs "
              f"({n_list} list read, {n_watch} watchlist queries, {n_lane} queries across {len(lanes_seen)} lanes, "
              f"{n_manual} manual), {len(payload['exclude_ids'])} excluded ids, target {spec['target']}",
              file=sys.stderr)
        return 0
    ok, line = (sender or send)(payload)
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
    problem = _bundle_result_problem(res, rid)
    if problem:
        print(problem); return 3
    try:
        n_parents = _bundle_parent_count(res)
        n_threads = _bundle_thread_count(res)
    except ValueError as e:
        print(f"cold bundle: bad result collection: {e}"); return 3
    stats = res.get("stats") if isinstance(res.get("stats"), dict) else {}
    print(f"cold bundle: ok id={rid} source={res.get('source')} fetched_at={res.get('fetched_at')} "
          f"x_reads_used={res.get('x_reads_used')} parents={n_parents} threads={n_threads} "
          f"stats={json.dumps(stats)}")
    print(f"cold bundle: result file {result_path(rid)}")
    return 0


def selfcheck():
    import tempfile
    class R:  # fake response
        status = 202
        def __enter__(self): return self
        def __exit__(self, *a): return False
    with tempfile.TemporaryDirectory() as t:
        conf, log = Path(t) / "c", Path(t) / "log.jsonl"
        conf.mkdir()
        assert send({"id": "x"}, conf, log=log)[0] is False
        (conf / "grok_bridge_webhook_url").write_text("https://example.invalid/hook\n")
        (conf / "grok_bridge_webhook_secret").write_text("SECRET-TOKEN\n")
        seen = {}
        def op(req, timeout=0):
            seen["auth"] = req.get_header("Authorization"); return R()
        ok, line = send({"id": "vps-1", "kind": "x_fetch"}, conf, opener=op, log=log)
        assert ok and "202" in line and "SECRET" not in line and "example.invalid" not in line and seen["auth"] == "Bearer SECRET-TOKEN", line
        for _ in range(MAX_PER_HOUR):
            _log({"ts": time.time()}, log)
        assert send({"id": "y"}, conf, opener=op, log=log)[0] is False
    assert build_fetch(["{\"user\": \"a\"}"], {})[0] == {"user": "a"}
    assert build_fetch([], {"post-ids": "1,2", "max-results": "3"})[0] == {"post_ids": ["1", "2"], "max_results": 3}
    _cold_bundle_selfcheck()
    print("grok_bridge selfcheck: OK")
    return 0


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
    assert g["ali_handle"] == COLD_ALI_HANDLE and g["off_niche_handles"] == COLD_OFF_NICHE_HANDLES
    assert g["max_age_h"] == 12 and g["require_full_expansions"] is True and g["replies_per_thread"] == 6
    assert "target" not in g and "target" not in payload  # local progress metadata only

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
        paths = {"watch_path": wl, "lanes_path": lj, "snapshot_path": snap, "pushed_path": pus}
        sent = []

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
                    ["--max-age-h", "0"], ["--replies-per-thread", "7"], ["--max-thread-candidates", "0"],
                    ["--target"], ["--extra-exclude", ""], ["--extra-exclude", "   "],
                    ["--extra-exclude", "/definitely/missing.json"])
        for args in bad_args:
            rc, _, _ = run(args)
            assert rc == 2, (args, rc)
            assert not sent, args

        rc, out, err = run(["--dry-run", "--target", "7", "--extra-exclude", str(exf)])
        assert rc == 0 and not sent, (rc, len(sent))
        dry = json.loads(out)
        assert dry["kind"] == "cold_hunt_bundle" and "12345" in dry["exclude_ids"], dry["exclude_ids"]
        assert "target 7" in err and "dry run" in err, err

        rc, out, _ = run([])
        assert rc == 0 and len(sent) == 1 and sent[0]["id"].startswith("vps-"), (rc, len(sent))
        one = sent[0]
        assert one["exclude_ids"] == sorted({str(x) for x in one["exclude_ids"]})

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

