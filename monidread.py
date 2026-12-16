#!/usr/bin/env python3
"""Monid X read lane for the Chief of Staff: the primary X read path, one read per process.

`cosctl.py x ...` calls this through its source layer (`monid` primary, `burners` fallback, `auto` default):

    python3 monidread.py search "<query>"
    python3 monidread.py profile "<handle>"
    python3 monidread.py posts "<handle>"
    python3 monidread.py tweet "<id or status URL>"
    python3 monidread.py status            free: balance, both budgets, today's reads and spend. No X read.
    python3 monidread.py --selfcheck       offline; no CLI, no network, no file outside a temp dir.

Every row is mapped onto the exact contract `xclient.candidate_row` gives the burner lane, so
`state/cold_hunt_helper.py`, `cos.py` and the cold cards never learn the word "Monid". The full untruncated read goes
to the SHARED `state/last-xread.json` (nonce-bound from COS_XREAD_NONCE) before the slimmed stdout copy, exactly like
`xread.py`, so the handoff is one file with one contract whichever lane answered.

Reads only, public data only. Providers and endpoints are allowlisted (`scrapecreators` stays banned) and only the
`run` and `balance` subcommands are ever built, so an X write does not exist here. A failure prints
`{"error": ..., "error_class": ..., "billed": true|false}` with exit 0, the way `xread.py` reports: the payload is
the only signal, `error_class` is one of not_installed, auth, transport, run_failed, timeout, empty_payload,
bad_output, bad_rows, route_error, money (brief docs/briefs/2026-12-08-monid-primary-x-read.md sections 7.2 and 4
decide fallback on it), and `billed` says a run receipt came back, so the read may already have been charged.

Budgets: the read limiter (60/rolling hour, 240/rolling 24h) lives in `state/monid-reads.json` and is owned by
`cosctl.py`; this module only reads it for `status`. The spend floor and the budget refusal messages are cosctl's. What
this module owns is the usage log `state/monid-runs.json` (one row per read, cap 500, never reset).
"""
import ast
import datetime
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

DIR = Path(__file__).resolve().parent
STATE_DIR = DIR / "state"
LAST_PATH = STATE_DIR / "last-xread.json"        # SHARED with xread.py (decision D5): one nonce-bound handoff
RUNS_LOG = STATE_DIR / "monid-runs.json"         # this module's usage log (cap 500)
MONID_READS = STATE_DIR / "monid-reads.json"     # cosctl's limiter file; read-only here, only for `status`
ROUTES = {"search": "giraffe", "tweet": "lynx", "profile": "lynx", "posts": "giraffe"}
ALLOWED_PROVIDERS = ("anyapi", "sft", "tikhub", "everyinfra")     # never "scrapecreators"
ALLOWED_ENDPOINTS = ("/twitter.search", "/twitter.tweet", "/twitter.profile", "/twitter.user_posts",
                     "/free/x/profile")                            # never a write endpoint
ALLOWED_SUBCOMMANDS = ("run", "balance")
SCHEMA_VERSION = 1

RUNS_CAP = 500

# The row contract, in the order of the brief's mapping table (section 3.1). xclient.candidate_row also carries
# is_retweet, in_reply_to_user_id and media_type; the table does not, and nothing downstream reads them.
ROW_KEYS = ("tweet_id", "author", "author_id", "author_name", "author_followers", "author_avatar", "author_bio",
            "text", "url", "lang", "created_at", "views", "likes", "replies", "reposts", "quotes", "bookmarks",
            "is_reply", "in_reply_to_tweet_id", "conversation_id", "media", "quoted", "card", "links")
PROFILE_KEYS = ("id", "username", "display_name", "bio", "followers", "following", "protected", "avatar",
                "location", "tweets", "verified")
LOG_KEYS = ("at", "kind", "arg", "source", "endpoint", "route", "rows", "cost_usd", "run_id")

ERROR_CLASSES = ("not_installed", "auth", "transport", "run_failed", "timeout", "empty_payload", "bad_output",
                 "bad_rows", "route_error", "money")

# The two stderr lines this module emits. Never stdout: stdout stays pure JSON for parse_xsearch_output().
NOTE_READ = "x read: kind={kind} source=monid rows={rows} cost={cost} run={run}"
NOTE_EMPTY = ("note: monid returned 0 rows for {kind}; this is an empty result, not a failure, "
              "and no burner read was spent.")

# Every refusal/note string Ali was told to expect (brief section 6, final text). cosctl.py owns M1-M9 and M11; M10 is
# this module's own. This table is the reference copy: selfcheck m11 takes cosctl.py's own MSG_M* assignments and
# requires every entry here (M10 aside) to appear there, placeholders and line wrapping normalised, so a reword in the
# file that actually prints them fails. m11 does not compare the table against this module's source: the table is that
# source, so such a check can never fail. M2B/M7B/M12 are cosctl-only and in no table here; m11 does not cover them.
# M3/M3b/M4-M9/M11 are not used here; they are cosctl's to emit.
REFUSAL_TEMPLATES = {
    "M1": 'refused: unknown X read source "{v}" (use monid, burners or auto). No read was spent.',
    "M2": ("note: monid {kind} failed ({reason}); answered by burners (source=burners-fallback). "
           "Burner budget: {n}/{max} in 10 min, {spent}/{cap} today."),
    "M3": ("refused: {max_hour} Monid reads already used in the last 60 minutes (next slot in {retry}s). "
           "No burner read was spent; answer from what you have."),
    "M3b": ("refused: {max_day} Monid reads already used in the last 24 hours. "
            "No burner read was spent; answer from what you have."),
    "M4": ("refused: Monid {kind} failed ({reason}). Source is monid, so the burner fallback was not tried; "
           "pass --source burners to spend burner budget instead."),
    "M5": ("refused: monidread.py timed out after {n}s (the run may still be billed; check `monid balance` before "
           "retrying). No burner read was spent."),
    "M6": "refused: Monid {kind} failed ({reason}). A burner read would not fix this, so none was spent.",
    "M7": ("refused: Monid balance is ${bal:.2f}, below the ${floor:.2f} spend floor (COS_MONID_MIN_BALANCE). "
           "No read was charged. Top up Monid, or set COS_XREAD_SOURCE=burners on purpose."),
    "M8": ("refused: Monid balance could not be read (monid balance --json failed), so the ${floor:.2f} floor "
           "cannot be checked. Nothing was charged; retry, or set COS_XREAD_SOURCE=burners."),
    "M9": "refused: Monid {kind} failed ({reason}) and burners then refused ({burner}). Nothing further was spent.",
    "M10": NOTE_EMPTY,
    "M11": "refused: the monid CLI is not on PATH. Install it, or set COS_XREAD_SOURCE=burners.",
}

# Why a non-zero CLI exit happened, when no run receipt came back. Words only, never bare numbers: a run id can
# contain "400", and a wrong guess here only decides which refusal text Ali reads.
_BALANCE_MARKERS = ("insufficient balance", "payment required", "wallet balance", "top up", "topup",
                    "402 payment")
_AUTH_MARKERS = ("no active api key", "api key is expired", "api key is invalid", "api key is revoked",
                 "unauthorized", "unauthorised", "not authenticated", "access denied")
_ROUTE_MARKERS = ("endpoint not found", "unknown endpoint", "provider not found", "unknown provider",
                  "route not found", "unknown route", "invalid input", "invalid body", "invalid params",
                  "bad request", "input validation")

_DAMASCUS = datetime.timezone(datetime.timedelta(hours=3))       # matches the burner `spent_today` day
_UNSET = object()


# --- env, read per call (never frozen at import) -------------------------------------------------------------
def _env(env: dict | None = None) -> dict:
    return os.environ if env is None else env


def _env_int(env, name: str, default: int, lo: int, hi: int) -> int:
    """Blank, missing or non-numeric returns the default; the value is then clamped to [lo, hi]."""
    raw = _env(env).get(name)
    if raw is None:
        return default
    try:
        val = int(str(raw).strip())
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, val))


def _env_float(env, name: str, default: float, lo: float, hi: float) -> float:
    """Same as _env_int for floats. nan/inf are not usable numbers, so they fall back to the default."""
    raw = _env(env).get(name)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        val = float(str(raw).strip())
    except (TypeError, ValueError):
        return default
    if not math.isfinite(val):
        return default
    return max(lo, min(hi, val))


def monid_wait_s(env: dict | None = None) -> int:
    """Seconds handed to `monid run -w`. COS_MONID_TIMEOUT, default 60, clamp 10..90.

    The ceiling is 90 and not 600 because `monid_run_timeout_s` is this value plus 60s of slack, and cosctl.py caps
    the whole read at 150s (`MONID_READ_TIMEOUT_S`) so the stack stays under the helper's 720s. A larger wait would
    be killed by that outer cap before the CLI ever finished, and the kill would be reported as a `timeout`, which
    reads as a hang. Raise this ceiling only together with the outer cap in cosctl.py. Note the margin: at 90 the inner
    timeout is exactly 150, equal to that outer cap, so there cosctl's kill always wins and the CLI's own timeout
    classification never runs; 90 stays because it satisfies `<= 150`.
    """
    return _env_int(env, "COS_MONID_TIMEOUT", 60, 10, 90)


def monid_run_timeout_s(env: dict | None = None) -> int:
    """Outer subprocess timeout: the CLI's own wait plus 60s, so a slow poll never looks like a hang.

    Default 120, maximum 150. cosctl.py runs this whole read inside its own 150s cap (`MONID_READ_TIMEOUT_S`) to keep
    probe 60 + monid 150 + precheck 60 + pacing sleep 120 + xread 300 under the helper's 720s, so this value must never
    exceed 150:
    that is why `monid_wait_s` clamps to 10..90 and defaults to 60. Do not raise the plus-60 slack without lowering
    the wait clamp by the same amount.
    """
    return monid_wait_s(env) + 60


def min_balance(env: dict | None = None) -> float:
    """The spend floor in USD. COS_MONID_MIN_BALANCE, default 0.10, clamp 0..100."""
    return _env_float(env, "COS_MONID_MIN_BALANCE", 0.10, 0.0, 100.0)


