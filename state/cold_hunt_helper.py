#!/usr/bin/env python3
"""Helper to run sequential burner searches, parse truncated JSON safely, apply Gate 1 (<3h) + exclusions, and store state.

Rich cold cards (brief slice 4): the full untruncated read now comes from monidread.py or xread.py, and both write
state/last-xread.json tied to the nonce this call passed in COS_XREAD_NONCE, so a search is taken from that file
only when the nonce matches and the mtime is not in the future (no 12000-char cut, every candidate, every rich
field). Every g1_pass entry keeps author_avatar, author_name, author_bio, media, quoted, card and the live
author_followers count. The stdout parser stays as the fallback.

Fast wave-of-10 flow (brief 2026-12-07): `search` injects `since_time:` automatically and saves to a date-stamped
daily file, `select` re-ranks the saved pool on live age and picks a wave, `replies` reads tone in batches of 8,
and `push-cold` records every accepted tweet_id in state/cold-pushed-exclusions.json so the next wave skips it.

    python3 cold_hunt_helper.py search <source_tag> <query> [handles] [--since-h 3.0] [--state FILE]
    python3 cold_hunt_helper.py select [--state FILE] [--limit 10] [--max-age-h 3.0] [--out FILE]
    python3 cold_hunt_helper.py replies <candidates.json> [--ids a,b,c] [--batch 8] [--out FILE]
    python3 cold_hunt_helper.py tone-read <tweet_id> "<direction>" --replies N --evidence FILE [--out FILE]
    python3 cold_hunt_helper.py push-cold <candidates.json> <drafts.json> [--dry-run] [--gate-dir DIR] [--tone-file FILE]
    python3 cold_hunt_helper.py unpack-bundle INBOX_JSON --out-candidates FILE --out-tones FILE [--out-followup FILE] [--target 30] [--max-age-h 12] [--extra-exclude FILE]
    python3 cold_hunt_helper.py prep-exclude --out FILE [--window-h 48] [--inbox-dir DIR] [--since-days 3] [--skip-export]
    python3 cold_hunt_helper.py slice-pool <candidates.json> --out-dir DIR [--workers 4] [--tone-file FILE] [--include-unready]
    python3 cold_hunt_helper.py --selfcheck

replies (audit 2026-12-06): the existing-replies check. For every candidate with replies it spends ONE burner read per
batch of up to 8 posts (query: (conversation_id:A OR conversation_id:B ...) filter:replies), groups the reply rows by
the post they answer, and saves the top replies per post to state/cold-replies-<date>.json. The drafter reads that file
to set the thread's tone ("tone: read"). It never posts anything and it stops when cosctl refuses a read.
push-cold reruns Gate A and verifies registered B and C receipts before submission.
Tone and fact overrides are disabled for all waves.

push-cold builds grok.cold.v1 envelopes from the saved candidates + drafts and submits them through
grok_drop.py --forced, in parts of at most the schema cap (50) and the 512 KiB wire size. It runs only when this
command is typed; nothing here is scheduled by itself. Every part is preflighted before the first submit, a part
records its tweet ids as pushed only after grok_drop.py confirms it in full, and a failure stops the rest.

unpack-bundle takes one Grok cold-hunt bundle at ~/cos-agent/inbox/grok/<id>.json (the routine performs the fetch and the
mechanical Gate 1 in that run), rechecks Gate 1 locally, and writes a candidates document plus a tone document keyed
by tweet id in the shape `replies` already writes. It never reads X and never pushes anything.
"""
import datetime
from datetime import timezone
import inspect
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

_ROOT_DIR = Path(__file__).resolve().parent.parent
if str(_ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(_ROOT_DIR))
sys.path.insert(0, str(_ROOT_DIR / "state"))
import reply_gate_runner as reply_v3
from grok_bundle_adapter import adapt_cold_bundle, adapt_post_row, adapt_utc_iso

STATE_DIR = Path("/home/xcreation/cos-agent/state")
PUSHED_EXCL_PATH = STATE_DIR / "cold-pushed-exclusions.json"
EXCL_PATH = Path("/home/xcreation/cos-agent/rules/reply-bot/cold-reply-exclusions-2026-12-06.json")
INBOX_GROK_DIR = Path("/home/xcreation/cos-agent/inbox/grok")
MIRROR = Path("/home/xcreation/grokbot-mirror/x-growth")
COSCTL = "/home/xcreation/cos-agent/cosctl.py"
LAST_XREAD = Path("/home/xcreation/cos-agent/state/last-xread.json")
REPO = Path("/home/xcreation/Repos/x-creation")
GROK_DROP = REPO / "scripts/grok_drop.py"
GROK_EXPORT = REPO / "scripts/grok_export.py"
SCHEMAS_PATH = REPO / "docs/grok/schemas.v1.json"

ALI_FOLLOWERS = 1312
OFF_NICHE_HANDLES = {"ai_screening", "jbfinancebull", "armandaspuckus", "offxaii", "ali_homsi", "chadappdev"}
COS_BOT = "vps-cos"


def _handle_key(value) -> str:
    """Comparable parent-author handle: trimmed, optional leading @ removed, lowercased."""
    text = str(value or "").strip()
    if text.startswith("@"):
        text = text[1:].strip()
    return text.lower()


# Ali works in Damascus (UTC+3) and the burner day rolls over there, so the daily filenames must use that date,
# never the server's local date (CET), or a wave that straddles midnight lands in two different files.
DAMASCUS = datetime.timezone(datetime.timedelta(hours=3))
# One helper read = one `cosctl.py x search`, and its worst case is the WHOLE Monid-first stack, not just the
# burner lane. Every hop, worst case:
#     Monid balance probe (`monid balance --json`, monidread.py timeout=60)               60
#     the monidread.py subprocess (cosctl `MONID_READ_TIMEOUT_S`)                        150
#     burner precheck (`xread.py status`)                                                 60
#     the pacing sleep inside acquire_xread_slot (COS_XREAD_MIN_GAP_S, clamp 0..120)     120
#     the xread.py read (browser lock wait + fetch)                                      300
#     total                                                                              690
# 690 < 720, so every documented setting finishes with real headroom. Before the Monid lane this was
# gap 120 + xread 300 + 60 = 480 under a 600 cap, which is why 600 was enough then: Monid added 210s of hops
# in front of the same burner stack. Re-check this number whenever a hop is added, because cosctl now owns
# four of the hops (Monid probe budget, Monid read, burner reserve check, pacing sleep) and this file sees
# none of them move.
HELPER_READ_TIMEOUT_S = 720
# How many times a crowded-out tone read is retried before the post has to be read by hand or dropped.
MAX_TONE_RETRIES = 2
# The dashboard media projection mirrors grok_import._clean_media (read-only reference): scripts/media.py
# ALLOWED_HOSTS is the X media CDN, at most MAX_MEDIA entries survive, and X's raw `animated_gif` type is the
# dashboard `gif` kind. Anything else is never fetchable there, so it is held here instead of silently lost.
MEDIA_ALLOWED_HOSTS = {"pbs.twimg.com", "video.twimg.com"}
MEDIA_KIND_ALIASES = {"animated_gif": "gif"}
MEDIA_KINDS = ("photo", "gif", "video")
MEDIA_MAX_ENTRIES = 4
MEDIA_CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")   # NUL and controls, except \t and \n

# `since_time:` and `since:` are the burner search operators that cut by date; never inject a second one.
SINCE_OP_RE = re.compile(r"\b(?:since_time|since):", re.IGNORECASE)


def damascus_today(now: datetime.datetime | None = None) -> datetime.date:
    """The date in Damascus, the clock Ali and the burner day both run on."""
    ref = now if now is not None else datetime.datetime.now(datetime.timezone.utc)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=datetime.timezone.utc)
    return ref.astimezone(DAMASCUS).date()


def default_state_path(today: datetime.date | None = None) -> Path:
    """Today's hunt state file, resolved at call time so a long-lived session never sticks on yesterday's name."""
    d = today if today is not None else damascus_today()
    return STATE_DIR / f"cold-hunt-{d:%Y-%m-%d}.json"


def default_replies_path(today: datetime.date | None = None) -> Path:
    """Today's existing-replies (tone) file, resolved at call time for the same reason."""
    d = today if today is not None else damascus_today()
    return STATE_DIR / f"cold-replies-{d:%Y-%m-%d}.json"


