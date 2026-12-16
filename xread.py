#!/usr/bin/env python3
"""One burner read per process, through x-creation's own read path (xclient, transport forced to burners).
Runs in its own process so the burner Chrome closes when it ends. Prints JSON. No writes exist in this path.

Two copies of every read, from one read (rich cold cards, brief slice 4):
- stdout keeps the 12000-char cap cos.py has always printed;
- state/last-xread.json gets the FULL untruncated result (never slim(), never a 20-row cut) written atomically
  first, so cold_hunt_helper.py sees every candidate and every rich field (author_avatar, media, quoted, card)
  with no truncation, plus the COS_XREAD_NONCE the caller minted so a stale file can never stand in for this read.
  The file is a local cache inside cos-agent, never an X call and never a write to x-creation.
"""
import json, os, sys
from pathlib import Path
os.environ["X_TRANSPORT"] = "burners"          # never ScrapeCreators, never the main account
REPO = Path.home() / "Repos/x-creation/scripts"
sys.path.insert(0, str(REPO))
import xclient  # noqa: E402

RESERVE = int(os.environ.get("COS_BURNER_RESERVE", "30"))
DIR = Path(__file__).resolve().parent
STATE_DIR = DIR / "state"
LAST_PATH = STATE_DIR / "last-xread.json"
KEEP = ("id", "tweet_id", "handle", "username", "author", "text", "created_at", "likes", "like_count", "views",
        "view_count", "bookmarks", "bookmark_count", "replies", "reply_count", "retweets", "retweet_count", "quotes",
        "quote_count", "url", "followers", "followers_count", "name", "description", "bio", "following_count",
        "author_avatar", "author_name", "author_followers", "author_bio", "media", "quoted", "card",
        "conversation_id", "in_reply_to_tweet_id", "reposts", "lang")
# Nested contracts xclient builds (media_list / quoted_of / card_of). They are passed through whole: filtering
# their inner keys would empty them, and a cold card needs all of them to show the avatar, images, quote and link.
RICH = ("media", "quoted", "card")


def _empty(v) -> bool:
    """True for the shapes a dict value takes when there is nothing to send (None, "", [], {})."""
    return v is None or v == "" or v == [] or v == {}


def slim(x):
    if isinstance(x, list):
        return [slim(i) for i in x[:20]]
    if isinstance(x, dict):
        out = {}
        for k, v in x.items():
            if k in RICH:
                if not _empty(v):
                    out[k] = v                  # whole object: media[], quoted, card
            elif k in KEEP and v not in (None, ""):
                out[k] = v
        return out or {k: v for k, v in list(x.items())[:12] if isinstance(v, (str, int, float))}
    return x


def save_full(payload) -> bool:
    """Write the full payload to state/last-xread.json atomically (.part + fsync + os.replace), so a reader never
    sees half a file. Best effort: a disk or encoding error must not cost the read, the helper falls back to the
    stdout parser. ensure_ascii=True so a lone surrogate in post text is escaped to a \\uXXXX sequence, never a
    crash and never a lost read."""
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
        print(f"(last-xread.json not saved: {type(e).__name__})", file=sys.stderr)
        return False


def main():
    kind, arg = sys.argv[1], " ".join(sys.argv[2:]).strip()
    if kind == "status":
        print(json.dumps(xclient.burner_status(), default=str)); return
    left = xclient.actions_left_today()
    if left is None:
        print(json.dumps({"error": "X reads are not on burners right now; refusing (no fallback)"})); return
    if left < RESERVE:
        print(json.dumps({"error": f"only {left} burner page actions left today; keeping them for the dashboard"})); return
    if kind == "search":
        res = xclient.run(xclient.search_tweets(arg, pages=1))
    elif kind == "profile":
        res = xclient.run(xclient.fetch_profile(arg.lstrip("@")))
    elif kind == "posts":
        prof = xclient.run(xclient.fetch_profile(arg.lstrip("@")))
        uid = (prof or {}).get("id") or (prof or {}).get("user_id")
        if not uid:
            print(json.dumps({"error": "profile not found"})); return
        res = xclient.run(xclient.fetch_user_posts(str(uid), handle=arg.lstrip("@")))
    elif kind == "tweet":
        res = xclient.run(xclient.fetch_tweet(arg))
    else:
        print(json.dumps({"error": "unknown read"})); return
    # full copy first (every row, every rich field, nonce-bound), then the capped stdout cos.py prints
    save_full({"left_before": left, "result": res, "source": "burners",
               "nonce": os.environ.get("COS_XREAD_NONCE")})
    print(json.dumps({"left_before": left, "result": slim(res)}, default=str, ensure_ascii=True)[:12000])

if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # message only, never a traceback with locals
        print(json.dumps({"error": f"{type(e).__name__}: {str(e)[:200]}"}))