def route_for(kind: str, env: dict | None = None) -> str:
    """The pinned AnyAPI route for one read kind, or the COS_MONID_ROUTE override when it is set."""
    override = str(_env(env).get("COS_MONID_ROUTE") or "").strip().lower()
    if override:
        return override
    return ROUTES.get(str(kind or "").strip().lower(), "")


def free_allowed(kind: str, env: dict | None = None) -> bool:
    """The $0 sft lane is OFF by default and only ever answers a profile read (decision D4)."""
    if str(kind or "").strip().lower() != "profile":
        return False
    raw = _env(env).get("COS_MONID_FREE")
    if raw is None:
        return False
    return str(raw).strip().lower() in ("1", "true", "yes", "on")


def provider_endpoint_allowed(provider: str, endpoint: str) -> bool:
    """The whole no-writes guarantee: only these four providers and these five read endpoints exist here."""
    return (str(provider or "").strip().lower() in ALLOWED_PROVIDERS
            and str(endpoint or "").strip() in ALLOWED_ENDPOINTS)


def _monid_limits(env: dict | None = None) -> tuple:
    """(max reads per rolling hour, max reads per rolling 24h). The limiter itself is cosctl's; this is for status."""
    return (_env_int(env, "COS_MONID_MAX_HOUR", 60, 1, 600),
            _env_int(env, "COS_MONID_MAX_DAY", 240, 1, 5000))


# --- pure mapping helpers -----------------------------------------------------------------------------------
def iso_utc(ts) -> str:
    """Unix seconds -> the burner path's created_at shape ('2026-12-08T12:34:56Z'); unparseable -> ''."""
    if isinstance(ts, bool) or ts is None:
        return ""
    if isinstance(ts, str):
        text = ts.strip()
        if not text:
            return ""
        try:
            ts = float(text)
        except (TypeError, ValueError):
            return ""
    if not isinstance(ts, (int, float)):
        return ""
    try:
        val = float(ts)
    except (OverflowError, TypeError, ValueError):        # 10**400 and friends
        return ""
    if not math.isfinite(val):
        return ""
    try:
        return datetime.datetime.fromtimestamp(int(val), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (OSError, OverflowError, ValueError):
        return ""


def avatar_bigger(url) -> str | None:
    """The same upsizing xclient.avatar_url does: https only, `_normal.` -> `_bigger.` once, else None."""
    if not isinstance(url, str) or not url or not url.startswith("https://"):
        return None
    if "_normal." in url:
        return url.replace("_normal.", "_bigger.", 1)
    return url


def media_rows(items) -> list:
    """Monid media[] -> the burner contract [{"kind", "src", "poster"}]. A row with nothing to show is dropped."""
    out = []
    for item in items or ():
        if not isinstance(item, dict):
            continue
        kind = str(item.get("type") or "").strip().lower()
        url = item.get("url")
        url = url.strip() if isinstance(url, str) else ""
        video = item.get("videoUrl")
        video = video.strip() if isinstance(video, str) else ""
        if not url and not video:
            continue                                      # never a half row
        if kind == "photo":
            if url:
                out.append({"kind": "photo", "src": url})
        elif kind == "gif":
            out.append({"kind": "gif", "src": video or None, "poster": url or None})
        elif kind == "video":
            out.append({"kind": "video", "src": None, "poster": url or None})
        elif url:
            out.append({"kind": "photo", "src": url})     # unknown type with a url: nothing better to say
    return out


def _first(d: dict, *keys):
    """The first key that is present and not None. 0 and '' are real values and must never fall through."""
    for key in keys:
        if key in d and d[key] is not None:
            return d[key]
    return None


def _int_or_none(v):
    """int or None. Missing stays None: a missing count must never read as 0."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, int):
        return v
    try:
        return int(float(v))
    except (TypeError, ValueError, OverflowError):
        return None


def _str_or_none(v):
    if v is None:
        return None
    text = str(v).strip()
    return text or None


def _handle(v) -> str:
    """A handle with the leading @ and surrounding blanks removed."""
    text = str(v or "").strip()
    return text.lstrip("@").strip() if text else ""


def _row(*, tweet_id: str, author: str, author_id, author_name, author_followers, author_image, text, url, lang,
         created, views, likes, replies, reposts, quotes, bookmarks, is_reply, in_reply_to, conversation, media):
    """One candidate_row in the brief's key order. `quoted`/`card`/`author_bio` are None: Monid does not carry them."""
    return {
        "tweet_id": tweet_id,
        "author": author,
        "author_id": str(author_id or ""),
        "author_name": author_name,
        "author_followers": _int_or_none(author_followers),
        "author_avatar": avatar_bigger(author_image),
        "author_bio": None,
        "text": text if isinstance(text, str) else "",
        "url": url,
        "lang": lang,
        "created_at": iso_utc(created),
        "views": _int_or_none(views),
        "likes": _int_or_none(likes),
        "replies": _int_or_none(replies),
        "reposts": _int_or_none(reposts),
        "quotes": _int_or_none(quotes),
        "bookmarks": _int_or_none(bookmarks),
        "is_reply": 1 if is_reply else 0,
        "in_reply_to_tweet_id": _str_or_none(in_reply_to),
        "conversation_id": _str_or_none(conversation),
        "media": media_rows(media),
        "quoted": None,
        "card": None,
        "links": 0,
    }


def _tweet_id_of(d) -> str:
    """`str()` of a tweet id, with only None and "" treated as missing: a numeric id of 0 is still an id."""
    raw = d.get("id") if isinstance(d, dict) else None
    return "" if raw is None else str(raw).strip()


def row_search(item) -> dict | None:
    """One /twitter.search item -> candidate_row. Dropped when the id or the author handle is missing."""
    if not isinstance(item, dict):
        return None
    tweet_id = _tweet_id_of(item)
    author = _handle(item.get("authorUsername"))
    if not tweet_id or not author:
        return None
    return _row(
        tweet_id=tweet_id, author=author, author_id=item.get("authorId"), author_name=item.get("authorName"),
        author_followers=item.get("authorFollowers"), author_image=item.get("authorImage"),
        text=item.get("text"),
        url=item.get("url") or f"https://x.com/{author}/status/{tweet_id}",
        lang=item.get("lang"), created=item.get("createdUtc"),
        views=item.get("viewCount"), likes=item.get("likeCount"), replies=item.get("replyCount"),
        reposts=item.get("retweetCount"), quotes=item.get("quoteCount"), bookmarks=item.get("bookmarkCount"),
        is_reply=item.get("inReplyToId"),
        in_reply_to=item.get("inReplyToId"), conversation=item.get("conversationId"),
        media=item.get("media"))


def row_tweet(d) -> dict | None:
    """One /twitter.tweet payload -> candidate_row. This endpoint says views/likes/retweets; both spellings work."""
    if not isinstance(d, dict):
        return None
    tweet_id = _tweet_id_of(d)
    if not tweet_id:
        return None
    author = _handle(d.get("authorHandle") or d.get("authorUsername"))
    return _row(
        tweet_id=tweet_id, author=author, author_id=d.get("authorId"), author_name=d.get("authorName"),
        author_followers=d.get("authorFollowers"), author_image=d.get("authorImage"),
        text=d.get("text"),
        url=d.get("url") or (f"https://x.com/{author}/status/{tweet_id}" if author else ""),
        lang=d.get("lang"), created=d.get("createdUtc"),
        views=_first(d, "views", "viewCount"), likes=_first(d, "likes", "likeCount"),
        replies=_first(d, "replies", "replyCount"), reposts=_first(d, "retweets", "retweetCount"),
        quotes=_first(d, "quotes", "quoteCount"), bookmarks=_first(d, "bookmarks", "bookmarkCount"),
        is_reply=d.get("inReplyToId"),
        in_reply_to=d.get("inReplyToId"), conversation=d.get("conversationId"),
        media=d.get("media"))


def row_user_post(t) -> dict | None:
    """One /twitter.user_posts item -> candidate_row. This endpoint carries no followers: None, on purpose (D6)."""
    if not isinstance(t, dict):
        return None
    tweet_id = _tweet_id_of(t)
    if not tweet_id:
        return None
    author = _handle(t.get("authorHandle") or t.get("authorUsername"))
    return _row(
        tweet_id=tweet_id, author=author, author_id=t.get("authorId"), author_name=t.get("authorName"),
        author_followers=None,                               # absent upstream; the mirror maps fill it later
        author_image=t.get("authorImage"),
        text=t.get("text"),
        url=t.get("url") or (f"https://x.com/{author}/status/{tweet_id}" if author else ""),
        lang=t.get("lang"), created=t.get("createdUtc"),
        views=_first(t, "views", "viewCount"), likes=_first(t, "likes", "likeCount"),
        replies=_first(t, "replies", "replyCount"), reposts=_first(t, "retweets", "retweetCount"),
        quotes=_first(t, "quotes", "quoteCount"), bookmarks=_first(t, "bookmarks", "bookmarkCount"),
        is_reply=t.get("isReply"),
        in_reply_to=t.get("inReplyToId"), conversation=t.get("conversationId"),
        media=t.get("media"))


def profile_row(d) -> dict | None:
    """One /twitter.profile payload -> the shape xclient.fetch_profile returns (not a candidate row)."""
    if not isinstance(d, dict):
        return None
    return {
        "id": str(d.get("id") or ""),
        "username": str(d.get("handle") or d.get("username") or "").strip(),
        "display_name": d.get("displayName"),
        "bio": d.get("bio"),
        "followers": _int_or_none(d.get("followers")),
        "following": _int_or_none(d.get("following")),
        "protected": bool(d.get("private")),
        "avatar": avatar_bigger(d.get("avatarUrl")),
        "location": d.get("location"),
        "tweets": _int_or_none(d.get("tweets")),
        "verified": d.get("verified"),
    }


def slim(payload, cap: int = 20):
    """The printed copy is capped, the saved copy never is. A list keeps its order and its rows whole."""
    if isinstance(payload, list):
        return payload[:cap]
    return payload


# --- the shared handoff and the usage log -------------------------------------------------------------------
def save_full(payload: dict) -> bool:
    """Write the full untruncated payload to the SHARED state/last-xread.json, atomically (.part + fsync + replace).

    Same idiom and same guarantees as xread.py: a reader never sees half a file, ensure_ascii=True so a lone
    surrogate in post text is escaped rather than fatal, and a disk error costs the file, never the read.
    """
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = LAST_PATH.with_name(f".{LAST_PATH.name}.part-{os.getpid()}")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, default=str, ensure_ascii=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, LAST_PATH)
        return True
    except (OSError, ValueError, TypeError) as e:
        try:
            print(f"(last-xread.json not saved: {type(e).__name__})", file=sys.stderr)
        except OSError:
            pass
        return False