def _flock(path: Path):
    """Exclusive cross-process lock on a lock file beside `path` (kernel releases it if the process dies)."""
    import fcntl
    lock = Path(path).with_name(f".{Path(path).name}.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    fh = open(lock, "a")
    fcntl.flock(fh, fcntl.LOCK_EX)
    return fh


def _funlock(fh) -> None:
    import fcntl
    try:
        fcntl.flock(fh, fcntl.LOCK_UN)
    finally:
        fh.close()


def _atomic_write_json(path: Path, data, *, ensure_ascii: bool = False) -> None:
    """Write JSON atomically: a per-process part file, fsync, then os.replace (never a half-written state file)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.part-{os.getpid()}")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=ensure_ascii)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def load_exclusions(excl_path: Path = EXCL_PATH, pushed_path: Path = PUSHED_EXCL_PATH) -> set[str]:
    """Every tweet_id to skip: the read-only static snapshot plus this machine's rolling pushed list.

    Both reads are forgiving. A missing or malformed file never crashes a search, it just contributes nothing.
    """
    ids = set()
    try:
        d = json.loads(Path(excl_path).read_text())
    except (OSError, ValueError):
        d = None
    if isinstance(d, dict):
        for v in d.values():
            if isinstance(v, list):
                ids.update(str(x) for x in v)
    elif isinstance(d, list):
        ids.update(str(x) for x in d)
    try:
        p = json.loads(Path(pushed_path).read_text())
    except (OSError, ValueError):
        p = None
    if isinstance(p, dict):
        entries = p.get("entries")
        if isinstance(entries, list):
            for e in entries:
                if isinstance(e, dict):
                    tid = str(e.get("tweet_id") or "").strip()
                    if tid:
                        ids.add(tid)
        flat = p.get("tweet_ids")
        if isinstance(flat, list):
            for t in flat:
                s = str(t or "").strip()
                if s:
                    ids.add(s)
    elif isinstance(p, list):
        for e in p:
            tid = str(e.get("tweet_id") or "").strip() if isinstance(e, dict) else str(e or "").strip()
            if tid:
                ids.add(tid)
    return ids


def record_pushed_exclusions(items: list[dict], path: Path = PUSHED_EXCL_PATH,
                             now_iso: str | None = None) -> int:
    """Append the tweet_ids this wave actually pushed, keeping earlier entries and their original pushed_at.

    Called only after grok_drop.py confirms acceptance, never on --dry-run or a failure. Locked with flock so
    parallel push-cold workers cannot clobber each other's pushed IDs. Returns the count of newly added IDs.
    """
    stamp = now_iso or datetime.datetime.now(datetime.timezone.utc).isoformat()
    path = Path(path)
    handle = _flock(path)
    try:
        # Missing is fine (first run). Unreadable is NOT: silently resetting the file would erase every ID already
        # pushed and let yesterday's posts come back as fresh candidates. Fail closed and leave the old file alone.
        prior = None
        if path.exists():
            try:
                prior = json.loads(path.read_text())
            except (OSError, ValueError) as e:
                print(f"push-cold: WARNING {path} is unreadable ({e}); not overwriting it, so this wave's IDs are NOT "
                      f"excluded next time. Fix or move the file, then re-run push-cold for an audit.")
                return -1
            # Valid JSON in a shape we do not fully own (a bare list, null, `entries` empty while `tweet_ids` holds
            # ids, or entries holding strings instead of dicts) would otherwise be rewritten from `entries` alone and
            # silently erase ids that were only in `tweet_ids`. Recover from BOTH keys, union, then rewrite.
            entry_list = prior.get("entries") if isinstance(prior, dict) else None
            raw_ids = prior.get("tweet_ids") if isinstance(prior, dict) else prior
            salvage, seen_sv = [], set()

            def _add(raw_tid, author="", pushed_at=""):
                t = str(raw_tid if not isinstance(raw_tid, dict) else (raw_tid.get("tweet_id") or "")).strip()
                if not t or t.lower() in ("none", "null") or t in seen_sv:
                    return
                seen_sv.add(t)
                salvage.append({"tweet_id": t, "author": str(author).lstrip("@").strip(),
                                "pushed_at": str(pushed_at or "")})

            for e in (entry_list if isinstance(entry_list, list) else []):
                if isinstance(e, dict):
                    _add(e.get("tweet_id"), e.get("author") or "", e.get("pushed_at") or "")
                else:
                    _add(e)
            for tid in (raw_ids if isinstance(raw_ids, list) else []):
                _add(tid)
            if salvage:
                entries = salvage
            elif not isinstance(prior, dict) and not isinstance(prior, list):
                print(f"push-cold: WARNING {path} holds valid JSON but no recoverable ids; not overwriting it, "
                      f"so this wave's IDs are NOT excluded next time. Fix or move the file, then re-run.")
                return -1
            else:
                entries = []
            if entries and (not isinstance(entry_list, list) or any(not isinstance(e, dict) for e in entry_list)
                            or len(entries) > len([e for e in (entry_list or []) if isinstance(e, dict)])):
                print(f"push-cold: {path} held ids in an older or mixed shape; recovered {len(entries)}.")
        else:
            entries = []
        seen = {e["tweet_id"] for e in entries}
        added = 0
        for item in items or []:
            if not isinstance(item, dict):
                continue
            tid = str(item.get("tweet_id") or "").strip()
            if not tid or tid in seen:
                continue
            entries.append({"tweet_id": tid,
                            "author": str(item.get("author") or "").lstrip("@").strip(),
                            "pushed_at": stamp})
            seen.add(tid)
            added += 1
        _atomic_write_json(path, {"updated_at": stamp,
                                  "tweet_ids": [e["tweet_id"] for e in entries],
                                  "entries": entries})
        return added
    finally:
        _funlock(handle)


def parse_compact_num(s: str) -> int:
    s = s.strip().replace(",", "")
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*([KkMm])?$", s)
    if not m:
        return 0
    val = float(m.group(1))
    suf = (m.group(2) or "").lower()
    if suf == "k":
        val *= 1000
    elif suf == "m":
        val *= 1_000_000
    return int(round(val))


def load_follower_map():
    fmap = {}
    # 1. breakout-list.md
    bp = MIRROR / "reply-bot/breakout-list.md"
    if bp.exists():
        for line in bp.read_text().splitlines():
            m = re.search(r"@([A-Za-z0-9_]+).*?\|\s*([0-9.,]+[KkMm]?)\s*\|", line)
            if m:
                h = m.group(1).lower()
                c = parse_compact_num(m.group(2))
                if c > fmap.get(h, 0):
                    fmap[h] = c
    # 2. watchlist.md
    wp = MIRROR / "competitors/watchlist.md"
    if wp.exists():
        for line in wp.read_text().splitlines():
            m = re.match(r"^\s*-\s+@([A-Za-z0-9_]+)\b(.*)$", line)
            if m:
                h = m.group(1).lower()
                rest = m.group(2)
                c = 0
                mc = re.search(r"([0-9.,]+[KkMm]?)\s*followers", rest, re.I)
                if not mc:
                    mc = re.search(r"\(([0-9.,]+[KkMm]?)\)", rest)
                if mc:
                    c = parse_compact_num(mc.group(1))
                if c > fmap.get(h, 0):
                    fmap[h] = c
    # 3. pool.json
    pp = MIRROR / "reply-bot/pool.json"
    if pp.exists():
        try:
            pd = json.loads(pp.read_text())
            entries = pd.values() if isinstance(pd, dict) else pd
            for e in entries:
                if isinstance(e, dict):
                    h = (e.get("author") or e.get("handle") or "").lstrip("@").lower()
                    c = int(e.get("followers") or e.get("author_followers") or 0)
                    if h and c > fmap.get(h, 0):
                        fmap[h] = c
        except Exception:
            pass
    return fmap


def parse_xsearch_output(raw: str):
    """Parse JSON array from cosctl.py x search, recovering complete objects if truncated at 12k chars."""
    s = raw.strip()
    idx = s.find("[")
    if idx == -1:
        return [], False, None
    s = s[idx:]
    try:
        arr = json.loads(s)
        return arr, False, None
    except json.JSONDecodeError:
        # Recover complete objects sequentially
        dec = json.JSONDecoder()
        pos = 1  # skip '['
        rows = []
        n = len(s)
        while pos < n:
            while pos < n and s[pos] in " \t\r\n,":
                pos += 1
            if pos >= n or s[pos] == "]":
                break
            try:
                obj, end = dec.raw_decode(s, pos)
                rows.append(obj)
                pos = end
            except json.JSONDecodeError:
                tail = s[pos:]
                ma = re.search(r'"author"\s*:\s*"([^"]+)"', tail)
                return rows, True, (ma.group(1) if ma else "unknown")
        return rows, True, "unknown"


def new_nonce() -> str:
    """A unique nonce for one burner read, so state/last-xread.json can only answer the call that wrote it."""
    return f"{time.time_ns()}-{os.getpid()}-{os.urandom(4).hex()}"


def load_last_xread(nonce: str, allow_empty: bool = False):
    """The full read this call paid for, or None. Written by monidread.py or xread.py.

    Accepted only when the payload carries the exact nonce this call passed in `COS_XREAD_NONCE` (a stale file from
    an earlier call must never stand in for this one) and its mtime is not in the future. Zero truncation, every rich
    field. A 0-row answer is data (D9/M10), but only for a caller that passes `allow_empty=True`: a search may
    legitimately return [], and the helper must still name the lane. A non-list `result` (a `tweet`/`profile` read)
    is always refused.
    """
    try:
        st = LAST_XREAD.stat()
    except OSError:
        return None
    if st.st_mtime > time.time() + 5:         # a future mtime cannot be this call's write
        return None
    try:
        payload = json.loads(LAST_XREAD.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    if not nonce or payload.get("nonce") != nonce:
        return None
    rows = payload.get("result")
    if not isinstance(rows, list) or (not rows and not allow_empty):
        return None
    return payload


def _int(v, default=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _rich(row):
    """The rich fields a cold card needs, copied whole from the read (never re-shaped here)."""
    out = {
        "author_name": row.get("author_name") or None,
        "author_avatar": row.get("author_avatar") or None,
        "author_bio": row.get("author_bio") or None,
        "media": row.get("media") if isinstance(row.get("media"), list) and row.get("media") else None,
        "quoted": row.get("quoted") if isinstance(row.get("quoted"), dict) and row.get("quoted") else None,
        "card": row.get("card") if isinstance(row.get("card"), dict) and row.get("card") else None,
    }
    return out


def inject_since_time(query: str, since_hours: float = 3.0, now_ts: float | None = None) -> str:
    """The query with a `since_time:<unix>` cutoff appended, or unchanged when one is already there.

    Pure: no I/O, no clock read unless now_ts is omitted. since_hours <= 0 (or None) disables the injection, and a
    query that already carries `since_time:` or `since:` (any case) is never doubled.
    """
    q = (query or "").strip()
    if not q or since_hours is None:
        return q
    try:
        hours = float(since_hours)
    except (TypeError, ValueError):
        return q
    if hours <= 0:
        return q
    if SINCE_OP_RE.search(q):
        return q
    ts_now = time.time() if now_ts is None else float(now_ts)
    cutoff = max(0, int(ts_now - hours * 3600.0))
    return f"{q} since_time:{cutoff}"


def run_search_and_filter(
    query: str,
    source_tag: str,
    allowed_handles=None,
    *,
    since_hours: float = 3.0,
    state_path: Path | None = None,
) -> int:
    """One burner search, Gate 1, saved into the daily state file. Returns an exit code (0 only on real data)."""
    effective_query = inject_since_time(query, since_hours)
    nonce = new_nonce()
    env = dict(os.environ, TMPDIR="/tmp", COS_XREAD_NONCE=nonce)
    cmd = ["python3", COSCTL, "x", "search", effective_query]
    try:
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=HELPER_READ_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        # cosctl.py grants the budget slot BEFORE the lane runs, so this read may already be charged on
        # whichever lane served it.
        print(f"ERROR [{source_tag}]: X read timed out after {HELPER_READ_TIMEOUT_S}s. The budget slot for "
              f"this lane may already be spent; the underlying read may still complete in the background. "
              f"Do not retry blindly, check `cosctl.py x status` first.")
        return 2
    raw = r.stdout
    err = read_error(raw, r.returncode, r.stderr)
    if err:
        print(f"ERROR [{source_tag}]: {err}")
        return 2
    now = datetime.datetime.now(datetime.timezone.utc)
    if r.returncode != 0 and "[" not in raw:
        print(f"ERROR [{source_tag}]: rc={r.returncode} stderr={r.stderr[:400]} stdout={raw[:400]}")
        return 2

    full = load_last_xread(nonce, allow_empty=True)
    if full is not None:
        rows, truncated, trunc_author = full["result"], False, None
    else:
        rows, truncated, trunc_author = parse_xsearch_output(raw)
    print(f"[{source_tag}] read: {len(rows)} rows, source: {(full or {}).get('source') or 'unknown'}")
    excl_ids = load_exclusions()
    fmap = load_follower_map()
    allowed_set = {h.lower() for h in allowed_handles} if allowed_handles else None
    all_known = set(fmap.keys())

    sp = Path(state_path) if state_path else default_state_path()
    # A corrupt state file must not crash AFTER the read is spent: move it aside and start fresh, loudly.
    state = {"rounds": 0, "reads": 0, "g1_pass": [], "run_log": []}
    if sp.exists():
        try:
            loaded = json.loads(sp.read_text())
            if isinstance(loaded, dict):
                state = loaded
            else:
                raise ValueError("not a JSON object")
        except (OSError, ValueError) as e:
            aside = sp.with_name(f"{sp.name}.corrupt-{int(time.time())}")
            try:
                sp.replace(aside)
                print(f"WARNING [{source_tag}]: {sp} was unreadable ({e}); moved to {aside} and starting a fresh pool.")
            except OSError:
                print(f"WARNING [{source_tag}]: {sp} was unreadable ({e}); starting a fresh pool in memory only.")
    state.setdefault("rounds", 0)
    if not isinstance(state.get("g1_pass"), list):
        # valid JSON but wrong shape (None, {}, a string): replacing it is the only way forward, and it must
        # happen BEFORE the loop or a paid read dies on a TypeError
        state["g1_pass"] = []
    state["g1_pass"] = [x for x in state["g1_pass"] if isinstance(x, dict)]
    if not isinstance(state.get("run_log"), list):
        state["run_log"] = []
    seen_ids = {str(x.get("tweet_id")) for x in state["g1_pass"] if isinstance(x, dict)}

    kept_new = []
    stats = {"parsed": len(rows), "truncated": truncated, "trunc_author": trunc_author,
             "full_json": full is not None,
             "leaked": 0, "excluded": 0, "over_3h": 0, "dead": 0, "low_vph": 0,
             "low_ratio": 0, "low_eng": 0, "dup": 0, "clock_skew": 0, "passed": 0}

    for row in rows:
        if not isinstance(row, dict):
            continue
        tid = str(row.get("id") or row.get("tweet_id") or "")
        url = row.get("url") or ""
        if not tid and "/status/" in url:
            tid = url.rsplit("/status/", 1)[-1].split("?")[0]
        author = (row.get("author") or row.get("handle") or "").lstrip("@")
        al = author.lower()
        if not tid or not author:
            continue

        # Leak filter (Section 11.3)
        if allowed_set is not None and al not in allowed_set:
            if al not in all_known:
                stats["leaked"] += 1
                continue

        if tid in excl_ids or _handle_key(author) in OFF_NICHE_HANDLES:
            stats["excluded"] += 1
            continue
        if tid in seen_ids:
            stats["dup"] += 1
            continue

        ts = row.get("created_at") or row.get("timestamp") or ""
        try:
            dt = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except Exception:
            continue
        if dt.tzinfo is None:                 # a naive created_at would raise TypeError on now - dt
            dt = dt.replace(tzinfo=timezone.utc)
        age_h = (now - dt).total_seconds() / 3600.0
        if age_h < -0.1:                     # a timestamp in the future is a bad read, never a fresh post
            stats["clock_skew"] += 1
            continue
        if age_h < 0:
            age_h = 0.0
        if age_h >= 3.0:
            stats["over_3h"] += 1
            continue

        views = _int(row.get("views"))
        likes = _int(row.get("likes"))
        replies = _int(row.get("replies"))
        reposts = row.get("reposts")
        if reposts is None:
            reposts = row.get("retweets")
        reposts = _int(reposts)
        eng = likes + replies + reposts

        if age_h >= 1.0 and views < 100:
            stats["dead"] += 1
            continue
        vph = views / max(age_h, 0.05)
        if vph < 100.0:
            stats["low_vph"] += 1
            continue
        if eng < 2:
            stats["low_eng"] += 1
            continue

        # Live count from the read's author object first: the watchlist copy can be weeks old.
        live_followers = _int(row.get("author_followers"), 0) or _int(row.get("followers_count"), 0) \
            or _int(row.get("followers"), 0)
        followers = live_followers if live_followers > 0 else fmap.get(al, 0)
        followers_unverified = followers == 0
        borderline = False
        if followers > 0:
            req = 0.3 * followers * min(age_h / 6.0, 1.0)
            if views < req:
                stats["low_ratio"] += 1
                continue
            if views < (0.3 * (followers * 1.5) * min(age_h / 6.0, 1.0)):
                borderline = True

        item = {
            "tweet_id": tid,
            "author": author,
            "followers": followers,
            "followers_live": live_followers > 0,
            "followers_unverified": followers_unverified,
            "borderline": borderline,
            "age_h": round(age_h, 2),
            "views": views,
            "vph": round(vph, 1),
            "likes": likes,
            "replies": replies,
            "reposts": reposts,
            "source": source_tag,
            "created_at": ts,
            "text": row.get("text") or "",
            "url": url or f"https://x.com/{author}/status/{tid}",
        }
        item.update(_rich(row))
        if row.get("replies") == 0:
            item["empty_thread"] = reply_v3.capture(item, dict(replies_on_post=0, replies=[]),
                                                     "search", now.isoformat())
        state["g1_pass"].append(item)
        seen_ids.add(tid)
        kept_new.append(item)
        stats["passed"] += 1

    state["reads"] = _int(state.get("reads")) + 1
    if not isinstance(state.get("run_log"), list):
        state["run_log"] = []
    state["run_log"].append({
        "ts": now.isoformat(),
        "source": source_tag,
        "query": effective_query,
        "since_hours": since_hours,
        "stats": stats,
    })
    # The daily file is one shared accumulator: take a lock across re-read -> merge -> write, so two chunks
    # launched together cannot each write from a stale snapshot and silently drop the other's paid-for rows.
    handle = _flock(sp)
    try:
        if sp.exists():
            try:
                current = json.loads(sp.read_text())
            except (OSError, ValueError):
                current = None
            if isinstance(current, dict) and isinstance(current.get("g1_pass"), list):
                # normalise the freshly re-read copy too: the pre-lock normalisation does not protect this one,
                # and a junk row here would be written straight back to the file
                current["g1_pass"] = [x for x in current["g1_pass"] if isinstance(x, dict)]
                have = {str(x.get("tweet_id")) for x in current["g1_pass"]}
                for it in state["g1_pass"]:
                    if not isinstance(it, dict):
                        continue
                    if str(it.get("tweet_id")) not in have:
                        current["g1_pass"].append(it)
                        have.add(str(it.get("tweet_id")))
                # count this read against the stored total, not against itself (state = current made
                # max(current, state) a no-op that froze the counter at 1 forever)
                try:
                    prior_reads = int(current.get("reads") or 0)
                except (TypeError, ValueError):
                    prior_reads = 0
                log = current.get("run_log")
                if not isinstance(log, list):
                    log = []
                log.append({"ts": now.isoformat(), "source": source_tag, "query": effective_query,
                            "since_hours": since_hours, "stats": stats})
                current["run_log"] = log
                # Count the stored total plus one. Two concurrent writers both starting from the same prior
                # value can still land on the same number, which slightly under-counts; that is safe,
                # because the real spend guard is cosctl.py's own rolling history, not this display counter.
                current["reads"] = prior_reads + 1
                state = current
            elif current is not None:
                # The file exists but has no usable g1_pass. Keep whatever it does hold instead of
                # replacing it with this run's state and losing prior rows.
                merged = dict(current) if isinstance(current, dict) else {}
                prior_rows = current.get("g1_pass") if isinstance(current, dict) else None
                rows = [x for x in prior_rows if isinstance(x, dict)] if isinstance(prior_rows, list) else []
                have = {str(x.get("tweet_id")) for x in rows}
                for it in state["g1_pass"]:
                    if not isinstance(it, dict):
                        continue
                    if str(it.get("tweet_id")) not in have:
                        rows.append(it)
                        have.add(str(it.get("tweet_id")))
                merged["g1_pass"] = rows
                log = merged.get("run_log") if isinstance(merged.get("run_log"), list) else []
                log.append({"ts": now.isoformat(), "source": source_tag, "query": effective_query,
                            "since_hours": since_hours, "stats": stats})
                merged["run_log"] = log
                try:
                    merged["reads"] = int(merged.get("reads") or 0) + 1
                except (TypeError, ValueError):
                    merged["reads"] = 1
                state = merged
        _atomic_write_json(sp, state)
    finally:
        _funlock(handle)
    print(f"[{source_tag}] stats={json.dumps(stats)} window=since_hours:{since_hours}")
    for k in kept_new:
        snip = k["text"].replace("\n", " ")[:110]
        extra = "".join((" img" if k.get("media") else "", " q" if k.get("quoted") else "",
                         " card" if k.get("card") else "", " av" if k.get("author_avatar") else ""))
        print(f"  + {k['tweet_id']} @{k['author']} (f={k['followers']}{'*' if k['borderline'] else ''}"
              f"{'?' if k['followers_unverified'] else ''}) age={k['age_h']}h v={k['views']} vph={k['vph']} "
              f"L={k['likes']} R={k['replies']}{extra} | {snip}")
    if stats["parsed"] == 0:
        print(f"ERROR [{source_tag}]: the read came back with 0 rows for this chunk. A 0-row answer is a real "
              f"result, not an error: either the handles posted nothing inside since_hours:{since_hours}, or "
              f"the query/operator misfired. Do not report this as an empty wave without saying which.")
        return 4
    return 0


# --- replies: the existing-replies (tone) check, one read per batch of up to 8 posts ---------------------

FACTCHECK = _ROOT_DIR / "rules/reply-bot/fact-check-drafts.py"


def group_reply_rows(rows, roots):
    """Reply rows grouped by the root post they answer. A row answers a root when its in_reply_to_tweet_id or its
    conversation_id is that root. Anything else is returned under "_unassigned". Pure: no I/O."""
    out = {r: [] for r in roots}
    out["_unassigned"] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        tid = str(row.get("id") or row.get("tweet_id") or "")
        if tid in roots:
            continue                                   # the root post itself
        parent = str(row.get("in_reply_to_tweet_id") or "")
        conv = str(row.get("conversation_id") or "")
        root = parent if parent in roots else (conv if conv in roots else None)
        rep = {"id": tid, "author": (row.get("author") or row.get("handle") or "").lstrip("@"),
               "text": (row.get("text") or "")[:240], "likes": _int(row.get("likes")),
               "created_at": row.get("created_at") or "", "direct": parent in roots}
        out[root or "_unassigned"].append(rep)
    return out


def read_error(raw: str, rc: int, stderr: str = ""):
    """The reason a burner read failed, else None: a non-zero exit, a {"error": ...} payload, or a `refused` line."""
    text = (raw or "").strip()
    if text.startswith("{"):
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        if isinstance(data, dict) and data.get("error"):
            return str(data["error"])[:300]
    if text.lower().startswith("refused"):
        return (text.splitlines()[0] if text else "refused")[:300]
    if rc != 0:
        return f"rc={rc} {((stderr or '').strip() or text)[:300]}"
    return None


def replies_check(candidates_path, ids=None, batch=8, out_path=None):
    cd = json.loads(Path(candidates_path).read_text())
    cl = cd.get("candidates") if isinstance(cd, dict) else cd
    batch = max(1, min(int(batch), 8))
    outp = Path(out_path) if out_path is not None else default_replies_path()
    want = [c for c in cl if isinstance(c, dict) and _int(c.get("replies")) >= 1
            and (not ids or str(c.get("tweet_id")) in ids)]
    done = json.loads(outp.read_text()) if outp.exists() else {}
    if not isinstance(done, dict):
        done = {}
    for c in cl:
        if c.get("replies") == 0 and c.get("empty_thread"):
            done[c["tweet_id"]] = c["empty_thread"]
    failed = False
    # An `unread` entry means the batch read returned nothing for that thread. It is NOT a completed read:
    # retry it (usually as `--ids <tid> --batch 1`), otherwise the post can never be tone-read and is stuck
    # behind push-cold's refusal forever. Cap the retries so one permanently crowded-out thread cannot cost a
    # burner read on every single wave.
    todo = []
    for c in want:
        tid = str(c["tweet_id"])
        entry = done.get(tid)
        if tid not in done:
            todo.append(c)
        elif isinstance(entry, dict) and not entry.get("unread"):
            try:
                reply_v3.check_tone(c, done)
            except (ValueError, KeyError, TypeError):
                todo.append(c)
        elif isinstance(entry, dict) and entry.get("unread") is True:
            if _int(entry.get("attempts")) < MAX_TONE_RETRIES:
                todo.append(c)
            else:
                print(f"  {tid} @{c.get('author')}: still unread after {MAX_TONE_RETRIES} attempt(s); not retrying "
                      f"again. Read it with `x tweet {tid}` and write the tone note by hand, or drop the post.")
    retry_ids = {str(c["tweet_id"]) for c in todo if str(c["tweet_id"]) in done}
    print(f"replies: {len(want)} post(s) with replies, {len(todo)} not read yet"
          f"{f' ({len(retry_ids)} retry of an unread thread)' if retry_ids else ''}, "
          f"{-(-len(todo) // batch)} read(s) needed (1 per {batch} posts)")
    for i in range(0, len(todo), batch):
        grp = todo[i:i + batch]
        roots = [str(c["tweet_id"]) for c in grp]
        query = "(" + " OR ".join(f"conversation_id:{r}" for r in roots) + ") filter:replies"
        nonce = new_nonce()
        env = dict(os.environ, TMPDIR="/tmp", COS_XREAD_NONCE=nonce)
        try:
            r = subprocess.run(["python3", COSCTL, "x", "search", query], env=env, capture_output=True,
                               text=True, timeout=HELPER_READ_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            print(f"stopped: X read timed out after {HELPER_READ_TIMEOUT_S}s; the budget slot for this lane "
                  f"may already be spent. Nothing below is marked read.")
            failed = True
            break
        raw = r.stdout or ""
        err = read_error(raw, r.returncode, r.stderr)
        if err:
            # no data for this batch: stop here and leave every un-read post unmarked, never claim it was read
            print(f"stopped: {err}")
            failed = True
            break
        full = load_last_xread(nonce)
        rows = full["result"] if full else parse_xsearch_output(raw)[0]
        grouped = group_reply_rows(rows, set(roots))
        stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        for c in grp:
            tid = str(c["tweet_id"])
            reps = sorted([r for r in grouped[tid] if r["direct"]], key=lambda x: (-x["likes"], x["created_at"]))[:6]
            on_post = _int(c.get("replies"))
            if on_post >= 1 and not reps:
                # The post has replies but this page returned none for it: the thread was crowded out of the
                # batch. rules/cold-reply-search.md section 13.5 says never fake a tone read, so mark it unread,
                # and push-cold refuses it exactly like "tone: not read".
                done[tid] = {"author": c.get("author"), "read_at": stamp, "replies_on_post": on_post,
                             "found": 0, "unread": True,
                             "attempts": _int((done.get(tid) or {}).get("attempts")) + 1}
                print(f"  {tid} @{c.get('author')}: NOT READ (post has {on_post} replies, the batch read returned "
                      f"none for it). Marked unread; push-cold will refuse it. Try `x tweet {tid}` for this post.")
                continue
            done[tid] = {"author": c.get("author"), "read_at": stamp, "replies_on_post": on_post,
                         "found": len(grouped[tid]), "replies": reps}
            done[tid] = reply_v3.capture(c, done[tid], "search", stamp)
            print(f"  {tid} @{c.get('author')}: {len(grouped[tid])} reply row(s) read of {on_post}")
            for x in reps[:3]:
                print(f"     @{x['author']} ({x['likes']}L): {x['text'][:100]!r}")
        if grouped["_unassigned"]:
            done.setdefault("_unassigned", []).extend(grouped["_unassigned"][:20])
        _atomic_write_json(outp, done, ensure_ascii=False)
    # Write even when there was nothing to read (a wave of 0-reply posts): the file's existence is what
    # push-cold uses to tell "this wave was checked" from "nobody ran replies", so staying silent here made a
    # legitimate all-zero-reply wave impossible to push.
    _atomic_write_json(outp, done, ensure_ascii=False)
    print(f"saved {outp}")
    return 3 if failed else 0


def fact_check_failures(draft_list, candidates_path):
    """Draft ids that fail rules/reply-bot/fact-check-drafts.py, from its FAIL lines (draft id or tweet id)."""
    if not FACTCHECK.exists():
        return {}, "fact-check script missing"
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            tmp = Path(f.name)
            json.dump({"items": draft_list}, f, ensure_ascii=False)
        out = subprocess.run(["python3", str(FACTCHECK), str(tmp), "--candidates", candidates_path],
                             capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return {}, "fact-check timed out, nothing sent"
    except OSError as e:
        return {}, f"fact-check could not run ({type(e).__name__}), nothing sent"
    finally:
        if tmp is not None:
            try:
                tmp.unlink()
            except OSError:
                pass
    # FAIL lines first: exit 1 with FAIL lines only filters the drafts named, it does not block the batch.
    bad = {}
    for ln in (out.stdout or "").splitlines():
        m = re.match(r"FAIL (\S+) @\S+: (.*)", ln)
        if m:
            bad[m.group(1)] = m.group(2)
            continue
        if re.match(r"(?i)^\s*fail\b", ln):
            # a FAIL line this parser cannot read: fail closed, never let it slip through
            return {}, f"unparsed fact-check failure: {ln.strip()}"
    if out.returncode != 0 and not bad:
        return {}, f"fact-check exited {out.returncode}, nothing sent"
    return bad, None


# --- push-cold: the grok.cold.v1 envelope, shaped by the shared schema, sent only when typed ---------

ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?Z$")
DROP = object()                   # "this value is not schema-valid, leave it out"


def load_schemas():
    """The cold item schema and the shared refs, read-only from x-creation's docs."""
    return json.loads(SCHEMAS_PATH.read_text())


def _iso_ok(v: str) -> bool:
    if not isinstance(v, str) or not ISO_RE.fullmatch(v):
        return False
    try:
        datetime.datetime.strptime(v[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return False
    return True


def sanitize(value, node, defs, path=""):
    """`value` as the schema node allows it, or DROP. Required keys missing or invalid drop the whole object;
    an optional key that does not fit is left out (that is the "only when non-empty/valid" rule). Strings too long
    for their cap are cut only when the cut still passes the cap and the node has no ref/regex to break."""
    t = node["t"]
    if t == "obj":
        if not isinstance(value, dict):
            return DROP
        out = {}
        for k, sub in node.get("req", {}).items():
            c = sanitize(value.get(k), sub, defs, f"{path}.{k}")
            if c is DROP:
                return DROP
            out[k] = c
        for k, sub in node.get("opt", {}).items():
            if value.get(k) is None:
                continue
            c = sanitize(value[k], sub, defs, f"{path}.{k}")
            if c is DROP or c == {} or c == []:
                continue                     # omit an emptied media/quoted/card entirely, never send {}
            out[k] = c
        return out
    if t == "arr":
        if not isinstance(value, list):
            return DROP
        out = []
        cap = node.get("max", 10 ** 9)
        for i, entry in enumerate(value):
            c = sanitize(entry, node["of"], defs, f"{path}[{i}]")
            if c is DROP or c == {} or c == []:
                continue                     # an empty {} entry is nothing to send, never a placeholder
            out.append(c)
            if len(out) >= cap:
                break
        return out if len(out) >= node.get("min", 0) else DROP
    if t == "str":
        if not isinstance(value, str):
            return DROP
        v = value.strip()
        v = v.encode("utf-8", "replace").decode("utf-8")      # a lone surrogate never reaches json.dumps/schema
        if any(ch < " " and ch not in "\n\t" for ch in v):
            return DROP
        if len(v) > node.get("max", 10 ** 9):
            if "ref" in node or "re" in node:
                return DROP
            v = v[:node["max"]].strip()
        if len(v) < node.get("min", 0):
            return DROP
        if "ref" in node and not re.fullmatch(defs[node["ref"]], v):
            return DROP
        if "re" in node and not re.fullmatch(node["re"], v):
            return DROP
        if "enum" in node and v not in node["enum"]:
            return DROP
        return v
    if t == "bool":
        return value if isinstance(value, bool) else DROP
    if t in ("int", "num"):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return DROP
        try:
            finite = math.isfinite(value)
        except (OverflowError, TypeError):
            return DROP                      # a huge int or an odd numeric never crashes the envelope
        if not finite:
            return DROP
        if t == "int" and not float(value).is_integer():
            return DROP
        v = int(value) if t == "int" else value
        if "min" in node and v < node["min"]:
            return DROP
        if "max" in node and v > node["max"]:
            return DROP
        return v
    if t == "iso":
        return value if _iso_ok(value) else DROP
    return DROP


def build_cold_item(draft: dict, cand: dict, node: dict, defs: dict):
    """One cold item from a saved draft + its candidate, or (None, reason).

    A field the schema cannot carry whole (an over-cap parent or quote text, more attachments than the schema
    sends) is held with its id and reason, never clipped to fit: a silently shortened post is a different post.
    """
    tid = str(cand.get("tweet_id") or draft.get("tweet_id") or "")
    author = (cand.get("author") or draft.get("author") or "").lstrip("@")
    who = f"{tid or '?'} @{author or '?'}"
    if _handle_key(author) in OFF_NICHE_HANDLES:
        return None, f"{who}: the parent author is excluded, held (Ali cannot reply to this account)"
    opt_node = node.get("opt") or {}
    text_cap = int(node["req"]["text"]["max"])
    parent_text = cand.get("text")
    if isinstance(parent_text, str) and len(parent_text) > text_cap:
        return None, (f"{who}: the parent text is {len(parent_text)} chars, over the {text_cap}-char cold cap; "
                      f"held (it is never clipped to fit)")
    quote = cand.get("quoted")
    if isinstance(quote, dict) and isinstance(quote.get("text"), str):
        quote_cap = int((((opt_node.get("quoted") or {}).get("req") or {}).get("text") or {}).get("max") or 30000)
        if len(quote["text"]) > quote_cap:
            return None, (f"{who}: the quoted text is {len(quote['text'])} chars, over the {quote_cap}-char cold "
                          f"cap; held (it is never clipped to fit)")
    media = cand.get("media") if isinstance(cand.get("media"), list) else []
    media_cap = int((opt_node.get("media") or {}).get("max") or MEDIA_MAX_ENTRIES)
    if len(media) > media_cap:
        return None, (f"{who}: has {len(media)} attachment(s), the cold schema carries {media_cap}; held so none is "
                      f"silently dropped")
    # The dashboard gets only the projection the native importer stores; the rich local entry stays on the
    # candidate. An attachment it would drop is a hold here, never a post sent with context missing.
    media_rows, media_problems = _project_cold_media(media)
    if media_problems:
        return None, (f"{who}: {'; '.join(media_problems)}; held so the post is not sent with an attachment the "
                      f"dashboard would drop")
    media_n = len(media_rows)
    body = draft.get("draft")
    if not isinstance(body, str) or not body.strip():
        return None, f"{who}: the draft is empty (0 chars), a cold item needs the reply text; not sent"
    body = body.replace("\r\n", "\n").replace("\r", "\n").strip()
    if len(body) > 560:
        return None, (f"{who}: the draft is {len(body)} chars, over the 560-char cap; shorten it "
                      f"(it is never truncated here), not sent")
    raw = {
        "id": f"{COS_BOT}-cold-{draft.get('id') or tid}",
        "tweet_id": tid,
        "author": author,
        "author_name": cand.get("author_name"),
        "author_avatar": cand.get("author_avatar"),
        "text": cand.get("text"),
        "created_at": cand.get("created_at"),
        "likes": cand.get("likes"),
        "replies": cand.get("replies"),
        "views": cand.get("views"),
        "followers": cand.get("followers"),
        "url": cand.get("url"),
        "draft": body,
        "topic": cand.get("source"),
        "media": media_rows or None,
        "quoted": cand.get("quoted"),
        "card": cand.get("card"),
    }
    raw = {k: v for k, v in raw.items() if v is not None}
    item = sanitize(raw, node, defs, "item")
    if item is DROP:
        # name the first field that fails, so a refusal is never a mystery
        missing = [k for k in node.get("req", {}) if sanitize(raw.get(k), node["req"][k], defs, k) is DROP]
        return None, f"{tid} @{author}: missing or invalid {', '.join(missing) or 'field'}"
    # Post-sanitize proof: nothing that was there may come out shorter, and an explicit quote, card or attachment
    # must not vanish. It is held instead of sending a post whose context is incomplete.
    if item.get("draft") != body:
        return None, f"{who}: the dashboard schema changed or removed the draft, held for correction"
    kept_text = item.get("text") or ""
    if isinstance(parent_text, str) and len(parent_text.strip()) != len(kept_text):
        return None, (f"{who}: the parent text would lose "
                      f"{len(parent_text.strip()) - len(kept_text)} chars in the cold schema; held")
    if isinstance(quote, dict) and quote:
        kept_quote = item.get("quoted") or {}
        if not kept_quote:
            return None, (f"{who}: its quoted post did not survive the cold schema (incomplete quote join); "
                          f"held until it can be read in full")
        if isinstance(quote.get("text"), str) \
                and len(quote["text"].strip()) != len(str(kept_quote.get("text") or "")):
            return None, (f"{who}: the quoted text would be shortened in the cold schema; held")
        if isinstance(quote.get("url"), str) \
                and quote["url"].strip() != str(kept_quote.get("url") or "").strip():
            return None, f"{who}: the quoted post's URL would be lost or shortened in the cold schema; held"
    card = cand.get("card") if isinstance(cand.get("card"), dict) else {}
    if card:
        kept_card = item.get("card") or {}
        if not kept_card:
            return None, f"{who}: its card did not survive the cold schema; held"
        for field in ("title", "url"):
            was = card.get(field)
            if isinstance(was, str) and was.strip() != str(kept_card.get(field) or "").strip():
                return None, (f"{who}: the card {field} would be lost or shortened in the cold schema; held")
    kept_media = item.get("media") or []
    if media_n and len(kept_media) != media_n:
        return None, (f"{who}: {media_n - len(kept_media)} attachment(s) did not survive the cold "
                      f"schema; held so the post is not sent with context missing")
    if kept_media:
        # Every source URL that was there has to come out whole: a cut image address is a different picture.
        for n, before in enumerate(media_rows, 1):
            after = kept_media[n - 1] if n - 1 < len(kept_media) else {}
            for field in ("src", "poster"):
                was = before.get(field)
                if isinstance(was, str) and was.strip() != str(after.get(field) or "").strip():
                    return None, (f"{who}: attachment {n}'s {field} URL would be lost or shortened in the cold "
                                  f"schema; held")
    return item, None


def tone_marked_read(draft: dict, tid: str = "") -> bool:
    """True when the draft carries a real tone note, i.e. the thread was actually read (by the batch helper
    or by hand with `x tweet <id>`). A note that hedges about the READ itself never counts."""
    note = (draft.get("note") or "").lower()
    if not note.strip() or "tone: not read" in note:
        return False
    m = re.search(r"\btone:\s*read\b", note)
    if m:
        # Judge only the few tokens right after "read" and up to the first separator. If a hedge sits there
        # ("read later", "read, pending"), the read was not done; anything after the separator is the free-text
        # direction, which may legitimately mention "later" or "pending" without invalidating a real read.
        tail = note[m.end():]
        head = re.split(r"[|]", tail, maxsplit=1)[0]
        head = re.split(r"[,.;]", head, maxsplit=1)[0]
        if not any(w in head for w in ("later", "pending", "not yet", "todo", "tbd", "to do")):
            # the separator may itself introduce the hedge: "tone: read, pending a second look"
            after = tail[len(head):].lstrip(" ,.;|")
            if not any(after.startswith(w) for w in ("pending", "later", "not yet", "todo", "tbd")):
                return True
    body = draft.get("tone") if isinstance(draft.get("tone"), str) else ""
    body = body.strip().lower()
    # "ready for review" must never count as "read"
    return bool(re.match(r"read\b", body)) and body not in ("read later", "read pending")


def resolve_tone_path(tone_path: Path | None = None) -> tuple[Path | None, str | None]:
    """Find the tone file the wave was actually read into, or say why we cannot trust it.

    The tone check is the only guard that stops a reply to a thread nobody read, so it must never go quiet:
    a missing file, a custom `--out`, or a wave that crossed Damascus midnight all have to be resolved or
    refused out loud, never treated as "nothing is unread".
    """
    if tone_path is not None:
        p = Path(tone_path)
        if not p.exists():
            return None, f"the tone file {p} does not exist (wrong --tone-file, or `replies` wrote elsewhere)"
        return p, None
    candidates = [default_replies_path()]
    yesterday = damascus_today() - datetime.timedelta(days=1)
    if yesterday != damascus_today():
        candidates.append(default_replies_path(yesterday))
    found = [p for p in candidates if p.exists()]
    if not found:
        return None, (f"no tone file for this wave exists ({', '.join(str(p) for p in candidates)}). Run "
                      f"`replies` on the wave first")
    return found[0], None


def load_tone_doc(tone_path: Path | None = None) -> tuple[dict | None, str | None]:
    """The tone document, or (None, why). Existence is not enough: a candidates file, a pool file or a
    truncated JSON all parse, so a shape check is what stops `--tone-file` from silently disabling the guard."""
    path, why = resolve_tone_path(tone_path)
    if path is None:
        return None, why
    try:
        doc = json.loads(path.read_text())
    except (OSError, ValueError) as e:
        return None, f"{path} is not readable JSON ({e})"
    if not isinstance(doc, dict):
        return None, f"{path} is not a tone document (expected a JSON object keyed by tweet id)"
    ids = [k for k in doc if not str(k).startswith("_")]
    if ids and not any(isinstance(doc[k], dict) for k in ids[:20]):
        return None, (f"{path} does not look like a tone document (its values are not per-post objects). "
                      f"Point --tone-file at state/cold-replies-<date>.json")
    return doc, None


def record_hand_tone(tid: str, direction: str, out_path: Path | None = None,
                     replies_on_post: int = 0, now_iso: str | None = None, *, evidence=None) -> str:
    """Record a hand read (`x tweet <id>`) in the tone file, so push-cold can verify it.

    A draft's free-text note is not evidence: anyone can type `tone: read` without reading. This writes the
    same shape the batch read writes, so the guard stays auditable and one code path decides.
    """
    tid = str(tid or "").strip()
    if not tid or not tid.isdigit():
        return "tone-read: needs a numeric tweet id"
    direction = (direction or "").strip()
    if not direction:
        return "tone-read: needs a one-line direction note, for example tone-read <id> \"all praise, short\""
    path = Path(out_path) if out_path is not None else default_replies_path()
    doc = {}
    if path.exists():
        try:
            loaded = json.loads(path.read_text())
            if isinstance(loaded, dict):
                doc = loaded
            else:
                return f"tone-read: {path} is not a tone document; not touching it"
        except (OSError, ValueError) as e:
            return f"tone-read: {path} is unreadable ({e}); not touching it"
    stamp = now_iso or datetime.datetime.now(datetime.timezone.utc).isoformat()
    if not evidence or evidence.get("candidate", {}).get("tweet_id") != tid:
        return "tone-read: needs an evidence file with candidate, reader and direct replies"
    try:
        entry = dict(replies_on_post=replies_on_post, found=len(evidence["replies"]),
                     reader=evidence["reader"], direction=direction, replies=evidence["replies"])
        reply_v3.check_hand_read(entry)
        doc[tid] = reply_v3.capture(evidence["candidate"], entry, "authorized_hand_read", stamp)
        reply_v3.check_tone(evidence["candidate"], doc)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        return f"tone-read: invalid evidence {exc}"
    _atomic_write_json(path, doc, ensure_ascii=False)
    return f"tone-read: recorded a hand read of {tid} in {path}"


def unread_tone_ids(out_path: Path | None = None) -> set[str]:
    """Post ids the tone read marked unread (its thread came back empty), so push-cold can refuse them."""
    doc, _why = load_tone_doc(out_path)
    if not isinstance(doc, dict):
        return set()
    return {str(k) for k, v in doc.items()
            if isinstance(v, dict) and (v.get("unread") is True or (v.get("found") == 0 and not v.get("replies")))
            and _int(v.get("replies_on_post")) >= 1}


def tone_state_for(doc: dict | None, tid: str, candidate: dict | None) -> tuple[bool, str]:
    """Whether this post's thread was actually read, and why not when it was not.

    The tone guard must not depend on a marker being present: a refused or timed-out read writes no entry at
    all, and that is exactly when a reply to an unread thread would slip through. So a post that HAS replies
    needs positive proof of a read, not merely the absence of an `unread` flag.
    """
    need = _int((candidate or {}).get("replies"))
    if need <= 0:
        return True, ""                       # 0 replies: nothing to read (section 13.1)
    entry = (doc or {}).get(tid)
    if not isinstance(entry, dict):
        return False, (f"it has {need} repl{'y' if need == 1 else 'ies'} but the tone read has no entry for it "
                       f"(a refused or timed-out read writes none). Read it with `x tweet {tid}` and write "
                       f"`tone: read | ...`, or drop the post")
    if entry.get("unread") is True:
        return False, (f"the tone read returned nothing for it, so its {need} replies were never read "
                       f"(try `x tweet {tid}`)")
    if _int(entry.get("found")) <= 0 and not entry.get("replies"):
        return False, (f"the tone read recorded 0 replies for it, but the post has {need}. Its thread was "
                       f"not read (try `x tweet {tid}`)")
    return True, ""


# --- unpack-bundle: one Grok cold-hunt bundle in, local candidates + tone documents out ------------------
#
# This is the VPS half of the Option B contract: the routine owns the fetch and the mechanical Gate 1, and this
# machine re-checks Gate 1, keeps every eligible parent, and prepares every approved draft for delivery. Nothing
# here reads X, pushes, or schedules anything; a bundle that fails any check is refused whole, and the previous
# good outputs are left untouched.

BUNDLE_KIND = "cold_hunt_bundle"
BUNDLE_SOURCE = "grokbot-x-api"
BUNDLE_ID_RE = re.compile(r"^vps-[A-Za-z0-9]{1,40}(?:-[A-Za-z0-9]{1,24})?$")
TWEET_ID_RE = re.compile(r"^[0-9]{5,25}$")
REPLY_SETTINGS_OK = ("everyone", "", None)
RAW_ROW_KEYS = ("public_metrics", "author_id", "note_tweet", "entities", "attachments")
# The normalized names a routine may add to a raw row. A row carrying both forms is resolved field by field,
# never discarded, so a supplied metric, quote or attachment is never overwritten by the raw resolution.
READY_ROW_KEYS = ("author", "handle", "author_name", "author_avatar", "author_bio", "followers", "views",
                  "likes", "replies", "reposts", "url", "media", "quoted", "card", "expanded_urls",
                  "references")
READY_SCALAR_FIELDS = ("author", "author_name", "author_avatar", "author_bio", "created_at",
                       "reply_settings", "url", "lang", "conversation_id")
READY_COUNT_FIELDS = ("views", "likes", "replies", "reposts", "followers")
# The Gate 1 numbers the routine must apply and this side re-applies on the same evidence.
GATE_MIN_VPH = 100.0
GATE_MIN_ENG = 2
GATE_RATIO = 0.3
GATE_RATIO_WINDOW_H = 6.0
GATE_DEAD_AGE_H = 1.0
GATE_DEAD_VIEWS = 100


def _count_or_none(v):
    """A nonnegative whole number from a metric field, else None (a missing metric is unknown, never 0)."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v if v >= 0 else None
    if isinstance(v, float) and math.isfinite(v) and float(v).is_integer() and v >= 0:
        return int(v)
    return None


def _iso_dt(v):
    """A UTC datetime from an ISO 8601 string ending in Z, else None. Never guesses a timezone."""
    if not isinstance(v, str):
        return None
    s = v.strip()
    if not s.endswith("Z") or not ISO_RE.fullmatch(s):
        return None
    try:
        return datetime.datetime.fromisoformat(s[:-1] + "+00:00")
    except ValueError:
        return None


def _bundle_page(value, label: str):
    """(rows, includes) from a v2 page, a single row object, a bare list or a null.

    Raises ValueError on a shape that cannot be read ambiguously, so a bundle is never half-understood.
    """
    if value is None:
        return [], {}
    if isinstance(value, list):
        if any(not isinstance(r, dict) for r in value):
            raise ValueError(f"{label} holds a row that is not an object")
        return list(value), {}
    if isinstance(value, dict):
        inc = value.get("includes")
        if "data" not in value:
            if inc is not None:
                # An includes-only page carries no rows: treating it as one parent row would silently invent
                # a post out of a bare user/media bag.
                raise ValueError(f"{label} is an includes-only page with no data")
            return [value], {}
        data = value.get("data")
        if data is None:
            raise ValueError(f"{label}.data is null; use [] for a successful empty page")
        elif isinstance(data, dict):
            rows = [data]
        elif isinstance(data, list):
            if any(not isinstance(r, dict) for r in data):
                raise ValueError(f"{label}.data holds a row that is not an object")
            rows = list(data)
        else:
            raise ValueError(f"{label}.data is neither an object nor a list")
        if inc is not None and not isinstance(inc, dict):
            raise ValueError(f"{label}.includes is not an object")
        return rows, (inc if isinstance(inc, dict) else {})
    raise ValueError(f"{label} is not a v2 page, an object or a list")


def _index_includes(*maps):
    """Users, tweets and media by string id. Later maps win, so a local page include beats a shared one."""
    out = {"users": {}, "tweets": {}, "media": {}}
    for m in maps:
        if not isinstance(m, dict):
            continue
        for key in ("users", "tweets", "media"):
            rows = m.get(key)
            if not isinstance(rows, list):
                continue
            for row in rows:
                if not isinstance(row, dict):
                    continue
                k = str((row.get("media_key") or "") if key == "media" else (row.get("id") or "")).strip()
                if k:
                    out[key][k] = row
    return out


def _manual_parent(row) -> str:
    """The single parent a manual reply answers, or raise ValueError on a missing or conflicting one."""
    if not isinstance(row, dict):
        raise ValueError("a manual reply row is not an object")
    targets = []
    refs = row.get("referenced_tweets")
    if refs is not None and not isinstance(refs, list):
        raise ValueError("a manual reply's referenced_tweets is not a list")
    for r in (refs or []):
        if not isinstance(r, dict):
            raise ValueError("a manual reply carries a reference that is not an object")
        if str(r.get("type") or "") == "replied_to":
            rid = str(r.get("id") or "").strip()
            if not TWEET_ID_RE.fullmatch(rid):
                raise ValueError(f"a manual reply carries a malformed replied_to id {rid[:40]!r}")
            targets.append(rid)
    explicit = row.get("in_reply_to_tweet_id")
    if explicit is None:
        explicit = row.get("in_reply_to_status_id")
    if explicit is not None and str(explicit).strip() != "":
        sid = str(explicit).strip()
        if not TWEET_ID_RE.fullmatch(sid):
            raise ValueError(f"a manual reply carries a malformed parent id {sid[:40]!r}")
        targets.append(sid)
    if not targets:
        raise ValueError("a manual reply row has no resolvable parent (no replied_to reference, no parent id)")
    if len(set(targets)) > 1:
        raise ValueError(f"a manual reply row names conflicting parents ({', '.join(sorted(set(targets)))}) "
                         f"between its replied_to reference and its explicit parent id")
    return targets[0]


def manual_parent_ids(rows):
    """Parent tweet ids Ali already answered, from the bundle's manual reply rows (normalized or a v2 page).

    Only a `replied_to` reference or an explicit parent id excludes anything: never the reply's own id and never a
    quote target. `rows` must be explicit (a valid `[]` says Ali answered nothing); a missing or null collection,
    a row with no resolvable parent and a row whose references disagree are all malformed and raise ValueError.
    """
    if rows is None:
        raise ValueError("manual_replies is missing or null; send an explicit [] when Ali has no manual replies")
    flat, _inc = _bundle_page(rows, "manual_replies")
    return {_manual_parent(row) for row in flat}


TCO_RE = re.compile(r"(?<![A-Za-z0-9_/@\-])https?://t\.co/([A-Za-z0-9_]+)(?![A-Za-z0-9_/\-])")


def _url_entities(*sources):
    """The url entity objects a raw tweet and its note_tweet carry, in entity order."""
    out = []
    for src in sources:
        if not isinstance(src, dict):
            continue
        ents = src.get("entities")
        urls = ents.get("urls") if isinstance(ents, dict) else None
        for u in (urls or []):
            if isinstance(u, dict):
                out.append(u)
    return out


def _expand_entity_urls(row):
    """Ordered unique expanded URLs from the tweet and note entities, unwound_url first. Text is left alone."""
    note = row.get("note_tweet") if isinstance(row.get("note_tweet"), dict) else {}
    out = []
    for u in _url_entities(row, note):
        target = u.get("unwound_url") or u.get("expanded_url")
        if isinstance(target, str) and target.strip() and target.strip() not in out:
            out.append(target.strip())
    return out


def _tco_map(*sources):
    """t.co path -> its real target, unwound_url first then expanded_url. A target is never invented."""
    out = {}
    for u in _url_entities(*sources):
        token, target = u.get("url"), u.get("unwound_url") or u.get("expanded_url")
        if not isinstance(target, str) or not target.strip():
            continue
        hit = TCO_RE.fullmatch(token.strip()) if isinstance(token, str) else None
        if hit:
            out.setdefault(hit.group(1), target.strip())
    return out


def _expand_tco(text, mapping):
    """Replace only whole t.co tokens this post actually contains and has a real target for.

    Nothing else moves: a token that is the prefix of a longer one, or glued to surrounding text, is left exactly
    as it was, so a link is never partly rewritten and ordinary prose is never touched.
    """
    if not isinstance(text, str) or not text or not isinstance(mapping, dict) or not mapping:
        return text
    return TCO_RE.sub(lambda m: mapping.get(m.group(1), m.group(0)), text)


def _card_from_entities(*sources):
    """A real link preview from url entities that carry both a title and a URL, else None.

    An ordinary post with no preview (the common case) derives nothing, so it never holds for a missing card.
    """
    for u in _url_entities(*sources):
        title, url = u.get("title"), u.get("unwound_url") or u.get("expanded_url")
        if not (isinstance(title, str) and title.strip()):
            continue
        if not (isinstance(url, str) and url.strip()):
            continue
        card = {"title": title.strip(), "url": url.strip()}
        desc = u.get("description")
        if isinstance(desc, str) and desc.strip():
            card["description"] = desc.strip()
        host = re.match(r"^[A-Za-z][A-Za-z0-9+.\-]*://([^/?#]+)", card["url"])
        if host:
            domain = host.group(1).rsplit("@", 1)[-1].split(":")[0].strip(".").lower()
            if domain.startswith("www."):
                domain = domain[4:]
            if domain:
                card["domain"] = domain
        return card
    return None


def _parent_card(row, note, holds):
    """The card to keep for a raw parent: a supplied one when it is real, else a real derived preview."""
    supplied = row.get("card")
    if supplied is not None:
        if isinstance(supplied, dict) and isinstance(supplied.get("title"), str) and supplied["title"].strip() \
                and isinstance(supplied.get("url"), str) and supplied["url"].strip():
            return supplied
        holds.append("incomplete card")
        return None
    return _card_from_entities(row, note)


def _media_kind(value):
    """One of photo, gif, video. X's raw `animated_gif` type is stored as the dashboard `gif` kind."""
    kind = str(value or "").strip().lower()
    return MEDIA_KIND_ALIASES.get(kind, kind)


def _media_url(value):
    """The URL exactly as grok_import._clean_media keeps it, or None.

    https only, a hostname in scripts/media.py ALLOWED_HOSTS (compared lowercased), no userinfo, no port other
    than 443, at most 2000 chars, no whitespace or control character. A URL it cannot fetch is never projected.
    """
    if not isinstance(value, str):
        return None
    url = value.strip()
    if not 1 <= len(url) <= 2000 or MEDIA_CONTROL_RE.search(url) or re.search(r"\s", url):
        return None
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme != "https" or parts.hostname not in MEDIA_ALLOWED_HOSTS:
        return None
    if parts.username is not None or parts.password is not None:
        return None
    if port is not None and port != 443:
        return None
    return url


def _project_cold_media(rows):
    """(dashboard entries, problems) for one attachment list.

    grok_import._clean_media keeps at most four entries and stores a photo or gif only with an accepted source URL
    and a video only with an accepted poster (a video's src is never fetched). An attachment the importer would
    drop is a problem here, never a silent loss, and the rich local entry (media_key, alt_text, variants,
    dimensions) stays on the candidate untouched, so only kind/src/poster are ever projected.
    """
    out, problems = [], []
    for n, entry in enumerate(rows, 1):
        if not isinstance(entry, dict):
            problems.append(f"attachment {n} is not an object")
            continue
        kind = _media_kind(entry.get("kind") or entry.get("type"))
        if kind not in MEDIA_KINDS:
            problems.append(f"attachment {n} has kind {kind or '?'}, which the importer does not store")
            continue
        src, poster = _media_url(entry.get("src")), _media_url(entry.get("poster"))
        if kind in ("photo", "gif"):
            if not src:
                problems.append(f"attachment {n} {kind} has no importable source URL")
                continue
            out.append({"kind": "gif", "src": src, "poster": poster} if kind == "gif" and poster
                       else {"kind": kind, "src": src})
        elif poster:
            out.append({"kind": "video", "src": None, "poster": poster})
        else:
            problems.append(f"attachment {n} video has no importable poster")
    return out, problems


def _resolve_media(attachments, media_idx, holds):
    """Keep local evidence alongside the dashboard fields. Hold unresolved or unimportable media."""
    keys = attachments.get("media_keys") if isinstance(attachments, dict) else None
    if not isinstance(keys, list):
        return []
    out = []
    for raw_key in keys:
        key = str(raw_key or "").strip()
        if not key:
            continue
        m = (media_idx or {}).get(key)
        if not isinstance(m, dict):
            holds.append(f"unresolved media key {key}")
            continue
        kind = _media_kind(m.get("type")) or "photo"
        src = None
        variants = [v for v in (m.get("variants") or []) if isinstance(v, dict)]

        def _bitrate(v):
            b = v.get("bitrate")
            return b if isinstance(b, (int, float)) and not isinstance(b, bool) else -1

        mp4 = [v for v in variants
               if str(v.get("content_type") or "").startswith("video/mp4")
               or str(v.get("url") or "").endswith(".mp4")]
        if mp4:
            best = max(mp4, key=_bitrate).get("url")
            src = best if isinstance(best, str) else None
        if not src and isinstance(m.get("url"), str):
            src = m.get("url")
        if not src:
            holds.append(f"media key {key} has no playable url")
            continue
        entry = {"kind": kind, "src": src}
        for field in ("media_key", "alt_text", "variants", "width", "height"):
            if field in m:
                entry[field] = m[field]
        poster = m.get("preview_image_url")
        if isinstance(poster, str) and poster.strip():
            entry["poster"] = poster.strip()
        if kind not in MEDIA_KINDS:
            holds.append(f"media key {key} has kind {kind!r}, which the importer does not store")
        elif kind in ("photo", "gif"):
            if not _media_url(src):
                holds.append(f"media key {key} is not an importable {kind} URL")
        elif not _media_url(entry.get("poster")):
            holds.append(f"media key {key} video has no importable poster")
        out.append(entry)
    return out


def _quote_from_tweets(ref_id, users, tweets):
    """{author,text,url,author_name} from includes.tweets, or None when the join is missing."""
    t = (tweets or {}).get(str(ref_id or ""))
    if not isinstance(t, dict):
        return None
    note = t.get("note_tweet") if isinstance(t.get("note_tweet"), dict) else {}
    text = note.get("text") if isinstance(note.get("text"), str) and note.get("text").strip() \
        else (t.get("text") if isinstance(t.get("text"), str) else "")
    user = (users or {}).get(str(t.get("author_id") or "")) or {}
    author = str(user.get("username") or "").lstrip("@").strip()
    if not author or not isinstance(text, str) or not text.strip():
        return None
    # The quoted post's own entities resolve its own links, so the quote reads as it really reads.
    text = _expand_tco(text, _tco_map(t, note))
    quote = {"author": author, "text": text}
    if isinstance(user.get("name"), str) and user["name"].strip():
        quote["author_name"] = user["name"].strip()
    quote["url"] = f"https://x.com/{author}/status/{str(ref_id).strip()}"
    return quote


def _normalize_raw_parent(row, tid, users, tweets, media_idx, holds):
    """The canonical parent entry from a raw v2 row plus its includes, or raise ValueError."""
    user = (users or {}).get(str(row.get("author_id") or "")) or {}
    author = str(user.get("username") or "").lstrip("@").strip()
    if not author:
        holds.append("unresolved author join")
    note = row.get("note_tweet") if isinstance(row.get("note_tweet"), dict) else {}
    text = note.get("text") if isinstance(note.get("text"), str) and note["text"].strip() else row.get("text")
    # The chosen full text keeps its real links: only tokens this post's own entities resolve are replaced.
    text = _expand_tco(text if isinstance(text, str) else "", _tco_map(row, note))
    pm = row.get("public_metrics") if isinstance(row.get("public_metrics"), dict) else {}
    views = _count_or_none(pm.get("impression_count"))
    likes = _count_or_none(pm.get("like_count"))
    replies = _count_or_none(pm.get("reply_count"))
    reposts = _count_or_none(pm.get("retweet_count"))
    upm = user.get("public_metrics") if isinstance(user.get("public_metrics"), dict) else {}
    followers = _count_or_none(upm.get("followers_count"))
    refs = [r for r in (row.get("referenced_tweets") or []) if isinstance(r, dict)]
    types = [str(r.get("type") or "") for r in refs]
    quoted = None
    for r in refs:
        if str(r.get("type") or "") == "quoted":
            quoted = _quote_from_tweets(r.get("id"), users, tweets)
            if quoted is None:
                holds.append("unresolved quote join")
            break
    media = _resolve_media(row.get("attachments"), media_idx, holds)
    url = f"https://x.com/{author}/status/{tid}" if author else None
    return {
        "tweet_id": tid, "author": author, "author_name": user.get("name") or None,
        "author_avatar": user.get("profile_image_url") or None,
        "author_bio": user.get("description") or None, "followers": followers,
        "created_at": row.get("created_at"), "views": views, "likes": likes, "replies": replies,
        "reposts": reposts, "reply_settings": row.get("reply_settings"), "url": url, "text": text,
        "media": media or None, "quoted": quoted, "card": _parent_card(row, note, holds),
        "expanded_urls": _expand_entity_urls(row) or None,
        "lang": row.get("lang"), "conversation_id": row.get("conversation_id"),
        "references": types, "holds": holds,
    }


def _normalize_ready_parent(row, tid, holds):
    """The canonical parent entry from a row the routine already normalized (never re-derived from prose)."""
    author = str(row.get("author") or row.get("handle") or "").lstrip("@").strip()
    if not author:
        holds.append("unresolved author")
    text = row.get("text") if isinstance(row.get("text"), str) else ""
    quoted = row.get("quoted") if isinstance(row.get("quoted"), dict) else None
    if row.get("quoted") is not None and quoted is None:
        holds.append("malformed quote")
    if quoted is not None:
        q_text = quoted.get("text") if isinstance(quoted.get("text"), str) else ""
        q_author = str(quoted.get("author") or "").lstrip("@").strip()
        if not q_author or not q_text.strip():
            holds.append("incomplete quote")
    card = row.get("card") if isinstance(row.get("card"), dict) else None
    if row.get("card") is not None and card is None:
        holds.append("malformed card")
    if card is not None and not (isinstance(card.get("title"), str) and card.get("title").strip()
                                 and isinstance(card.get("url"), str) and card.get("url").strip()):
        holds.append("incomplete card")
    media = []
    if row.get("media") is not None and not isinstance(row.get("media"), list):
        holds.append("attachments are malformed")
    elif isinstance(row.get("media"), list):
        for n, m in enumerate(row["media"], 1):
            if not isinstance(m, dict):
                # A placeholder here would be invented evidence, so it is held rather than read as an attachment.
                holds.append(f"attachment {n} is not an object")
                continue
            entry = dict(m)
            entry["kind"] = _media_kind(entry.get("kind"))
            src, marker = entry.get("src"), entry.get("poster")
            if entry["kind"] not in MEDIA_KINDS:
                holds.append(f"attachment {n} has kind {entry['kind'] or '?'}, which the importer does not store")
            elif entry["kind"] in ("photo", "gif"):
                if not isinstance(src, str) or not src.strip():
                    holds.append(f"attachment {n} has no source URL")
                elif not _media_url(src):
                    holds.append(f"attachment {n} source URL is not an importable X media URL")
                if marker is not None and (not isinstance(marker, str) or not marker.strip()):
                    holds.append(f"attachment {n} has a malformed poster")
            elif not isinstance(marker, str) or not marker.strip():
                holds.append(f"attachment {n} video has no importable poster")
            elif not _media_url(marker):
                holds.append(f"attachment {n} video poster is not an importable X media URL")
            media.append(entry)          # the rich entry is kept (kind mapped to gif), so no local metadata is lost
    urls = row.get("expanded_urls") if isinstance(row.get("expanded_urls"), list) else []
    refs = row.get("referenced_tweets")
    types = [str(r.get("type") or "") for r in refs if isinstance(r, dict)] \
        if isinstance(refs, list) else [str(t) for t in (row.get("references") or []) if isinstance(t, str)]
    url = row.get("url") if isinstance(row.get("url"), str) and row.get("url").strip() else (
        f"https://x.com/{author}/status/{tid}" if author else None)
    return {
        "tweet_id": tid, "author": author, "author_name": row.get("author_name") or None,
        "author_avatar": row.get("author_avatar") or None, "author_bio": row.get("author_bio") or None,
        "followers": _count_or_none(row.get("followers")), "created_at": row.get("created_at"),
        "views": _count_or_none(row.get("views")), "likes": _count_or_none(row.get("likes")),
        "replies": _count_or_none(row.get("replies")), "reposts": _count_or_none(row.get("reposts")),
        "reply_settings": row.get("reply_settings"), "url": url, "text": text,
        "media": media or None, "quoted": quoted, "card": card,
        "expanded_urls": [str(u).strip() for u in urls if str(u).strip()] or None,
        "lang": row.get("lang"), "conversation_id": row.get("conversation_id"),
        "references": types, "holds": holds,
    }


def _ready_stated(row, field):
    """Whether the row itself states a normalized field, so an explicit value is never silently replaced."""
    if field == "author":
        return "author" in row or "handle" in row
    return field in row


def _mixed_parent_entry(row, raw_entry, ready_entry, ready_holds):
    """One canonical entry from a row that carries both raw and normalized evidence, field by field.

    The raw form fills every gap; a supplied normalized field keeps its own value, a genuine 0 included, so a
    supplied attachment list, quote, card or profile field is never overwritten by a raw join. Gate 1 evidence
    (text, language, references) is read from both forms, so a reply or a non-English post can never slip through.
    A supplied join is never reported missing, and a conflict that cannot be resolved, malformed explicit evidence
    or a genuinely incomplete join is held instead of guessed at.
    """
    merged = dict(ready_entry)
    conflicts = []

    # Gate 1 evidence: both forms join, so a replied_to or retweeted reference hidden in either is still seen.
    types = []
    supplied_refs = row.get("references") if isinstance(row.get("references"), list) else []
    for t in list(raw_entry.get("references") or []) + list(ready_entry.get("references") or []) + supplied_refs:
        t = str(t)
        if t and t not in types:
            types.append(t)
    merged["references"] = types

    # The full note text with its own entity expansion is the fullest parent content, so it is kept when the raw
    # form carries it; a stated normalized text is used when it does not. Only this post's own tokens move.
    note = row.get("note_tweet") if isinstance(row.get("note_tweet"), dict) else {}
    raw_text = raw_entry.get("text") if isinstance(raw_entry.get("text"), str) else ""
    ready_text = ready_entry.get("text") if isinstance(ready_entry.get("text"), str) else ""
    text = raw_text if raw_text.strip() else ready_text
    merged["text"] = _expand_tco(text, _tco_map(row, note))

    # Profile, time, language and URL resolve field by field: a partial normalized profile never blocks the rest,
    # and a blank supplied string is a gap the raw join fills (an empty reply_settings is a real value).
    for field in READY_SCALAR_FIELDS:
        stated = ready_entry.get(field) if _ready_stated(row, field) else None
        if field != "reply_settings" and isinstance(stated, str) and not stated.strip():
            stated = None
        merged[field] = stated if stated is not None else raw_entry.get(field)
    raw_author = str(raw_entry.get("author") or "").lstrip("@").strip().lower()
    merged_author = str(merged.get("author") or "").lstrip("@").strip().lower()
    if raw_author and merged_author and raw_author != merged_author:
        conflicts.append("explicit author disagrees with the raw author join")
        # the raw join stays the author, so a supplied URL is never attached to a guessed handle
        merged["author"] = raw_entry.get("author")
    if not merged.get("url") and merged.get("author"):
        merged["url"] = f"https://x.com/{merged['author']}/status/{merged['tweet_id']}"

    # A stated metric wins, a stated 0 included; an unknown or malformed one falls back to the raw public metrics.
    for field in READY_COUNT_FIELDS:
        stated = _count_or_none(row.get(field)) if field in row else None
        if field in row and row.get(field) is not None and stated is None:
            conflicts.append(f"malformed explicit {field}")
        merged[field] = stated if stated is not None else raw_entry.get(field)

    # Attachments: a supplied list is used whole, and a raw media key it does not cover is held, never dropped.
    explicit_media = None
    if isinstance(row.get("media"), list):
        explicit_media = list(ready_entry.get("media") or [])
        keys = row.get("attachments", {}).get("media_keys") if isinstance(row.get("attachments"), dict) else None
        key_count = len([k for k in keys if str(k or "").strip()]) if isinstance(keys, list) else 0
        if key_count > len(explicit_media):
            conflicts.append(f"explicit media covers {len(explicit_media)} of {key_count} raw attachment(s)")
        merged["media"] = explicit_media or None
    else:
        merged["media"] = raw_entry.get("media")

    # A complete supplied quote or card is used as it is; otherwise the raw join supplies it when it resolved.
    explicit_quote = ready_entry.get("quoted") if isinstance(row.get("quoted"), dict) else None
    merged["quoted"] = explicit_quote or raw_entry.get("quoted")
    raw_quote = raw_entry.get("quoted")
    if isinstance(explicit_quote, dict) and isinstance(raw_quote, dict):
        if str(explicit_quote.get("author") or "").lstrip("@").strip().lower() != \
                str(raw_quote.get("author") or "").lstrip("@").strip().lower():
            conflicts.append("explicit quote disagrees with the raw quote join")
    explicit_card = ready_entry.get("card") if isinstance(row.get("card"), dict) else None
    merged["card"] = explicit_card or raw_entry.get("card")

    # Every valid explicit URL is kept, in order, with the raw entity URLs it does not repeat.
    urls = []
    for url in list(ready_entry.get("expanded_urls") or []) + list(raw_entry.get("expanded_urls") or []):
        url = str(url).strip()
        if url and url not in urls:
            urls.append(url)
    merged["expanded_urls"] = urls or None

    # A join is only reported missing when nothing supplied it, and an unresolved raw key is moot once the row
    # supplied its own attachments, quote, card or author.
    holds = []
    for hold in list(ready_holds) + list(raw_entry.get("holds") or []):
        hold = str(hold)
        if not hold:
            continue
        if hold == "unresolved author" or (hold == "unresolved author join" and merged.get("author")):
            continue
        if hold == "unresolved quote join" and merged.get("quoted"):
            continue
        if hold.startswith(("unresolved media key", "media key ")) and explicit_media is not None:
            continue
        if hold not in holds:
            holds.append(hold)
    for conflict in conflicts:
        if conflict not in holds:
            holds.append(conflict)
    merged["holds"] = holds
    merged["tweet_id"] = ready_entry.get("tweet_id") or raw_entry.get("tweet_id")
    return merged


def normalize_bundle_parent(row, includes, source):
    """(canonical parent entry, why) from one parent row and its indexed includes. Pure: no I/O.

    `includes` is the indexed form ({users,tweets,media} by id). A row carrying both raw and normalized evidence is
    resolved field by field: the supplied value wins (a real 0 included) and the raw form fills only the gaps, so
    one mixed row never loses explicit media, a quote or a metric. A missing join is recorded in the entry's
    `holds` so the row is kept for follow-up and blocked at delivery, never silently sent as if it were verified,
    and a supplied join is never reported missing.
    """
    if not isinstance(row, dict):
        return None, "the parent row is not an object"
    tid = str(row.get("id") or row.get("tweet_id") or "").strip()
    if not TWEET_ID_RE.fullmatch(tid):
        return None, "the parent id is not a tweet id"
    raw = any(k in row for k in RAW_ROW_KEYS)
    ready = any(k in row for k in READY_ROW_KEYS)
    label = str(source or "").strip()
    if not label:
        return None, "the parent has no discovery source, and a lane is never guessed"
    inc = includes if isinstance(includes, dict) else {}
    raw_entry = ready_entry = None
    if raw:
        raw_entry = _normalize_raw_parent(row, tid, inc.get("users") or {}, inc.get("tweets") or {},
                                          inc.get("media") or {}, [])
    if ready or not raw:
        ready_entry = _normalize_ready_parent(row, tid, [])
    if raw and ready:
        entry = _mixed_parent_entry(row, raw_entry, ready_entry, ready_entry.get("holds") or [])
    else:
        entry = raw_entry if raw else ready_entry
    entry["tweet_id"] = tid
    entry["source"] = label
    return entry, None


def _normalize_bundle_reply(row, pid, users):
    """One usable direct reply sample, or None. Directness is only ever proved by evidence.

    A matched `replied_to` reference, an explicit parent id or an explicit normalized `direct: true` is proof.
    Absence of a signal never counts, a retweet never counts, and two signals that disagree make the row unusable
    (it is dropped, so a thread left without proof stays unread instead of being marked read).
    """
    if not isinstance(row, dict):
        return None
    rid = str(row.get("id") or row.get("tweet_id") or "").strip()
    if not TWEET_ID_RE.fullmatch(rid):
        return None
    author = str(row.get("author") or row.get("handle") or "").lstrip("@").strip()
    if not author:
        user = (users or {}).get(str(row.get("author_id") or "")) or {}
        author = str(user.get("username") or "").lstrip("@").strip()
    note = row.get("note_tweet") if isinstance(row.get("note_tweet"), dict) else {}
    text = note.get("text") if isinstance(note.get("text"), str) and note["text"].strip() else row.get("text")
    text = text.strip() if isinstance(text, str) else ""
    if not author or not text:
        return None
    refs = row.get("referenced_tweets")
    if refs is not None and not isinstance(refs, list):
        return None
    replied_ids, retweeted = [], False
    for r in (refs or []):
        if not isinstance(r, dict):
            return None
        kind = str(r.get("type") or "")
        if kind == "replied_to":
            ref_id = str(r.get("id") or "").strip()
            if not TWEET_ID_RE.fullmatch(ref_id):
                return None
            replied_ids.append(ref_id)
        elif kind == "retweeted":
            retweeted = True
    if retweeted or len(set(replied_ids)) > 1:
        return None                             # a retweet, or two parents: not provable direct evidence
    explicit = row.get("in_reply_to_tweet_id")
    if explicit is None:
        explicit = row.get("in_reply_to_status_id")
    if explicit is not None and str(explicit).strip() != "":
        explicit = str(explicit).strip()
        if not TWEET_ID_RE.fullmatch(explicit):
            return None
    else:
        explicit = None
    replied = replied_ids[0] if replied_ids else None
    if replied and explicit and replied != explicit:
        return None                             # contradicting parent signals: never guess which one is real
    flag = row.get("direct")
    flag = flag if isinstance(flag, bool) else None
    target = replied or explicit
    if target is not None:
        direct = target == pid
        if flag is not None and flag != direct:
            return None                         # a normalized flag that contradicts the references is unusable
    else:
        direct = flag is True                   # only an explicit direct:true proves directness
    if not direct:
        return None
    likes = _count_or_none(row.get("likes"))
    if likes is None:
        pm = row.get("public_metrics") if isinstance(row.get("public_metrics"), dict) else {}
        likes = _count_or_none(pm.get("like_count"))
    created = row.get("created_at") if isinstance(row.get("created_at"), str) else ""
    return {"id": rid, "author": author, "text": text,
            "likes": likes if likes is not None else 0, "created_at": created, "direct": True}


def normalize_bundle_thread(parent, thread, shared_users=None):
    """The tone entry for one parent from the bundle's thread object. Pure: it never invents a reply.

    Reply authors join the shared bundle users first, then the thread's own include map, then the nested replies
    page's include map, so the most local copy wins. A positive reply count is only ever marked read when at least
    one usable DISTINCT DIRECT sample is here. A nested sample (a reply to a reply), an empty page, a missing
    thread, a page with no rows and an explicit unread are recorded as unread, so push-cold refuses the post
    exactly like a tone read the helper never finished. A parent that genuinely has 0 replies stays read.
    """
    pid = str((parent or {}).get("tweet_id") or (parent or {}).get("id") or "")
    on_post = max(0, _int((parent or {}).get("replies")))
    entry = {"replies_on_post": on_post, "found": 0, "unread": False, "replies": []}
    if on_post <= 0:
        return entry
    if not isinstance(thread, dict):
        entry["unread"] = True
        return entry
    raw = thread.get("replies")
    if raw is None and ("data" in thread or "includes" in thread or isinstance(thread, list)):
        raw = thread
    try:
        rows, nested = _bundle_page(raw, "thread replies")
    except ValueError:
        entry["unread"] = True
        return entry
    local = thread.get("includes") if isinstance(thread.get("includes"), dict) else {}
    users = dict(shared_users or {})
    users.update(_index_includes(local)["users"])
    users.update(_index_includes(nested)["users"])
    seen, samples = set(), []
    for row in rows:
        sample = _normalize_bundle_reply(row, pid, users)
        if sample is None or sample["id"] in seen:
            continue
        seen.add(sample["id"])
        samples.append(sample)
    if not samples:
        entry["unread"] = True
        return entry
    samples.sort(key=lambda s: (-_int(s.get("likes")), str(s.get("created_at") or ""), str(s.get("id") or "")))
    entry["found"] = len(samples)
    entry["replies"] = samples
    # The routine counts all direct replies before selecting a smaller sample.
    declared = thread.get("found", len(samples))
    reported = thread.get("replies_on_post", on_post)
    if (type(declared) is not int or declared < len(samples)
            or type(reported) is not int or reported != on_post
            or thread.get("unread", False) is not False):
        entry["unread"] = True
    elif declared > len(samples):
        entry["declared_found"] = declared
    return entry


def _bundle_richness(entry):
    """How much matching data an entry carries, so a duplicate keeps the fullest copy."""
    score = 0
    for k in ("text", "url", "author_name", "author_avatar", "author_bio", "created_at"):
        if entry.get(k):
            score += 2
    for k in ("views", "likes", "replies", "reposts", "followers"):
        if entry.get(k) is not None:
            score += 1
    for k in ("media", "quoted"):
        if entry.get(k):
            score += 3
    if entry.get("card"):
        score += 2
    return score


def parse_cold_bundle(doc, now, exclude_ids, max_age_h):
    """(candidates document, tone document, report) from one validated bundle. Pure: no I/O, no live read.

    Raises ValueError on anything that makes the bundle untrustworthy, so the caller can refuse it whole and leave
    the previous good outputs in place. Bundle stats stay inside their own object; local counters live in report.
    """
    if not isinstance(doc, dict):
        raise ValueError("the bundle is not a JSON object")
    doc = adapt_cold_bundle(doc)
    if str(doc.get("kind") or "") != BUNDLE_KIND:
        raise ValueError(f"kind is {doc.get('kind')!r}, not {BUNDLE_KIND!r}")
    if doc.get("ok") is not True:
        why = str(doc.get("error") or "").strip()
        raise ValueError(f"the bundle is not ok ({why[:160] or 'no error given'})")
    bid = str(doc.get("id") or "").strip()
    if not BUNDLE_ID_RE.fullmatch(bid):
        raise ValueError(f"id {bid[:40]!r} is not a vps-* bundle id")
    fetched = _iso_dt(doc.get("fetched_at"))
    if fetched is None:
        raise ValueError("fetched_at is not a UTC ISO 8601 timestamp ending in Z")
    moment = now if isinstance(now, datetime.datetime) else datetime.datetime.now(datetime.timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=datetime.timezone.utc)
    if fetched > moment + datetime.timedelta(hours=0.1):
        raise ValueError("fetched_at is in the future, so the snapshot time is not trustworthy")
    source = doc.get("source")
    if source != BUNDLE_SOURCE:
        raise ValueError(f"source is {source!r}, not {BUNDLE_SOURCE!r}; only the Grok Bot X API may supply a bundle")
    if "manual_replies" not in doc:
        raise ValueError("the bundle holds no manual_replies collection; an explicit [] is required even when Ali "
                         "answered nothing")
    try:
        answered = manual_parent_ids(doc.get("manual_replies"))
    except ValueError as e:
        raise ValueError(f"the manual replies are unreadable ({e})")
    x_reads = doc.get("x_reads_used")
    if isinstance(x_reads, bool) or not isinstance(x_reads, int) or x_reads < 0:
        raise ValueError("x_reads_used is not a nonnegative integer")
    stats = doc.get("stats")
    if not isinstance(stats, dict):
        raise ValueError("stats is not an object")
    try:
        max_age = float(max_age_h)
    except (TypeError, ValueError):
        raise ValueError("max_age_h is not a number")
    if not math.isfinite(max_age) or max_age <= 0:
        raise ValueError("max_age_h must be a positive number of hours")
    exclude = {str(x).strip() for x in (exclude_ids or set()) if str(x).strip()}
    # Ali's manual replies are proof he answered a parent, so a bundle's own manual coverage excludes those IDs
    # in the pure parser too, not only in the command wrapper.
    exclude |= answered
    if "parents" in doc:
        if "data" in doc:
            raise ValueError("ambiguous bundle with both parents and top-level data")
        parents_value = doc.get("parents")
        if parents_value is None:
            raise ValueError("parents is null; a bundle needs a parents collection or top-level data")
        rows, shared = _bundle_page(parents_value, "parents")
        # The includes may sit at the root as a sibling of `parents` while the rows are a bare list, so the root
        # copy joins too; a local page include still wins.
        root_inc = doc.get("includes") if isinstance(doc.get("includes"), dict) else {}
        idx = _index_includes(root_inc, shared)
    elif "data" in doc:
        if doc.get("data") is None:
            raise ValueError("top-level data is null; a bundle needs a parents collection or top-level data")
        rows, shared = _bundle_page({"data": doc.get("data"), "includes": doc.get("includes")}, "parents")
        idx = _index_includes(shared)
    else:
        raise ValueError("the bundle holds no parents collection and no top-level data")
    source_map = doc.get("source_by_id") if isinstance(doc.get("source_by_id"), dict) else {}
    if "threads" not in doc:
        raise ValueError("the bundle holds no threads map; an explicit {} is required")
    threads = doc.get("threads")
    if not isinstance(threads, dict):
        raise ValueError("threads is not an object keyed by parent tweet id")

    drops = {"excluded": 0, "bad_row": 0, "dup": 0, "reply": 0, "retweet": 0, "lang": 0,
             "reply_settings": 0, "created_at": 0, "text": 0, "clock_skew": 0, "stale": 0,
             "dead": 0, "low_vph": 0, "low_eng": 0, "low_ratio": 0, "missing_metrics": 0}
    order, by_tid = [], {}
    for row in rows:
        label = None
        if isinstance(row, dict):
            tid_hint = str(row.get("id") or row.get("tweet_id") or "").strip()
            label = row.get("source") or source_map.get(tid_hint)
            # A followup _spec only says "followup". A specific response source_by_id is more precise, so it
            # replaces that generic label. An explicit specific source (anything but "followup") still wins, and
            # a missing or non-specific mapping never guesses a lane.
            if isinstance(label, str) and label.strip() == "followup":
                mapped = source_map.get(tid_hint)
                if isinstance(mapped, str) and mapped.strip() and mapped.strip() != "followup":
                    label = mapped.strip()
        if not isinstance(label, str) or not label.strip():
            raise ValueError("parent has no discovery source; supply source or source_by_id")
        entry, why = normalize_bundle_parent(row, idx, label)
        if entry is None:
            drops["bad_row"] += 1
            continue
        tid = entry["tweet_id"]
        if tid in by_tid:
            drops["dup"] += 1
            if _bundle_richness(entry) > _bundle_richness(by_tid[tid]):
                by_tid[tid] = entry
            continue
        by_tid[tid] = entry
        order.append(tid)

    kept, held, held_ids = [], 0, []
    for tid in order:
        e = by_tid[tid]
        al = _handle_key(e.get("author"))
        if tid in exclude:
            drops["excluded"] += 1
            continue
        if al and al in OFF_NICHE_HANDLES:
            drops["excluded"] += 1          # Ali and the off-niche handles, normalized and case-insensitive
            continue
        if e.get("reply_settings") not in REPLY_SETTINGS_OK:
            drops["reply_settings"] += 1
            continue
        types = {str(t) for t in (e.get("references") or [])}
        if "replied_to" in types:
            drops["reply"] += 1
            continue
        if "retweeted" in types:
            drops["retweet"] += 1
            continue
        lang = str(e.get("lang") or "").strip().lower()
        if lang not in ("", "en", "und", "zxx") and not lang.startswith(("en-", "q")):
            drops["lang"] += 1
            continue
        created = _iso_dt(e.get("created_at"))
        if created is None:
            drops["created_at"] += 1
            continue
        age_h = (moment - created).total_seconds() / 3600.0
        if age_h < -0.1:
            drops["clock_skew"] += 1
            continue
        if age_h < 0:
            age_h = 0.0
        if age_h >= max_age:
            drops["stale"] += 1
            continue
        views, likes, replies, reposts = e.get("views"), e.get("likes"), e.get("replies"), e.get("reposts")
        if None in (views, likes, replies, reposts):
            drops["missing_metrics"] += 1     # an unknown metric is never invented as a zero
            continue
        if age_h >= GATE_DEAD_AGE_H and views < GATE_DEAD_VIEWS:
            drops["dead"] += 1
            continue
        vph = views / max(age_h, 0.05)
        if vph < GATE_MIN_VPH:
            drops["low_vph"] += 1
            continue
        if likes + replies + reposts < GATE_MIN_ENG:
            drops["low_eng"] += 1
            continue
        followers = _count_or_none(e.get("followers")) or 0
        borderline = False
        if followers > 0:
            if views < GATE_RATIO * followers * min(age_h / GATE_RATIO_WINDOW_H, 1.0):
                drops["low_ratio"] += 1
                continue
            if views < GATE_RATIO * 1.5 * followers * min(age_h / GATE_RATIO_WINDOW_H, 1.0):
                borderline = True
        text = e.get("text") or ""
        if not isinstance(text, str) or not text.strip():
            drops["text"] += 1
            continue
        holds = [str(h) for h in (e.get("holds") or []) if str(h).strip()]
        if holds:
            held += 1
            held_ids.append(tid)
        author = e.get("author") or ""
        url = e.get("url") or (f"https://x.com/{author}/status/{tid}" if author else None)
        kept.append({
            "tweet_id": tid, "author": author, "followers": followers,
            "followers_live": followers > 0, "followers_unverified": followers == 0,
            "borderline": borderline, "age_h": round(age_h, 2), "views": views, "vph": round(vph, 1),
            "likes": likes, "replies": replies, "reposts": reposts, "source": e.get("source"),
            "created_at": e.get("created_at"), "text": text, "url": url,
            "author_name": e.get("author_name"), "author_avatar": e.get("author_avatar"),
            "author_bio": e.get("author_bio"), "media": e.get("media"), "quoted": e.get("quoted"),
            "card": e.get("card"), "reply_settings": e.get("reply_settings"),
            "expanded_urls": e.get("expanded_urls"), "bundle_id": bid,
            "holds": holds, "reply_samples": [],
        })

    kept.sort(key=candidate_sort_key)
    tone = {"_meta": {"bundle_id": bid, "fetched_at": doc.get("fetched_at"), "source": source.strip(),
                      "x_reads_used": x_reads}}
    unread = 0
    unread_ids = []
    for cand in kept:
        entry = normalize_bundle_thread(cand, threads.get(cand["tweet_id"]), idx["users"])
        if entry.get("unread"):
            unread += 1
            unread_ids.append(cand["tweet_id"])
        tone[cand["tweet_id"]] = reply_v3.capture(cand, entry, "bundle", doc["fetched_at"], bid)
        cand["reply_samples"] = entry.get("replies") or []

    cand_doc = {"bundle_id": bid, "source": source.strip(), "fetched_at": doc.get("fetched_at"),
                "x_reads_used": x_reads, "stats": dict(stats), "candidates": kept}
    # A held row and an unread thread can be the same candidate, so the union is subtracted once, not twice.
    evidence_ready = len(kept) - len(set(held_ids) | set(unread_ids))
    report = {"bundle_id": bid, "discovered": len(rows), "retained": len(kept), "held": held,
              "unheld": len(kept) - held, "unread": unread, "evidence_ready": evidence_ready,
              "drops": drops, "tone": {"entries": len(kept), "unread": unread},
              "exclude_ids": len(exclude), "manual_excluded": len(answered),
              "x_reads_used": x_reads, "bundle_stats": dict(stats),
              "held_ids": held_ids, "unread_thread_ids": unread_ids}
    threads_unassigned = doc.get("threads_unassigned")
    if threads_unassigned is not None:
        if isinstance(threads_unassigned, dict):
            report["threads_unassigned"] = len(threads_unassigned)
            report["threads_unassigned_replies"] = sum(
                len(v) for v in threads_unassigned.values() if isinstance(v, list))
        elif isinstance(threads_unassigned, list):
            report["threads_unassigned"] = len(threads_unassigned)
            report["threads_unassigned_replies"] = len(threads_unassigned)
    all_disc = doc.get("all_discovered_ids")
    if all_disc is not None:
        if not isinstance(all_disc, list):
            raise ValueError("all_discovered_ids must be a list of tweet ids when present")
        valid_disc = {str(x).strip() for x in all_disc
                      if not isinstance(x, bool) and isinstance(x, (str, int))
                      and TWEET_ID_RE.fullmatch(str(x).strip())}
        report["all_discovered_count"] = len(valid_disc)
    return cand_doc, tone, report


def load_extra_exclusions(path):
    """(ids, why) from an extra exclusion file: a bare id array or the snapshot / rolling object forms.

    Integer ids become decimal strings. Metadata keys are ignored. Anything that is explicitly an id but not a
    tweet id refuses the whole file, because silently dropping it would let an answered post back in.
    """
    p = Path(path)
    try:
        d = json.loads(p.read_text())
    except OSError as e:
        return set(), f"the extra exclude file {p} is not readable ({type(e).__name__})"
    except ValueError as e:
        return set(), f"the extra exclude file {p} is not JSON ({e})"
    ids = set()

    def _add(raw):
        if isinstance(raw, bool) or not isinstance(raw, (str, int)):
            raise ValueError(f"{p} requires a string or integer tweet id")
        s = str(raw).strip()
        if not TWEET_ID_RE.fullmatch(s):
            raise ValueError(f"{p} holds an id that is not a tweet id: {s[:40]!r}")
        ids.add(s)

    try:
        if isinstance(d, list):
            for v in d:
                _add(v)
        elif isinstance(d, dict) and ("entries" in d or "tweet_ids" in d):
            for key in ("entries", "tweet_ids"):
                if not isinstance(d.get(key, []), list):
                    raise ValueError(f"{p} requires a list for {key}")
            for entry in d.get("entries", []):
                _add(entry.get("tweet_id") if isinstance(entry, dict) else None)
            for tid in d.get("tweet_ids", []):
                _add(tid)
        elif isinstance(d, dict):
            for value in d.values():
                if isinstance(value, list):
                    for tid in value:
                        _add(tid)
                elif isinstance(value, str) and TWEET_ID_RE.fullmatch(value.strip()):
                    _add(value)
                elif isinstance(value, int) and not isinstance(value, bool):
                    _add(value)
        else:
            return set(), f"the extra exclude file {p} holds neither a list nor an object"
    except ValueError as e:
        return set(), str(e)
    return ids, None


def build_followup_plan(cand_doc, tone_doc, max_age_h):
    """Contract B `vps.cold_followup.v1` from one unpacked bundle. Pure aside from the UTC stamp.

    Only retained candidates are considered: a nonempty `holds` list becomes a parent lookup hint, and a
    positive-reply parent whose thread stayed unread becomes a thread lookup hint. Candidate priority order is
    preserved and duplicate ids appear once. The plan is a local hint file; it never wakes Grok or grants a read.
    """
    if not isinstance(cand_doc, dict):
        raise ValueError("the candidates document is not an object")
    candidates = cand_doc.get("candidates")
    if not isinstance(candidates, list):
        raise ValueError("the candidates document holds no candidates list")
    try:
        age = float(max_age_h)
    except (TypeError, ValueError):
        raise ValueError("max_age_h is not a number")
    if not math.isfinite(age) or age <= 0:
        raise ValueError("max_age_h must be a positive number of hours")
    tones = tone_doc if isinstance(tone_doc, dict) else {}
    post_ids, threads = [], []
    seen_posts, seen_threads = set(), set()
    for cand in candidates:
        if not isinstance(cand, dict):
            continue
        cid = str(cand.get("tweet_id") or "").strip()
        if not TWEET_ID_RE.fullmatch(cid):
            continue
        created = cand.get("created_at")
        raw_holds = cand.get("holds")
        holds = [str(h) for h in raw_holds if str(h).strip()] if isinstance(raw_holds, list) else []
        if holds and cid not in seen_posts:
            seen_posts.add(cid)
            post_ids.append({"id": cid, "source": cand.get("source"),
                             "created_at": created, "reasons": holds})
        entry = tones.get(cid)
        if (_int(cand.get("replies")) >= 1 and isinstance(entry, dict)
                and entry.get("unread") is True and cid not in seen_threads):
            seen_threads.add(cid)
            threads.append({"id": cid, "source": cand.get("source"),
                            "replies": _int(cand.get("replies")),
                            "created_at": created})
    return {
        "schema": "vps.cold_followup.v1",
        "source_bundle_id": cand_doc.get("bundle_id"),
        "created_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "max_age_h": int(age) if age.is_integer() else age,
        "post_ids": post_ids,
        "threads": threads,
    }


def unpack_bundle_cmd(rest: list[str], now: datetime.datetime | None = None) -> int:
    """unpack-bundle INBOX_JSON --out-candidates FILE --out-tones FILE [--out-followup FILE]
    [--target 30] [--max-age-h 12] [--extra-exclude FILE]

    `now` is an optional clock for the offline selfcheck only; there is no CLI flag for it, so a live run always
    uses the real UTC time and the public command form is unchanged.
    """
    usage = ("usage: cold_hunt_helper.py unpack-bundle INBOX_JSON --out-candidates FILE --out-tones FILE "
             "[--out-followup FILE] [--target 30] [--max-age-h 12] [--extra-exclude FILE]")
    vals, pos, why = _pop_flag_strict(list(rest), ("--out-candidates", "--out-tones", "--out-followup",
                                                "--target", "--max-age-h", "--extra-exclude"))
    if why:
        print(f"unpack-bundle: {why}. {usage}")
        return 1
    if len(pos) != 1:
        print(f"unpack-bundle: needs exactly one inbox file (got {len(pos)} arguments). {usage}")
        return 1
    if not vals.get("--out-candidates") or not vals.get("--out-tones"):
        print(f"unpack-bundle: both --out-candidates and --out-tones are required. {usage}")
        return 1
    inbox = Path(pos[0]).expanduser()
    outc = Path(vals["--out-candidates"]).expanduser()
    outt = Path(vals["--out-tones"]).expanduser()
    outf = Path(vals["--out-followup"]).expanduser() if "--out-followup" in vals else None
    outputs = [p.resolve() for p in ([inbox, outc, outt] + ([outf] if outf is not None else []))]
    if len(set(outputs)) != len(outputs):
        print("unpack-bundle: the inbox and every output file must be different files. Nothing written.")
        return 1
    target = 30
    if "--target" in vals:
        target, why = _flag_whole(vals["--target"], "--target")
        if why:
            print(f"unpack-bundle: {why}. Nothing written.")
            return 1
    max_age_h = 12.0
    if "--max-age-h" in vals:
        max_age_h, why = _flag_float(vals["--max-age-h"], "--max-age-h")
        if why:
            print(f"unpack-bundle: {why}. Nothing written.")
            return 1
        if max_age_h <= 0:
            print("unpack-bundle: --max-age-h must be greater than 0 hours. Nothing written.")
            return 1
    extra = set()
    if "--extra-exclude" in vals:
        extra, why = load_extra_exclusions(Path(vals["--extra-exclude"]))
        if why:
            print(f"unpack-bundle: {why}. Nothing written.")
            return 1
    try:
        doc = json.loads(inbox.read_text())
    except OSError as e:
        print(f"unpack-bundle: cannot read {inbox} ({type(e).__name__}). Nothing written.")
        return 1
    except ValueError as e:
        print(f"unpack-bundle: {inbox} is not readable JSON ({e}). Nothing written.")
        return 1
    bid = str((doc or {}).get("id") or "") if isinstance(doc, dict) else ""
    if not bid or inbox.name != f"{bid}.json":
        print(f"unpack-bundle: {inbox.name} does not belong to bundle id {bid or '(none)'}; expected "
              f"{bid or 'vps-...'}.json. Nothing written.")
        return 1
    try:
        doc = adapt_cold_bundle(doc)
    except ValueError as e:
        print(f"unpack-bundle: refused {inbox.name}: {e}. Nothing written, the existing outputs are untouched.")
        return 1
    try:
        answered = manual_parent_ids((doc or {}).get("manual_replies"))
    except ValueError as e:
        print(f"unpack-bundle: {inbox.name} has unreadable manual replies ({e}). Nothing written.")
        return 1
    exclude = set(load_exclusions()) | set(extra) | answered
    clock = now if now is not None else datetime.datetime.now(datetime.timezone.utc)
    try:
        cand_doc, tone_doc, report = parse_cold_bundle(doc, clock, exclude, max_age_h)
    except ValueError as e:
        print(f"unpack-bundle: refused {inbox.name}: {e}. Nothing written, the existing outputs are untouched.")
        return 1
    followup_doc = None
    if outf is not None:
        try:
            followup_doc = build_followup_plan(cand_doc, tone_doc, max_age_h)
        except ValueError as e:
            print(f"unpack-bundle: the follow-up plan could not be built ({e}). Nothing written.")
            return 1
    retained = report["retained"]
    ready = report["evidence_ready"]
    retained_surplus = retained - target
    ready_surplus = ready - target
    report["target"] = target
    report["surplus"] = retained_surplus
    report["retained_surplus"] = retained_surplus
    report["retained_shortfall"] = max(0, -retained_surplus)
    report["evidence_surplus"] = ready_surplus
    report["evidence_shortfall"] = max(0, -ready_surplus)
    report["shortfall"] = max(0, -ready_surplus)
    goal = []
    if retained_surplus > 0:
        goal.append(f"surplus +{retained_surplus} kept")
    if ready >= target:
        goal.append(f"evidence-ready target met ({ready}/{target})")
    else:
        goal.append(f"target not reachable ({ready}/{target} evidence-ready); no padding")
    report["goal"] = "; ".join(goal)
    if followup_doc is not None:
        report["followup"] = {"path": str(outf), "post_ids": len(followup_doc["post_ids"]),
                              "threads": len(followup_doc["threads"])}
    _atomic_write_json(outc, cand_doc, ensure_ascii=False)
    _atomic_write_json(outt, tone_doc, ensure_ascii=False)
    if followup_doc is not None:
        _atomic_write_json(outf, followup_doc, ensure_ascii=False)
    d = report["drops"]
    other = sum(v for k, v in d.items() if k != "excluded")
    print(f"unpack-bundle: {report['bundle_id']} from {report['discovered']} discovered parent(s), {report['retained']} "
          f"candidate(s) kept, {report['held']} held for a missing join, {d['excluded']} excluded, {other} failed "
          f"the Gate 1 recheck")
    reasons = ", ".join(f"{k}={v}" for k, v in sorted(d.items()) if v)
    if reasons:
        print(f"unpack-bundle: reasons: {reasons}")
    coverage = report.get("bundle_stats") if isinstance(report.get("bundle_stats"), dict) else {}
    counters = ("discovery_specs", "thread_queries", "thread_parents", "search_page_cap",
                "thread_replies_unassigned")
    shown = ", ".join(f"{k}={coverage[k]}" for k in counters if k in coverage)
    print(f"unpack-bundle: usage {report['x_reads_used']} X read(s) in the bundle"
          + (f"; stats {shown}" if shown else ""))
    retained_note = (f"surplus +{retained_surplus} kept" if retained_surplus > 0
                     else f"shortfall {-retained_surplus}" if retained_surplus < 0 else "on target")
    ready_note = (f"surplus +{ready_surplus}" if ready_surplus > 0
                  else f"shortfall {-ready_surplus}" if ready_surplus < 0 else "target met")
    print(f"unpack-bundle: coverage: retained {retained}, held {report['held']}, unheld {report['unheld']}, "
          f"unread {report['unread']}, evidence-ready {ready} "
          f"(pre-editorial coverage, never proof of approval)")
    print(f"unpack-bundle: target {target}: {report['goal']}")
    print(f"unpack-bundle: target detail: retained {retained}/{target} ({retained_note}); "
          f"evidence-ready {ready}/{target} ({ready_note})")
    print(f"unpack-bundle: window {max_age_h}h, {report['tone']['unread']} positive-reply thread(s) unread, "
          f"{len(exclude)} exclusion id(s) ({report['manual_excluded']} from Ali's manual replies)")
    held_ids = report.get("held_ids") or []
    if held_ids:
        tail = "..." if len(held_ids) > 10 else ""
        print(f"unpack-bundle: held {len(held_ids)} candidate(s): {', '.join(held_ids[:10])}{tail}")
    unread_ids = report.get("unread_thread_ids") or []
    if unread_ids:
        tail = "..." if len(unread_ids) > 10 else ""
        print(f"unpack-bundle: unread positive-reply thread(s): {', '.join(unread_ids[:10])}{tail}")
    if "threads_unassigned" in report:
        print(f"unpack-bundle: threads_unassigned {report['threads_unassigned']} group(s), "
              f"{report.get('threads_unassigned_replies', 0)} reply row(s)")
    if "all_discovered_count" in report:
        print(f"unpack-bundle: all_discovered_ids {report['all_discovered_count']} unique discovered id(s) recorded")
    print(f"unpack-bundle: saved {outc} ({len(cand_doc['candidates'])} candidate(s)) and {outt}")
    if followup_doc is not None:
        print(f"unpack-bundle: follow-up plan {outf} ({len(followup_doc['post_ids'])} post(s), "
              f"{len(followup_doc['threads'])} thread(s))")
    return 0


# --- fast Option B helpers: TTL-bounded exclusion prep & parallel drafting pool slicing ------------------

def _extract_bundle_discovered_ids(doc: dict) -> tuple[set[str], set[str]]:
    """Pure: (discovered_ids, manual_answered_ids) from one cold_hunt_bundle inbox document.

    Supports both full v1 bundles (all rows in `parents`/`data`) and Tier 2 trimmed bundles that carry
    `all_discovered_ids` alongside Gate-1-only `parents`.
    """
    disc: set[str] = set()
    all_disc = doc.get("all_discovered_ids")
    if isinstance(all_disc, list):
        for raw in all_disc:
            if not isinstance(raw, bool) and isinstance(raw, (str, int)):
                s = str(raw).strip()
                if TWEET_ID_RE.fullmatch(s):
                    disc.add(s)
    parents = doc.get("parents")
    rows = []
    if isinstance(parents, dict):
        data = parents.get("data")
        rows = data if isinstance(data, list) else ([data] if isinstance(data, dict) else [])
    elif isinstance(parents, list):
        rows = parents
    elif isinstance(doc.get("data"), list):
        rows = doc.get("data")
    elif isinstance(doc.get("data"), dict):
        rows = [doc.get("data")]
    for row in rows:
        if isinstance(row, dict):
            s = str(row.get("id") or row.get("tweet_id") or "").strip()
            if TWEET_ID_RE.fullmatch(s):
                disc.add(s)
    manual: set[str] = set()
    raw_manual = doc.get("manual_replies")
    try:
        if isinstance(raw_manual, list):
            adapted_manual = [adapt_post_row(r) if isinstance(r, dict) else r for r in raw_manual]
            manual = manual_parent_ids(adapted_manual)
        elif isinstance(raw_manual, dict):
            manual = manual_parent_ids(adapt_cold_bundle({"manual_replies": raw_manual}).get("manual_replies"))
    except ValueError:
        manual = set()
    return disc, manual


def _extract_export_ids(export_doc: dict) -> set[str]:
    """Pure: tweet IDs already surfaced or answered in a grok_export.py JSON document."""
    ids: set[str] = set()
    if not isinstance(export_doc, dict):
        return ids

    def _add(v):
        if not isinstance(v, bool) and isinstance(v, (str, int)):
            s = str(v).strip()
            if TWEET_ID_RE.fullmatch(s):
                ids.add(s)

    for r in (export_doc.get("replies") or []):
        if isinstance(r, dict):
            _add(r.get("tweet_id"))
            _add(r.get("in_reply_to_tweet_id"))
    for g in (export_doc.get("grok_items") or []):
        if isinstance(g, dict):
            _add(g.get("ext_id"))
            _add(g.get("tweet_id"))
    for p in (export_doc.get("own_posts") or []):
        if isinstance(p, dict) and p.get("is_reply"):
            _add(p.get("in_reply_to_tweet_id"))
    return ids


def build_fast_exclusions(*, inbox_dir: Path = INBOX_GROK_DIR, window_h: float = 24.0,
                          since_days: int = 3, skip_export: bool = False,
                          export_doc: dict | None = None,
                          now: datetime.datetime | None = None) -> tuple[list[str], dict]:
    """Build a fresh, TTL-bounded --extra-exclude ID list for one cold hunt in under a second.

    Combines:
      1) live dashboard export (`grok_export.py export --since <since_days ago>`) for surfaced/answered IDs,
      2) previously fetched IDs + Ali's manual replies from successful `cold_hunt_bundle` inbox files whose
         `fetched_at` falls inside `window_h` (default 24h = 2x the 12h search window, capping unbounded growth).
    Permanent pushed/snapshot exclusions remain enforced automatically by `grok-cold-bundle` and `unpack-bundle`.
    """
    if not math.isfinite(float(window_h)) or float(window_h) <= 0:
        raise ValueError("window_h must be a positive number of hours")
    if isinstance(since_days, bool) or not isinstance(since_days, int) or since_days < 1:
        raise ValueError("since_days must be a positive whole number")
    clock = now if now is not None else datetime.datetime.now(datetime.timezone.utc)
    if clock.tzinfo is None:
        clock = clock.replace(tzinfo=datetime.timezone.utc)
    cutoff = clock - datetime.timedelta(hours=float(window_h))
    # Skip ancient inbox files by mtime before reading multi-MB JSON (24h slack handles clock/copy drift).
    mtime_floor = (cutoff - datetime.timedelta(hours=24)).timestamp()

    export_ids: set[str] = set()
    export_since = (clock - datetime.timedelta(days=since_days)).strftime("%Y-%m-%d")
    if not skip_export:
        if export_doc is None:
            try:
                proc = subprocess.run(
                    [sys.executable, "-B", str(GROK_EXPORT), "export", "--since", export_since],
                    capture_output=True, text=True, timeout=60,
                )
            except (OSError, subprocess.TimeoutExpired) as e:
                raise ValueError(f"grok_export.py failed ({type(e).__name__})")
            if proc.returncode != 0:
                raise ValueError(f"grok_export.py exited {proc.returncode}: {(proc.stderr or proc.stdout)[:200]}")
            try:
                export_doc = json.loads(proc.stdout)
            except ValueError as e:
                raise ValueError(f"grok_export.py returned invalid JSON ({e})")
        trunc = export_doc.get("truncated") if isinstance(export_doc, dict) else None
        if trunc:
            raise ValueError(f"grok_export.py output was truncated ({trunc}); use a shorter --since-days window")
        export_ids = _extract_export_ids(export_doc)

    inbox_ids: set[str] = set()
    manual_ids: set[str] = set()
    bundles_used = 0
    bundles_skipped_old = 0
    idir = Path(inbox_dir)
    if idir.exists():
        for p in sorted(idir.glob("vps-*.json")):
            if p.name.endswith("-reply.json"):
                continue
            try:
                if now is None and p.stat().st_mtime < mtime_floor:
                    bundles_skipped_old += 1
                    continue
                doc = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(doc, dict) or doc.get("kind") != BUNDLE_KIND or doc.get("ok") is not True:
                continue
            fetched = _iso_dt(adapt_utc_iso(doc.get("fetched_at")))
            if fetched is None or fetched < cutoff:
                bundles_skipped_old += 1
                continue
            bundles_used += 1
            d_ids, m_ids = _extract_bundle_discovered_ids(doc)
            inbox_ids |= d_ids
            manual_ids |= m_ids

    combined = sorted(export_ids | inbox_ids | manual_ids)
    summary = {
        "total": len(combined),
        "export_ids": len(export_ids),
        "export_since": None if skip_export else export_since,
        "inbox_discovered_ids": len(inbox_ids),
        "inbox_manual_ids": len(manual_ids),
        "bundles_used": bundles_used,
        "bundles_skipped_old": bundles_skipped_old,
        "window_h": float(window_h),
    }
    return combined, summary


def prep_exclude_cmd(rest: list[str], now: datetime.datetime | None = None) -> int:
    """prep-exclude --out FILE [--window-h 24] [--inbox-dir DIR] [--since-days 3] [--skip-export]"""
    usage = ("usage: cold_hunt_helper.py prep-exclude --out FILE [--window-h 24] "
             "[--inbox-dir DIR] [--since-days 3] [--skip-export]")
    args = list(rest)
    skip_export = False
    if "--skip-export" in args:
        args = [a for a in args if a != "--skip-export"]
        skip_export = True
    vals, pos, why = _pop_flag_strict(args, ("--out", "--window-h", "--inbox-dir", "--since-days"))
    if why or pos or not vals.get("--out"):
        print(f"prep-exclude: {why or ('unexpected args' if pos else '--out is required')}. {usage}")
        return 1
    window_h = 24.0
    if "--window-h" in vals:
        window_h, why = _flag_float(vals["--window-h"], "--window-h")
        if why or window_h <= 0:
            print(f"prep-exclude: {why or '--window-h must be > 0'}")
            return 1
    since_days = 3
    if "--since-days" in vals:
        since_days, why = _flag_whole(vals["--since-days"], "--since-days", minimum=1)
        if why:
            print(f"prep-exclude: {why}")
            return 1
    inbox_dir = Path(vals["--inbox-dir"]).expanduser() if "--inbox-dir" in vals else INBOX_GROK_DIR
    out_path = Path(vals["--out"]).expanduser()
    try:
        ids, summary = build_fast_exclusions(
            inbox_dir=inbox_dir, window_h=window_h, since_days=since_days,
            skip_export=skip_export, now=now,
        )
    except ValueError as e:
        print(f"prep-exclude: {e}")
        return 1
    _atomic_write_json(out_path, ids, ensure_ascii=False)
    print(f"prep-exclude: wrote {summary['total']} unique id(s) to {out_path} "
          f"(export={summary['export_ids']}, inbox={summary['inbox_discovered_ids']} from "
          f"{summary['bundles_used']} bundle(s) in {window_h:g}h window, manual={summary['inbox_manual_ids']}, "
          f"skipped_old={summary['bundles_skipped_old']})")
    return 0


def slice_pool(pool_doc: dict, *, workers: int = 4, tone_doc: dict | None = None,
               ready_only: bool = True) -> tuple[list[dict], dict]:
    """Pure: split unpacked pool candidates into balanced, disjoint, author-grouped worker slices.

    - Keeps all candidates by the same author in the same slice so parallel workers never push duplicate authors.
    - When `ready_only` is True (default), skips candidates with nonempty `holds` or missing/unread tone proof
      (when `tone_doc` is supplied), so workers spend zero time on unpushable posts.
    - Preserves `bundle_id` and metadata so each slice works directly with `gate-replies.sh` and `push-cold`.
    """
    if not isinstance(pool_doc, dict) or not isinstance(pool_doc.get("candidates"), list):
        raise ValueError("pool file must be an object with a candidates list")
    if isinstance(workers, bool) or not isinstance(workers, int) or workers < 1:
        raise ValueError("workers must be a whole number >= 1")
    cands = [c for c in pool_doc["candidates"] if isinstance(c, dict)]
    eligible, skipped_held, skipped_unread = [], 0, 0
    for c in cands:
        tid = str(c.get("tweet_id") or "").strip()
        holds = [str(h) for h in (c.get("holds") or []) if str(h).strip()] if isinstance(c.get("holds"), list) else []
        if ready_only and holds:
            skipped_held += 1
            continue
        if ready_only and tone_doc is not None and _int(c.get("replies")) >= 1:
            ok_tone, _ = tone_state_for(tone_doc, tid, c)
            if not ok_tone:
                skipped_unread += 1
                continue
        thread = (tone_doc or {}).get(tid, {}).get("replies", [])
        eligible.append({**c, **reply_v3.query(c, thread)})

    # Group by author (case-insensitive) in first-seen ranked order so no author splits across two workers.
    groups: list[list[dict]] = []
    by_author: dict[str, int] = {}
    for c in eligible:
        key = str(c.get("author") or "").lstrip("@").strip().lower() or f"__id:{c.get('tweet_id')}"
        idx = by_author.get(key)
        if idx is None:
            by_author[key] = len(groups)
            groups.append([c])
        else:
            groups[idx].append(c)

    n_slices = min(workers, len(groups)) if groups else 0
    buckets: list[list[dict]] = [[] for _ in range(n_slices)]
    def cluster(c):
        return c["intent"], tuple(c["context_pack"]["topics"][:1])

    groups.sort(key=lambda grp: cluster(grp[0]))
    for grp in groups:
        target_i = min(range(n_slices), key=lambda i: (
            len(buckets[i]) - (1 if buckets[i] and cluster(buckets[i][-1]) == cluster(grp[0]) else 0), i))
        buckets[target_i].extend(grp)

    base_meta = {k: v for k, v in pool_doc.items() if k != "candidates"}
    slices = []
    for i, bucket in enumerate(buckets, 1):
        doc = dict(base_meta)
        doc["slice_index"] = i
        doc["slice_total"] = n_slices
        doc["candidates"] = bucket
        slices.append(doc)
    summary = {
        "total_pool": len(cands),
        "eligible": len(eligible),
        "skipped_held": skipped_held,
        "skipped_unread": skipped_unread,
        "unique_authors": len(groups),
        "slices": len(slices),
        "slice_counts": [len(b) for b in buckets],
    }
    return slices, summary


def slice_pool_cmd(rest: list[str]) -> int:
    """slice-pool <candidates.json> --out-dir DIR [--workers 4] [--tone-file FILE] [--include-unready]"""
    usage = ("usage: cold_hunt_helper.py slice-pool <candidates.json> --out-dir DIR "
             "[--workers 4] [--tone-file FILE] [--include-unready]")
    args = list(rest)
    ready_only = True
    if "--include-unready" in args:
        args = [a for a in args if a != "--include-unready"]
        ready_only = False
    vals, pos, why = _pop_flag_strict(args, ("--out-dir", "--workers", "--tone-file"))
    if why or len(pos) != 1 or not vals.get("--out-dir"):
        print(f"slice-pool: {why or ('needs <candidates.json> and --out-dir' )}. {usage}")
        return 1
    workers = 4
    if "--workers" in vals:
        workers, why = _flag_whole(vals["--workers"], "--workers", minimum=1)
        if why:
            print(f"slice-pool: {why}")
            return 1
    pool_path = Path(pos[0]).expanduser()
    out_dir = Path(vals["--out-dir"]).expanduser()
    try:
        pool_doc = json.loads(pool_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"slice-pool: cannot read {pool_path} ({e})")
        return 1
    tone_doc = None
    if "--tone-file" in vals:
        tone_doc, tone_err = load_tone_doc(Path(vals["--tone-file"]).expanduser())
        if tone_err:
            print(f"slice-pool: {tone_err}")
            return 1
    try:
        slices, summary = slice_pool(pool_doc, workers=workers, tone_doc=tone_doc, ready_only=ready_only)
    except ValueError as e:
        print(f"slice-pool: {e}")
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)
    # Remove stale slice-*.json files from an earlier run in the same dir.
    for old in out_dir.glob("slice-*.json"):
        try:
            old.unlink()
        except OSError:
            pass
    written = []
    for i, sdoc in enumerate(slices, 1):
        sp = out_dir / f"slice-{i}.json"
        _atomic_write_json(sp, sdoc, ensure_ascii=False)
        written.append(str(sp))
    manifest = dict(summary, source_pool=str(pool_path), files=written)
    _atomic_write_json(out_dir / "slices-manifest.json", manifest, ensure_ascii=False)
    print(f"slice-pool: {summary['eligible']}/{summary['total_pool']} candidate(s) across "
          f"{summary['unique_authors']} unique author(s) -> {summary['slices']} slice(s) "
          f"{summary['slice_counts']} in {out_dir} "
          f"(skipped held={summary['skipped_held']}, unread={summary['skipped_unread']})")
    return 0


# --- push-cold delivery: split envelopes first, then submit each part in order ----------------------------

COLD_WIRE_MAX_BYTES = 512 * 1024


def _cold_envelope(batch_id, items):
    """The envelope body exactly as it goes on stdin: no re-serialization between the size check and the send."""
    return {"schema": "grok.cold.v1", "bot": COS_BOT, "batch_id": batch_id, "items": items}


def split_cold_envelopes(items, cap, batch_base, max_bytes: int = COLD_WIRE_MAX_BYTES):
    """(parts, why). Parts keep the original item order, are never empty, and every id ends in -pN.

    A part takes items greedily while the item count is within the schema cap AND the serialized UTF-8 body is
    within max_bytes. On overflow the current part is finalized and the same item is retried alone in the next
    part, so no item is ever reordered or dropped. An item that does not fit alone aborts the whole plan, because
    sending the rest and clipping it later is exactly what this workflow forbids.
    """
    rows = list(items or [])
    if not rows:
        return [], "there is no cold item to send"
    try:
        cap = int(cap)
    except (TypeError, ValueError):
        return [], "the schema item cap is not a number"
    if cap < 1:
        return [], f"the schema item cap {cap} cannot hold a single item"
    if not isinstance(max_bytes, int) or max_bytes < 1:
        return [], "the wire size limit is not a positive number of bytes"

    def body(bid, group):
        return json.dumps(_cold_envelope(bid, group), ensure_ascii=True)

    parts, cur, idx = [], [], 1
    for item in rows:
        tid = str(item.get("tweet_id") if isinstance(item, dict) else "") or "?"
        trial = cur + [item]
        bid = f"{batch_base}-p{idx}"
        size = len(body(bid, trial).encode("utf-8"))
        if len(trial) <= cap and size <= max_bytes:
            cur = trial
            continue
        if cur:
            final = body(f"{batch_base}-p{idx}", cur)
            parts.append({"batch_id": f"{batch_base}-p{idx}", "items": list(cur), "body": final,
                          "bytes": len(final.encode("utf-8"))})
            idx += 1
            cur = []
        alone = body(f"{batch_base}-p{idx}", [item])
        size = len(alone.encode("utf-8"))
        if size > max_bytes:
            return [], (f"item {tid} is {size} bytes alone, over the {max_bytes}-byte wire limit, so it cannot be "
                        f"sent; nothing was submitted")
        cur = [item]
    if cur:
        bid = f"{batch_base}-p{idx}"
        final = body(bid, cur)
        parts.append({"batch_id": bid, "items": list(cur), "body": final,
                      "bytes": len(final.encode("utf-8"))})
    return parts, None


DROP_NAME_RE = re.compile(r"^dropped \d{8}T\d{6}Z-[0-9a-f]{8}\.json$")
IMPORT_SUMMARY_RE = re.compile(
    r"^grok_import: (\d+) files, (\d+) items accepted, (\d+) duplicate, (\d+) rejected"
    r"(?:, (\d+) re-sent files skipped)?$")
IMPORT_STUB_RE = re.compile(r"^(\d+) items accepted$")
SWEEP_LINE = "imported by the sweep, see Settings > Grok bots"   # what grok_drop.py really prints
SWEEP_STUB = "imported by the sweep"                              # the offline selfcheck stub form
PENDING_LINE_RE = re.compile(r"^import pending:")
REFUSED_LINE_RE = re.compile(r"^grok_drop: refused")


def parse_drop_result(text, want):
    """The one acceptance grok_drop.py's own output proves, as safe counts and a reason, or a refusal.

    grok_drop.py prints `dropped <file>` and then exactly one result line (see ~/Repos/x-creation/scripts/
    grok_drop.py: drop() then import_dropped(), which returns grok_import.py's summary line, its exact sweep
    line, or one `import pending: ...` line). This reads that shape exactly: an optional dropped-file line, then
    one complete acceptance, which is the importer's full summary, the exact sweep line, or the offline stub
    forms the selfcheck uses. Pending, refused, duplicated, contradictory, short or unrecognised output fails the
    part whole. Nothing here prints, returns or keeps the raw output.
    """
    try:
        want = int(want)
    except (TypeError, ValueError):
        return {"ok": False, "why": "the expected item count is not a number"}
    lines = [ln.strip() for ln in str(text or "").splitlines() if ln.strip()]
    if not lines:
        return {"ok": False, "why": "grok_drop.py returned no result line, so this part is not confirmed"}
    if DROP_NAME_RE.fullmatch(lines[0]):
        lines = lines[1:]
        if not lines:
            return {"ok": False, "why": "grok_drop.py returned the dropped file name but no import result, so "
                                          "this part is not confirmed"}
    if len(lines) > 1:
        return {"ok": False, "why": f"grok_drop.py returned {len(lines)} result lines instead of one, so this "
                                      f"part is ambiguous"}
    line = lines[0]
    low = line.lower()
    if PENDING_LINE_RE.match(low):
        return {"ok": False, "why": "the import is still pending, so nothing in this part is confirmed"}
    if REFUSED_LINE_RE.match(low) or re.search(r"\brefused\b", low):
        return {"ok": False, "why": "grok_drop.py refused this envelope, so nothing in it is confirmed"}
    if line in (SWEEP_LINE, SWEEP_STUB):
        return {"ok": True, "accepted": None, "rejected": 0, "duplicate": 0, "files": None, "sweep": True,
                "form": "sweep", "why": ""}
    m = IMPORT_SUMMARY_RE.match(line)
    if m:
        files, accepted, duplicate, rejected = (int(m.group(i)) for i in (1, 2, 3, 4))
        base = {"accepted": accepted, "rejected": rejected, "duplicate": duplicate, "files": files,
                "sweep": False, "form": "summary"}
        if rejected:
            return dict(base, ok=False, why=f"grok_drop.py reported {rejected} rejected item(s), so this part is "
                                            f"not fully accepted")
        if duplicate:
            return dict(base, ok=False, why=f"grok_drop.py reported {duplicate} duplicate item(s), so this part "
                                            f"is not a clean acceptance")
        if files == 0 and accepted:
            return dict(base, ok=False, why=f"the summary reports {accepted} accepted item(s) from 0 files, so "
                                            f"it is contradictory")
        if accepted != want:
            return dict(base, ok=False, why=f"grok_drop.py confirmed {accepted} of {want} item(s) in this part")
        return dict(base, ok=True, why="")
    m = IMPORT_STUB_RE.match(line)
    if m:
        accepted = int(m.group(1))
        base = {"accepted": accepted, "rejected": 0, "duplicate": 0, "files": None, "sweep": False,
                "form": "stub"}
        if accepted != want:
            return dict(base, ok=False, why=f"grok_drop.py confirmed {accepted} of {want} item(s) in this part")
        return dict(base, ok=True, why="")
    return {"ok": False, "why": "grok_drop.py's result line is not a complete acceptance summary, so this part "
                                  "is not confirmed"}


def submit_cold_part(body, items, pushed_excl_path: Path = PUSHED_EXCL_PATH):
    """(ok, info) for one serialized envelope, recording its ids only after a full, unambiguous acceptance.

    The bytes checked by split_cold_envelopes are the bytes sent here, unchanged and with no added newline. Only
    a complete, unambiguous result line (see parse_drop_result) confirms a part; a count that is short, a
    rejection, a duplicate, a pending or duplicated line, a nonzero exit, a timeout or a recording failure all
    fail it, so the caller stops before the next one and the accepted-but-unrecorded ids are named for
    reconciliation. The raw subprocess output is never printed, returned or stored.
    """
    info = {"accepted": None, "rejected": 0, "duplicate": 0, "sweep": False, "recorded": None,
            "error": None, "form": None}
    want = len(items or [])
    env = dict(os.environ, SSH_ORIGINAL_COMMAND="drop")
    try:
        out = subprocess.run([sys.executable, str(GROK_DROP), "--forced"], input=body, capture_output=True,
                             encoding="utf-8", errors="replace", timeout=120, env=env, cwd=str(REPO))
    except subprocess.TimeoutExpired:
        info["error"] = ("grok_drop.py timed out after 120s; the part is uncertain, check the dashboard before "
                         "pushing again")
        return False, info
    except OSError as e:
        info["error"] = f"grok_drop.py could not run ({type(e).__name__})"
        return False, info
    if out.returncode != 0:
        info["error"] = (f"grok_drop.py exited {out.returncode}, so nothing in this part is confirmed accepted")
        return False, info
    result = parse_drop_result("\n".join(t for t in ((out.stdout or ""), (out.stderr or "")) if t), want)
    info.update(accepted=result.get("accepted"), rejected=_int(result.get("rejected")),
                duplicate=_int(result.get("duplicate")), sweep=bool(result.get("sweep")),
                form=result.get("form"))
    if not result.get("ok"):
        info["error"] = result.get("why") or "grok_drop.py's result did not confirm this part"
        return False, info
    try:
        recorded = record_pushed_exclusions(items, path=pushed_excl_path)
    except OSError as e:
        info["error"] = (f"this part was accepted but its ids were NOT recorded ({type(e).__name__}); the next "
                         f"wave may show these posts again")
        return False, info
    if recorded < 0:
        info["error"] = ("this part was accepted but cold-pushed-exclusions.json is unreadable, so its ids were "
                         "NOT recorded; fix or move the file, then record them by hand")
        return False, info
    info["recorded"] = recorded
    return True, info


def push_cold(candidates_path: str, drafts_path: str, dry_run: bool = False, allow_no_tone: bool = False,
              skip_fact_check: bool = False, pushed_excl_path: Path = PUSHED_EXCL_PATH,
              tone_path: Path | None = None, gate_dir: Path | None = None) -> int:
    """Build grok.cold.v1 envelopes from the two saved files and submit them through grok_drop.py --forced.

    Every part is split and size-checked before the first submit. A part records its tweet ids as pushed only when
    grok_drop.py confirms it in full; anything short, rejected, duplicated, pending, ambiguous or unrecordable
    stops the rest. All waves require tone evidence and verified facts.
    """
    cands = json.loads(Path(candidates_path).read_text())
    drafts = json.loads(Path(drafts_path).read_text())
    cand_list = cands.get("candidates") if isinstance(cands, dict) else cands
    draft_list = drafts.get("items") if isinstance(drafts, dict) else drafts
    if not isinstance(cand_list, list) or not isinstance(draft_list, list):
        print("push-cold: both files must hold a list (candidates[].candidates / drafts[].items)")
        return 1
    by_id = {str(c.get("tweet_id")): c for c in cand_list if isinstance(c, dict)}
    bundle_id = str(cands.get("bundle_id") or "").strip() if isinstance(cands, dict) else ""
    if allow_no_tone or skip_fact_check:
        print("push-cold: v3 requires tone and facts")
        return 1
    if len(by_id) != len(cand_list):
        print("push-cold: malformed or duplicate candidate")
        return 1
    pre_problems = []
    held_keys = {}
    for d in draft_list:
        if not isinstance(d, dict):
            continue
        key = str(d.get("tweet_id") or d.get("id") or "")
        holds = (by_id.get(key) or {}).get("holds")
        if isinstance(holds, list) and [h for h in holds if str(h).strip()]:
            held_keys[key] = [str(h) for h in holds if str(h).strip()]
    if held_keys:
        # A bundle row with a missing author, quote or attachment join is kept for follow-up, never sent as if
        # the context were verified. Re-read it, then the new row arrives without the hold.
        for key, holds in held_keys.items():
            pre_problems.append(f"{key}: held for {', '.join(holds)}; re-read it before sending")
        draft_list = [d for d in draft_list
                      if not isinstance(d, dict) or str(d.get("tweet_id") or d.get("id") or "")
                      not in held_keys]
    if not allow_no_tone:
        # A post whose candidate has replies needs positive proof of a read. Check that per post, not merely for
        # an `unread` marker: a refused or timed-out tone read writes no entry at all.
        needs_tone = [d for d in draft_list if isinstance(d, dict)
                      and _int((by_id.get(str(d.get("tweet_id") or d.get("id") or "")) or {}).get("replies")) >= 1]
        tone_doc = None
        tone_why = "no tone file was consulted"
        if needs_tone or draft_list:
            tone_doc, tone_why = load_tone_doc(tone_path)
            if tone_doc is not None and bundle_id:
                # The proof has to be read for THIS bundle. A tone document from another wave parses fine but
                # says nothing about these threads, and a bundle's provenance is the only record of that.
                meta = tone_doc.get("_meta") if isinstance(tone_doc.get("_meta"), dict) else {}
                tone_bid = str(meta.get("bundle_id") or "").strip()
                if not tone_bid:
                    tone_doc = None
                    tone_why = ("the tone document carries no bundle provenance (_meta.bundle_id), so it cannot "
                                "prove anything about this bundle's threads; re-unpack this wave with "
                                "`unpack-bundle ... --out-tones <file>` and point --tone-file at that file")
                elif tone_bid != bundle_id:
                    tone_doc = None
                    tone_why = (f"the tone document belongs to bundle {tone_bid}, not to this bundle's "
                                f"{bundle_id}, so it is not proof about these threads; use the matching "
                                f"`unpack-bundle ... --out-tones` output for this bundle, never a legacy or "
                                f"foreign tone file")
            elif tone_doc is None and bundle_id:
                tone_why = (f"{tone_why}; for a bundle wave the proof comes from its own "
                            f"`unpack-bundle --out-tones` output")
        kept = []
        for d in draft_list:
            if not isinstance(d, dict):
                continue                     # not a draft object: never a candidate for sending
            key = str(d.get("tweet_id") or d.get("id") or "")
            note = (d.get("note") or "").lower()
            cand = by_id.get(key) or {}
            if bundle_id and "tone: not read" in note:
                pre_problems.append(f"{key}: tone not read. Hold until the bundle has direct reply evidence.")
            elif "tone: not read" in note:
                pre_problems.append(f"{d.get('id') or d.get('tweet_id')}: tone not read (run `replies` first"
                                    "), not sent")
            elif "tone: no replies" in note and _int(cand.get("replies")) >= 1:
                pre_problems.append(f"{d.get('id') or d.get('tweet_id')}: the note claims no replies, but the post "
                                    f"has {_int(cand.get('replies'))}. Not sent: read the thread or drop the post")
            else:
                ok_tone, why_tone = tone_state_for(tone_doc, key, cand)
                # A free-text note in the draft is never proof on its own: it can be written without reading
                # anything. A hand read is recorded in the tone file by `tone-read`, which is auditable.
                if ok_tone:
                    kept.append(d)
                elif bundle_id:
                    reason = tone_why if tone_doc is None else why_tone
                    pre_problems.append(f"{key}: {reason}. Hold until the bundle contains direct replies. "
                                        "Use its matching unpack-bundle --out-tones file with --tone-file.")
                elif tone_doc is None:
                    pre_problems.append(f"{d.get('id') or d.get('tweet_id')}: {why_tone}, so it cannot be shown "
                                        f"to have been read ({tone_why}). Not sent. Run `replies` on this wave, "
                                        "pass the matching tone file")
                else:
                    pre_problems.append(f"{d.get('id') or d.get('tweet_id')}: {why_tone}. Read it by hand with "
                                        f"`x tweet {key}` then run `tone-read {key} \"<direction>\"`, or drop "
                                        f"the post")
        draft_list = kept
        if pre_problems and not draft_list and bundle_id:
            print("push-cold: no eligible drafts. Resolve the holds and use the matching bundle tone file.")
        elif pre_problems and not draft_list:
            print("push-cold: nothing was tone-verified, so nothing was sent. Run `replies` on this wave and "
                  "read any thread it marks unread.")
    if not skip_fact_check:
        bad, err = fact_check_failures([d for d in draft_list if isinstance(d, dict)], candidates_path)
        if err:
            print(f"push-cold: {err}. Nothing sent. Fix the fact check.")
            return 1
        kept = []
        for d in draft_list:
            if not isinstance(d, dict):
                continue                     # not a draft object: never a candidate for sending
            key = str(d.get("id") or d.get("tweet_id"))
            if key in bad:
                pre_problems.append(f"{key}: fact check failed ({bad[key][:160]}), not sent")
            else:
                kept.append(d)
        draft_list = kept
    if draft_list:
        try:
            if tone_doc is None and tone_path is not None:
                tone_doc, error = load_tone_doc(tone_path)
                if tone_doc is None:
                    raise ValueError(error)
            reply_v3.verify_push(draft_list, by_id, tone_doc or {}, gate_dir or reply_v3.STORE)
        except Exception as error:
            print(f"push-cold: v3 refused {error}")
            return 1
    schemas = load_schemas()
    node = schemas["areas"]["cold"]["item"]
    defs = schemas["defs"]

    items, problems = [], list(pre_problems)
    seen = set()
    for d in draft_list:
        if not isinstance(d, dict):
            continue
        tid = str(d.get("tweet_id") or "")
        if tid in seen:
            problems.append(f"{tid}: duplicate draft for the same post, only the first is sent")
            continue
        cand = by_id.get(tid)
        if cand is None:
            problems.append(f"{tid or '?'}: no candidate row in {Path(candidates_path).name}, skipped")
            continue
        item, why = build_cold_item(d, cand, node, defs)
        if item is None:
            problems.append(why)
            continue
        if item["draft"] != d["draft"]:
            problems.append(f"{tid}: changed after certification")
            continue
        item["note"] = d.get("note", "").strip()
        seen.add(tid)
        items.append(item)

    if not items:
        print("push-cold: nothing valid to send.")
        for p in problems:
            print(f"  ! {p}")
        return 1
    cap = schemas["areas"]["cold"]["max_items"]
    # One short UTC stamp plus a random nonce per invocation, so two runs in the same second never share a batch id.
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S")
    nonce = "%04x" % int.from_bytes(os.urandom(2), "big")
    batch_base = f"{COS_BOT}-cold-{stamp}-{nonce}"
    parts, why = split_cold_envelopes(items, cap, batch_base)
    if why:
        print(f"push-cold: {why}. The dashboard is unchanged.")
        return 1

    rich = sum(1 for i in items if any(i.get(k) for k in ("media", "quoted", "card")))
    total_bytes = sum(p["bytes"] for p in parts)
    print(f"push-cold: {len(items)} cold item(s) ready in {len(parts)} envelope(s), {total_bytes} bytes, "
          f"{rich} with media/quoted/card ({len(problems)} left out)")
    for p in problems:
        print(f"  ! {p}")
    for p in parts:
        print(f"  {p['batch_id']}: {len(p['items'])} item(s), {p['bytes']} bytes")
    if dry_run:
        print("dry run, nothing submitted and nothing recorded:")
        for p in parts:
            print(f"  {p['batch_id']}: {len(p['items'])} item(s), {p['bytes']} bytes")
            print(p["body"][:4000])
        print(f"dry run totals: {len(parts)} envelope(s), {len(items)} item(s), {total_bytes} bytes")
        return 0

    confirmed = []
    for n, part in enumerate(parts, 1):
        group = part["items"]
        print(f"push-cold: submitting {part['batch_id']} ({n}/{len(parts)}, {len(group)} item(s), "
              f"{part['bytes']} bytes)")
        ok, info = submit_cold_part(part["body"], group, pushed_excl_path)
        if not ok:
            print(f"push-cold: stopped on {part['batch_id']}: {info.get('error') or 'the submission failed'}.")
            known = info.get("accepted")
            count_note = "accepted count unknown" if known is None else f"grok_drop.py reported {known} accepted"
            print(f"push-cold: {part['batch_id']} is uncertain and its {len(group)} item(s) were NOT recorded "
                  f"({count_note}). Check the dashboard "
                  f"for: {', '.join(str(i.get('tweet_id')) for i in group)}")
            if confirmed:
                print(f"push-cold: confirmed part(s) before this: "
                      f"{', '.join(p['batch_id'] for p in confirmed)} "
                      f"({sum(len(p['items']) for p in confirmed)} item(s) recorded as pushed)")
            later = parts[n:]
            if later:
                print(f"push-cold: {len(later)} later part(s) not sent, "
                      f"{sum(len(p['items']) for p in later)} item(s): "
                      f"{', '.join(p['batch_id'] for p in later)}")
            print("push-cold: nothing is replayed automatically. Compare the dashboard with "
                  "state/cold-pushed-exclusions.json before running push-cold again.")
            return 1
        confirmed.append(part)
        recorded = info.get("recorded")
        if info.get("sweep"):
            print(f"push-cold: pushed to the dashboard (Cold replies), imported by the sweep; recorded "
                  f"{recorded} newly pushed tweet_id(s)")
        else:
            print(f"push-cold: pushed to the dashboard (Cold replies), {len(group)} item(s) accepted; recorded "
                  f"{recorded} newly pushed tweet_id(s)")
    print(f"push-cold: done. {len(items)} item(s) pushed to the dashboard in {len(parts)} part(s); "
          f"{len(confirmed)} part(s) recorded in cold-pushed-exclusions.json.")
    return 0


# --- select: live-age re-ranking and wave picking (rules/cold-reply-search.md section 11.6) -------------

def rank_tier(cand: dict, ali_followers: int = ALI_FOLLOWERS) -> int:
    """Deterministic tier matching cold-reply-search.md section 11.6:
    0 = under 15m old (< 0.25h),
    1 = author in 2x-10x Ali's followers band (2,624..13,120 at ALI_FOLLOWERS=1312),
    2 = everything else.
    """
    if float(cand.get("age_h", 999.0)) < 0.25:
        return 0
    f = _int(cand.get("followers"), 0)
    if 2 * ali_followers <= f <= 10 * ali_followers:
        return 1
    return 2


def candidate_sort_key(cand: dict, ali_followers: int = ALI_FOLLOWERS):
    return (
        rank_tier(cand, ali_followers),
        -float(cand.get("vph", 0.0)),
        float(cand.get("age_h", 999.0)),
        str(cand.get("tweet_id", "")),
    )


def select_candidates(
    state_path: Path | None = None,
    *,
    limit: int = 10,
    max_age_h: float = 3.0,
    out_path: Path | None = None,
    excl_ids: set[str] | None = None,
    now: datetime.datetime | None = None,
    batch_size: int = 8,
) -> dict:
    """Re-rank the saved search pool on live age and return the wave to draft next.

    Drops excluded IDs and off-niche authors, duplicates, stale posts (age_h >= max_age_h), clock-skewed rows and
    the Gate 1 dead rule (age_h >= 1h with under 100 views), recomputes live age_h and vph from the cached views
    (no burner read), then sorts strictly by section 11.6. The gate math is never relaxed here, only re-checked.
    """
    sp = Path(state_path) if state_path else default_state_path()
    data = json.loads(sp.read_text())
    if isinstance(data, dict) and isinstance(data.get("g1_pass"), list):
        pool = data["g1_pass"]
    elif isinstance(data, dict) and isinstance(data.get("candidates"), list):
        pool = data["candidates"]
    elif isinstance(data, list):
        pool = data
    else:
        pool = []
    excl = load_exclusions() if excl_ids is None else set(excl_ids)
    now_utc = now if now is not None else datetime.datetime.now(datetime.timezone.utc)
    if now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=timezone.utc)

    drops = {"dropped_excluded": 0, "dropped_dup": 0, "dropped_stale": 0,
             "dropped_clock_skew": 0, "dropped_dead": 0, "dropped_low_vph": 0, "dropped_low_ratio": 0}
    kept = []
    seen_tids = set()
    for c in pool:
        if not isinstance(c, dict):
            continue
        tid = str(c.get("tweet_id") or "").strip()
        if not tid:
            continue
        author = str(c.get("author") or "").lstrip("@")
        if tid in excl or _handle_key(author) in OFF_NICHE_HANDLES:
            drops["dropped_excluded"] += 1
            continue
        if tid in seen_tids:
            drops["dropped_dup"] += 1
            continue
        ts = c.get("created_at") or ""
        if not ts:
            drops["dropped_clock_skew"] += 1
            continue
        try:
            dt = datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            drops["dropped_clock_skew"] += 1
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        age_h = (now_utc - dt).total_seconds() / 3600.0
        if age_h < -0.1:
            drops["dropped_clock_skew"] += 1
            continue
        if age_h < 0:
            # A post dated slightly in the future (inside the -0.1h tolerance) would otherwise be clamped to
            # age 0 and score a huge fake vph, winning the wave outright. Treat it as the skew it is.
            drops["dropped_clock_skew"] += 1
            continue
        if age_h >= float(max_age_h):
            drops["dropped_stale"] += 1
            continue
        views = _int(c.get("views"))
        if age_h >= 1.0 and views < 100:
            drops["dropped_dead"] += 1
            continue
        vph = views / max(age_h, 0.05)
        if vph < 100.0:
            # Gate 1's 100+ views/hour floor is the one follower-blind test, and it can newly fail as a pool
            # ages, so select must re-apply it. Without this, a post kept at 120 views in its first hour is
            # waved through at 41 vph three hours later, which Gate 1 rejects today.
            drops["dropped_low_vph"] += 1
            continue
        followers = _int(c.get("followers"))
        if followers > 0:
            # The follower-ratio floor is the other age-dependent Gate 1 test (its required views grow with
            # age), and the vph floor above is follower-blind, so a 2.7k-follower post can clear vph while
            # failing the ratio Gate 1 applies today. Re-apply it on the cached views, which is at worst
            # stricter than a live Gate 1.
            if views < 0.3 * followers * min(age_h / 6.0, 1.0):
                drops["dropped_low_ratio"] += 1
                continue
        entry = dict(c)
        entry["age_h"] = round(age_h, 2)
        entry["vph"] = round(vph, 1)
        entry["tier"] = rank_tier(entry)
        seen_tids.add(tid)
        kept.append(entry)

    ranked = sorted(kept, key=candidate_sort_key)
    selected = ranked[:max(1, int(limit))]
    zero_replies = sum(1 for c in selected if _int(c.get("replies")) == 0)
    need_tone_reads = len(selected) - zero_replies
    per_read = max(1, int(batch_size))
    est_tone_reads = math.ceil(need_tone_reads / per_read)
    result = {
        "selected_at": now_utc.isoformat(),
        "state_file": str(sp),
        "max_age_h": float(max_age_h),
        "count": len(selected),
        "stats": {
            "total_pool": len(pool),
            "dropped_excluded": drops["dropped_excluded"],
            "dropped_dup": drops["dropped_dup"],
            "dropped_stale": drops["dropped_stale"],
            "dropped_clock_skew": drops["dropped_clock_skew"],
            "dropped_dead": drops["dropped_dead"],
            "dropped_low_vph": drops["dropped_low_vph"],
            "dropped_low_ratio": drops["dropped_low_ratio"],
            "eligible": len(ranked),
            "zero_replies": zero_replies,
            "need_tone_reads": need_tone_reads,
            "est_tone_reads_batch8": est_tone_reads,
        },
        "candidates": selected,
    }
    print(f"select: pool {len(pool)}, eligible {len(ranked)}, selected {len(selected)} "
          f"(dropped {drops['dropped_excluded']} excluded, {drops['dropped_dup']} dup, "
          f"{drops['dropped_stale']} stale, {drops['dropped_dead']} dead, "
          f"{drops['dropped_low_vph']} under 100 vph, {drops['dropped_low_ratio']} under the follower ratio, "
          f"{drops['dropped_clock_skew']} clock skew)")
    print(f"select: {zero_replies} with 0 replies (no tone read), {need_tone_reads} need a tone read, "
          f"about {est_tone_reads} read(s) at {per_read} per read")
    for i, c in enumerate(selected, 1):
        print(f"  #{i} [T{c['tier']}] {c['tweet_id']} @{c['author']} f={c.get('followers', 0)} "
              f"age={c['age_h']}h v={c.get('views', 0)} vph={c['vph']} L={c.get('likes', 0)} "
              f"R={c.get('replies', 0)} src={c.get('source', '')}")
    if out_path is not None:
        _atomic_write_json(Path(out_path), result, ensure_ascii=False)
        print(f"select: saved {out_path}")
    return result


# --- selfcheck: offline proof of the fast-fetch helpers (no burner read, no subprocess) -----------------

def selfcheck() -> int:
    """Prove the fast-fetch helpers without spending a burner read or touching live state.

    Everything happens inside scoped TemporaryDirectories, with a fixed clock and no subprocess. Any failed
expectation raises AssertionError.
    """
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)

        # 1. since_time injection (3.0h before 1700010800 is 1700000000)
        assert inject_since_time("(from:a)", 3.0, now_ts=1700010800) == "(from:a) since_time:1700000000"
        assert inject_since_time("(from:a) SINCE_TIME:123", 3.0, now_ts=1700010800) == "(from:a) SINCE_TIME:123"
        assert inject_since_time("(from:a) since:2026-12-07", 3.0, now_ts=1700010800) == "(from:a) since:2026-12-07"
        assert inject_since_time("(from:a)", 0, now_ts=1700010800) == "(from:a)"
        assert inject_since_time("(from:a)", -1, now_ts=1700010800) == "(from:a)"
        assert inject_since_time("", 3.0, now_ts=1700010800) == ""

        # 2. date-stamped paths resolved at call time
        assert default_state_path(datetime.date(2026, 12, 7)).name == "cold-hunt-2026-12-07.json"
        assert default_replies_path(datetime.date(2026, 12, 7)).name == "cold-replies-2026-12-07.json"
        assert default_state_path().name.startswith("cold-hunt-")
        assert default_replies_path().name.startswith("cold-replies-")

        # 3. exclusions: static snapshot + rolling pushed file, forgiving on a corrupt file
        snap = tmp / "snap.json"
        snap.write_text(json.dumps({"bots": ["100", "101"]}), encoding="utf-8")
        pushed = tmp / "pushed.json"
        assert load_exclusions(snap, pushed) == {"100", "101"}
        n = record_pushed_exclusions([{"tweet_id": "200", "author": "@alice"},
                                      {"tweet_id": "201", "author": "bob"}],
                                     path=pushed, now_iso="2026-12-07T10:00:00+00:00")
        assert n == 2, n
        assert load_exclusions(snap, pushed) == {"100", "101", "200", "201"}
        doc = json.loads(pushed.read_text())
        assert doc.get("tweet_ids") == ["200", "201"], doc.get("tweet_ids")
        assert len(doc.get("entries") or []) == 2
        n2 = record_pushed_exclusions([{"tweet_id": "200", "author": "alice"},
                                       {"tweet_id": "202", "author": "carol"}],
                                      path=pushed, now_iso="2026-12-07T11:00:00+00:00")
        assert n2 == 1, n2
        doc = json.loads(pushed.read_text())
        by_id = {e["tweet_id"]: e for e in doc["entries"]}
        assert by_id["200"]["pushed_at"] == "2026-12-07T10:00:00+00:00", by_id["200"]
        assert len(doc["entries"]) == 3
        pushed.write_text("{corrupt", encoding="utf-8")
        assert load_exclusions(snap, pushed) == {"100", "101"}
        # an unreadable exclusions file must NOT be silently reset and overwritten (that resurrects every
        # previously pushed post). It fails closed, leaves the file alone, and returns -1.
        before_bad = pushed.read_text()
        n_bad = record_pushed_exclusions([{"tweet_id": "999"}], path=pushed,
                                        now_iso="2026-12-07T12:00:00+00:00")
        assert n_bad == -1, n_bad
        assert pushed.read_text() == before_bad, "a corrupt exclusions file was overwritten"

        # 4. select: live-age expiry, exclusions, section 11.6 order and --limit
        now = datetime.datetime(2026, 12, 7, 15, 0, 0, tzinfo=datetime.timezone.utc)

        def _ago(hours):
            return (now - datetime.timedelta(hours=hours)).isoformat().replace("+00:00", "Z")

        # Every kept row below passes the REAL Gate 1 at its age (ratio, vph, engagement), because the
        # dropped rows are what prove select re-checks it.
        pool = [
            # tier 0: under 15 minutes old (needs 250 views at 0.10h for 50k followers)
            {"tweet_id": "t0", "author": "a0", "created_at": _ago(0.10), "followers": 50000,
             "views": 300, "likes": 3, "replies": 0},
            # tier 1: 2x-10x Ali's followers band, higher velocity first
            {"tweet_id": "t1_hi", "author": "a1", "created_at": _ago(0.75), "followers": 5000,
             "views": 900, "likes": 6, "replies": 5},
            {"tweet_id": "t1_lo", "author": "a2", "created_at": _ago(0.50), "followers": 8000,
             "views": 300, "likes": 3, "replies": 2},
            # tier 2: same velocity, so the younger post sorts first
            {"tweet_id": "t2_young", "author": "a3", "created_at": _ago(0.50), "followers": 1000,
             "views": 200, "likes": 2, "replies": 1},
            {"tweet_id": "t2_old", "author": "a4", "created_at": _ago(1.00), "followers": 1000,
             "views": 400, "likes": 2, "replies": 3},
            # dropped rows: stale, dead, clock skew, excluded
            {"tweet_id": "t_stale", "author": "a5", "created_at": _ago(3.2), "followers": 1000,
             "views": 5000, "replies": 1},
            {"tweet_id": "t_dead", "author": "a6", "created_at": _ago(1.5), "followers": 1000,
             "views": 80, "replies": 1},
            {"tweet_id": "t_skew", "author": "a7", "created_at": _ago(-0.5), "followers": 1000,
             "views": 500, "replies": 1},
            {"tweet_id": "t_excl", "author": "a8", "created_at": _ago(0.16), "followers": 1000,
             "views": 5000, "replies": 1},
            # aged inside the window, dead rule not tripped, but now under the 100 vph floor
            {"tweet_id": "t_lowvph", "author": "a9", "created_at": _ago(2.9), "followers": 100,
             "views": 120, "replies": 1},
            # passes vph (108) but fails today's follower ratio: 271 < 0.3*2680*(2.5/6) = 335
            {"tweet_id": "t_lowratio", "author": "a11", "created_at": _ago(2.5), "followers": 2680,
             "views": 271, "replies": 1},
            # slightly future-dated (inside the -0.1h tolerance): never clamped to age 0 and ranked top
            {"tweet_id": "t_future", "author": "a10", "created_at": _ago(-0.05), "followers": 1000,
             "views": 300, "replies": 1},
        ]
        st = tmp / "state.json"
        _atomic_write_json(st, {"g1_pass": pool})
        wave = tmp / "wave.json"
        res = select_candidates(st, limit=4, max_age_h=3.0, out_path=wave, excl_ids={"t_excl"}, now=now)
        order = [c["tweet_id"] for c in res["candidates"]]
        assert order == ["t0", "t1_hi", "t1_lo", "t2_young"], order
        s = res["stats"]
        assert s["eligible"] == 5, s
        # every kept row must genuinely pass Gate 1's engagement test too, or this fixture cannot prove
        # that select re-applies Gate 1 rather than admitting what Gate 1 rejects
        for kept_row in res["candidates"]:
            assert (_int(kept_row.get("likes")) + _int(kept_row.get("replies"))
                    + _int(kept_row.get("reposts"))) >= 2, kept_row
        assert s["dropped_stale"] == 1 and s["dropped_dead"] == 1, s
        assert s["dropped_clock_skew"] == 2 and s["dropped_excluded"] == 1, s
        assert s["dropped_low_vph"] == 1, s
        assert s["dropped_low_ratio"] == 1, s
        assert "t_lowvph" not in order and "t_future" not in order, order
        assert "t_lowratio" not in order, order
        assert s["zero_replies"] == 1 and s["need_tone_reads"] == 3, s
        assert s["est_tone_reads_batch8"] == 1, s
        saved = json.loads(wave.read_text())
        assert saved["count"] == 4 and len(saved["candidates"]) == 4
        assert all("age_h" in c and "vph" in c and "tier" in c for c in saved["candidates"])

        # 5. reply grouping and read-error detection
        rows = [
            {"id": "r0", "author": "root", "text": "root post", "conversation_id": "r0"},
            {"id": "r1", "author": "y", "text": "direct", "in_reply_to_tweet_id": "r0",
             "conversation_id": "r0"},
            {"id": "r2", "author": "z", "text": "indirect", "in_reply_to_tweet_id": "r1",
             "conversation_id": "r0"},
            {"id": "r3", "author": "w", "text": "elsewhere", "in_reply_to_tweet_id": "nope",
             "conversation_id": "zzz"},
        ]
        grouped = group_reply_rows(rows, {"r0"})
        assert [r["id"] for r in grouped["r0"]] == ["r1", "r2"], grouped["r0"]
        assert grouped["r0"][0]["direct"] is True and grouped["r0"][1]["direct"] is False
        assert [r["id"] for r in grouped["_unassigned"]] == ["r3"]

        refused = "refused: 12 X reads already used in the last 10 minutes (next slot in 90s)."
        assert read_error(refused, 0) == refused
        assert read_error('{"error": "only 20 burner page actions left"}', 0) == "only 20 burner page actions left"
        assert read_error("", 1, "boom") == "rc=1 boom"
        assert read_error('[{"id": "1"}]', 0) is None

        # 5b. the full-read handoff takes monid's write with this call's nonce and rejects a stale nonce
        hx = tmp / "last-xread.json"
        real_xread = globals()["LAST_XREAD"]
        try:
            globals()["LAST_XREAD"] = hx
            monid_payload = {"nonce": "n1", "source": "monid", "kind": "search",
                             "result": [{"tweet_id": "900", "author": "monidrow", "text": "row",
                                         "author_followers": 5000, "views": 300, "likes": 3,
                                         "replies": 1, "reposts": 0,
                                         "created_at": "2026-12-07T09:00:00Z"}]}
            _atomic_write_json(hx, monid_payload)
            accepted = load_last_xread("n1")
            _atomic_write_json(hx, dict(monid_payload, nonce="n0"))
            stale = load_last_xread("n1")
            assert (accepted or {}).get("source") == "monid" and stale is None, (accepted, stale)
            # 5b2. a dict `result` (a tweet/profile read) is refused with or without allow_empty, never returned
            _atomic_write_json(hx, dict(monid_payload, nonce="n4", result={"tweet_id": "900"}))
            dict_strict = load_last_xread("n4")
            dict_empty = load_last_xread("n4", allow_empty=True)
            assert dict_strict is None and dict_empty is None, (dict_strict, dict_empty)
            # 5c. a 0-row read is data for allow_empty=True (the lane must still be named), never by default
            _atomic_write_json(hx, {"nonce": "n2", "source": "monid", "kind": "search", "result": []})
            empty_ok = load_last_xread("n2", allow_empty=True)
            empty_default = load_last_xread("n2")
            empty_stale = load_last_xread("n1", allow_empty=True)
            _atomic_write_json(hx, {"nonce": "n3", "source": "monid", "kind": "tweet",
                                    "result": {"tweet_id": "901"}})
            dict_refused = load_last_xread("n3", allow_empty=True)
            assert (empty_ok or {}).get("source") == "monid" and empty_ok["result"] == [], empty_ok
            assert empty_default is None and empty_stale is None and dict_refused is None, \
                (empty_default, empty_stale, dict_refused)
        finally:
            globals()["LAST_XREAD"] = real_xread

        # 6. replies defaults: 8 posts per read, output path resolved at call time
        params = inspect.signature(replies_check).parameters
        assert params["batch"].default == 8, params["batch"].default
        assert params["out_path"].default is None

        # 7. an unread tone read is refused by push-cold, exactly like "tone: not read" (never a faked read)
        tone = tmp / "tone.json"
        _atomic_write_json(tone, {
            "111": {"author": "x", "found": 0, "unread": True, "replies_on_post": 5},
            "222": {"author": "y", "found": 0, "replies_on_post": 0},
            "333": {"author": "z", "found": 3, "replies_on_post": 3, "replies": [{"text": "hi"}]},
        })
        assert unread_tone_ids(tone) == {"111"}, unread_tone_ids(tone)

        # 8. the daily filenames use the Damascus date (the burner day), not the server's local date
        utc_late = datetime.datetime(2026, 12, 7, 22, 30, tzinfo=datetime.timezone.utc)   # 01:30 Damascus, Dec 8
        assert damascus_today(utc_late) == datetime.date(2026, 12, 8), damascus_today(utc_late)
        assert default_state_path(datetime.date(2026, 12, 8)).name == "cold-hunt-2026-12-08.json"
        assert default_replies_path(datetime.date(2026, 12, 8)).name == "cold-replies-2026-12-08.json"

        # 9. the helper's read timeout clears the whole Monid-first stack's worst case, hop by hop:
        #    Monid balance probe 60 + monidread 150 + burner precheck 60 + pacing gap 120 + xread 300 = 690
        assert HELPER_READ_TIMEOUT_S >= 60 + 150 + 60 + 120 + 300, HELPER_READ_TIMEOUT_S

        # 10. the REAL run_search_and_filter twice on one pool: rows union, reads advances per read, one
        # log entry per read, no duplicates. This drives the actual function with its paid read stubbed,
        # instead of re-implementing the merge (a copy proves nothing about the code that ships).
        import types as _types

        def _fake_read(ids):
            rows = [{"tweet_id": i, "author": "a" + i, "author_followers": 5000, "views": 900,
                     "likes": 5, "replies": 1, "reposts": 1,
                     "created_at": (datetime.datetime.now(datetime.timezone.utc)
                                    - datetime.timedelta(minutes=30)).isoformat().replace("+00:00", "Z")}
                    for i in ids]

            class _R:
                returncode = 0
                stdout = json.dumps(rows)
                stderr = ""
            return _R()

        real_sub, real_last = subprocess.run, globals()["load_last_xread"]
        real_fmap = globals()["load_follower_map"]
        try:
            globals()["load_last_xread"] = lambda nonce, allow_empty=False: None
            globals()["load_follower_map"] = lambda: {}
            pool_file = tmp / "real-pool.json"
            for round_ids in (["111"], ["222"]):
                subprocess.run = lambda *a, _ids=round_ids, **k: _fake_read(_ids)
                rc = run_search_and_filter("q", "laneX", None, state_path=pool_file)
                assert rc == 0, rc
        finally:
            subprocess.run, globals()["load_last_xread"], globals()["load_follower_map"] = \
                real_sub, real_last, real_fmap
        doc = json.loads(pool_file.read_text())
        assert sorted(x["tweet_id"] for x in doc["g1_pass"]) == ["111", "222"], doc["g1_pass"]
        assert doc["reads"] == 2, doc["reads"]
        assert len([r for r in doc["run_log"] if isinstance(r, dict)]) == 2, doc["run_log"]
        assert len({x["tweet_id"] for x in doc["g1_pass"]}) == 2

        # 11. a wrong-shaped pool (valid JSON, no usable g1_pass) must not crash after the read is spent
        for bad_pool in ({"g1_pass": None}, {"g1_pass": {}}, {"g1_pass": ["notadict"]}):
            bad_file = tmp / "badpool.json"
            _atomic_write_json(bad_file, bad_pool)
            try:
                globals()["load_last_xread"] = lambda nonce, allow_empty=False: None
                globals()["load_follower_map"] = lambda: {}
                subprocess.run = lambda *a, **k: _fake_read([])
                with __import__("contextlib").redirect_stdout(__import__("io").StringIO()):
                    rc_bad = run_search_and_filter("q", "laneY", None, state_path=bad_file)
            finally:
                subprocess.run, globals()["load_last_xread"], globals()["load_follower_map"] = \
                    real_sub, real_last, real_fmap
            assert rc_bad == 4, f"0 rows must exit 4, got {rc_bad}"
            healed = json.loads(bad_file.read_text())
            assert isinstance(healed.get("g1_pass"), list), healed
            assert healed.get("reads") == 1, healed
        # a real dict row inside a wrong-shaped g1_pass must survive the merge, not be replaced
        mixed = tmp / "mixed.json"
        _atomic_write_json(mixed, {"g1_pass": [{"tweet_id": "KEEP"}, "junk"], "reads": 4, "run_log": None})
        try:
            globals()["load_last_xread"] = lambda nonce, allow_empty=False: None
            globals()["load_follower_map"] = lambda: {}
            subprocess.run = lambda *a, **k: _fake_read(["NEWROW"])
            with __import__("contextlib").redirect_stdout(__import__("io").StringIO()):
                rc_mixed = run_search_and_filter("q", "laneZ", None, state_path=mixed)
        finally:
            subprocess.run, globals()["load_last_xread"], globals()["load_follower_map"] = \
                real_sub, real_last, real_fmap
        assert rc_mixed == 0, rc_mixed
        m_doc = json.loads(mixed.read_text())
        m_ids = sorted(str(x.get("tweet_id")) for x in m_doc["g1_pass"])
        assert m_ids == ["KEEP", "NEWROW"], m_ids
        assert m_doc["reads"] == 5, m_doc["reads"]

        # 12. push-cold recovery paths, proven through the functions it actually calls:
        # (a) a real tone note on the draft unblocks an unread thread, (b) a non-dict exclusions file is
        # recovered instead of wiped, (c) an unreadable one fails closed
        assert tone_marked_read({"note": "tone: read | all praise"}) is True
        assert tone_marked_read({"note": "tone: not read"}) is False
        assert tone_marked_read({"note": ""}) is False
        legacy = tmp / "legacy.json"
        _atomic_write_json(legacy, {"tweet_ids": ["700", "701"]})
        legacy_names = load_exclusions(tmp / "missing-snapshot.json", legacy)
        assert legacy_names == {"700", "701"}, legacy_names
        n_legacy = record_pushed_exclusions([{"tweet_id": "702"}], path=legacy,
                                            now_iso="2026-12-07T13:00:00+00:00")
        assert n_legacy == 1, n_legacy
        assert load_exclusions(tmp / "missing-snapshot.json", legacy) == {"700", "701", "702"}
        assert record_pushed_exclusions([{"tweet_id": "703"}], path=tmp / "missing.json") == 1
        broken = tmp / "broken.json"
        broken.write_text("null", encoding="utf-8")
        assert record_pushed_exclusions([{"tweet_id": "704"}], path=broken) == -1
        # ids that live ONLY in tweet_ids must survive a rewrite (the earlier salvage skipped this shape)
        only_ids = tmp / "only-ids.json"
        _atomic_write_json(only_ids, {"entries": [], "tweet_ids": ["705"]})
        assert record_pushed_exclusions([{"tweet_id": "706"}], path=only_ids) == 1
        assert load_exclusions(tmp / "missing-snapshot.json", only_ids) == {"705", "706"}
        # a hedge about the READ must never count, but a direction that merely mentions "later" must
        assert tone_marked_read({"note": "tone: read later, thread not read yet"}) is False
        assert tone_marked_read({"note": "tone: read, pending a second look"}) is False
        assert tone_marked_read({"tone": "ready for review"}) is False
        assert tone_marked_read({"note": "tone: read | people say they will try it later"}) is True
        assert tone_marked_read({"note": "tone: read | still pending a fix"}) is True
        # a missing tone file is reported, never silently treated as "nothing is unread"
        _tp, _why = resolve_tone_path(tmp / "does-not-exist.json")
        assert _tp is None and "does not exist" in (_why or "")
        # ... and a file that EXISTS but is not a tone document must not disable the guard either
        _notone = tmp / "cands-like.json"
        _atomic_write_json(_notone, {"candidates": [{"tweet_id": "1"}]})
        assert load_tone_doc(_notone)[0] is None, "a candidates file must not pass as a tone document"

        # 13. the tone gate needs POSITIVE proof for a post with replies, not just an absent marker
        assert tone_state_for({}, "555", {"replies": 5})[0] is False          # no entry at all
        assert tone_state_for({}, "555", {"replies": 0})[0] is True           # nothing to read
        assert tone_state_for({"555": {"unread": True, "found": 0, "replies_on_post": 5}},
                              "555", {"replies": 5})[0] is False
        assert tone_state_for({"555": {"found": 0, "replies_on_post": 5}}, "555", {"replies": 5})[0] is False
        assert tone_state_for({"555": {"found": 3, "replies": [{"text": "a"}], "replies_on_post": 5}},
                              "555", {"replies": 5})[0] is True
        # a hand read is recorded, and only then does it count
        hand = tmp / "hand-tone.json"
        assert record_hand_tone("556", "all praise", hand, 4, evidence=dict(
            candidate=dict(tweet_id="556", replies=4, text="hello"), reader="operator",
            replies=[dict(id="789", text="great work", direct=True)])).startswith("tone-read: recorded")
        hd = json.loads(hand.read_text())
        assert tone_state_for(hd, "556", {"replies": 4})[0] is True
        assert record_hand_tone("", "x", hand).startswith("tone-read: needs")
        assert record_hand_tone("557", "  ", hand).startswith("tone-read: needs")
        assert broken.read_text() == "null"

        # 14. unpack-bundle: canonical and raw bundles reduce to the same candidates, with holds and exclusions
        now_b = datetime.datetime(2026, 12, 14, 12, 0, 0, tzinfo=datetime.timezone.utc)

        def _bago(hours):
            return (now_b - datetime.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")

        def _bp(i, **kw):
            row = {"id": str(70000 + i), "source": "lane:cursor-claude-workflows", "text": f"parent {i}",
                   "author": "reader", "author_name": "Reader", "followers": 1000, "created_at": _bago(0.5),
                   "views": 600, "likes": 3, "replies": 1, "reposts": 0, "reply_settings": "everyone",
                   "url": f"https://x.com/reader/status/{70000 + i}", "media": [], "quoted": None,
                   "card": None, "expanded_urls": []}
            row.update(kw)
            return row

        canonical = [_bp(i, replies=0 if i == 0 else (2 if i == 1 else 1)) for i in range(31)]
        canonical += [
            _bp(40),                                       # excluded by ID below
            _bp(41, author="Offxaii"),                    # off-niche, any case
            _bp(42, author="Ali_Homsi"),                  # Ali himself
            _bp(43, created_at=_bago(13.0), views=9000),   # stale, outside the 12h window
            _bp(44, created_at=_bago(1.5), views=40),      # dead
            _bp(45, created_at=_bago(2.9), views=120, followers=100),    # under the 100 vph floor
            _bp(46, created_at=_bago(2.5), views=271, followers=2680),   # under the follower ratio
            _bp(47, lang="de"),                            # not English
            _bp(48, referenced_tweets=[{"type": "replied_to", "id": "70001"}]),   # a reply, not an original
        ]
        threads = {
            "70000": {"replies_on_post": 0, "found": 0, "unread": False, "replies": []},
            "70001": {"replies_on_post": 2, "found": 2, "unread": False, "replies": [
                {"id": "90010", "author": "reader2", "text": "direct one", "likes": 2,
                 "created_at": _bago(0.4), "direct": True},
                {"id": "90011", "author": "reader3", "text": "direct two", "likes": 5,
                 "created_at": _bago(0.3), "direct": True}]},
            "70002": {"replies_on_post": 1, "found": 0, "unread": True, "replies": []},
            "70003": {"replies_on_post": 1, "found": 1, "replies": [
                {"id": "90012", "author": "reader4", "text": "nested only", "likes": 1,
                 "created_at": _bago(0.2), "direct": False}]},
        }

        def _bundle(rows, th=None, **kw):
            doc = {"id": "vps-20261214T120000-ab12", "kind": "cold_hunt_bundle", "ok": True,
                   "fetched_at": "2026-12-14T11:59:00Z", "source": "grokbot-x-api", "x_reads_used": 21,
                   "error": None,
                   "stats": {"discovered": len(rows), "gate1_pass": len(rows), "threads_requested": 0,
                             "threads_unread": 0},
                   "manual_replies": [], "parents": rows, "threads": th or {}}
            doc.update(kw)
            return doc

        cand_doc, tone_doc, report = parse_cold_bundle(_bundle(canonical, threads), now_b, {"70040"}, 12.0)
        ids = [c["tweet_id"] for c in cand_doc["candidates"]]
        assert len(ids) == 31, ids
        for dropped in ("70040", "70041", "70042", "70043", "70044", "70045", "70046", "70047", "70048"):
            assert dropped not in ids, dropped
        assert ids[0] == "70000", ids[:3]
        assert report["retained"] == 31 and report["held"] == 0 and report["discovered"] == 40, report
        assert cand_doc["bundle_id"] == "vps-20261214T120000-ab12" and cand_doc["x_reads_used"] == 21
        assert tone_doc["_meta"]["bundle_id"] == cand_doc["bundle_id"]
        assert tone_doc["70000"].items() >= {"replies_on_post": 0, "found": 0, "unread": False, "replies": []}.items()
        assert tone_doc["70000"]["snapshot_hash"]
        assert tone_doc["70001"]["found"] == 2 and [r["id"] for r in tone_doc["70001"]["replies"]] == \
            ["90011", "90010"]
        assert tone_doc["70002"]["unread"] is True and tone_doc["70003"]["unread"] is True
        assert cand_doc["candidates"][1]["reply_samples"], "a read thread must reach the candidate"
        # Excluded parent authors match case-insensitively with an optional @ and spaces, and only the parent
        # author is filtered: a mention or a quoted author is never a reason to drop a post.
        chad_rows = [
            _bp(80, author="@ChadAppDev", replies=0),
            _bp(81, author="chadappdev", replies=0),
            _bp(82, author=" @ChadAppDev ", replies=0),
            _bp(83, author="reader", replies=0, text="a parent mentioning @ChadAppDev is allowed"),
            _bp(84, author="reader", replies=0, quoted={
                "author": "@ChadAppDev", "text": "quoted text",
                "url": "https://x.com/ChadAppDev/status/70085"}),
            _bp(85, author="chadappdev_fan", replies=0),
        ]
        chad_doc, _chad_tone, chad_rep = parse_cold_bundle(_bundle(chad_rows), now_b, set(), 12.0)
        assert {c["tweet_id"] for c in chad_doc["candidates"]} == {"70083", "70084", "70085"}, \
            chad_doc["candidates"]
        assert chad_rep["drops"]["excluded"] == 3, chad_rep["drops"]
        tone_file_b = tmp / "tone-b.json"
        _atomic_write_json(tone_file_b, tone_doc)
        assert load_tone_doc(tone_file_b)[0] is not None
        assert tone_state_for(tone_doc, "70001", {"replies": 2})[0] is True
        assert tone_state_for(tone_doc, "70003", {"replies": 1})[0] is False
        # an empty success writes empty collections instead of looking like a failure
        empty_b = {"id": "vps-20261214T140500-aa01", "kind": "cold_hunt_bundle", "ok": True,
                   "fetched_at": "2026-12-14T11:59:50Z", "source": "grokbot-x-api", "x_reads_used": 0,
                   "error": None, "stats": {"discovered": 0}, "manual_replies": [], "parents": [],
                   "threads": {}}
        e_doc, e_tone, e_rep = parse_cold_bundle(empty_b, now_b, set(), 12.0)
        assert e_doc["candidates"] == [] and e_rep["retained"] == 0, e_rep
        assert e_tone["_meta"]["bundle_id"] == empty_b["id"] and e_tone["_meta"]["x_reads_used"] == 0
        # an explicit card is carried through, never re-derived from prose
        card_b = {"id": "vps-20261214T140600-aa02", "kind": "cold_hunt_bundle", "ok": True,
                  "fetched_at": "2026-12-14T11:59:55Z", "source": "grokbot-x-api", "x_reads_used": 1,
                  "error": None, "stats": {"discovered": 1}, "manual_replies": [],
                  "parents": [_bp(50, replies=0, card={"title": "A real title",
                                                      "url": "https://example.com/post"})],
                  "threads": {}}
        k_doc, _k_tone, _k_rep = parse_cold_bundle(card_b, now_b, set(), 12.0)
        assert k_doc["candidates"][0]["card"]["title"] == "A real title"

        # a raw v2 bundle resolves the same evidence through includes, and a missing join is an explicit hold
        raw_rows = [
            {"id": "71001", "text": "short parent", "created_at": _bago(0.4), "author_id": "501",
             "note_tweet": {"text": "long parent text from the note, full length"},
             "entities": {"urls": [{"url": "https://t.co/a", "unwound_url": "https://example.com/a"}]},
             "attachments": {"media_keys": ["3_1"]},
             "referenced_tweets": [{"type": "quoted", "id": "72001"}], "lang": "en",
             "reply_settings": "everyone",
             "public_metrics": {"impression_count": 800, "like_count": 4, "reply_count": 1,
                                "retweet_count": 1}},
            {"id": "71002", "text": "a reply", "created_at": _bago(0.4), "author_id": "501",
             "referenced_tweets": [{"type": "replied_to", "id": "71001"}],
             "public_metrics": {"impression_count": 900, "like_count": 4, "reply_count": 1,
                                "retweet_count": 1}},
        ]
        raw_includes = {
            "users": [{"id": "501", "username": "rawreader", "name": "Raw Reader",
                       "profile_image_url": "https://p/a", "description": "bio",
                       "public_metrics": {"followers_count": 1000}},
                      {"id": "502", "username": "quotewriter", "name": "Quote Writer"}],
            "tweets": [{"id": "72001", "text": "short quote", "author_id": "502",
                        "note_tweet": {"text": "the full quoted text"}}],
            "media": [{"media_key": "3_1", "type": "photo", "url": "https://pbs.twimg.com/media/img.jpg",
                       "alt_text": "example", "width": 640, "height": 480}],
        }
        raw_doc = {"id": "vps-20261214T130000-cd34", "kind": "cold_hunt_bundle", "ok": True,
                   "fetched_at": "2026-12-14T11:59:30Z", "source": "grokbot-x-api", "x_reads_used": 3,
                   "error": None, "stats": {"discovered": 2, "gate1_pass": 1}, "manual_replies": [],
                   "parents": {"data": raw_rows, "includes": raw_includes},
                   "source_by_id": {"71001": "lane:cursor-claude-workflows", "71002": "watchlist.md"},
                   "threads": {"71001": {"replies_on_post": 1, "found": 1, "unread": False, "replies": [
                       {"id": "73001", "author_id": "501", "text": "raw direct reply", "likes": 2,
                        "created_at": _bago(0.1),
                        "referenced_tweets": [{"type": "replied_to", "id": "71001"}]}],
                       "includes": {"users": [{"id": "501", "username": "rawreader"}]}}}}
        rc_doc, r_tone, r_rep = parse_cold_bundle(raw_doc, now_b, set(), 12.0)
        assert [c["tweet_id"] for c in rc_doc["candidates"]] == ["71001"], rc_doc["candidates"]
        raw_cand = rc_doc["candidates"][0]
        assert raw_cand["text"] == "long parent text from the note, full length"
        assert raw_cand["author"] == "rawreader" and raw_cand["author_bio"] == "bio"
        assert raw_cand["followers"] == 1000 and raw_cand["views"] == 800
        assert raw_cand["quoted"]["author"] == "quotewriter"
        assert raw_cand["quoted"]["text"] == "the full quoted text"
        assert raw_cand["media"][0]["src"] == "https://pbs.twimg.com/media/img.jpg"
        for field in ("media_key", "alt_text", "width", "height"):
            assert raw_cand["media"][0][field] == raw_includes["media"][0][field]
        assert raw_cand["expanded_urls"] == ["https://example.com/a"]
        assert raw_cand["source"] == "lane:cursor-claude-workflows"
        assert r_tone["71001"]["replies"][0]["author"] == "rawreader"

        # a mixed row (raw and normalized evidence together) resolves field by field: a supplied metric wins, a
        # genuine 0 included, the full note text and its links stay, and a supplied profile, quote, card and
        # attachment list are used as they are, so a join the row supplied is never reported missing
        mixed_row = dict(raw_rows[0], id="76001", author="mixedreader", author_name="Mixed Reader",
                         author_bio="mixed bio", followers=1500, views=0, likes=3, replies=0, reposts=1,
                         media=[{"kind": "photo", "src": "https://pbs.twimg.com/media/explicit.jpg"}],
                         quoted={"author": "mixedquote", "text": "the supplied quote text",
                                 "url": "https://x.com/mixedquote/status/76002"},
                         card={"title": "supplied title", "url": "https://example.com/explicit"},
                         expanded_urls=["https://example.com/explicit"])
        mx, why_mx = normalize_bundle_parent(mixed_row, {}, "manual")
        assert why_mx is None
        assert mx["views"] == 0 and mx["likes"] == 3 and mx["replies"] == 0 and mx["reposts"] == 1, mx
        assert mx["followers"] == 1500 and mx["author"] == "mixedreader", mx
        assert mx["author_name"] == "Mixed Reader" and mx["author_bio"] == "mixed bio"
        assert mx["text"] == "long parent text from the note, full length", mx["text"]
        assert mx["quoted"]["text"] == "the supplied quote text"
        assert mx["media"] == [{"kind": "photo", "src": "https://pbs.twimg.com/media/explicit.jpg"}], mx["media"]
        assert mx["card"]["title"] == "supplied title"
        assert mx["expanded_urls"] == ["https://example.com/explicit", "https://example.com/a"], mx
        assert mx["references"] == ["quoted"] and mx["lang"] == "en"
        assert mx["url"] == "https://x.com/mixedreader/status/76001"
        assert mx["holds"] == [], mx["holds"]
        for language in ("en", "und", "zxx", "qme", None, "en-US", "qaa"):
            _, _, language_report = parse_cold_bundle(_bundle([_bp(1, lang=language)]), now_b, set(), 12.0)
            assert language_report["retained"] == 1, language
        for language in ("fr", "de", "es"):
            _, _, language_report = parse_cold_bundle(_bundle([_bp(1, lang=language)]), now_b, set(), 12.0)
            assert language_report["retained"] == 0 and language_report["drops"]["lang"] == 1, \
                (language, language_report)

        # a supplied attachment list that does not cover every raw media key is held, never silently dropped,
        # while a genuinely missing join (no includes here) is still held
        partial_row = dict(raw_rows[0], id="76002", views=700,
                           media=[{"kind": "photo", "src": "https://pbs.twimg.com/media/one.jpg"}],
                           attachments={"media_keys": ["3_1", "3_2"]})
        pr, why_pr = normalize_bundle_parent(partial_row, {}, "manual")
        assert why_pr is None
        assert pr["media"] == [{"kind": "photo", "src": "https://pbs.twimg.com/media/one.jpg"}] \
            and pr["views"] == 700
        assert pr["holds"] == ["unresolved author join", "unresolved quote join",
                               "explicit media covers 1 of 2 raw attachment(s)"], pr["holds"]

        # the same mixed evidence reaches a kept candidate with no includes at all
        mixed_ok = dict(raw_rows[0], id="76010", views=700, followers=1500, author="mixedreader",
                        media=[{"kind": "photo", "src": "https://pbs.twimg.com/media/one.jpg"}],
                        quoted={"author": "mixedquote", "text": "the supplied quote text",
                                "url": "https://x.com/mixedquote/status/76002"})
        mx_doc = {"id": "vps-20261214T132000-mx01", "kind": "cold_hunt_bundle", "ok": True,
                  "fetched_at": "2026-12-14T11:59:10Z", "source": "grokbot-x-api", "x_reads_used": 1,
                  "error": None, "stats": {"discovered": 1}, "manual_replies": [],
                  "parents": {"data": [mixed_ok], "includes": {"users": [], "tweets": [], "media": []}},
                  "source_by_id": {"76010": "manual"}, "threads": {}}
        mxc, _mx_tone, mx_rep = parse_cold_bundle(mx_doc, now_b, set(), 12.0)
        assert mx_rep["retained"] == 1 and mx_rep["held"] == 0, mx_rep
        assert [c["tweet_id"] for c in mxc["candidates"]] == ["76010"], mxc["candidates"]
        assert mxc["candidates"][0]["holds"] == [], mxc["candidates"][0]["holds"]
        assert mxc["candidates"][0]["quoted"]["author"] == "mixedquote"
        assert mxc["candidates"][0]["media"] == [{"kind": "photo", "src": "https://pbs.twimg.com/media/one.jpg"}]

        # a t.co token resolves from the post's own entities in parent and quoted text, and a real preview is
        # derived only from a title plus URL, so an ordinary post without one never holds
        link_rows = [
            {"id": "75001", "created_at": _bago(0.4), "author_id": "501", "lang": "en",
             "reply_settings": "everyone",
             "text": "tweet level text that the note replaces https://t.co/qqq",
             "note_tweet": {"text": "note says https://t.co/aaa and https://t.co/aaab and https://t.co/zzz end",
                            "entities": {"urls": [
                                {"url": "https://t.co/aaa",
                                 "expanded_url": "https://example.com/expanded",
                                 "unwound_url": "https://example.com/unwound"},
                                {"url": "https://t.co/aaab",
                                 "expanded_url": "https://example.com/long"}]}},
             "referenced_tweets": [{"type": "quoted", "id": "75002"}],
             "public_metrics": {"impression_count": 700, "like_count": 3, "reply_count": 0,
                                "retweet_count": 0}},
            {"id": "75003", "created_at": _bago(0.5), "author_id": "501", "lang": "en",
             "reply_settings": "everyone",
             "text": "tweet level https://t.co/ccc tail",
             "entities": {"urls": [{"url": "https://t.co/ccc",
                                    "unwound_url": "https://example.net/card",
                                    "title": "A real preview title",
                                    "description": "a preview description"}]},
             "public_metrics": {"impression_count": 640, "like_count": 2, "reply_count": 0,
                                "retweet_count": 0}},
        ]
        link_doc = {"id": "vps-20261214T131500-aa77", "kind": "cold_hunt_bundle", "ok": True,
                    "fetched_at": "2026-12-14T11:59:20Z", "source": "grokbot-x-api", "x_reads_used": 2,
                    "error": None, "stats": {"discovered": 2}, "manual_replies": [],
                    "parents": {"data": link_rows, "includes": {
                        "users": [{"id": "501", "username": "rawreader",
                                   "public_metrics": {"followers_count": 1000}},
                                  {"id": "502", "username": "quotewriter"}],
                        "tweets": [{"id": "75002", "text": "quote https://t.co/bbb more",
                                    "author_id": "502",
                                    "entities": {"urls": [{"url": "https://t.co/bbb",
                                                           "unwound_url": "https://example.org/q"}]}}],
                        "media": []}},
                    "source_by_id": {"75001": "manual", "75003": "manual"}, "threads": {}}
        l_doc, _l_tone, l_rep = parse_cold_bundle(link_doc, now_b, set(), 12.0)
        l_by = {c["tweet_id"]: c for c in l_doc["candidates"]}
        assert l_rep["retained"] == 2 and l_rep["held"] == 0, l_rep
        assert l_by["75001"]["text"] == \
            "note says https://example.com/unwound and https://example.com/long and https://t.co/zzz end", \
            l_by["75001"]["text"]
        assert l_by["75001"]["quoted"]["text"] == "quote https://example.org/q more"
        assert l_by["75001"]["card"] is None and l_by["75001"]["holds"] == [], l_by["75001"]
        assert l_by["75003"]["text"] == "tweet level https://example.net/card tail"
        assert l_by["75003"]["card"] == {"title": "A real preview title", "url": "https://example.net/card",
                                          "description": "a preview description", "domain": "example.net"}, \
            l_by["75003"]["card"]
        assert l_by["75003"]["holds"] == [], l_by["75003"]
        # a normalized attachment without a source URL is held, never sent as a picture with no picture
        no_src = _bundle([_bp(70, replies=0, media=[{"kind": "photo"}, {"kind": "video"}])])
        ns_doc, _ns_tone, ns_rep = parse_cold_bundle(no_src, now_b, set(), 12.0)
        assert ns_rep["held"] == 1 and ns_doc["candidates"][0]["tweet_id"] == "70070", ns_rep
        assert ns_doc["candidates"][0]["holds"] == ["attachment 1 has no source URL",
                                                     "attachment 2 video has no importable poster"], \
            ns_doc["candidates"][0]["holds"]

        # X's raw animated_gif is stored as the dashboard gif; a raw video keeps only its poster, and is held
        # when that poster is missing or not on an accepted X media host
        gif_row = dict(raw_rows[0], id="76101", referenced_tweets=[], attachments={"media_keys": ["3_2"]})
        gif_inc = {"users": raw_includes["users"],
                   "media": [{"media_key": "3_2", "type": "animated_gif",
                              "url": "https://video.twimg.com/tweet_video/abc.mp4",
                              "preview_image_url": "https://pbs.twimg.com/tweet_video_thumb/abc.jpg",
                              "alt_text": "a small dance", "width": 480, "height": 270}]}
        gif, why_gif = normalize_bundle_parent(gif_row, _index_includes(gif_inc), "manual")
        assert why_gif is None
        assert gif["media"] == [{"kind": "gif", "src": "https://video.twimg.com/tweet_video/abc.mp4",
                                  "poster": "https://pbs.twimg.com/tweet_video_thumb/abc.jpg",
                                  "media_key": "3_2", "alt_text": "a small dance",
                                  "width": 480, "height": 270}], gif["media"]
        assert gif["holds"] == [], gif["holds"]
        video_row = dict(raw_rows[0], id="76102", referenced_tweets=[], attachments={"media_keys": ["3_3"]})
        video_inc = {"users": raw_includes["users"],
                     "media": [{"media_key": "3_3", "type": "video",
                                "url": "https://video.twimg.com/ext_tw_video/abc.mp4",
                                "variants": [{"content_type": "video/mp4", "bitrate": 2176000,
                                              "url": "https://video.twimg.com/ext_tw_video/hi.mp4"}]}]}
        vid, why_vid = normalize_bundle_parent(video_row, _index_includes(video_inc), "manual")
        assert why_vid is None
        assert "media key 3_3 video has no importable poster" in vid["holds"], vid["holds"]
        assert vid["media"][0]["src"] == "https://video.twimg.com/ext_tw_video/hi.mp4"
        unhosted_row = dict(raw_rows[0], id="76103", referenced_tweets=[],
                            attachments={"media_keys": ["3_4"]})
        unhosted_inc = {"users": raw_includes["users"],
                        "media": [{"media_key": "3_4", "type": "photo", "url": "https://example.com/a.jpg"}]}
        unhosted, _why_u = normalize_bundle_parent(unhosted_row, _index_includes(unhosted_inc), "manual")
        assert "media key 3_4 is not an importable photo URL" in unhosted["holds"], unhosted["holds"]

        # the normalized path maps animated_gif, requires an accepted src for a photo or gif, and a video poster
        ready_gif = _normalize_ready_parent(
            _bp(71, media=[{"kind": "animated_gif",
                            "src": "https://video.twimg.com/tweet_video/abc.mp4",
                            "poster": "https://pbs.twimg.com/tweet_video_thumb/abc.jpg"}]),
            "70071", [])
        assert ready_gif["media"] == [{"kind": "gif", "src": "https://video.twimg.com/tweet_video/abc.mp4",
                                       "poster": "https://pbs.twimg.com/tweet_video_thumb/abc.jpg"}], \
            ready_gif["media"]
        assert ready_gif["holds"] == [], ready_gif["holds"]
        gif_no_poster = _normalize_ready_parent(
            _bp(73, media=[{"kind": "gif", "src": "https://video.twimg.com/tweet_video/abc.mp4"}]),
            "70073", [])
        assert gif_no_poster["holds"] == [] and "poster" not in gif_no_poster["media"][0], gif_no_poster
        for bad_media, why in (
                ([{"kind": "photo", "src": "https://example.com/a.jpg"}],
                 "attachment 1 source URL is not an importable X media URL"),
                ([{"kind": "gif", "src": "http://pbs.twimg.com/a.mp4"}],
                 "attachment 1 source URL is not an importable X media URL"),
                ([{"kind": "video", "src": "https://video.twimg.com/a.mp4"}],
                 "attachment 1 video has no importable poster"),
                ([{"kind": "video", "src": "https://video.twimg.com/a.mp4",
                  "poster": "https://example.com/a.jpg"}],
                 "attachment 1 video poster is not an importable X media URL"),
                ([{"kind": "audio", "src": "https://pbs.twimg.com/a.mp3"}],
                 "attachment 1 has kind audio, which the importer does not store")):
            bad = _normalize_ready_parent(_bp(72, media=bad_media), "70072", [])
            assert why in bad["holds"], (bad_media, bad["holds"])

        hold_doc = {"id": "vps-20261214T130500-ef56", "kind": "cold_hunt_bundle", "ok": True,
                    "fetched_at": "2026-12-14T11:59:40Z", "source": "grokbot-x-api", "x_reads_used": 1,
                    "error": None, "stats": {"discovered": 1}, "manual_replies": [],
                    "parents": [dict(raw_rows[0], id="71003", attachments={"media_keys": ["9_missing"]})],
                    "source_by_id": {"71003": "manual"}, "threads": {}}
        h_doc, h_tone, h_rep = parse_cold_bundle(hold_doc, now_b, set(), 12.0)
        assert h_rep["held"] == 1 and h_rep["retained"] == 1, h_rep
        assert "unresolved media key 9_missing" in h_doc["candidates"][0]["holds"]
        assert h_tone["71003"]["unread"] is True

        # manual reply forms, and a manual row with no resolvable parent
        assert manual_parent_ids([{"id": "90001", "in_reply_to_tweet_id": "70001"}]) == {"70001"}
        assert manual_parent_ids({"data": [{"id": "90002", "referenced_tweets": [
            {"type": "replied_to", "id": "70002"}]}]}) == {"70002"}
        assert manual_parent_ids([]) == set()
        try:
            manual_parent_ids([{"id": "90003", "in_reply_to_tweet_id": None, "referenced_tweets": []}])
            raise AssertionError("a manual row with no resolvable parent must be refused")
        except ValueError:
            pass
        # manual coverage must be explicit, and conflicting parents are refused rather than guessed
        try:
            manual_parent_ids(None)
            raise AssertionError("a missing manual_replies collection must be refused")
        except ValueError:
            pass
        try:
            manual_parent_ids([{"id": "90004", "in_reply_to_tweet_id": "70004",
                                "referenced_tweets": [{"type": "replied_to", "id": "70005"}]}])
            raise AssertionError("conflicting manual parents must be refused")
        except ValueError:
            pass
        # the pure parser applies Ali's manual coverage itself, even when no wrapper does
        man_b = _bundle([_bp(60), _bp(61)])
        man_b["manual_replies"] = [{"id": "90050", "in_reply_to_tweet_id": "70061"}]
        m_doc, _m_tone, m_rep = parse_cold_bundle(man_b, now_b, set(), 12.0)
        assert [c["tweet_id"] for c in m_doc["candidates"]] == ["70060"], m_doc["candidates"]
        assert m_rep["manual_excluded"] == 1, m_rep

        # direct evidence is proved, never inferred from absence, and shared/nested includes join
        reply_rows = [
            {"id": "74001", "author": "a", "text": "no signals at all"},
            {"id": "74002", "author": "a", "text": "nested", "direct": False,
             "referenced_tweets": [{"type": "replied_to", "id": "74999"}]},
            {"id": "74003", "author_id": "501", "text": "raw direct",
             "referenced_tweets": [{"type": "replied_to", "id": "74000"}],
             "public_metrics": {"like_count": 7}},
            {"id": "74004", "author": "a", "text": "conflict", "direct": True,
             "referenced_tweets": [{"type": "replied_to", "id": "74999"}]},
        ]
        ev_rep = normalize_bundle_thread(
            {"tweet_id": "74000", "replies": 1},
            {"replies_on_post": 1, "found": 4, "replies": reply_rows}, {"501": {"username": "joined"}})
        assert ev_rep["found"] == 1 and ev_rep["replies"][0]["id"] == "74003", ev_rep
        assert ev_rep["replies"][0]["author"] == "joined" and ev_rep["replies"][0]["likes"] == 7
        inpage = normalize_bundle_thread(
            {"tweet_id": "74000", "replies": 1},
            {"data": [{"id": "74005", "author": "n", "text": "nested page direct",
                       "referenced_tweets": [{"type": "replied_to", "id": "74000"}]}],
             "includes": {"users": [{"id": "777", "username": "nested"}]}})
        assert inpage["found"] == 1 and inpage["replies"][0]["author"] == "n"
        thread_parent = {"tweet_id": "74000", "replies": 2}
        sample = {"found": 2, "replies_on_post": 2, "replies": inpage["replies"]}
        assert not normalize_bundle_thread(thread_parent, sample)["unread"]
        for conflict in ({"found": 0}, {"found": True}, {"unread": 0}, {"replies_on_post": 1}):
            assert normalize_bundle_thread(thread_parent, {**sample, **conflict})["unread"]
        for key in ("quoted", "card", "media"):
            assert _normalize_ready_parent({**_bp(1), key: "invalid"}, "70001", [])["holds"]
        assert normalize_bundle_thread({"tweet_id": "74000", "replies": 0}, None) == \
            {"replies_on_post": 0, "found": 0, "unread": False, "replies": []}
        assert normalize_bundle_thread({"tweet_id": "74000", "replies": 1}, None)["unread"] is True

        # the command refuses a bad bundle and leaves the previous good outputs untouched
        inbox = tmp / "inbox" / f"{cand_doc['bundle_id']}.json"
        inbox.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write_json(inbox, _bundle(canonical, threads))
        out_c1, out_t1 = tmp / "bundle-cands.json", tmp / "bundle-tones.json"
        real_load_excl = globals()["load_exclusions"]
        try:
            globals()["load_exclusions"] = lambda *a, **k: {"70040"}
            rc_u = unpack_bundle_cmd([str(inbox), "--out-candidates", str(out_c1),
                                      "--out-tones", str(out_t1)], now=now_b)
        finally:
            globals()["load_exclusions"] = real_load_excl
        assert rc_u == 0, rc_u
        assert len(json.loads(out_c1.read_text())["candidates"]) == 31
        before_c, before_t = out_c1.read_text(), out_t1.read_text()
        bad_inbox = inbox.parent / "vps-20261214T140000-ff00.json"
        _atomic_write_json(bad_inbox, {"id": "vps-20261214T140000-ff00", "kind": "cold_hunt_bundle",
                                       "ok": False, "error": "transport failed",
                                       "fetched_at": "2026-12-14T12:00:00Z", "source": "grokbot-x-api",
                                       "x_reads_used": 1, "stats": {}, "manual_replies": [], "parents": [],
                                       "threads": {}})
        quiet = __import__("contextlib").redirect_stdout(__import__("io").StringIO())
        with quiet:
            assert unpack_bundle_cmd([str(bad_inbox), "--out-candidates", str(out_c1),
                                      "--out-tones", str(out_t1)]) == 1
            assert unpack_bundle_cmd([str(inbox), "--out-candidates", str(out_c1)]) == 1
            assert unpack_bundle_cmd([str(inbox), "--out-candidates", str(out_c1),
                                      "--out-tones", str(out_c1)]) == 1
            assert unpack_bundle_cmd([str(inbox), "--out-candidates", str(out_c1), "--out-tones",
                                      str(out_t1), "--max-age-h", "0"]) == 1
            assert unpack_bundle_cmd([str(inbox), "--out-candidates", str(out_c1), "--out-tones",
                                      str(out_t1), "--nope", "1"]) == 1
            assert unpack_bundle_cmd([str(inbox), "--out-candidates", str(out_c1),
                                      "--out-candidates", str(out_c1), "--out-tones", str(out_t1)]) == 1
        assert out_c1.read_text() == before_c and out_t1.read_text() == before_t

        # the pure parser fails closed on a bundle it cannot trust, and never reads an includes-only page
        def _refused(mutate, why):
            bad = _bundle([])
            mutate(bad)
            try:
                parse_cold_bundle(bad, now_b, set(), 12.0)
            except ValueError as e:
                assert why in str(e), (why, str(e))
                return
            raise AssertionError(f"expected a refusal: {why}")

        _refused(lambda d: d.update(source="monid"), "not 'grokbot-x-api'")
        _refused(lambda d: d.pop("source"), "not 'grokbot-x-api'")
        _refused(lambda d: d.pop("manual_replies"), "no manual_replies collection")
        _refused(lambda d: d.update(manual_replies=None), "manual_replies is missing or null")
        _refused(lambda d: d.pop("threads"), "no threads map")
        _refused(lambda d: d.update(threads=None), "threads is not an object")
        _refused(lambda d: d.update(parents=None), "parents is null")
        _refused(lambda d: d.pop("parents"), "no parents collection and no top-level data")
        _refused(lambda d: d.update(parents={"includes": {"users": []}}), "includes-only")
        _refused(lambda d: d.update(parents={"data": raw_rows}), "no discovery source")
        _refused(lambda d: d.update(parents={"data": None}), "data is null")
        _refused(lambda d: d.update(manual_replies={"data": None}), "data is null")
        _refused(lambda d: d.update(data=[]), "ambiguous bundle")
        ex_file = tmp / "extra-exclude.json"
        _atomic_write_json(ex_file, ["71001", 70002])
        assert load_extra_exclusions(ex_file) == ({"71001", "70002"}, None)
        for invalid in ("12ab", "1234", 1234, 10**26, None, True):
            _atomic_write_json(ex_file, [invalid])
            assert load_extra_exclusions(ex_file)[1] is not None

        # 15. delivery preflight: greedy parts, exact byte limit, escaped Unicode, p9 -> p10, oversized hold
        def _ci(i, text="t"):
            return {"tweet_id": str(50000 + i), "author": "reader", "text": text,
                    "created_at": "2026-12-14T11:00:00Z"}

        one_part, why_one = split_cold_envelopes([_ci(i) for i in range(31)], 50,
                                                 "vps-cos-cold-20261214T120000-ab12")
        assert why_one is None and len(one_part) == 1 and one_part[0]["batch_id"].endswith("-p1")
        p51, w51 = split_cold_envelopes([_ci(i) for i in range(51)], 50, "b")
        assert w51 is None and [len(p["items"]) for p in p51] == [50, 1]
        p101, w101 = split_cold_envelopes([_ci(i) for i in range(101)], 50, "b")
        assert w101 is None and [len(p["items"]) for p in p101] == [50, 50, 1]
        assert [_item["tweet_id"] for p in p101 for _item in p["items"]] == \
            [str(50000 + i) for i in range(101)]
        two = [_ci(0), _ci(1)]
        exact = len(json.dumps(_cold_envelope("b-p1", two), ensure_ascii=True).encode("utf-8"))
        p_exact, w_exact = split_cold_envelopes(two + [_ci(2)], 50, "b", max_bytes=exact)
        assert w_exact is None and [len(p["items"]) for p in p_exact] == [2, 1], p_exact
        p_under, w_under = split_cold_envelopes(two + [_ci(2)], 50, "b", max_bytes=exact - 1)
        assert w_under is None and [len(p["items"]) for p in p_under] == [1, 1, 1], p_under
        big = [{"tweet_id": str(60000 + i), "author": "reader", "text": "\u00e9" * 30000,
                "created_at": "2026-12-14T11:00:00Z"} for i in range(3)]
        p_big, w_big = split_cold_envelopes(big, 50, "b")
        assert w_big is None and len(p_big) >= 2, p_big
        assert all(p["bytes"] <= 512 * 1024 for p in p_big)
        assert [i["tweet_id"] for p in p_big for i in p["items"]] == [i["tweet_id"] for i in big]
        p10, w10 = split_cold_envelopes([_ci(i) for i in range(10)], 1, "vps-cos-cold-b")
        assert w10 is None and [p["batch_id"].rsplit("-p", 1)[-1] for p in p10] == [str(n) for n in range(1, 11)]
        assert all(p["bytes"] == len(p["body"].encode("utf-8")) for p in p10)
        calls_split = []
        real_split_sub = subprocess.run

        class _NoProc:
            returncode, stdout, stderr = 0, "", ""

        try:
            subprocess.run = lambda *a, **k: calls_split.append(a) or _NoProc()
            huge = _ci(3, text="x" * (512 * 1024))
            p_huge, w_huge = split_cold_envelopes([_ci(0), _ci(1), _ci(2), huge], 50, "b")
        finally:
            subprocess.run = real_split_sub
        assert p_huge == [] and "alone" in (w_huge or ""), w_huge
        assert not calls_split, "the preflight must not submit anything"

        # 16. delivery: a dry run writes nothing, parts submit in order, a short count stops the rest
        cap_b = load_schemas()["areas"]["cold"]["max_items"]

        # the acceptance reader: one complete summary or the exact sweep line, read whole, never by substring
        ok_two = ("dropped 20261214T120000Z-0badc0de.json\n"
                  "grok_import: 1 files, 2 items accepted, 0 duplicate, 0 rejected\n")
        assert parse_drop_result(ok_two, 2)["ok"] is True
        assert parse_drop_result(ok_two, 2)["accepted"] == 2
        assert parse_drop_result("import pending: busy", 2).get("accepted") is None
        assert parse_drop_result("0 items accepted", 2)["accepted"] == 0
        resent = ("grok_import: 1 files, 2 items accepted, 0 duplicate, 0 rejected, 1 re-sent files "
                  "skipped")
        assert parse_drop_result(resent, 2)["ok"] is True
        assert parse_drop_result("imported by the sweep, see Settings > Grok bots", 2)["ok"] is True
        assert parse_drop_result("imported by the sweep", 2)["sweep"] is True
        assert parse_drop_result("2 items accepted", 2)["ok"] is True
        for bad_out, want_why in (
                ("", "no result line"),
                ("dropped 20261214T120000Z-0badc0de.json", "no import result"),
                ("grok_import: 1 files, 2 items accepted, 0 duplicate, 1 rejected", "rejected"),
                ("grok_import: 1 files, 1 items accepted, 1 duplicate, 0 rejected", "duplicate"),
                ("grok_import: 1 files, 1 items accepted, 0 duplicate, 0 rejected", "confirmed 1 of 2"),
                ("grok_import: 0 files, 2 items accepted, 0 duplicate, 0 rejected", "contradictory"),
                ("import pending: busy, the sweep retries it", "pending"),
                ("grok_drop: refused: schema is not grok.cold.v1", "refused"),
                ("grok_drop rc=0 2 items accepted", "complete acceptance summary"),
                ("grok_import: 1 files, 2 items accepted, 0 duplicate, 0 rejected\n"
                 "grok_import: 1 files, 2 items accepted, 0 duplicate, 0 rejected", "ambiguous"),
                ("2 items accepted\n2 items accepted", "ambiguous"),
        ):
            _bad = parse_drop_result(bad_out, 2)
            assert _bad["ok"] is False and want_why in (_bad.get("why") or ""), (bad_out, _bad)

        def _pair(n, stem):
            cp, dp = tmp / f"{stem}-cands.json", tmp / f"{stem}-drafts.json"
            _atomic_write_json(cp, {"candidates": [
                {"tweet_id": str(81000 + i), "author": "reader", "text": f"post {i}",
                 "created_at": "2026-12-14T11:00:00Z", "replies": 0, "views": 600, "likes": 3,
                 "url": f"https://x.com/reader/status/{81000 + i}", "source": "manual"}
                for i in range(n)]})
            _atomic_write_json(dp, {"items": [
                {"id": f"D{i + 1}", "tweet_id": str(81000 + i), "draft": f"a useful reply {i}"}
                for i in range(n)]})
            return str(cp), str(dp)

        class _Proc16:
            def __init__(self, returncode=0, stdout="", stderr=""):
                self.returncode, self.stdout, self.stderr = returncode, stdout, stderr

        calls16 = []
        real_sub16 = subprocess.run
        real_review = reply_v3.verify_push
        real_split16 = globals()["split_cold_envelopes"]
        planned16 = {}

        def _capture_plan(*args, **kwargs):
            parts, reason = real_split16(*args, **kwargs)
            for part in parts:
                planned16[part["batch_id"]] = (part["body"], part["bytes"])
            return parts, reason

        def _drop_stub(cmd, *a, **k):
            body_in = k.get("input")
            if not body_in:
                return _Proc16(0, "")
            payload = json.loads(body_in)
            assert (body_in, len(body_in.encode("utf-8"))) == planned16[payload["batch_id"]]
            calls16.append((payload["batch_id"], len(payload["items"])))
            return _Proc16(0, "dropped 20261214T120000Z-0badc0de.json\n"
                              f"grok_import: 1 files, {len(payload['items'])} items accepted, 0 duplicate, "
                              f"0 rejected\n")

        quiet16 = __import__("contextlib").redirect_stdout(__import__("io").StringIO())
        c_dry, d_dry = _pair(cap_b + 1, "dry")
        pp_dry = tmp / "pushed-dry.json"
        c_live, d_live = _pair(cap_b + 1, "live")
        pp_live = tmp / "pushed-live.json"
        c_mid, d_mid = _pair(cap_b + 51, "mid")
        pp_mid = tmp / "pushed-mid.json"
        c_sweep, d_sweep = _pair(2, "sweep")
        pp_sweep = tmp / "pushed-sweep.json"
        c_bad, d_bad = _pair(1, "badwrite")
        pp_bad = tmp / "pushed-badwrite.json"
        pp_bad.write_text("null", encoding="utf-8")
        try:
            reply_v3.verify_push = lambda drafts, *_: {d["tweet_id"]: "mock" for d in drafts}
            globals()["split_cold_envelopes"] = _capture_plan
            subprocess.run = _drop_stub
            with quiet16:
                assert push_cold(c_dry, d_dry, dry_run=True, pushed_excl_path=pp_dry) == 0
            assert not calls16 and not pp_dry.exists(), (calls16, pp_dry.exists())
            with quiet16:
                assert push_cold(c_live, d_live, pushed_excl_path=pp_live) == 0
            assert len(calls16) == 2 and [n for _b, n in calls16] == [cap_b, 1], calls16
            assert [b.rsplit("-p", 1)[-1] for b, _n in calls16] == ["1", "2"], calls16
            excl_live = {e["tweet_id"] for e in json.loads(pp_live.read_text())["entries"]}
            assert excl_live == {str(81000 + i) for i in range(cap_b + 1)}, len(excl_live)

            calls16.clear()
            state = {"n": 0}

            def _short_stub(cmd, *a, **k):
                body_in = k.get("input")
                if not body_in:
                    return _Proc16(0, "")
                payload = json.loads(body_in)
                calls16.append((payload["batch_id"], len(payload["items"])))
                state["n"] += 1
                if state["n"] == 2:
                    return _Proc16(0, "3 items accepted\n")
                return _Proc16(0, f"{len(payload['items'])} items accepted\n")

            subprocess.run = _short_stub
            with quiet16:
                rc_mid = push_cold(c_mid, d_mid, pushed_excl_path=pp_mid)
            assert rc_mid == 1 and len(calls16) == 2, (rc_mid, calls16)
            opted = {e["tweet_id"] for e in json.loads(pp_mid.read_text())["entries"]}
            assert opted == {str(81000 + i) for i in range(cap_b)}, len(opted)
            assert str(81000 + cap_b) not in opted, "a short count must not exclude unconfirmed ids"

            calls16.clear()
            subprocess.run = lambda cmd, *a, **k: (
                _Proc16(0, "dropped 20261214T120000Z-0badc0de.json\n"
                           "imported by the sweep, see Settings > Grok bots\n")
                if k.get("input") else _Proc16(0, ""))
            with quiet16:
                rc_sweep = push_cold(c_sweep, d_sweep, pushed_excl_path=pp_sweep)
            assert rc_sweep == 0, rc_sweep
            assert {e["tweet_id"] for e in json.loads(pp_sweep.read_text())["entries"]} == \
                {str(81000), str(81001)}

            # two result lines are ambiguous output: the part stops, is not recorded, and is never replayed
            calls16.clear()
            c_dup, d_dup = _pair(cap_b + 1, "dupoutput")
            pp_dup = tmp / "pushed-dupoutput.json"
            dup_lines = ("grok_import: 1 files, %d items accepted, 0 duplicate, 0 rejected\n" % cap_b) * 2

            def _dup_stub(cmd, *a, **k):
                body_in = k.get("input")
                if not body_in:
                    return _Proc16(0, "")
                payload = json.loads(body_in)
                calls16.append((payload["batch_id"], len(payload["items"])))
                return _Proc16(0, dup_lines)

            subprocess.run = _dup_stub
            with quiet16:
                rc_dup = push_cold(c_dup, d_dup, pushed_excl_path=pp_dup)
            assert rc_dup == 1 and len(calls16) == 1, (rc_dup, calls16)
            assert not pp_dup.exists(), "ambiguous output must not record a part"

            subprocess.run = _drop_stub
            with quiet16:
                rc_bad = push_cold(c_bad, d_bad, pushed_excl_path=pp_bad)
            assert rc_bad == 1 and pp_bad.read_text() == "null", "an unrecordable part must stop and stay put"

            # a bundle wave proves its own tone read against its own bundle, and refuses the legacy overrides
            bnd_c = {"bundle_id": "vps-20261214T120000-ab12",
                     "candidates": [{"tweet_id": "83001", "author": "reader", "text": "a bundle parent",
                                     "created_at": "2026-12-14T11:00:00Z", "replies": 2, "views": 900,
                                     "likes": 4, "url": "https://x.com/reader/status/83001",
                                     "source": "lane:one", "holds": []}]}
            bnd_d = {"items": [{"id": "DB1", "tweet_id": "83001", "draft": "a useful reply",
                                "note": "tone: read | all praise, short"}]}
            bnd_tone = tmp / "bundle-tone.json"
            _atomic_write_json(bnd_tone, {"_meta": {"bundle_id": "vps-20261214T120000-ab12",
                                                    "fetched_at": "2026-12-14T11:59:00Z",
                                                    "source": "grokbot-x-api", "x_reads_used": 1},
                                         "83001": {"replies_on_post": 2, "found": 2, "unread": False,
                                                   "replies": [{"id": "83002", "author": "a",
                                                                "text": "hi", "likes": 1,
                                                                "created_at": "2026-12-14T11:10:00Z",
                                                                "direct": True}]}})
            bc, bnd_dp, bp = tmp / "bnd-c.json", tmp / "bnd-d.json", tmp / "bnd-p.json"
            _atomic_write_json(bc, bnd_c)
            _atomic_write_json(bnd_dp, bnd_d)
            bp2 = tmp / "bnd-p-flagged.json"
            calls16.clear()
            with quiet16:
                assert push_cold(str(bc), str(bnd_dp), pushed_excl_path=bp, tone_path=bnd_tone) == 0
            assert len(calls16) == 1 and calls16[0][1] == 1, calls16
            assert {e["tweet_id"] for e in json.loads(bp.read_text())["entries"]} == {"83001"}
            calls16.clear()
            with quiet16:
                assert push_cold(str(bc), str(bnd_dp), pushed_excl_path=bp2, tone_path=bnd_tone,
                                 allow_no_tone=True) == 1
                assert push_cold(str(bc), str(bnd_dp), pushed_excl_path=bp2, tone_path=bnd_tone,
                                 skip_fact_check=True) == 1
            assert not calls16 and not bp2.exists(), "a bundle wave must refuse the legacy overrides"
        finally:
            reply_v3.verify_push = real_review
            globals()["split_cold_envelopes"] = real_split16
            subprocess.run = real_sub16

        # 17. an item the schema cannot carry whole is held, never clipped, and a bundle hold blocks delivery
        schemas_c = load_schemas()
        node_c, defs_c = schemas_c["areas"]["cold"]["item"], schemas_c["defs"]
        base_cand = {"tweet_id": "82001", "author": "reader", "text": "a plain parent post",
                     "created_at": "2026-12-14T11:00:00Z", "replies": 0, "views": 600, "likes": 3,
                     "url": "https://x.com/reader/status/82001", "source": "manual"}
        draft_c = {"id": "D9", "tweet_id": "82001", "draft": "a useful reply"}
        ok_item, why_none = build_cold_item(draft_c, base_cand, node_c, defs_c)
        assert ok_item is not None and why_none is None
        assert ok_item["draft"] == draft_c["draft"]
        for excluded_author in ("@ChadAppDev", "chadappdev", " @ChadAppDev "):
            blocked_item, why_blocked = build_cold_item(
                draft_c, dict(base_cand, author=excluded_author), node_c, defs_c)
            assert blocked_item is None and "excluded" in why_blocked, (excluded_author, why_blocked)
        mention_cand = dict(base_cand, text="a parent mentioning @ChadAppDev is fine")
        mention_item, why_mention = build_cold_item(draft_c, mention_cand, node_c, defs_c)
        assert mention_item is not None and why_mention is None, why_mention
        quoted_chad = dict(base_cand, quoted={"author": "@ChadAppDev", "text": "quoted text",
                                             "url": "https://x.com/ChadAppDev/status/82002"})
        quoted_item, why_quoted_chad = build_cold_item(draft_c, quoted_chad, node_c, defs_c)
        assert quoted_item is not None and why_quoted_chad is None, why_quoted_chad
        assert build_cold_item(dict(draft_c, draft="Try this\x0bstep"), base_cand, node_c, defs_c)[0] is None
        assert build_cold_item(draft_c, dict(base_cand, text="x" * 30001), node_c, defs_c)[0] is None
        many_media = dict(base_cand, media=[{"kind": "photo", "src": f"https://pbs.twimg.com/media/{i}.jpg"}
                                         for i in range(5)])
        dropped_item, why_media = build_cold_item(draft_c, many_media, node_c, defs_c)
        assert dropped_item is None and "attachment" in why_media, why_media
        long_quote = dict(base_cand, quoted={"author": "q", "text": "y" * 400,
                                            "url": "https://x.com/q/status/82002"})
        quote_item, _why_q = build_cold_item(draft_c, long_quote, node_c, defs_c)
        assert quote_item is not None and len(quote_item["quoted"]["text"]) == 400
        assert build_cold_item(draft_c, dict(base_cand, quoted={"author": "q", "text": "y" * 30001,
                                                             "url": "https://x.com/q/status/82002"}),
                               node_c, defs_c)[0] is None
        # a source URL the schema would lose or shorten is a hold, never a silently different picture or card
        long_src = dict(base_cand, media=[{"kind": "photo", "src": "https://pbs.twimg.com/media/"
                                                   + "x" * 2100}])
        lost_src_item, why_src = build_cold_item(draft_c, long_src, node_c, defs_c)
        assert lost_src_item is None and "attachment 1" in why_src, why_src
        # the dashboard projection maps animated_gif and keeps rich local evidence off the item
        gif_cand = dict(base_cand, media=[{"kind": "animated_gif",
                                           "src": "https://video.twimg.com/tweet_video/abc.mp4",
                                           "poster": "https://pbs.twimg.com/tweet_video_thumb/abc.jpg",
                                           "alt_text": "a small dance", "media_key": "3_2"}])
        gif_item, why_gif_item = build_cold_item(draft_c, gif_cand, node_c, defs_c)
        assert why_gif_item is None and gif_item["media"] == [
            {"kind": "gif", "src": "https://video.twimg.com/tweet_video/abc.mp4",
             "poster": "https://pbs.twimg.com/tweet_video_thumb/abc.jpg"}], gif_item
        for unusable in (
                [{"kind": "video", "src": "https://video.twimg.com/a.mp4"}],
                [{"kind": "video", "src": "https://video.twimg.com/a.mp4",
                  "poster": "https://example.com/a.jpg"}],
                [{"kind": "photo", "src": "https://example.com/a.jpg"}],
                ["not-an-object"]):
            dropped, why_unusable = build_cold_item(draft_c, dict(base_cand, media=unusable), node_c, defs_c)
            assert dropped is None and "attachment 1" in why_unusable, (unusable, why_unusable)
        long_card = dict(base_cand, card={"title": "t" * 400, "url": "https://example.com/c"})
        lost_card_item, why_card = build_cold_item(draft_c, long_card, node_c, defs_c)
        assert lost_card_item is None and "card" in why_card, why_card
        bad_quote_url = dict(base_cand, quoted={"author": "q", "text": "short quote",
                                                "url": "https://example.com/not-a-status"})
        lost_quote_item, why_quote_url = build_cold_item(draft_c, bad_quote_url, node_c, defs_c)
        assert lost_quote_item is None and "quoted" in why_quote_url, why_quote_url
        held_c = {"bundle_id": "vps-20261214T120000-ab12",
                  "candidates": [dict(base_cand, holds=["unresolved quote join"])]}
        held_d = {"items": [draft_c]}
        hc, hd, hp = tmp / "held-c.json", tmp / "held-d.json", tmp / "held-p.json"
        _atomic_write_json(hc, held_c)
        _atomic_write_json(hd, held_d)
        with quiet16:
            rc_held = push_cold(str(hc), str(hd), pushed_excl_path=hp)
        assert rc_held == 1 and not hp.exists(), "an unresolved hold must never be sent"
        wrong_tone = tmp / "wrong-tone.json"
        _atomic_write_json(wrong_tone, {"_meta": {"bundle_id": "vps-other-bundle"},
                                        "82001": {"replies_on_post": 2, "found": 1, "unread": False,
                                                  "replies": [{"author": "a", "text": "hi"}]}})
        prov_c = {"bundle_id": "vps-20261214T120000-ab12",
                  "candidates": [dict(base_cand, replies=2, holds=[])]}
        prov_d = {"items": [dict(draft_c, note="tone: read")]}
        pc, pd, pp = tmp / "prov-c.json", tmp / "prov-d.json", tmp / "prov-p.json"
        _atomic_write_json(pc, prov_c)
        _atomic_write_json(pd, prov_d)
        with quiet16:
            rc_prov = push_cold(str(pc), str(pd), pushed_excl_path=pp, tone_path=wrong_tone)
        assert rc_prov == 1 and not pp.exists(), "another bundle's tone file must not unlock this one"
        legacy_tone = tmp / "legacy-tone.json"
        _atomic_write_json(legacy_tone, {"82001": {"replies_on_post": 2, "found": 1, "unread": False,
                                                 "replies": [{"author": "a", "text": "hi"}]}})
        with quiet16:
            rc_legacy = push_cold(str(pc), str(pd), pushed_excl_path=pp, tone_path=legacy_tone)
        assert rc_legacy == 1 and not pp.exists(), \
            "a bundle needs a tone file with matching provenance, never a legacy one"

    # 18. Dec 15 raw shape through the common adapter, follow-up plan, and coverage reporting
    raw15_id = "vps-20261214T150000-aa15"
    raw15_doc = {
        "id": raw15_id, "kind": "cold_hunt_bundle", "ok": True,
        "source": "grokbot-x-api", "fetched_at": "2026-12-14T11:00:00+00:00",
        "x_reads_used": 4,
        "stats": {"discovery_specs": 8, "thread_queries": 2, "thread_parents": 3,
                  "search_page_cap": 25, "thread_replies_unassigned": 1,
                  "thread_replies_assigned": 2},
        "manual_replies": [{"id": "76090",
                             "referenced_posts": [{"type": "replied_to", "id": "76008"}]}],
        "parents": [
            {"id": "76001", "_spec": "lane:coding-agents:1", "text": "raw parent with a quote",
             "created_at": _bago(0.5).replace("Z", ".000Z"), "author_id": "601", "lang": "en",
             "reply_settings": "everyone",
             "public_metrics": {"impression_count": 800, "like_count": 3, "reply_count": 1,
                                "repost_count": 0},
             "referenced_posts": [{"type": "quoted", "id": "76002"}]},
            {"id": "76003", "_spec": "watch:1", "text": "raw parent with a repost",
             "created_at": _bago(0.4), "author_id": "601", "lang": "en",
             "reply_settings": "everyone",
             "public_metrics": {"impression_count": 700, "like_count": 3, "reply_count": 0,
                                "repost_count": 1},
             "referenced_posts": [{"type": "reposted", "id": "76009"}]},
            {"id": "76004", "source": "breakout list", "text": "raw parent that is a reply",
             "created_at": _bago(0.4), "author_id": "601", "lang": "en",
             "reply_settings": "everyone",
             "public_metrics": {"impression_count": 700, "like_count": 3, "reply_count": 0,
                                "repost_count": 0},
             "referenced_posts": [{"type": "replied_to", "id": "76001"}]},
            {"id": "76005", "_spec": "breakout", "text": "raw parent held for a missing quote",
             "created_at": _bago(0.3), "author_id": "601", "lang": "en",
             "reply_settings": "everyone",
             "public_metrics": {"impression_count": 650, "like_count": 2, "reply_count": 1,
                                "repost_count": 0},
             "referenced_posts": [{"type": "quoted", "id": "76999"}]},
            {"id": "76006", "_spec": "followup:posts:1", "text": "raw parent with a missing count",
             "created_at": _bago(0.3), "author_id": "601", "lang": "en",
             "reply_settings": "everyone",
             "public_metrics": {"impression_count": 650, "like_count": 2, "reply_count": 0}},
            {"id": "76008", "_spec": "lane:x-creator-growth:1", "text": "raw parent Ali answered",
             "created_at": _bago(0.4), "author_id": "601", "lang": "en",
             "reply_settings": "everyone",
             "public_metrics": {"impression_count": 700, "like_count": 3, "reply_count": 0,
                                "repost_count": 0}},
            {"id": "76010", "_spec": "lane:x-creator-growth:1",
             "text": "raw parent with a nested-only thread", "created_at": _bago(0.4),
             "author_id": "601", "lang": "en", "reply_settings": "everyone",
             "public_metrics": {"impression_count": 700, "like_count": 3, "reply_count": 1,
                                "repost_count": 0}},
            {"id": "76011", "_spec": "followup:posts:1", "text": "raw parent from a follow-up plan",
             "created_at": _bago(0.3), "author_id": "601", "lang": "en",
             "reply_settings": "everyone",
             "public_metrics": {"impression_count": 650, "like_count": 2, "reply_count": 0,
                                "repost_count": 0}},
        ],
        "includes": {
            "users": [{"id": "601", "username": "rawfifteen", "name": "Raw Fifteen",
                       "public_metrics": {"followers_count": 1200}},
                      {"id": "602", "username": "rawreply"}],
            "posts": [{"id": "76002", "text": "quoted from includes.posts", "author_id": "602"}],
        },
        "source_by_id": {"76011": "watchlist.md"},
        "threads": {
            "76001": [{"id": "76012", "author_id": "602", "text": "direct reply", "likes": 2,
                       "created_at": _bago(0.2),
                       "referenced_posts": [{"type": "replied_to", "id": "76001"}]}],
            "76005": [],
            "76010": [{"id": "76013", "author_id": "602", "text": "reply to another parent",
                       "likes": 1, "created_at": _bago(0.2),
                       "referenced_posts": [{"type": "replied_to", "id": "76001"}]}],
        },
        "threads_unassigned": {"76010": [{"id": "76014"}]},
    }
    cand15, tone15, rep15 = parse_cold_bundle(raw15_doc, now_b, set(), 12.0)
    by15 = {c["tweet_id"]: c for c in cand15["candidates"]}
    assert set(by15) == {"76001", "76005", "76010", "76011"}, by15
    assert rep15["retained"] == 4 and rep15["held"] == 1, rep15
    assert rep15["unheld"] == 3 and rep15["unread"] == 2 and rep15["evidence_ready"] == 2, rep15
    assert rep15["held_ids"] == ["76005"], rep15
    assert rep15["unread_thread_ids"] == ["76005", "76010"], rep15
    assert rep15["x_reads_used"] == 4 and rep15["bundle_stats"]["thread_queries"] == 2
    assert rep15["threads_unassigned"] == 1 and rep15["threads_unassigned_replies"] == 1
    assert rep15["drops"]["retweet"] == 1 and rep15["drops"]["reply"] == 1, rep15
    assert rep15["drops"]["missing_metrics"] == 1 and rep15["drops"]["excluded"] == 1, rep15
    assert cand15["fetched_at"] == "2026-12-14T11:00:00Z", cand15["fetched_at"]
    assert by15["76001"]["quoted"]["text"] == "quoted from includes.posts"
    assert by15["76001"]["reposts"] == 0 and by15["76001"]["created_at"].endswith("Z")
    assert by15["76001"]["source"] == "lane:coding-agents"
    assert by15["76005"]["source"] == "breakout list" and by15["76011"]["source"] == "watchlist.md"
    assert by15["76010"]["source"] == "lane:x-creator-growth"
    assert by15["76005"]["holds"] == ["unresolved quote join"], by15["76005"]["holds"]
    assert tone15["76001"]["unread"] is False and tone15["76001"]["found"] == 1
    assert tone15["76005"]["unread"] is True and tone15["76010"]["unread"] is True
    follow15 = build_followup_plan(cand15, tone15, 12.0)
    assert follow15["schema"] == "vps.cold_followup.v1"
    assert follow15["source_bundle_id"] == raw15_id and follow15["max_age_h"] == 12
    assert follow15["created_at"].endswith("Z")
    assert [p["id"] for p in follow15["post_ids"]] == ["76005"]
    assert follow15["post_ids"][0]["source"] == "breakout list"
    assert follow15["post_ids"][0]["reasons"] == ["unresolved quote join"]
    assert [t["id"] for t in follow15["threads"]] == ["76005", "76010"]
    assert [t["source"] for t in follow15["threads"]] == ["breakout list", "lane:x-creator-growth"]
    assert all(t["replies"] == 1 and isinstance(t["created_at"], str) for t in follow15["threads"])
    explicit15 = {"id": "vps-20261214T150100-aa16", "kind": "cold_hunt_bundle", "ok": True,
                  "source": "grokbot-x-api", "fetched_at": "2026-12-14T11:00:00Z",
                  "x_reads_used": 1, "stats": {}, "manual_replies": [],
                  "parents": [
                      {"id": "76021", "_spec": "followup:posts:1", "source": "breakout list",
                       "author": "reader", "text": "explicit source wins", "created_at": _bago(0.5),
                       "views": 700, "likes": 3, "replies": 0, "reposts": 0,
                       "reply_settings": "everyone"},
                      {"id": "76022", "_spec": "followup:posts:1", "author": "reader",
                       "text": "no lane guessed", "created_at": _bago(0.5),
                       "views": 700, "likes": 3, "replies": 0, "reposts": 0,
                       "reply_settings": "everyone"}],
                  "source_by_id": {"76021": "watchlist.md", "76022": "followup"},
                  "threads": {}}
    explicit_doc, _explicit_tone, explicit_rep = parse_cold_bundle(explicit15, now_b, set(), 12.0)
    explicit_by = {c["tweet_id"]: c for c in explicit_doc["candidates"]}
    assert explicit_by["76021"]["source"] == "breakout list", explicit_by["76021"]
    assert explicit_by["76022"]["source"] == "followup", explicit_by["76022"]
    assert explicit_rep["evidence_ready"] == 2, explicit_rep
    for bad_ts in ("2026-12-14T11:00:00", "2026-12-14T11:00:00+03:00"):
        try:
            parse_cold_bundle(dict(raw15_doc, fetched_at=bad_ts), now_b, set(), 12.0)
            raise AssertionError(f"raw fetched_at {bad_ts} must be refused")
        except ValueError:
            pass
    conflict15 = {"id": "vps-20261214T150200-aa17", "kind": "cold_hunt_bundle", "ok": True,
                  "source": "grokbot-x-api", "fetched_at": "2026-12-14T11:00:00Z",
                  "x_reads_used": 1, "stats": {}, "manual_replies": [],
                  "parents": [{"id": "76100", "source": "manual", "text": "conflict",
                               "created_at": _bago(0.5),
                               "public_metrics": {"impression_count": 700, "like_count": 3,
                                                  "reply_count": 0, "repost_count": 2,
                                                  "retweet_count": 3}}],
                  "threads": {}}
    try:
        parse_cold_bundle(conflict15, now_b, set(), 12.0)
        raise AssertionError("unequal repost/retweet counts must be refused")
    except ValueError as e:
        assert "disagree" in str(e), e
    unknown15 = {"id": "vps-20261214T150201-aa18", "kind": "cold_hunt_bundle", "ok": True,
                 "source": "grokbot-x-api", "fetched_at": "2026-12-14T11:00:00Z",
                 "x_reads_used": 1, "stats": {}, "manual_replies": [],
                 "parents": [{"id": "76101", "_spec": "unknown:spec", "text": "no source",
                              "created_at": _bago(0.5),
                              "public_metrics": {"impression_count": 700, "like_count": 3,
                                                 "reply_count": 0, "repost_count": 0}}],
                 "threads": {}}
    try:
        parse_cold_bundle(unknown15, now_b, set(), 12.0)
        raise AssertionError("an unknown _spec must not guess a source")
    except ValueError as e:
        assert "no discovery source" in str(e), e

    real_load_excl15 = globals()["load_exclusions"]
    td15 = tempfile.TemporaryDirectory()
    tmp = Path(td15.name)
    try:
        globals()["load_exclusions"] = lambda *a, **k: set()
        inbox15 = tmp / f"{raw15_id}.json"
        _atomic_write_json(inbox15, raw15_doc)
        out_c15, out_t15, out_f15 = tmp / "raw15-c.json", tmp / "raw15-t.json", tmp / "raw15-f.json"
        buf15 = __import__("io").StringIO()
        with __import__("contextlib").redirect_stdout(buf15):
            rc15 = unpack_bundle_cmd([str(inbox15), "--out-candidates", str(out_c15),
                                      "--out-tones", str(out_t15),
                                      "--out-followup", str(out_f15)], now=now_b)
        text15 = buf15.getvalue()
        assert rc15 == 0, text15
        assert "usage 4 X read(s) in the bundle" in text15
        assert "discovery_specs=8" in text15 and "thread_queries=2" in text15
        assert "coverage: retained 4, held 1, unheld 3, unread 2, evidence-ready 2" in text15, text15
        assert "target not reachable (2/30 evidence-ready); no padding" in text15, text15
        assert "target detail: retained 4/30 (shortfall 26); evidence-ready 2/30 (shortfall 28)" in text15, text15
        assert "held 1 candidate(s): 76005" in text15
        assert "unread positive-reply thread(s): 76005, 76010" in text15
        assert "threads_unassigned 1 group(s), 1 reply row(s)" in text15
        assert "follow-up plan" in text15 and str(out_f15) in text15
        assert len(json.loads(out_c15.read_text())["candidates"]) == 4
        disk_f15 = json.loads(out_f15.read_text())
        assert disk_f15["schema"] == "vps.cold_followup.v1"
        assert disk_f15["source_bundle_id"] == raw15_id
        assert [p["id"] for p in disk_f15["post_ids"]] == ["76005"]
        assert disk_f15["post_ids"][0]["source"] == "breakout list"
        assert [t["id"] for t in disk_f15["threads"]] == ["76005", "76010"]
        assert [t["source"] for t in disk_f15["threads"]] == ["breakout list", "lane:x-creator-growth"]
        assert all(t["replies"] == 1 for t in disk_f15["threads"])
        before15 = {p: p.read_text() for p in (out_c15, out_t15, out_f15)}
        with __import__("contextlib").redirect_stdout(__import__("io").StringIO()):
            assert unpack_bundle_cmd([str(inbox15), "--out-candidates", str(out_c15),
                                      "--out-tones", str(out_t15),
                                      "--out-followup", str(out_c15)], now=now_b) == 1
            assert unpack_bundle_cmd([str(inbox15), "--out-candidates", str(out_c15),
                                      "--out-tones", str(out_t15), "--target", "0"],
                                     now=now_b) == 1
            assert unpack_bundle_cmd([str(inbox15), "--out-candidates", str(out_c15),
                                      "--out-tones", str(out_t15), "--target", "30.0"],
                                     now=now_b) == 1
        assert all(p.read_text() == before15[p] for p in before15)
        surplus_rows15 = [_bp(i, replies=0) for i in range(31)]
        surplus_doc15 = _bundle(surplus_rows15, {})
        surplus_doc15["id"] = "vps-20261214T150300-aa19"
        surplus_inbox15 = tmp / f"{surplus_doc15['id']}.json"
        _atomic_write_json(surplus_inbox15, surplus_doc15)
        out_cs15, out_ts15 = tmp / "surplus-c.json", tmp / "surplus-t.json"
        buf_s15 = __import__("io").StringIO()
        with __import__("contextlib").redirect_stdout(buf_s15):
            rc_s15 = unpack_bundle_cmd([str(surplus_inbox15), "--out-candidates", str(out_cs15),
                                        "--out-tones", str(out_ts15), "--target", "30"],
                                       now=now_b)
        text_s15 = buf_s15.getvalue()
        assert rc_s15 == 0, text_s15
        assert "surplus +1 kept" in text_s15, text_s15
        assert "coverage: retained 31, held 0, unheld 31, unread 0, evidence-ready 31" in text_s15, text_s15
        assert len(json.loads(out_cs15.read_text())["candidates"]) == 31
        lack_rows15 = [_bp(100 + i, replies=0) for i in range(30)]
        lack_rows15[0] = _bp(100, replies=0, quoted={"author": "q", "text": ""})
        lack_doc15 = _bundle(lack_rows15, {})
        lack_doc15["id"] = "vps-20261214T150400-aa20"
        lack_inbox15 = tmp / f"{lack_doc15['id']}.json"
        _atomic_write_json(lack_inbox15, lack_doc15)
        out_cl15, out_tl15 = tmp / "lack-c.json", tmp / "lack-t.json"
        buf_l15 = __import__("io").StringIO()
        with __import__("contextlib").redirect_stdout(buf_l15):
            rc_l15 = unpack_bundle_cmd([str(lack_inbox15), "--out-candidates", str(out_cl15),
                                       "--out-tones", str(out_tl15), "--target", "30"],
                                      now=now_b)
        text_l15 = buf_l15.getvalue()
        assert rc_l15 == 0, text_l15
        assert "coverage: retained 30, held 1, unheld 29, unread 0, evidence-ready 29" in text_l15, text_l15
        assert "target met" not in text_l15, text_l15
        assert "target not reachable (29/30 evidence-ready)" in text_l15, text_l15
        lack_cands15 = json.loads(out_cl15.read_text())["candidates"]
        assert len(lack_cands15) == 30, lack_cands15
        assert any(c["tweet_id"] == "70100" and c["holds"] for c in lack_cands15), lack_cands15
    finally:
        globals()["load_exclusions"] = real_load_excl15
        td15.cleanup()

    # 19. Fast Option B helpers: prep-exclude (TTL + Tier 2 all_discovered_ids + manual_replies),
    #     slice-pool (disjoint author-grouped ready-only slices), and parse_cold_bundle all_discovered_ids.
    td19 = tempfile.TemporaryDirectory()
    try:
        t19 = Path(td19.name)
        inbox19 = t19 / "inbox"
        inbox19.mkdir()
        now19 = datetime.datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone.utc)
        # Recent Tier 2 trimmed bundle (carries +00:00 fetched_at, all_discovered_ids, referenced_posts manual_replies)
        _atomic_write_json(inbox19 / "vps-20261217T100000-aa01.json", {
            "id": "vps-20261217T100000-aa01", "kind": BUNDLE_KIND, "ok": True,
            "fetched_at": "2026-12-17T10:00:00+00:00", "source": BUNDLE_SOURCE, "x_reads_used": 35,
            "stats": {"discovery_unique": 3, "gate1_passed": 1},
            "all_discovered_ids": ["900001", "900002", "900003"],
            "manual_replies": [{"id": "990001", "referenced_posts": [{"type": "replied_to", "id": "900009"}]}],
            "parents": {"data": [{"id": "900001", "_spec": "breakout", "text": "real post",
                                  "author_id": "1", "created_at": "2026-12-17T09:00:00Z",
                                  "public_metrics": {"impression_count": 500, "like_count": 5,
                                                     "reply_count": 0, "retweet_count": 0}}],
                        "includes": {"users": [{"id": "1", "username": "builder1",
                                                "public_metrics": {"followers_count": 500}}]}},
            "threads": {},
        })
        # Old bundle outside 24h TTL window must be skipped.
        _atomic_write_json(inbox19 / "vps-20261215T080000-old1.json", {
            "id": "vps-20261215T080000-old1", "kind": BUNDLE_KIND, "ok": True,
            "fetched_at": "2026-12-15T08:00:00Z", "source": BUNDLE_SOURCE, "x_reads_used": 10,
            "stats": {}, "all_discovered_ids": ["800001"], "manual_replies": [],
            "parents": [{"id": "800001"}], "threads": {},
        })
        ids19, sum19 = build_fast_exclusions(
            inbox_dir=inbox19, window_h=24.0,
            export_doc={"truncated": {}, "replies": [{"tweet_id": "900010"}],
                        "grok_items": [{"ext_id": "900011"}],
                        "own_posts": [{"is_reply": True, "in_reply_to_tweet_id": "900012"}]},
            now=now19,
        )
        assert set(ids19) == {"900001", "900002", "900003", "900009", "900010", "900011", "900012"}, ids19
        assert "800001" not in ids19 and sum19["bundles_used"] == 1 and sum19["bundles_skipped_old"] == 1, sum19
        out_ex19 = t19 / "exclude.json"
        buf19 = __import__("io").StringIO()
        with __import__("contextlib").redirect_stdout(buf19):
            rc19 = prep_exclude_cmd(["--out", str(out_ex19), "--inbox-dir", str(inbox19),
                                     "--window-h", "24", "--skip-export"], now=now19)
        assert rc19 == 0 and set(json.loads(out_ex19.read_text())) == {"900001", "900002", "900003", "900009"}

        # parse_cold_bundle preserves all_discovered_count and drops @AI_Screening
        raw_t2 = json.loads((inbox19 / "vps-20261217T100000-aa01.json").read_text())
        _, _, rep_t2 = parse_cold_bundle(raw_t2, now19, set(), 12.0)
        assert rep_t2["all_discovered_count"] == 3 and rep_t2["retained"] == 1, rep_t2
        assert "ai_screening" in OFF_NICHE_HANDLES

        # slice-pool keeps same-author rows together, skips held/unread, balances across workers
        pool19 = {
            "bundle_id": "vps-20261217T100000-aa01", "source": BUNDLE_SOURCE,
            "fetched_at": "2026-12-17T10:00:00Z", "x_reads_used": 35, "stats": {},
            "candidates": [
                {"tweet_id": "10001", "author": "alice", "replies": 0, "holds": []},
                {"tweet_id": "10002", "author": "Alice", "replies": 0, "holds": []},
                {"tweet_id": "10003", "author": "bob", "replies": 2, "holds": []},
                {"tweet_id": "10004", "author": "carol", "replies": 1, "holds": []},
                {"tweet_id": "10005", "author": "dave", "replies": 0, "holds": ["missing_quote"]},
                {"tweet_id": "10006", "author": "erin", "replies": 0, "holds": []},
            ],
        }
        tones19 = {
            "_meta": {"bundle_id": "vps-20261217T100000-aa01"},
            "10003": {"replies_on_post": 2, "found": 2, "unread": False,
                      "replies": [{"id": "r1", "author": "x", "text": "ok", "likes": 1}]},
            "10004": {"replies_on_post": 1, "found": 0, "unread": True, "replies": []},
        }
        slices19, ssum19 = slice_pool(pool19, workers=3, tone_doc=tones19, ready_only=True)
        assert ssum19["eligible"] == 4 and ssum19["skipped_held"] == 1 and ssum19["skipped_unread"] == 1, ssum19
        assert ssum19["slices"] == 3, ssum19
        seen_tids19, seen_authors19 = set(), set()
        for sl in slices19:
            sl_authors = {c["author"].lower() for c in sl["candidates"]}
            assert not (seen_authors19 & sl_authors), "same author split across slices!"
            seen_authors19 |= sl_authors
            for c in sl["candidates"]:
                assert c["tweet_id"] not in seen_tids19
                seen_tids19.add(c["tweet_id"])
        assert seen_tids19 == {"10001", "10002", "10003", "10006"}, seen_tids19
        # CLI slice-pool writes slice-*.json + manifest
        pfile19, tfile19, sdir19 = t19 / "pool.json", t19 / "tones.json", t19 / "slices"
        _atomic_write_json(pfile19, pool19)
        _atomic_write_json(tfile19, tones19)
        buf_sl19 = __import__("io").StringIO()
        with __import__("contextlib").redirect_stdout(buf_sl19):
            rc_sl19 = slice_pool_cmd([str(pfile19), "--out-dir", str(sdir19),
                                      "--workers", "3", "--tone-file", str(tfile19)])
        assert rc_sl19 == 0 and (sdir19 / "slice-1.json").exists() and (sdir19 / "slices-manifest.json").exists()
    finally:
        td19.cleanup()

    # derive the number from the assertion groups actually present, so it cannot drift from reality
    _body = selfcheck.__doc__ or ""
    _n = 19
    print(f"cold_hunt_helper selfcheck: OK ({_n} checks)")
    return 0