def _load_log(path) -> list:
    """The usage log as a list of dicts. Missing, unreadable or non-list JSON reads as empty (never raises)."""
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return []
    if not isinstance(raw, list):
        return []
    return [row for row in raw if isinstance(row, dict)]


def _write_log(path, hist: list) -> None:
    """Atomic part-file + fsync + replace, the idiom xread.save_full and cosctl._save_hist already use."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.part-{os.getpid()}")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(hist, f, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def log_run(kind: str, arg: str, source: str, *, endpoint: str | None = None, route: str | None = None,
            rows: int = 0, cost_usd: float | None = None, run_id: str | None = None,
            now_fn=time.time) -> None:
    """Append one usage row to state/monid-runs.json, keeping the newest 500. Never resets, never raises.

    Cost is null for the $0 sft lane (and for a run that reported no charge), a float otherwise, so Ali can add the
    spend up without a second API call. Best effort on purpose: a full disk must not cost a read that was paid for.
    """
    try:
        entry = {
            "at": datetime.datetime.fromtimestamp(float(now_fn()), datetime.timezone.utc)
                    .strftime("%Y-%m-%dT%H:%M:%SZ"),
            "kind": str(kind or "")[:40],
            "arg": str(arg or "")[:200],
            "source": str(source or ""),
            "endpoint": endpoint,
            "route": route,
            "rows": _int_or_none(rows) or 0,
            "cost_usd": (round(float(cost_usd), 8)
                         if isinstance(cost_usd, (int, float)) and not isinstance(cost_usd, bool) else None),
            "run_id": run_id,
        }
        hist = _load_log(RUNS_LOG)
        hist.append(entry)
        _write_log(RUNS_LOG, hist[-RUNS_CAP:])
    except (OSError, ValueError, TypeError):
        return


def _log_receipt(kind, arg, receipt, rows, source, endpoint, route, cost=_UNSET) -> None:
    """Log one read, but only when a run really happened (a receipt with a run id): that is what was charged."""
    if not (isinstance(receipt, dict) and _run_id(receipt)):
        return
    log_run(kind, arg, source, endpoint=endpoint, route=route, rows=rows,
            cost_usd=(_cost_of(receipt) if cost is _UNSET else cost), run_id=_run_id(receipt))


# --- monid plumbing -----------------------------------------------------------------------------------------
def _allowed_argv(argv) -> bool:
    """Only `monid run` and `monid balance` may ever be built. A write subcommand cannot be reached from here."""
    return (isinstance(argv, (list, tuple)) and len(argv) >= 2
            and str(argv[0]) == "monid" and str(argv[1]) in ALLOWED_SUBCOMMANDS)


def _exec(argv, *, timeout: int, env: dict | None = None, runner=None) -> tuple:
    """Run one monid command, never raising: returns (rc, stdout, stderr).

    `runner` is the offline seam: called as runner(argv) and returning .returncode/.stdout/.stderr, exactly like
    subprocess.CompletedProcess, so every do_* and main() can be driven with no CLI and no network.
    rc 127 means "not on PATH", rc 124 means "timed out" (the run may still finish and be billed server-side).
    """
    if not _allowed_argv(argv):
        raise ValueError(f"monid subcommand not allowed: {list(argv or ())[:2]}")
    if runner is not None:
        result = runner(list(argv))
        rc = getattr(result, "returncode", 1)
        try:
            rc = int(rc)
        except (TypeError, ValueError):
            rc = 1
        out = getattr(result, "stdout", "") or ""
        err = getattr(result, "stderr", "") or ""
        return rc, str(out), str(err)
    child_env = None if env is None else {**os.environ, **{str(k): str(v) for k, v in env.items()}}
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, errors="replace", timeout=timeout,
                              env=child_env)
    except FileNotFoundError:
        return 127, "", "monid CLI not found on PATH"
    except subprocess.TimeoutExpired:
        return 124, "", f"monid timed out after {timeout}s"
    except OSError as e:
        return 125, "", f"monid could not start: {type(e).__name__}: {e}"
    return int(proc.returncode), proc.stdout or "", proc.stderr or ""


def _short(text, limit: int = 120) -> str:
    """The first non-empty line, whitespace collapsed, cut to `limit`: one line, never a traceback dump."""
    for line in str(text or "").splitlines():
        line = " ".join(line.split())
        if line:
            return line[:limit]
    return ""


def _parse_receipt(text):
    """The run receipt from stdout, or None. `-j` prints one JSON object; notice lines are tolerated.

    Only a dict that looks like a run (runId/run_id/status) counts: a bare body printed by a CLI without `-j` must
    not be mistaken for a receipt, because that would hand `output` back as None and blame the payload shape.
    """
    raw = (text or "").strip()
    if not raw:
        return None

    def _is_receipt(obj):
        return isinstance(obj, dict) and bool(obj.get("runId") or obj.get("run_id") or obj.get("status"))

    try:
        obj = json.loads(raw)
        return obj if _is_receipt(obj) else None
    except ValueError:
        pass
    best = None
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if _is_receipt(obj):
            best = obj
    return best


def _cost_of(receipt) -> float | None:
    """What the run was charged, in USD, from the receipt. Never the price card: only the charge counts."""
    if not isinstance(receipt, dict):
        return None
    cost = receipt.get("cost")
    if isinstance(cost, (int, float)) and not isinstance(cost, bool):
        return round(float(cost), 8)
    if isinstance(cost, dict):
        val = _usd(cost.get("value"))
        if val is not None:
            return round(val, 8)
    billing = receipt.get("billing")
    if isinstance(billing, dict):
        reported = billing.get("reportedCost")
        if isinstance(reported, dict):
            val = _usd(reported.get("value"))
            if val is not None:
                return round(val / 1_000_000.0 if str(reported.get("unit") or "").upper() == "MICRO_DOLLAR"
                             else val, 8)
    return None


def _run_id(receipt) -> str | None:
    if not isinstance(receipt, dict):
        return None
    return _str_or_none(receipt.get("runId") or receipt.get("run_id") or receipt.get("id"))


def _usd(v) -> float | None:
    """A USD amount out of a number, a {"value": n} wrapper or a "$1.23" string; None when it is not one."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        val = float(v)
        return val if math.isfinite(val) else None
    if isinstance(v, dict):
        return _usd(v.get("value") if "value" in v else v.get("amount"))
    if isinstance(v, str):
        text = v.replace("$", "").replace(",", "").strip()
        try:
            val = float(text)
        except ValueError:
            return None
        return val if math.isfinite(val) else None
    return None


def _empty_payload(v) -> bool:
    return v is None or v == "" or v == [] or v == {}


def _fail(err_class: str, message: str, receipt=None) -> tuple:
    """A failure triple: (receipt-with-class, None payload, one-line reason).

    The class and `billed` travel on the receipt because the frozen 3-tuple has no other slot for them; `main` reads
    them from there and prints {"error": <reason>, "error_class": <class>, "billed": <bool>}.

    `billed` is True whenever a run receipt came back, whatever its status: the run existed, so the read may already
    have been charged and a burner read must not be spent on it. False only when no run was ever recorded.
    """
    rec = dict(receipt) if isinstance(receipt, dict) else {}
    rec["error_class"] = err_class if err_class in ERROR_CLASSES else "bad_output"
    rec["billed"] = receipt is not None
    return rec, None, _short(message, 300)


def _classify_no_receipt(rc: int, out: str, err: str) -> tuple:
    """Pick the error_class for a non-zero exit that produced no run receipt."""
    text = f"{err}\n{out}".lower()
    if any(marker in text for marker in _BALANCE_MARKERS):
        # Money, not transport: the wallet is empty or the CLI was billed and refused. Terminal (class `money`), so a
        # burner read is never spent on it; nothing was charged to the wallet by this attempt, so `billed` is False.
        return "money", f"monid has no balance for this read: {_short(err or out)}"
    if any(marker in text for marker in _AUTH_MARKERS):
        return "auth", f"monid could not authenticate: {_short(err or out)}"
    if any(marker in text for marker in _ROUTE_MARKERS):
        return "route_error", f"monid rejected the endpoint, route or input: {_short(err or out)}"
    return "transport", f"monid run exited {rc}"


def call_monid(provider: str, endpoint: str, body: dict, *, wait_s: int,
               env: dict | None = None, runner=None) -> tuple:
    """One monid endpoint run. Returns (receipt, payload, error).

    `receipt` is the CLI's run object (cost, runId, status, providerResponse) or a dict carrying only
    `error_class` when the run never happened; `payload` is the receipt's `output`; `error` is one line or None.
    Any provider/endpoint pair outside the allowlist is refused before a process is built.
    """
    if not provider_endpoint_allowed(provider, endpoint):
        return _fail("route_error", f"monid read {endpoint} on {provider} is not on the allowlist")
    # The fallback is 90, not the old 120: the timeout below is wait + 60, and 90 + 60 is exactly the 150s ceiling
    # cosctl.py puts on the whole read, so that ceiling holds even when a caller hands in a non-numeric `wait_s`.
    wait = int(wait_s) if isinstance(wait_s, (int, float)) and not isinstance(wait_s, bool) else 90
    argv = ["monid", "run", "-p", str(provider), "-e", str(endpoint), "-i",
            json.dumps(body or {}, ensure_ascii=True), "-w", str(wait), "-j"]
    rc, out, err = _exec(argv, timeout=wait + 60, env=env, runner=runner)

    if rc == 127:
        return _fail("not_installed", "monid CLI not found on PATH")
    if rc == 124:
        return _fail("timeout", f"monid run timed out after {wait + 60}s")

    receipt = _parse_receipt(out)
    if receipt is not None:
        status = str(receipt.get("status") or "").strip().upper()
        payload = receipt.get("output")
        if payload is None:
            payload = receipt.get("response") if "response" in receipt else receipt.get("body")
        http = None
        provider_response = receipt.get("providerResponse")
        if isinstance(provider_response, dict):
            http = _int_or_none(provider_response.get("httpStatus"))
        detail = _short(receipt.get("error") or receipt.get("message") or err, 120)

        if status in ("FAILED", "ERROR", "CANCELLED"):
            # Never treated as data, even when a partial output came back: a failed run's body is not a read. Risk 3
            # of the brief: this stays one class so cosctl's routing table is fixed, and the cost is logged whenever
            # a receipt exists, which is what makes a charged failure visible instead of silent. `_fail` marks it
            # `billed: true`, which is what keeps `auto` from spending a burner read on an already-charged run.
            return _fail("run_failed", f"monid run {status.lower()}{': ' + detail if detail else ''}", receipt)
        elif status in ("STARTED", "RUNNING", "PENDING", "QUEUED"):
            # Still in flight after the CLI's own wait: the run may yet complete and be billed, so this is terminal
            # `timeout` (never a fallback), exactly like TIMED_OUT below.
            return _fail("timeout", f"monid run still {status.lower()} after {wait}s, so it may still complete "
                                    f"and be billed", receipt)
        elif status in ("TIMED_OUT", "STOPPED"):
            # The run existed and may have been billed: terminal, so a burner read cannot double the cost.
            return _fail("timeout", f"monid run ended {status}", receipt)
        elif status == "BLOCKED":
            controls = receipt.get("controls")
            which = ""
            if isinstance(controls, list) and controls and isinstance(controls[0], dict):
                which = str(controls[0].get("controlType") or "")
            # No "nothing charged" claim here: the receipt path stamps `billed: true`, and cosctl appends its own
            # "already billed" note at the call site, so the claim would contradict the flag on the same line.
            return _fail("run_failed", f"monid run was BLOCKED ({which or 'workspace control'})", receipt)
        elif status not in ("COMPLETED", "SUCCEEDED", "SUCCESS", ""):
            return _fail("run_failed", f"monid run ended {status}", receipt)

        if http is not None and http >= 500:
            return _fail("run_failed", f"monid provider answered {http}{': ' + detail if detail else ''}", receipt)
        if http is not None and http >= 400:
            return _fail("route_error", f"monid provider rejected the request ({http})"
                                        f"{': ' + detail if detail else ''}", receipt)
        if _empty_payload(payload):
            return _fail("empty_payload", "monid run COMPLETED with no output", receipt)
        return receipt, payload, None

    if rc == 0:
        return _fail("bad_output", "monid run printed an output that is not a run receipt")
    err_class, message = _classify_no_receipt(rc, out, err)
    return _fail(err_class, message)


def balance_usd(env: dict | None = None) -> float | None:
    """Current wallet balance in USD from `monid balance --json` (free), or None when it cannot be read.

    Free is the point: this is the floor check's only input, and `x status` calls it too.
    """
    if not _allowed_argv(["monid", "balance", "--json"]):
        return None
    rc, out, err = _exec(["monid", "balance", "--json"], timeout=60, env=env)
    if rc != 0:
        return None
    raw = (out or "").strip()
    if not raw:
        return None
    try:
        obj = json.loads(raw)
    except ValueError:
        obj = _parse_receipt(out)
    if not isinstance(obj, dict):
        return None
    for key in ("balance", "walletBalance", "available", "amount", "balance_usd"):
        val = _usd(obj.get(key))
        if val is not None:
            return val
    for holder in ("wallet", "workspace", "account"):
        inner = obj.get(holder)
        if isinstance(inner, dict):
            for key in ("balance", "available", "amount"):
                val = _usd(inner.get(key))
                if val is not None:
                    return val
    return None


# --- the reads ----------------------------------------------------------------------------------------------
def _meta(endpoint: str, route: str, source: str, *, receipt=None, error_class: str | None = None) -> dict:
    """The per-read metadata every do_* returns. error_class and billed are extra keys the frozen four cannot carry.

    `billed` means "a run receipt came back, so this read may already have been charged". `_fail` stamps it explicitly
    on the triple it returns, so that stamp wins; a raw receipt carries no such key, and there `billed` is derived
    from the receipt itself (any key at all means a receipt exists). Reading only `rec.get("billed")` printed
    billed:false for a real receipt that then failed a shape check, which is the case G1 caught.
    """
    rec = receipt if isinstance(receipt, dict) else {}
    billed = rec.get("billed") if isinstance(rec.get("billed"), bool) else bool(rec)
    return {"cost_usd": _cost_of(rec), "run_id": _run_id(rec), "endpoint": endpoint, "route": route,
            "source": source, "error_class": error_class, "billed": billed}


def _failed(endpoint, route, source, receipt, error, err_class=None) -> tuple:
    """(None payload, meta, reason) with the class taken from the receipt when call_monid recorded one."""
    rec = receipt if isinstance(receipt, dict) else {}
    cls = err_class or _str_or_none(rec.get("error_class")) or "bad_output"
    return None, _meta(endpoint, route, source, receipt=rec, error_class=cls), _short(error, 300)


def _data_of(payload):
    """The endpoint's own object from a run output: `data` (the documented shape), else the payload itself."""
    if isinstance(payload, dict):
        inner = payload.get("data")
        return inner if isinstance(inner, dict) else payload
    return None


def _items_of(payload, kind: str):
    """The item list from a search/posts output, or None when the shape is not one we understand."""
    keys = {"search": ("items", "tweets", "results"), "posts": ("tweets", "items", "results")}.get(kind,
                                                                                                  ("items",))
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if not isinstance(payload, dict):
        return None
    for holder in (payload.get("data"), payload):
        if isinstance(holder, list):
            return [item for item in holder if isinstance(item, dict)]
        if isinstance(holder, dict):
            for key in keys:
                if isinstance(holder.get(key), list):
                    # Same item check as every other branch, so `bad_rows` counts real rows, not junk.
                    return [item for item in holder[key] if isinstance(item, dict)]
    return None


def do_search(query: str, *, env=None, runner=None) -> tuple:
    """A keyword search on /twitter.search. One paid read; 0 rows is data, not a failure."""
    endpoint, route, source = "/twitter.search", route_for("search", env), "monid"
    text = str(query or "").strip()
    if not text:
        return None, _meta(endpoint, route, source, error_class="bad_output"), "search needs a non-empty query"
    receipt, payload, err = call_monid("anyapi", endpoint, {"query": text, "route": route},
                                       wait_s=monid_wait_s(env), env=env, runner=runner)
    if err:
        _log_receipt("search", text, receipt, 0, source, endpoint, route)
        return _failed(endpoint, route, source, receipt, err)
    items = _items_of(payload, "search")
    if items is None:
        return _failed(endpoint, route, source, receipt, "monid search payload has no items list", "bad_output")
    rows = [row for row in (row_search(item) for item in items) if row]
    if items and not rows:
        _log_receipt("search", text, receipt, 0, source, endpoint, route)
        return _failed(endpoint, route, source, receipt,
                       f"monid search returned {len(items)} items and no usable row", "bad_rows")
    _log_receipt("search", text, receipt, len(rows), source, endpoint, route)
    return rows, _meta(endpoint, route, source, receipt=receipt), None


def do_profile(handle: str, *, env=None, runner=None) -> tuple:
    """One profile read. The $0 sft lane answers first only when COS_MONID_FREE is on (decision D4)."""
    endpoint, route, source = "/twitter.profile", route_for("profile", env), "monid"
    who = _handle(handle)
    if not who:
        return None, _meta(endpoint, route, source, error_class="bad_output"), "profile needs a handle"
    wait = monid_wait_s(env)

    if free_allowed("profile", env):
        frec, fpay, ferr = call_monid("sft", "/free/x/profile", {"handle": who}, wait_s=wait, env=env,
                                      runner=runner)
        if not ferr:
            prof = profile_row(_data_of(fpay))
            if prof and prof.get("username"):
                _log_receipt("profile", who, frec, 1, "sft/free", "/free/x/profile", "free", cost=None)
                meta = _meta("/free/x/profile", "free", "sft/free")
                meta["run_id"] = _run_id(frec)
                return prof, meta, None
        # Nothing usable and nothing charged: the paid lane still gets its own try. A free lane that did produce a
        # receipt is logged too, so a burst of sft failures is visible in the usage log.
        if ferr:
            _log_receipt("profile", who, frec, 0, "sft/free", "/free/x/profile", "free", cost=None)

    receipt, payload, err = call_monid("anyapi", endpoint, {"handle": who, "route": route},
                                       wait_s=wait, env=env, runner=runner)
    if err:
        _log_receipt("profile", who, receipt, 0, source, endpoint, route)
        return _failed(endpoint, route, source, receipt, err)
    if isinstance(payload, dict) and "data" in payload and not isinstance(payload.get("data"), dict):
        _log_receipt("profile", who, receipt, 0, source, endpoint, route)
        return _failed(endpoint, route, source, receipt, "monid profile run returned no data object",
                       "empty_payload")
    prof = profile_row(_data_of(payload))
    if not prof or not str(prof.get("username") or "").strip():
        _log_receipt("profile", who, receipt, 0, source, endpoint, route)
        return _failed(endpoint, route, source, receipt, "monid profile payload has no handle", "bad_output")
    _log_receipt("profile", who, receipt, 1, source, endpoint, route)
    return prof, _meta(endpoint, route, source, receipt=receipt), None


def do_posts(handle: str, *, env=None, runner=None) -> tuple:
    """One timeline read on /twitter.user_posts. ONE paid read: no hidden profile read (decision D6)."""
    endpoint, route, source = "/twitter.user_posts", route_for("posts", env), "monid"
    who = _handle(handle)
    if not who:
        return None, _meta(endpoint, route, source, error_class="bad_output"), "posts needs a handle"
    receipt, payload, err = call_monid("anyapi", endpoint, {"handle": who, "route": route},
                                       wait_s=monid_wait_s(env), env=env, runner=runner)
    if err:
        _log_receipt("posts", who, receipt, 0, source, endpoint, route)
        return _failed(endpoint, route, source, receipt, err)
    items = _items_of(payload, "posts")
    if items is None:
        return _failed(endpoint, route, source, receipt, "monid posts payload has no tweets list", "bad_output")
    rows = [row for row in (row_user_post(item) for item in items) if row]
    if items and not rows:
        _log_receipt("posts", who, receipt, 0, source, endpoint, route)
        return _failed(endpoint, route, source, receipt,
                       f"monid posts returned {len(items)} items and no usable row", "bad_rows")
    _log_receipt("posts", who, receipt, len(rows), source, endpoint, route)
    return rows, _meta(endpoint, route, source, receipt=receipt), None