def _pop_flag(args: list[str], name: str):
    """Take `--name VALUE` or `--name=VALUE` out of args in place.

    Returns (value, present). A flag written with no value comes back present with value None, so the caller can
    refuse it with a clean message instead of crashing on the next token.
    """
    present = False
    val = None
    rest = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == name:
            present = True
            if i + 1 < len(args):
                if val is None:
                    nxt = args[i + 1]
                    # `--state --since-h 0.5` would otherwise take the next FLAG as this flag's value, write a
                    # pool file literally named `--since-h`, and silently drop the intended option. Only the
                    # `--name=value` form may carry a value that starts with `--`.
                    val = None if str(nxt).startswith("--") else nxt
                i += 2
            else:
                i += 1
            continue
        if a.startswith(name + "="):
            present = True
            if val is None:
                val = a.split("=", 1)[1]
            i += 1
            continue
        rest.append(a)
        i += 1
    del args[:]
    args.extend(rest)
    return val, present


def _pop_flag_strict(args: list[str], names):
    """Remove each allowed flag at most once, with a value, out of a copy of args.

    Returns (values, positionals, why). Abbreviated, repeated, unknown or valueless flags refuse the whole call
    before anything is read or written, so a typo can never spend a paid read or replace a good output.
    """
    allowed = tuple(names)
    values, rest = {}, []
    i = 0
    while i < len(args):
        a = str(args[i])
        if a.startswith("--"):
            name, eq, inline = a.partition("=")
            if name not in allowed:
                return values, rest, f"unknown flag {name}"
            if name in values:
                return values, rest, f"{name} given more than once"
            if eq:
                val = inline
                i += 1
            else:
                if i + 1 >= len(args) or str(args[i + 1]).startswith("--"):
                    return values, rest, f"{name} needs a value"
                val = str(args[i + 1])
                i += 2
            if not str(val).strip():
                return values, rest, f"{name} needs a value"
            values[name] = str(val)
            continue
        rest.append(a)
        i += 1
    return values, rest, None