def do_tweet(arg: str, *, env=None, runner=None) -> tuple:
    """One post by numeric id or status URL. Returns the single row, not a list (brief section 3.2)."""
    endpoint, route, source = "/twitter.tweet", route_for("tweet", env), "monid"
    raw = str(arg or "").strip()
    if "/status/" in raw:
        url = raw.split("?")[0].split("#")[0]
    elif raw.isdigit():
        url = f"https://x.com/i/status/{raw}"
    else:
        return (None, _meta(endpoint, route, source, error_class="bad_output"),
                "tweet read needs the numeric id or a status URL")
    receipt, payload, err = call_monid("anyapi", endpoint, {"url": url, "route": route},
                                       wait_s=monid_wait_s(env), env=env, runner=runner)
    if err:
        _log_receipt("tweet", raw, receipt, 0, source, endpoint, route)
        return _failed(endpoint, route, source, receipt, err)
    if isinstance(payload, dict) and "data" in payload and not isinstance(payload.get("data"), dict):
        _log_receipt("tweet", raw, receipt, 0, source, endpoint, route)
        return _failed(endpoint, route, source, receipt, "monid tweet run returned no data object", "empty_payload")
    row = row_tweet(_data_of(payload))
    if not row:
        _log_receipt("tweet", raw, receipt, 0, source, endpoint, route)
        return _failed(endpoint, route, source, receipt, "monid tweet payload has no usable row", "bad_rows")
    _log_receipt("tweet", raw, receipt, 1, source, endpoint, route)
    return row, _meta(endpoint, route, source, receipt=receipt), None


# --- status (free: no X read, no spend, never fails) ---------------------------------------------------------
def _read_stamps(path) -> list:
    """The read timestamps in cosctl's limiter file, finite floats only. Anything else reads as empty."""
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return []
    if not isinstance(raw, list):
        return []
    out = []
    for stamp in raw:
        if isinstance(stamp, bool) or not isinstance(stamp, (int, float)):
            continue
        try:
            val = float(stamp)
        except (OverflowError, TypeError, ValueError):
            continue
        if math.isfinite(val):
            out.append(val)
    return out


def _parse_at(v):
    """An ISO-8601 usage-log timestamp with a timezone, or None."""
    text = str(v or "").strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        when = datetime.datetime.fromisoformat(text)
    except ValueError:
        return None
    return when if when.tzinfo is not None else when.replace(tzinfo=datetime.timezone.utc)


def status_payload(*, env=None, balance_fn=None, now_fn=time.time, log_path: Path = RUNS_LOG) -> dict:
    """The monid half of `x status` (brief section 5.4). Free, and it never fails: unknown is a state, not an error.

    reads_hour/reads_day come from cosctl's rolling limiter file; reads_today/spend_today_usd from this module's
    usage log on the Damascus calendar day, so they compare with the burner `spent_today`.
    """
    out = {"state": "unknown", "balance_usd": None, "min_balance_usd": None,
           "reads_hour": 0, "max_hour": None, "reads_day": 0, "max_day": None,
           "reads_today": 0, "spend_today_usd": 0.0, "free_tier": False,
           "default_routes": {}, "error": None}
    try:
        now = float(now_fn())
        max_hour, max_day = _monid_limits(env)
        out["max_hour"], out["max_day"] = max_hour, max_day
        out["min_balance_usd"] = min_balance(env)
        out["free_tier"] = free_allowed("profile", env)
        out["default_routes"] = {kind: route_for(kind, env) for kind in ROUTES}

        stamps = _read_stamps(MONID_READS)
        out["reads_hour"] = sum(1 for stamp in stamps if 0 <= now - stamp < 3600)
        out["reads_day"] = sum(1 for stamp in stamps if 0 <= now - stamp < 86400)

        today = datetime.datetime.fromtimestamp(now, _DAMASCUS).date()
        reads, spend = 0, 0.0
        for row in _load_log(log_path):
            when = _parse_at(row.get("at"))
            if when is None or when.astimezone(_DAMASCUS).date() != today:
                continue
            reads += 1
            cost = row.get("cost_usd")
            if isinstance(cost, (int, float)) and not isinstance(cost, bool) and math.isfinite(float(cost)):
                spend += float(cost)
        out["reads_today"], out["spend_today_usd"] = reads, round(spend, 6)

        bal = (balance_fn or (lambda: balance_usd(env)))()
        if isinstance(bal, (int, float)) and not isinstance(bal, bool) and math.isfinite(float(bal)):
            out["state"], out["balance_usd"] = "ok", round(float(bal), 6)
        else:
            out["state"] = "unknown"
            out["error"] = "monid balance --json did not return a balance"
    except Exception as e:                                # noqa: BLE001 - status must never fail a caller
        out["state"] = "unknown"
        out["error"] = _short(f"{type(e).__name__}: {e}", 120) or "monid status could not be read"
    return out


# --- entry point --------------------------------------------------------------------------------------------
def _note(line: str) -> None:
    """A stderr note. stderr can be closed; that must never cost a read that was already paid for."""
    try:
        print(line, file=sys.stderr)
    except OSError:
        pass


def _cost_str(cost) -> str:
    if isinstance(cost, (int, float)) and not isinstance(cost, bool):
        return f"${float(cost):.5f}"
    return "n/a"


def _main(a: list) -> int:
    args = list(a or [])
    kind = str(args[0]).strip() if args else ""
    arg = " ".join(str(x) for x in args[1:]).strip()
    if kind in ("--selfcheck", "selfcheck"):
        return selfcheck()
    if kind == "status":
        print(json.dumps(status_payload(), default=str, ensure_ascii=True))
        return 0
    if kind not in ("search", "profile", "posts", "tweet"):
        print(json.dumps({"error": f"unknown read {kind!r}", "error_class": "bad_output", "billed": False},
                         ensure_ascii=True))
        return 0
    fn = {"search": do_search, "profile": do_profile, "posts": do_posts, "tweet": do_tweet}[kind]
    payload, meta, err = fn(arg)
    err_class = meta.get("error_class") if isinstance(meta, dict) else None
    if payload is None and not err:
        err, err_class = "monid read returned no payload", err_class or "bad_output"
    if err or err_class:
        # xread.py's contract: a failure is a payload with exit 0, so cosctl.py routes on the class, not the code.
        # `billed` is the second half of that decision: a run that may already be charged is never worth a fallback.
        print(json.dumps({"error": str(err or "monid read failed")[:300],
                          "error_class": err_class or "bad_output",
                          "billed": bool(meta.get("billed")) if isinstance(meta, dict) else False},
                         ensure_ascii=True))
        return 0

    rows = len(payload) if isinstance(payload, list) else 1
    if kind in ("search", "posts"):
        wrapper = {"left_before": None, "source": "monid", "rows": rows, "result": slim(payload, 20)}
    else:
        wrapper = {"left_before": None, "source": "monid", "result": payload}
    # full copy first (every row, every field, nonce-bound), then the capped stdout copy xread.py also prints
    save_full({"left_before": None, "source": "monid", "kind": kind,
               "nonce": os.environ.get("COS_XREAD_NONCE"),
               "cost_usd": meta.get("cost_usd"), "run_id": meta.get("run_id"),
               "result": payload})
    print(json.dumps(wrapper, default=str, ensure_ascii=True)[:12000])
    _note(NOTE_READ.format(kind=kind, rows=rows, cost=_cost_str(meta.get("cost_usd")),
                           run=meta.get("run_id") or "-"))
    if kind in ("search", "posts") and rows == 0:
        _note(NOTE_EMPTY.format(kind=kind))
    return 0


def main(a: list) -> int:
    """Dispatch one read. Exit 0 for a success AND for a failure payload (the payload is the signal)."""
    try:
        return _main(a)
    except Exception as e:                                # noqa: BLE001 - message only, never a traceback
        print(json.dumps({"error": f"{type(e).__name__}: {str(e)[:200]}", "error_class": "bad_output",
                          "billed": False}, ensure_ascii=True))
        return 0


# --- offline selfcheck (cases m1-m11 of the brief, section 8) ------------------------------------------------
def _norm(s: str) -> str:
    """Source text normalised for the refusal-text check: quote characters and line wrapping cannot hide a reword."""
    text = str(s or "")
    text = text.replace('f"', '"').replace("f'", "'")
    text = text.replace('"', "").replace("'", "")
    return " ".join(text.split())


def selfcheck() -> int:
    """Offline and pure: row mapping, env parsing, budget helpers, usage log and the refusal text.

    No monid CLI, no network, no real state file. The `runner` seam feeds every do_* a fake receipt, and the module
    globals LAST_PATH / RUNS_LOG / MONID_READS are pointed at a temp dir for the duration (restored in `finally`),
    so nothing outside the temp dir is read or written.
    """
    import inspect
    import re as _re
    import tempfile

    def _ck(cond, msg):
        if not cond:
            raise AssertionError(msg)

    class _Stub:
        """subprocess.CompletedProcess lookalike: the offline seam every do_* honours."""

        def __init__(self, out="", rc=0, err=""):
            self.stdout, self.returncode, self.stderr = out, rc, err

    saved = (LAST_PATH, RUNS_LOG, MONID_READS)
    try:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            globals()["LAST_PATH"] = tmp / "last-xread.json"
            globals()["RUNS_LOG"] = tmp / "monid-runs.json"
            globals()["MONID_READS"] = tmp / "monid-reads.json"

            # m1 iso_utc: unix seconds -> the burner created_at shape, round-trippable, junk -> ""
            _ck(iso_utc(0) == "1970-01-01T00:00:00Z", f"m1 epoch -> {iso_utc(0)!r}")
            epoch = 1765026000
            got = iso_utc(epoch)
            _ck(len(got) == 20 and got.endswith("Z"), f"m1 shape -> {got!r}")
            back = datetime.datetime.strptime(got, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
            _ck(int(back.timestamp()) == epoch, f"m1 round trip -> {got!r}")
            _ck(iso_utc(float(epoch) + 0.9) == got, "m1 a float must truncate to the same second")
            _ck(iso_utc(str(epoch)) == got, "m1 a numeric string must map like the number")
            for junk in (None, "", "  ", "abc", True, [], {},
                         float("nan"), float("inf"), 10 ** 400, "1765026000.5x"):
                _ck(iso_utc(junk) == "", f"m1 {junk!r} -> {iso_utc(junk)!r}, want ''")

            # m2 avatar_bigger: _normal. -> _bigger. once, an already-bigger url unchanged, non-https -> None
            _ck(avatar_bigger("https://pbs.twimg.com/p/a_normal.jpg") == "https://pbs.twimg.com/p/a_bigger.jpg",
                "m2 _normal. was not upsized")
            _ck(avatar_bigger("https://pbs.twimg.com/p/a_normal._normal.jpg")
                == "https://pbs.twimg.com/p/a_bigger._normal.jpg", "m2 only one suffix may be replaced")
            _ck(avatar_bigger("https://pbs.twimg.com/p/a_bigger.jpg") == "https://pbs.twimg.com/p/a_bigger.jpg",
                "m2 an already bigger url must be unchanged")
            for bad in ("http://pbs.twimg.com/a_normal.jpg", "", None, 7, ["https://x/a_normal.jpg"]):
                _ck(avatar_bigger(bad) is None, f"m2 {bad!r} must be None, got {avatar_bigger(bad)!r}")

            # m3 media_rows: photo/gif/video/unknown, and everything with nothing to show is dropped
            photo = {"type": "photo", "url": "https://pbs.twimg.com/media/p.jpg"}
            gif = {"type": "gif", "url": "https://pbs.twimg.com/t.jpg", "videoUrl": "https://video.twimg.com/g.mp4"}
            video = {"type": "video", "url": "https://pbs.twimg.com/v.jpg", "videoUrl": "https://video.twimg.com/v.mp4"}
            _ck(media_rows([photo]) == [{"kind": "photo", "src": "https://pbs.twimg.com/media/p.jpg"}],
                f"m3 photo -> {media_rows([photo])!r}")
            _ck(media_rows([gif]) == [{"kind": "gif", "src": "https://video.twimg.com/g.mp4",
                                       "poster": "https://pbs.twimg.com/t.jpg"}], f"m3 gif -> {media_rows([gif])!r}")
            _ck(media_rows([video]) == [{"kind": "video", "src": None, "poster": "https://pbs.twimg.com/v.jpg"}],
                f"m3 video -> {media_rows([video])!r}")
            _ck(media_rows([{"type": "weird", "url": "https://x/z.jpg"}])
                == [{"kind": "photo", "src": "https://x/z.jpg"}], f"m3 unknown -> {media_rows([{'type': 'weird'}])!r}")
            _ck(media_rows([{"type": "photo"}, {"type": "gif"}, None, "x", {"url": ""}, 7]) == [],
                "m3 media with nothing to show must be dropped")
            _ck(media_rows(None) == [] and media_rows([]) == [], "m3 empty media must be []")

            # m4 row_search: the exact key set, offsets, reply flags, and the two drop rules
            item = {"id": "1234567890", "url": "https://x.com/Someone/status/1234567890", "text": "hello",
                    "authorId": "42", "authorName": "Some One", "authorUsername": "@Someone",
                    "authorImage": "https://pbs.twimg.com/profile_images/1/a_normal.jpg",
                    "authorFollowers": 1234, "createdUtc": 1765026000, "conversationId": "1234567890",
                    "inReplyToId": "99", "isReply": True, "lang": "en", "likeCount": 5, "retweetCount": 2,
                    "replyCount": 1, "quoteCount": 0, "bookmarkCount": 3, "viewCount": 400,
                    "media": [{"type": "photo", "url": "https://pbs.twimg.com/media/p.jpg"}]}
            row = row_search(item)
            _ck(isinstance(row, dict), "m4 a full search item must map")
            _ck(sorted(row) == sorted(ROW_KEYS),
                f"m4 key set drifted, symmetric difference {sorted(set(row) ^ set(ROW_KEYS))}")
            _ck(row["author"] == "Someone" and row["author_id"] == "42", f"m4 author -> {row['author']!r}")
            _ck(row["created_at"].endswith("Z") and len(row["created_at"]) == 20, f"m4 created_at {row['created_at']!r}")
            _ck(row["is_reply"] == 1 and row["in_reply_to_tweet_id"] == "99", "m4 reply flags")
            _ck((row["views"], row["likes"], row["replies"], row["reposts"], row["quotes"], row["bookmarks"])
                == (400, 5, 1, 2, 0, 3), f"m4 counts -> {[row[k] for k in ('views', 'likes', 'replies')]}")
            _ck(row["author_followers"] == 1234 and row["author_avatar"].endswith("a_bigger.jpg"), "m4 author fields")
            _ck(row["quoted"] is None and row["card"] is None and row["author_bio"] is None and row["links"] == 0,
                "m4 absent-by-design fields must be None/0")
            _ck(row["media"] == [{"kind": "photo", "src": "https://pbs.twimg.com/media/p.jpg"}], "m4 media")
            no_url = {k: v for k, v in item.items() if k != "url"}
            _ck(row_search(no_url)["url"] == "https://x.com/Someone/status/1234567890", "m4 url fallback")
            _ck(row_search({**item, "inReplyToId": None})["is_reply"] == 0, "m4 is_reply must be 0 without a parent")
            for broken in ({**item, "id": ""}, {**item, "authorUsername": ""}, {**item, "authorUsername": "@"},
                           None, "x", 7):
                _ck(row_search(broken) is None, f"m4 {broken if not isinstance(broken, dict) else 'empty id/author'}"
                                                " must drop the row")

            # m5 row_tweet / row_user_post aliases, author_followers None on a user post, and the runner seam
            tweet = {"id": "555", "text": "t", "authorHandle": "@Who", "authorId": "7", "authorName": "Who",
                     "authorImage": "https://pbs.twimg.com/a_normal.png", "authorFollowers": 9,
                     "createdUtc": 1765026000, "views": 10, "viewCount": 999, "likes": 1, "likeCount": 2,
                     "replies": 3, "replyCount": 4, "retweets": 5, "retweetCount": 6, "quotes": 7,
                     "quoteCount": 8, "bookmarks": 11, "bookmarkCount": 12, "lang": "en",
                     "conversationId": "555", "inReplyToId": None}
            one = row_tweet(tweet)
            _ck(sorted(one) == sorted(ROW_KEYS), "m5 row_tweet key set drifted")
            _ck((one["views"], one["likes"], one["replies"], one["reposts"], one["quotes"], one["bookmarks"])
                == (10, 1, 3, 5, 7, 11), "m5 /twitter.tweet names must win over the aliases")
            _ck(one["author"] == "Who" and one["is_reply"] == 0, f"m5 tweet author/reply -> {one['author']!r}")
            alias = row_tweet({"id": "556", "likeCount": 4, "retweetCount": 5, "replyCount": 6, "quoteCount": 7,
                               "bookmarkCount": 8, "authorUsername": "Other"})
            _ck((alias["likes"], alias["reposts"], alias["replies"], alias["quotes"], alias["bookmarks"])
                == (4, 5, 6, 7, 8), "m5 the count aliases must be read when the primary name is absent")
            _ck(alias["author"] == "Other" and alias["author_followers"] is None, "m5 authorUsername alias")
            _ck(row_tweet({"id": ""}) is None and row_tweet(None) is None, "m5 a tweet without an id must drop")
            post = {"id": "557", "text": "u", "authorHandle": "Who", "authorFollowers": 77, "views": 3, "likes": 2,
                    "replies": 1, "retweets": 4, "quotes": 0, "bookmarks": 0, "isReply": 1, "inReplyToId": "1",
                    "conversationId": "557", "createdUtc": 1765026000,
                    "media": [{"type": "photo", "url": "https://pbs.twimg.com/media/u.jpg"}]}
            up = row_user_post(post)
            _ck(sorted(up) == sorted(ROW_KEYS), "m5 row_user_post key set drifted")
            _ck(up["author_followers"] is None, "m5 user_posts must leave author_followers None (decision D6)")
            _ck(up["is_reply"] == 1 and up["in_reply_to_tweet_id"] == "1", "m5 user_posts reply flags")
            _ck(up["views"] == 3 and up["reposts"] == 4, "m5 user_posts counts")
            _ck(row_user_post({"id": ""}) is None and row_user_post(None) is None, "m5 a post without an id must drop")
            receipt = {"runId": "run-1", "status": "COMPLETED", "output": {"data": {"tweets": [post]}},
                       "cost": {"value": 0.00039}}
            calls = []

            def _posts_runner(argv):
                calls.append(list(argv))
                return _Stub(json.dumps(receipt))

            posts, meta, perr = do_posts("Who", env={}, runner=_posts_runner)
            _ck(perr is None and meta["error_class"] is None, f"m5 do_posts error -> {perr!r}")
            _ck(len(calls) == 1, f"m5 do_posts must spend ONE read, got {len(calls)}")
            _ck("/twitter.user_posts" in calls[0] and "/twitter.profile" not in " ".join(calls[0]),
                f"m5 do_posts must not resolve the profile first: {calls[0]}")
            _ck(len(posts) == 1 and posts[0]["tweet_id"] == "557", f"m5 do_posts rows -> {posts!r}")
            logged = _load_log(RUNS_LOG)
            _ck(len(logged) == 1 and logged[0]["kind"] == "posts" and logged[0]["route"] == "giraffe",
                f"m5 the read must be logged once: {logged!r}")

            # m6 profile_row: the fetch_profile shape, not a row
            prof = profile_row({"id": 77, "handle": "Ali_Homsi", "displayName": "Ali", "bio": "b", "followers": 1312,
                                "following": 1191, "tweets": 5024, "verified": True, "private": None,
                                "avatarUrl": "https://pbs.twimg.com/p/a_normal.jpg", "location": "Hamburg"})
            _ck(sorted(prof) == sorted(PROFILE_KEYS), f"m6 key set drifted {sorted(set(prof) ^ set(PROFILE_KEYS))}")
            _ck(prof["username"] == "Ali_Homsi" and prof["id"] == "77", f"m6 identity -> {prof!r}")
            _ck(prof["protected"] is False and prof["avatar"].endswith("a_bigger.jpg"), "m6 protected/avatar")
            _ck(profile_row({"private": True})["protected"] is True, "m6 a private account must be protected")
            _ck(profile_row(None) is None and profile_row("x") is None, "m6 a non-dict must map to None")

            # m7 every env var: blank, junk, negative, huge, and the clamps
            _ck((monid_wait_s({}), monid_run_timeout_s({})) == (60, 120), "m7 defaults must be 60/120")
            _ck(monid_wait_s({"COS_MONID_TIMEOUT": "abc"}) == 60, "m7 junk timeout must fall back")
            _ck(monid_wait_s({"COS_MONID_TIMEOUT": ""}) == 60, "m7 blank timeout must fall back")
            _ck(monid_wait_s({"COS_MONID_TIMEOUT": "3.5"}) == 60, "m7 a float timeout must fall back")
            _ck(monid_wait_s({"COS_MONID_TIMEOUT": "-5"}) == 10, "m7 negative timeout must clamp to 10")
            _ck(monid_wait_s({"COS_MONID_TIMEOUT": "9999"}) == 90, "m7 huge timeout must clamp to 90")
            _ck(monid_wait_s({"COS_MONID_TIMEOUT": "45"}) == 45
                and monid_run_timeout_s({"COS_MONID_TIMEOUT": "45"}) == 105, "m7 a real timeout must be honoured")
            # the outer cap itself: cosctl.py runs this read inside 150s, so no env value may push us past it
            _ck(monid_run_timeout_s({"COS_MONID_TIMEOUT": "9999"}) <= 150,
                f"m7 a huge timeout must still fit the 150s outer cap, got {monid_run_timeout_s({'COS_MONID_TIMEOUT': '9999'})}")
            _ck(monid_run_timeout_s({}) <= 150,
                f"m7 the default run timeout must fit the 150s outer cap, got {monid_run_timeout_s({})}")
            _ck(min_balance({}) == 0.10, "m7 default floor must be 0.10")
            _ck(min_balance({"COS_MONID_MIN_BALANCE": "abc"}) == 0.10, "m7 junk floor must fall back")
            _ck(min_balance({"COS_MONID_MIN_BALANCE": "nan"}) == 0.10, "m7 nan floor must fall back")
            _ck(min_balance({"COS_MONID_MIN_BALANCE": ""}) == 0.10, "m7 blank floor must fall back")
            _ck(min_balance({"COS_MONID_MIN_BALANCE": "-1"}) == 0.0, "m7 negative floor must clamp to 0")
            _ck(min_balance({"COS_MONID_MIN_BALANCE": "500"}) == 100.0, "m7 huge floor must clamp to 100")
            _ck(min_balance({"COS_MONID_MIN_BALANCE": "0.25"}) == 0.25, "m7 a real floor must be honoured")
            _ck([route_for(k, {}) for k in ("search", "tweet", "profile", "posts")]
                == ["giraffe", "lynx", "lynx", "giraffe"], "m7 the pinned routes must not drift")
            _ck(route_for("search", {"COS_MONID_ROUTE": " Bison "}) == "bison", "m7 the route override must be used")
            _ck(all(route_for(k, {"COS_MONID_ROUTE": "bison"}) == "bison" for k in ROUTES), "m7 override must apply")
            _ck(free_allowed("profile", {}) is False, "m7 the free lane must be off by default")
            _ck(free_allowed("profile", {"COS_MONID_FREE": "1"}) is True, "m7 COS_MONID_FREE=1 must enable it")
            _ck(free_allowed("search", {"COS_MONID_FREE": "1"}) is False, "m7 free is profile-only, never search")
            for off in ("0", "false", "no", ""):
                _ck(free_allowed("profile", {"COS_MONID_FREE": off}) is False, f"m7 {off!r} must keep it off")
            _ck(free_allowed("profile", {"COS_MONID_FREE": "yes"}) is True, "m7 yes must enable it")
            _ck(_monid_limits({}) == (60, 240), f"m7 limits -> {_monid_limits({})}")
            _ck(_monid_limits({"COS_MONID_MAX_HOUR": "0"}) == (1, 240), "m7 a zero hour cap must clamp to 1")
            _ck(_monid_limits({"COS_MONID_MAX_HOUR": "abc", "COS_MONID_MAX_DAY": "abc"}) == (60, 240),
                "m7 junk limits must fall back")
            _ck(_monid_limits({"COS_MONID_MAX_HOUR": "9999"})[0] == 600, "m7 a huge hour cap must clamp to 600")
            _ck(_monid_limits({"COS_MONID_MAX_DAY": "99999"})[1] == 5000, "m7 a huge day cap must clamp to 5000")

            # m8 slim: caps a list at 20, never reorders, never touches anything else
            many = [{"tweet_id": str(i)} for i in range(25)]
            capped = slim(many)
            _ck(len(capped) == 20 and capped == many[:20], f"m8 cap/reorder -> {len(capped)}")
            _ck(slim(many, 5) == many[:5], "m8 the cap parameter must be honoured")
            _ck(slim({"a": 1}) == {"a": 1} and slim([]) == [] and slim("x") == "x", "m8 only a list is capped")

            # m9 the allowlist: scrapecreators and a write endpoint are refused before any process is built
            for prov, ep in (("anyapi", "/twitter.search"), ("anyapi", "/twitter.tweet"),
                             ("anyapi", "/twitter.profile"), ("anyapi", "/twitter.user_posts"),
                             ("sft", "/free/x/profile")):
                _ck(provider_endpoint_allowed(prov, ep), f"m9 {prov}{ep} must be allowed")
            for prov, ep in (("scrapecreators", "/twitter.search"), ("anyapi", "/twitter.post_create"),
                             ("anyapi", "/twitter.search/"), ("anyapi", "/twitter.search?x=1"),
                             ("apify", "/twitter.search"), ("", "")):
                _ck(not provider_endpoint_allowed(prov, ep), f"m9 {prov}{ep} must be refused")

            def _no_spawn(argv):
                _ck(False, f"m9 an off-allowlist call spawned {argv}")

            off = call_monid("scrapecreators", "/twitter.search", {"query": "q"}, wait_s=10, env={},
                             runner=_no_spawn)
            _ck(off[1] is None and (off[0] or {}).get("error_class") == "route_error",
                f"m9 an off-allowlist call -> {off!r}")
            off2 = call_monid("anyapi", "/twitter.post_create", {"text": "x"}, wait_s=10, env={},
                              runner=_no_spawn)
            _ck(off2[1] is None and (off2[0] or {}).get("error_class") == "route_error",
                f"m9 a write endpoint -> {off2!r}")
            _ck(not _allowed_argv(["monid", "post"]), "m9 only run and balance may be built")

            # m10 the usage log: capped at 500, newest kept, the nine keys, arg truncated, corrupt file recovers
            log_path = tmp / "cap-runs.json"
            globals()["RUNS_LOG"] = log_path
            base = 1765026000.0
            for i in range(505):
                log_run("search", f"q{i}", "monid", endpoint="/twitter.search", route="giraffe", rows=i,
                        cost_usd=0.00039, run_id=f"r{i}", now_fn=(lambda i=i: base + i))
            hist = _load_log(log_path)
            _ck(len(hist) == RUNS_CAP, f"m10 cap -> {len(hist)} rows, want {RUNS_CAP}")
            _ck(sorted(hist[0]) == sorted(LOG_KEYS), f"m10 keys drifted {sorted(set(hist[0]) ^ set(LOG_KEYS))}")
            _ck(hist[0]["run_id"] == "r5" and hist[-1]["run_id"] == "r504",
                f"m10 the newest 500 must be kept, got {hist[0]['run_id']}..{hist[-1]['run_id']}")
            _ck(hist[-1]["at"] == iso_utc(base + 504), f"m10 timestamp -> {hist[-1]['at']!r}")
            log_run("search", "x" * 400, "monid", endpoint="/twitter.search", route="giraffe", rows=1,
                    cost_usd=0.00039, run_id="rlong", now_fn=(lambda: base + 505))
            _ck(len(_load_log(log_path)[-1]["arg"]) == 200, "m10 arg must be cut to 200 chars")
            log_run("profile", "h", "sft/free", endpoint="/free/x/profile", route="free", rows=1, cost_usd=None,
                    run_id="rf", now_fn=(lambda: base + 506))
            _ck(_load_log(log_path)[-1]["cost_usd"] is None, "m10 a free read must log cost_usd null")
            log_path.write_text("{bad json", encoding="utf-8")
            log_run("tweet", "1", "monid", endpoint="/twitter.tweet", route="lynx", rows=1,
                    cost_usd=0.00012, run_id="rx", now_fn=(lambda: base + 507))
            recovered = _load_log(log_path)
            _ck(len(recovered) == 1 and recovered[0]["run_id"] == "rx",
                f"m10 a corrupt usage log must recover, not raise: {recovered!r}")
            globals()["RUNS_LOG"] = tmp / "monid-runs.json"

            # m11 every refusal string, placeholders intact, really printed by cosctl; entry point real
            try:
                here = inspect.getsource(sys.modules[__name__])
            except (OSError, KeyError, TypeError):
                here = Path(__file__).read_text(encoding="utf-8")
            try:
                cosctl_src = Path(__file__).with_name("cosctl.py").read_text(encoding="utf-8")
            except OSError:
                cosctl_src = ""
            _ck(bool(cosctl_src.strip()),
                "m11 cosctl.py could not be read, so the refusal text cannot be checked across both files")
            # What this proves: REFUSAL_TEMPLATES here is the reference copy, and cosctl.py is the file that actually
            # prints M1-M9 and M11. Each template is compared against cosctl's own MSG_M* assignments, so a reword in
            # the printed text fails. It is NOT a check of this module's source against itself: the table lives in this
            # source, so such a comparison can never fail and was removed. M10 is this module's own note and is not in
            # cosctl's table; M2B, M7B and M12 exist only in cosctl.py and are in no template here, so m11 does not
            # cover them.
            msg_table = {}
            try:
                for node in ast.walk(ast.parse(cosctl_src)):
                    if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                            and isinstance(node.targets[0], ast.Name) \
                            and node.targets[0].id.startswith("MSG_M"):
                        val = node.value.value if isinstance(node.value, ast.Constant) else None
                        if isinstance(val, str):
                            msg_table[node.targets[0].id[len("MSG_"):].lower()] = _norm(val)
            except (SyntaxError, ValueError, AttributeError):
                msg_table = {}
            _ck(bool(msg_table), "m11 no MSG_M* assignment could be parsed out of cosctl.py")
            missing_cos = [key for key in sorted(REFUSAL_TEMPLATES)
                           if key != "M10" and _norm(REFUSAL_TEMPLATES[key])
                           not in msg_table.get(key.lower(), "")]
            _ck(not missing_cos,
                "m11 cosctl.py has these refusals reworded or missing: " + ", ".join(missing_cos))
            # The placeholder names are listed here a second time, independently of REFUSAL_TEMPLATES, so an edit that
            # drops, renames or adds a {slot} fails instead of silently breaking a formatter in cosctl.py.
            want_ph = {"M1": {"v"}, "M2": {"kind", "reason", "n", "max", "spent", "cap"},
                       "M3": {"max_hour", "retry"}, "M3b": {"max_day"},
                       "M4": {"kind", "reason"}, "M5": {"n"}, "M6": {"kind", "reason"},
                       "M7": {"bal", "floor"}, "M8": {"floor"},
                       "M9": {"kind", "reason", "burner"}, "M10": {"kind"}, "M11": set()}
            _ck(sorted(want_ph) == sorted(REFUSAL_TEMPLATES), "m11 a refusal id appeared or vanished")
            for key, template in REFUSAL_TEMPLATES.items():
                got_ph = set(_re.findall(r"\{([A-Za-z_][A-Za-z0-9_]*)[!:}]", template))
                _ck(got_ph == want_ph[key], f"m11 {key} placeholders {sorted(got_ph)} != {sorted(want_ph[key])}")
            _ck('if __name__ == "__main__":' in here and "sys.exit(main(sys.argv[1:]))" in here,
                "m11 the entry point must really run")

            # m12 the failure payload: `billed` on every failure, a billed run is never worth a burner read, an
            # in-flight run is terminal `timeout`, and balance trouble is the terminal `money` class
            _ck("money" in ERROR_CLASSES, f"m12 `money` must be one of ERROR_CLASSES, got {ERROR_CLASSES!r}")

            def _call(stdout="", rc=0, err=""):
                return call_monid("anyapi", "/twitter.search", {"query": "q"}, wait_s=10, env={},
                                  runner=lambda argv: _Stub(stdout, rc=rc, err=err))

            def _cls(failure):
                """(class, billed) of a failure triple, asserting the payload really is a failure with both keys."""
                rec, payload, err = failure
                _ck(payload is None and err, f"m12 not a failure triple: {failure!r}")
                _ck(isinstance(rec, dict) and rec.get("error_class") in ERROR_CLASSES,
                    f"m12 a failure must carry a known error_class: {rec!r}")
                _ck("billed" in rec, f"m12 a failure payload must carry `billed`: {rec!r}")
                return rec["error_class"], rec["billed"]

            # no receipt came back, so nothing can have been charged: billed is False, never missing and never True
            for want, out, rc, err in (("not_installed", "", 127, "monid CLI not found on PATH"),
                                       ("timeout", "", 124, "monid timed out after 180s"),
                                       ("auth", "", 1, "no active api key"),
                                       ("route_error", "", 1, "invalid body: query"),
                                       ("transport", "", 1, "connection reset by peer"),
                                       ("bad_output", "not a run receipt", 0, ""),
                                       ("money", "", 1, "Error: insufficient balance, top up your wallet")):
                got, billed = _cls(_call(out, rc, err))
                _ck((got, billed) == (want, False),
                    f"m12 no-receipt {want} -> class {got!r}, billed {billed!r}, want {want!r}/False")

            # a receipt exists, so the run may already be charged: billed is True even when output or cost came back
            for label, receipt, want in (
                    ("FAILED-no-output", {"runId": "r1", "status": "FAILED", "cost": {"value": 0.0004}},
                     "run_failed"),
                    ("FAILED-with-output", {"runId": "r2", "status": "FAILED", "cost": {"value": 0.0004},
                                            "output": {"data": {"items": [{"id": "1"}]}}}, "run_failed"),
                    ("FAILED-with-cost-only", {"runId": "r3", "status": "FAILED", "cost": {"value": 0.0004}},
                     "run_failed"),
                    ("ERROR", {"runId": "r4", "status": "ERROR"}, "run_failed"),
                    ("CANCELLED", {"runId": "r5", "status": "CANCELLED"}, "run_failed"),
                    ("TIMED_OUT", {"runId": "r6", "status": "TIMED_OUT"}, "timeout"),
                    ("STOPPED", {"runId": "r7", "status": "STOPPED"}, "timeout"),
                    ("BLOCKED", {"runId": "r8", "status": "BLOCKED"}, "run_failed"),
                    ("COMPLETED-no-output", {"runId": "r9", "status": "COMPLETED"}, "empty_payload"),
                    ("COMPLETED-http-500", {"runId": "r10", "status": "COMPLETED",
                                            "providerResponse": {"httpStatus": 500}}, "run_failed"),
                    ("COMPLETED-http-404", {"runId": "r11", "status": "COMPLETED",
                                            "providerResponse": {"httpStatus": 404}}, "route_error")):
                got, billed = _cls(_call(json.dumps(receipt)))
                _ck((got, billed) == (want, True),
                    f"m12 {label} -> class {got!r}, billed {billed!r}, want {want!r}/True")

            # in flight when the CLI's wait ran out: it may still complete and bill, so it is terminal `timeout`
            for status in ("STARTED", "RUNNING", "PENDING", "QUEUED"):
                got, billed = _cls(_call(json.dumps({"runId": "r-live", "status": status})))
                _ck((got, billed) == ("timeout", True),
                    f"m12 in-flight {status} -> class {got!r}, billed {billed!r}, want 'timeout'/True")

            # and the PRINTED payload carries both, since cosctl.py routes on stdout, not on the receipt
            import contextlib
            import io
            real_do_search = globals()["do_search"]
            printed_buf = io.StringIO()
            try:
                globals()["do_search"] = lambda arg: (
                    None, _meta("/twitter.search", "giraffe", "monid", receipt={"billed": True},
                                error_class="run_failed"), "monid run failed")
                with contextlib.redirect_stdout(printed_buf):
                    _ck(_main(["search", "q"]) == 0, "m12 a failure payload must still exit 0")
            finally:
                globals()["do_search"] = real_do_search
            printed = json.loads(printed_buf.getvalue().strip())
            _ck(printed.get("billed") is True and printed.get("error_class") == "run_failed"
                and bool(printed.get("error")), f"m12 the printed failure payload -> {printed!r}")

            # G1: a real receipt that only fails a shape check must still come out billed, not billed:false. The meta
            # is built straight from the raw receipt here, so the fallback path in `_meta` is the thing under test.
            shape_rec = {"runId": "r9", "status": "COMPLETED", "cost": {"value": 0.0004}, "output": {"data": {}}}
            shape_meta = _meta("/twitter.search", "giraffe", "monid", receipt=shape_rec)
            _ck(shape_meta.get("billed") is True,
                f"m12 a shape failure on a real receipt must be billed: {shape_meta!r}")
            _ck(_meta("/twitter.search", "giraffe", "monid").get("billed") is False,
                "m12 no receipt at all must stay billed:false")
            _ck(_meta("/twitter.search", "giraffe", "monid", receipt={}).get("billed") is False,
                "m12 an empty receipt must stay billed:false")
            shape_payload = {"runId": "r9", "status": "COMPLETED", "cost": {"value": 0.0004},
                             "output": {"data": {}}}
            shape_res = do_search("q", env={}, runner=lambda argv: _Stub(json.dumps(shape_payload)))
            _ck((shape_res[1].get("error_class"), shape_res[1].get("billed")) == ("bad_output", True),
                f"m12 search on a shapeless receipt -> {shape_res[1]!r}, want bad_output/billed")

            # G2: a bare "402" inside a run id must not read as an empty wallet (it used to classify as `money`,
            # which stops the burner fallback and tells Ali his balance is gone when it is not)
            got_4021 = _cls(_call("", 1, "run 4021 failed"))
            _ck(got_4021 == ("transport", False),
                f"m12 'run 4021 failed' -> {got_4021!r}, want 'transport'/False")
            got_402p = _cls(_call("", 1, "HTTP 402 payment required"))
            _ck(got_402p == ("money", False),
                f"m12 '402 payment' -> {got_402p!r}, want 'money'/False")

            # G3: the BLOCKED message must not claim nothing was charged while the receipt path stamps billed
            blocked_msg = _call(json.dumps({"runId": "r8", "status": "BLOCKED",
                                            "controls": [{"controlType": "workspace"}]}))[2]
            _ck("nothing charged" not in blocked_msg.lower(),
                f"m12 the BLOCKED message must not claim nothing charged: {blocked_msg!r}")
            _ck("workspace" in blocked_msg, f"m12 BLOCKED must still name the control: {blocked_msg!r}")

    except AssertionError as e:
        print(f"monidread selfcheck: FAIL ({e})")
        return 1
    except Exception as e:                                # noqa: BLE001 - a crash is a FAIL, never a silent exit 0
        print(f"monidread selfcheck: FAIL (unexpected {type(e).__name__}: {e})")
        return 1
    finally:
        globals()["LAST_PATH"], globals()["RUNS_LOG"], globals()["MONID_READS"] = saved

    try:
        found = {m for m in _re.findall(r"^\s*#\s*(m\d+[a-z]?)\b", inspect.getsource(selfcheck), _re.M)}
    except (OSError, KeyError, TypeError):
        found = set()
    print(f"monidread selfcheck: OK ({len(found) or 11} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