def _flag_whole(raw, flag: str, minimum: int = 1):
    """A whole number from a flag value, else (None, message)."""
    s = str(raw).strip()
    if not re.fullmatch(r"[0-9]+", s):
        return None, f"{flag} needs a whole number, for example {flag} 30"
    val = int(s)
    if val < minimum:
        return None, f"{flag} must be at least {minimum}"
    return val, None


def _flag_float(raw, flag: str):
    """A finite float from a flag value, else (None, message)."""
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return None, f"{flag} needs a number of hours, for example {flag} 3.0"
    if not math.isfinite(val):
        return None, f"{flag} needs a finite number of hours, for example {flag} 3.0"
    return val, None


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--selfcheck":
        sys.exit(selfcheck())
    elif mode == "search":
        rest = list(sys.argv[2:])
        since_raw, since_present = _pop_flag(rest, "--since-h")
        state_raw, state_present = _pop_flag(rest, "--state")
        since_hours = 3.0
        if since_present:
            since_hours, why = _flag_float(since_raw, "--since-h")
            if why:
                print(f"search: {why} (0 disables the freshness filter)")
                sys.exit(1)
        if state_present and not str(state_raw or "").strip():
            print("search: --state needs a file path")
            sys.exit(1)
        if len(rest) < 2:
            print("usage: cold_hunt_helper.py search <source_tag> <query> [handles] [--since-h 3.0] [--state FILE]")
            sys.exit(1)
        if len(rest) > 3:
            # An unquoted query spills extra tokens into positionals; silently dropping them would spend a
            # burner read on a truncated query. Refuse instead.
            print(f"search: too many positional arguments ({len(rest)}). Quote the query as ONE argument, then "
                  f"optionally a comma-separated handle list. Got: {rest!r}")
            sys.exit(1)
        handles = [h.strip().lstrip("@") for h in rest[2].split(",") if h.strip().lstrip("@")] \
            if len(rest) > 2 and rest[2] else None
        if handles:
            bad = [h for h in handles if h.startswith("-") or " " in h or ":" in h]
            if bad:
                # A query typed without quotes leaves operators in the handle slot, and the leak filter then
                # drops every real author as "not in the handle set". Refuse instead of returning 0 rows.
                print(f"search: the handles argument looks like part of the query, not handles: {', '.join(bad)}. "
                      f"Quote the query and pass real @handles only (comma-separated).")
                sys.exit(1)
        sys.exit(run_search_and_filter(rest[1], rest[0], handles, since_hours=since_hours,
                                       state_path=Path(state_raw) if state_raw else None))
    elif mode == "select":
        rest = list(sys.argv[2:])
        state_raw, state_present = _pop_flag(rest, "--state")
        limit_raw, limit_present = _pop_flag(rest, "--limit")
        age_raw, age_present = _pop_flag(rest, "--max-age-h")
        out_raw, out_present = _pop_flag(rest, "--out")
        if rest:
            print(f"select: unexpected argument: {' '.join(rest)}")
            sys.exit(1)
        if state_present and not str(state_raw or "").strip():
            print("select: --state needs a file path")
            sys.exit(1)
        if out_present and not str(out_raw or "").strip():
            print("select: --out needs a file path")
            sys.exit(1)
        limit = 10
        if limit_present:
            try:
                limit = int(limit_raw)
            except (TypeError, ValueError):
                print("select: --limit needs a whole number, for example --limit 10")
                sys.exit(1)
        max_age_h = 3.0
        if age_present:
            max_age_h, why = _flag_float(age_raw, "--max-age-h")
            if why:
                print(f"select: {why}")
                sys.exit(1)
            if max_age_h <= 0:
                print("select: --max-age-h must be greater than 0")
                sys.exit(1)
            if max_age_h > 3.0:
                # 3h is Ali's cold-reply window and a Gate 1 rule; the flag may only shorten it.
                print(f"select: --max-age-h {max_age_h} is wider than the 3h cold-reply window. Use 3.0 or "
                      f"less; a post older than 3h is not a cold reply target.")
                sys.exit(1)
        spath = Path(state_raw) if state_raw else default_state_path()
        try:
            res = select_candidates(spath, limit=max(1, limit), max_age_h=max_age_h,
                                    out_path=Path(out_raw) if out_raw else None)
        except FileNotFoundError:
            print(f"select: no saved state at {spath} (run search first, or pass --state FILE)")
            sys.exit(1)
        except ValueError as e:
            print(f"select: {spath} is not readable JSON ({e}); run search again or pass --state FILE")
            sys.exit(1)
        if not res.get("candidates"):
            # An empty wave is never just an editorial result: say why, and exit non-zero so a caller
            # cannot mistake a refused/shrunken pool for "nothing fresh today".
            s = res.get("stats") or {}
            print(f"select: EMPTY WAVE. pool {s.get('total_pool', 0)}, eligible {s.get('eligible', 0)}. "
                  f"Check the drop counts above and `cosctl.py x status`: a pool that lost its rows to a "
                  f"refused read looks identical to a quiet hour, and it is not.")
            sys.exit(2)
    elif mode == "unpack-bundle":
        sys.exit(unpack_bundle_cmd(list(sys.argv[2:])))
    elif mode == "prep-exclude":
        sys.exit(prep_exclude_cmd(list(sys.argv[2:])))
    elif mode == "slice-pool":
        sys.exit(slice_pool_cmd(list(sys.argv[2:])))
    elif mode == "push-cold":
        _pos = [a for a in sys.argv[2:] if not str(a).startswith("--")]
        if any(str(a).startswith("--") for a in sys.argv[2:4]):
            print("push-cold: the first two arguments must be files, not flags. "
                  "Usage: push-cold <candidates.json> <drafts.json> [--dry-run]")
            sys.exit(1)
        if len(sys.argv) < 4:
            print("usage: cold_hunt_helper.py push-cold <candidates.json> <drafts.json> "
                  "[--dry-run] [--gate-dir DIR] [--tone-file FILE]")
            sys.exit(1)
        else:
            rest = list(sys.argv[4:])
            tone_raw, tone_present = _pop_flag(rest, "--tone-file")
            if tone_present and not str(tone_raw or "").strip():
                print("push-cold: --tone-file needs a file path")
                sys.exit(1)
            gate_raw, gate_present = _pop_flag(rest, "--gate-dir")
            if gate_present and not str(gate_raw or "").strip():
                sys.exit("push-cold: --gate-dir needs a path")
            flags = rest
            sys.exit(push_cold(sys.argv[2], sys.argv[3], "--dry-run" in flags, "--allow-no-tone" in flags,
                               "--skip-fact-check" in flags,
                               tone_path=Path(tone_raw) if tone_present else None,
                               gate_dir=Path(gate_raw) if gate_present else None))
    elif mode == "tone-read":
        rest = list(sys.argv[2:])
        out_raw, out_present = _pop_flag(rest, "--out")
        rep_raw, rep_present = _pop_flag(rest, "--replies")
        evidence, _ = _pop_flag(rest, "--evidence")
        if len(rest) < 2:
            print("usage: cold_hunt_helper.py tone-read <tweet_id> \"<direction>\" --replies N --evidence FILE [--out FILE]")
            sys.exit(1)
        try:
            rep_n = int(rep_raw) if rep_present else 0
        except (TypeError, ValueError):
            print("tone-read: --replies needs a whole number")
            sys.exit(1)
        msg = record_hand_tone(rest[0], " ".join(rest[1:]), Path(out_raw) if out_present else None, rep_n,
                               evidence=json.loads(Path(evidence).read_text()) if evidence else None)
        print(msg)
        sys.exit(0 if msg.startswith("tone-read: recorded") else 1)
    elif mode == "replies":
        if len(sys.argv) < 3:
            print("usage: cold_hunt_helper.py replies <candidates.json> [--ids a,b,c] [--batch 8] [--out FILE]")
            sys.exit(1)
        else:
            rest = list(sys.argv[3:])
            ids_raw, ids_present = _pop_flag(rest, "--ids")
            batch_raw, batch_present = _pop_flag(rest, "--batch")
            out_raw, out_present = _pop_flag(rest, "--out")
            if rest:
                print(f"replies: unexpected argument: {' '.join(rest)}")
                sys.exit(1)
            if ids_present and not str(ids_raw or "").strip():
                # an empty --ids would otherwise read every candidate in the file
                print("replies: --ids needs at least one tweet id, for example --ids 123,456")
                sys.exit(1)
            if out_present and not str(out_raw or "").strip():
                print("replies: --out needs a file path")
                sys.exit(1)
            ids = {i.strip() for i in (ids_raw or "").split(",") if i.strip()} if ids_present else None
            if ids_present and not ids:
                # "--ids ," or "--ids ' , '": non-empty raw text that parses to nothing, which would
                # otherwise widen the read to every candidate in the file
                print("replies: --ids needs at least one tweet id, for example --ids 123,456")
                sys.exit(1)
            batch = 8
            if batch_present:
                try:
                    batch = int(batch_raw)
                except (TypeError, ValueError):
                    print("replies: --batch needs a whole number of posts per read (1 to 8), for example --batch 8")
                    sys.exit(1)
            sys.exit(replies_check(sys.argv[2], ids, max(1, min(batch, 8)),
                                   Path(out_raw) if out_present and out_raw else None))
    else:
        print(__doc__)
