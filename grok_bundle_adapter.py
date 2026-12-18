#!/usr/bin/env python3
"""Common VPS adapter for the Dec 15 raw cold-hunt bundle shape (stdlib only).

Pure helpers that normalize the Dec 15 raw Grok Bot bundle into the canonical v1 shape
without mutating caller input or weakening validation:
  adapt_cold_bundle(doc) -> dict
  adapt_post_row(row, *, is_parent=False)
  adapt_includes(inc)
  adapt_thread_value(value)
  source_from_spec(spec)
  adapt_utc_iso(value, *, strict=False)
Usage: python3 grok_bundle_adapter.py --selfcheck
"""
import copy
import re
import sys
from datetime import datetime

_UTC_ISO_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(\.\d{1,6})?(\+00:00|Z)$")
_WATCH_SPEC_RE = re.compile(r"^watch:[1-9][0-9]*$")
_LANE_SPEC_RE = re.compile(r"^lane:([A-Za-z0-9_-]+):[1-9][0-9]*$")
_FOLLOWUP_SPEC_RE = re.compile(r"^followup:posts:[1-9][0-9]*$")
_MISSING = object()


def adapt_utc_iso(value, *, strict=False):
    """Canonical Z timestamp from an explicit UTC ISO 8601 value. Never guesses a timezone.

    Strict mode raises ValueError on a naive timestamp, a non-UTC offset or a malformed value.
    Non-strict mode returns the original value unchanged on those cases, so Gate 1 records the drop.
    """
    if isinstance(value, str):
        s = value.strip()
        m = _UTC_ISO_RE.fullmatch(s)
        if m:
            base, frac, _tz = m.groups()
            try:
                datetime.fromisoformat(base + (frac or "") + "+00:00")
            except ValueError:
                m = None
        if m:
            return m.group(1) + (m.group(2) or "") + "Z"
    if strict:
        shown = value[:40] if isinstance(value, str) else repr(value)[:40]
        raise ValueError(f"timestamp {shown!r} is not an explicit UTC ISO 8601 timestamp")
    return value


def source_from_spec(spec):
    """Discovery source for an exact known _spec key, else None. Unknown specs never guess a lane."""
    if not isinstance(spec, str):
        return None
    if spec == "breakout":
        return "breakout list"
    if _WATCH_SPEC_RE.fullmatch(spec):
        return "watchlist.md"
    m = _LANE_SPEC_RE.fullmatch(spec)
    if m:
        return "lane:" + m.group(1)
    if _FOLLOWUP_SPEC_RE.fullmatch(spec):
        return "followup"
    return None


def _adapt_ref(ref):
    if not isinstance(ref, dict):
        raise ValueError("a referenced post is not an object")
    out = dict(ref)
    if out.get("type") == "reposted":
        out["type"] = "retweeted"
    return out


def _merge_refs(*groups):
    out, seen = [], set()
    for group in groups:
        for ref in group:
            key = (str(ref.get("type") or ""), str(ref.get("id") or ""))
            if key in seen:
                continue
            seen.add(key)
            out.append(ref)
    return out


def adapt_post_row(row, *, is_parent=False):
    """Canonical copy of one post/reply/user-less row from the Dec 15 raw shape. Pure: never mutates row."""
    if not isinstance(row, dict):
        return row
    out = dict(row)
    if "created_at" in out:
        out["created_at"] = adapt_utc_iso(out["created_at"])

    if "referenced_tweets" in out:
        raw = out["referenced_tweets"]
        if not isinstance(raw, list):
            raise ValueError("referenced_tweets is not a list")
        out["referenced_tweets"] = _merge_refs([_adapt_ref(r) for r in raw])
    if "referenced_posts" in out:
        raw = out.pop("referenced_posts")
        if not isinstance(raw, list):
            raise ValueError("referenced_posts is not a list")
        post_refs = [_adapt_ref(r) for r in raw]
        out["referenced_tweets"] = _merge_refs(out.get("referenced_tweets", []), post_refs)

    if isinstance(out.get("public_metrics"), dict):
        pm = dict(out["public_metrics"])
        if "repost_count" in pm:
            reposts = pm.get("repost_count")
            retweets = pm.get("retweet_count")
            if reposts is not None and retweets is not None and reposts != retweets:
                raise ValueError("public_metrics.repost_count and retweet_count disagree")
            if reposts is not None and retweets is None:
                pm["retweet_count"] = reposts
        out["public_metrics"] = pm

    if is_parent:
        spec = out.get("_spec")
        if isinstance(spec, str) and spec:
            mapped = source_from_spec(spec)
            if mapped is not None:
                source = out.get("source")
                absent = source is None or (isinstance(source, str) and not source.strip())
                if absent:
                    out["source"] = mapped
                elif mapped != "followup" and (not isinstance(source, str) or source.strip() != mapped):
                    raise ValueError(f"_spec {spec[:40]!r} disagrees with source")
    return out


def adapt_includes(inc):
    """Adapt includes: merge posts into tweets (canonical tweets override on duplicate id)."""
    if not isinstance(inc, dict):
        return inc
    out = dict(inc)
    posts = out.get("posts", _MISSING)
    tweets = out.get("tweets", _MISSING)
    if posts is not _MISSING and not isinstance(posts, list):
        raise ValueError("includes.posts is not a list")
    if tweets is not _MISSING and not isinstance(tweets, list):
        raise ValueError("includes.tweets is not a list")
    if posts is _MISSING and tweets is _MISSING:
        return out
    merged, at = [], {}

    def add(row, override):
        adapted = adapt_post_row(row)
        key = None
        if isinstance(adapted, dict):
            rid = adapted.get("id")
            if isinstance(rid, (str, int)) and not isinstance(rid, bool) and str(rid).strip():
                key = str(rid).strip()
        if key is not None and key in at:
            if override:
                merged[at[key]] = adapted
            return
        if key is not None:
            at[key] = len(merged)
        merged.append(adapted)

    for row in (posts if posts is not _MISSING else []):
        add(row, False)
    for row in (tweets if tweets is not _MISSING else []):
        add(row, True)
    out["tweets"] = merged
    if posts is not _MISSING:
        out.pop("posts", None)
    return out


def _adapt_page(page, *, is_parent=False):
    out = dict(page)
    if "includes" in out:
        out["includes"] = adapt_includes(out["includes"])
    if "data" in out:
        data = out["data"]
        if isinstance(data, list):
            out["data"] = [adapt_post_row(r, is_parent=is_parent) for r in data]
        elif isinstance(data, dict):
            out["data"] = adapt_post_row(data, is_parent=is_parent)
    return out


def adapt_thread_value(value):
    """Adapt one threads[parent_id] value. Bare reply lists become {"replies": [...]}.

    Non-dict/non-list shapes pass through so normalize_bundle_thread keeps that thread unread.
    """
    if isinstance(value, list):
        return {"replies": [adapt_post_row(r) for r in value]}
    if isinstance(value, dict):
        if "replies" in value:
            out = dict(value)
            if "includes" in out:
                out["includes"] = adapt_includes(out["includes"])
            replies = out["replies"]
            if isinstance(replies, list):
                out["replies"] = [adapt_post_row(r) for r in replies]
            elif isinstance(replies, dict):
                if "data" in replies or "includes" in replies or "id" not in replies:
                    out["replies"] = _adapt_page(replies)
                else:
                    out["replies"] = adapt_post_row(replies)
            return out
        if "data" in value or "includes" in value:
            return _adapt_page(value)
        return dict(value)
    return value


def _adapt_collection(value, *, is_parent=False):
    if isinstance(value, list):
        return [adapt_post_row(r, is_parent=is_parent) for r in value]
    if isinstance(value, dict):
        if "data" in value:
            return _adapt_page(value, is_parent=is_parent)
        if "id" in value or "tweet_id" in value:
            return adapt_post_row(value, is_parent=is_parent)
        if "includes" in value:
            return _adapt_page(value, is_parent=is_parent)
    return value


def adapt_cold_bundle(doc):
    """Adapt one raw Dec 15 cold_hunt_bundle document to canonical v1. Pure and idempotent.

    Never fabricates missing keys, never flips ok, never merges conflicting parents and data.
    """
    if not isinstance(doc, dict):
        raise ValueError("the bundle is not a JSON object")
    out = dict(doc)
    if "fetched_at" in out:
        out["fetched_at"] = adapt_utc_iso(out["fetched_at"], strict=True)
    if "includes" in out:
        out["includes"] = adapt_includes(out["includes"])
    if "manual_replies" in out:
        out["manual_replies"] = _adapt_collection(out["manual_replies"])
    if "parents" in out:
        out["parents"] = _adapt_collection(out["parents"], is_parent=True)
    if "data" in out:
        data = out["data"]
        if isinstance(data, list):
            out["data"] = [adapt_post_row(r, is_parent=True) for r in data]
        elif isinstance(data, dict):
            out["data"] = adapt_post_row(data, is_parent=True)
    if "threads" in out:
        threads = out["threads"]
        if not isinstance(threads, dict):
            raise ValueError("threads is not an object keyed by parent tweet id")
        out["threads"] = {k: adapt_thread_value(v) for k, v in threads.items()}
    return out


def selfcheck():
    """Offline synthetic checks for all 6 Dec 15 deltas. No I/O."""
    # Delta 1: explicit +00:00 normalizes to Z, invalid/non-UTC handled by mode.
    assert adapt_utc_iso("2026-12-15T11:38:59+00:00") == "2026-12-15T11:38:59Z"
    assert adapt_utc_iso("2026-12-15T11:38:59Z") == "2026-12-15T11:38:59Z"
    assert adapt_utc_iso("2026-12-15T11:38:59.250+00:00") == "2026-12-15T11:38:59.250Z"
    for bad in ("2026-12-15T11:38:59", "2026-12-15T11:38:59+03:00",
                "2026-12-15T11:38:59-05:00", "not-a-time", 123, None):
        try:
            adapt_utc_iso(bad, strict=True)
            raise AssertionError(f"strict accepted {bad!r}")
        except ValueError:
            pass
        assert adapt_utc_iso(bad) == bad
    assert adapt_post_row({"id": "1", "created_at": "not-iso"})["created_at"] == "not-iso"

    # Delta 2: includes.posts merged into tweets, canonical tweets override.
    inc = {"users": [], "posts": [
        {"id": "50001", "text": "post", "created_at": "2026-12-15T00:00:00+00:00"},
        {"id": "50002", "text": "post2", "created_at": "2026-12-15T00:00:01+00:00"}],
        "tweets": [{"id": "50001", "text": "canonical"}]}
    inc_snap = copy.deepcopy(inc)
    inc_out = adapt_includes(inc)
    assert inc == inc_snap
    assert "posts" not in inc_out
    assert [r["id"] for r in inc_out["tweets"]] == ["50001", "50002"]
    assert inc_out["tweets"][0]["text"] == "canonical"
    assert inc_out["tweets"][1]["created_at"] == "2026-12-15T00:00:01Z"
    assert adapt_includes(inc_out) == inc_out
    for bad in ({"posts": {}}, {"posts": "x"}, {"posts": None}, {"tweets": {}}, {"tweets": None}):
        try:
            adapt_includes(bad)
            raise AssertionError(f"accepted {bad!r}")
        except ValueError:
            pass

    # Delta 3: exact _spec allowlist, disagreement rejection, unknown refused to guess.
    assert source_from_spec("breakout") == "breakout list"
    assert source_from_spec("watch:1") == "watchlist.md"
    assert source_from_spec("watch:12") == "watchlist.md"
    assert source_from_spec("lane:coding-agents:1") == "lane:coding-agents"
    assert source_from_spec("lane:A_b-c:42") == "lane:A_b-c"
    assert source_from_spec("followup:posts:1") == "followup"
    for unknown in ("watch:0", "watch:01", "lane::1", "lane:coding-agents:0",
                    "followup:threads:1", "breakout list", "", None, 5):
        assert source_from_spec(unknown) is None
    assert adapt_post_row({"_spec": "breakout"}, is_parent=True)["source"] == "breakout list"
    assert adapt_post_row({"_spec": "watch:1"}, is_parent=True)["source"] == "watchlist.md"
    assert adapt_post_row({"_spec": "lane:coding-agents:1"}, is_parent=True)["source"] == "lane:coding-agents"
    assert adapt_post_row({"_spec": "followup:posts:1"}, is_parent=True)["source"] == "followup"
    assert adapt_post_row({"_spec": "followup:posts:1", "source": "watchlist.md"},
                          is_parent=True)["source"] == "watchlist.md"
    assert "source" not in adapt_post_row({"_spec": "unknown:spec"}, is_parent=True)
    assert adapt_post_row({"_spec": "unknown:spec", "source": "lane:x"},
                          is_parent=True)["source"] == "lane:x"
    assert "source" not in adapt_post_row({"_spec": "breakout"}, is_parent=False)
    try:
        adapt_post_row({"_spec": "breakout", "source": "watchlist.md"}, is_parent=True)
        raise AssertionError("disagreeing _spec accepted")
    except ValueError:
        pass

    # Delta 4: referenced_posts -> referenced_tweets with reposted mapping and unique merge.
    src = {"id": "70001", "_spec": "lane:coding-agents:1",
           "created_at": "2026-12-15T09:30:01+00:00",
           "public_metrics": {"repost_count": 0, "impression_count": 50},
           "referenced_posts": [{"type": "reposted", "id": "80001"}, {"type": "quoted", "id": "80002"}],
           "referenced_tweets": [{"type": "replied_to", "id": "80003"}, {"type": "quoted", "id": "80002"}]}
    src_snap = copy.deepcopy(src)
    row = adapt_post_row(src, is_parent=True)
    assert src == src_snap
    assert row["created_at"] == "2026-12-15T09:30:01Z"
    assert row["source"] == "lane:coding-agents"
    assert "referenced_posts" not in row
    assert row["referenced_tweets"] == [
        {"type": "replied_to", "id": "80003"},
        {"type": "quoted", "id": "80002"},
        {"type": "retweeted", "id": "80001"}]
    assert adapt_post_row({"referenced_posts": []}) == {"referenced_tweets": []}
    for bad in ({"id": "1", "referenced_posts": "nope"}, {"id": "1", "referenced_posts": None},
                {"id": "1", "referenced_tweets": None},
                {"id": "1", "referenced_tweets": None, "referenced_posts": []},
                {"id": "1", "referenced_posts": ["not-dict"]},
                {"id": "1", "referenced_tweets": "nope"},
                {"id": "1", "referenced_tweets": [1]}):
        try:
            adapt_post_row(bad)
            raise AssertionError(f"accepted {bad!r}")
        except ValueError:
            pass

    # Delta 5: repost_count -> retweet_count, preserving 0; both absent stays absent; conflict rejected.
    assert "retweet_count" not in adapt_post_row({"id": "1", "public_metrics": {}})["public_metrics"]
    assert adapt_post_row({"id": "1", "public_metrics": {"repost_count": 0}})[
        "public_metrics"]["retweet_count"] == 0
    assert adapt_post_row({"id": "1", "public_metrics": {"retweet_count": 0, "repost_count": 0}})[
        "public_metrics"]["retweet_count"] == 0
    assert adapt_post_row({"id": "1", "public_metrics": {"retweet_count": 4}})[
        "public_metrics"]["retweet_count"] == 4
    try:
        adapt_post_row({"id": "1", "public_metrics": {"repost_count": 3, "retweet_count": 2}})
        raise AssertionError("conflicting repost/retweet counts accepted")
    except ValueError:
        pass

    # Delta 6: bare list threads[pid] -> {"replies": [...]}; malformed siblings pass through.
    assert adapt_thread_value([]) == {"replies": []}
    tl = [{"id": "60001", "created_at": "2026-12-15T01:00:00+00:00",
           "referenced_posts": [{"type": "replied_to", "id": "70001"}]}]
    tl_snap = copy.deepcopy(tl)
    tv = adapt_thread_value(tl)
    assert tl == tl_snap
    assert tv["replies"][0]["created_at"] == "2026-12-15T01:00:00Z"
    assert tv["replies"][0]["referenced_tweets"] == [{"type": "replied_to", "id": "70001"}]
    assert adapt_thread_value("bad") == "bad"
    assert adapt_thread_value({"replies": "bad"})["replies"] == "bad"
    tp = {"data": [{"id": "2", "created_at": "2026-12-15T01:00:00+00:00"}],
          "includes": {"posts": [{"id": "3"}], "tweets": [{"id": "3", "text": "t"}]}}
    tpv = adapt_thread_value(tp)
    assert "posts" not in tpv["includes"] and tpv["includes"]["tweets"][0]["text"] == "t"
    assert tpv["data"][0]["created_at"] == "2026-12-15T01:00:00Z"

    # All 6 deltas together, non-mutation, idempotence, failed/empty clean paths.
    raw = {
        "id": "vps-20261215T113859-56c9", "kind": "cold_hunt_bundle", "ok": True,
        "fetched_at": "2026-12-15T11:38:59+00:00", "source": "grokbot-x-api",
        "x_reads_used": 9, "stats": {"discovered": 2},
        "manual_replies": [{"id": "90001", "in_reply_to_tweet_id": "80001",
                            "created_at": "2026-12-15T10:00:00+00:00",
                            "referenced_posts": [{"type": "replied_to", "id": "80001"}]}],
        "parents": {
            "data": [
                {"id": "70001", "_spec": "lane:coding-agents:1", "text": "p",
                 "created_at": "2026-12-15T09:30:01+00:00",
                 "public_metrics": {"repost_count": 0, "impression_count": 100,
                                    "like_count": 1, "reply_count": 1},
                 "referenced_posts": [{"type": "reposted", "id": "80002"}]},
                {"id": "70002", "source": "watchlist.md", "_spec": "watch:1", "text": "p2",
                 "created_at": "2026-12-15T09:30:01Z",
                 "referenced_posts": [{"type": "quoted", "id": "80003"}]}],
            "includes": {
                "posts": [{"id": "50001", "text": "post"}],
                "tweets": [{"id": "50001", "text": "canonical"}],
                "users": [{"id": "1", "username": "u"}]}},
        "threads": {
            "70001": [{"id": "60001", "author": "r", "text": "reply",
                       "created_at": "2026-12-15T10:00:00+00:00",
                       "referenced_posts": [{"type": "replied_to", "id": "70001"}]}],
            "70002": []},
        "source_by_id": {"70002": "watchlist.md"}}
    raw_snap = copy.deepcopy(raw)
    ad = adapt_cold_bundle(raw)
    assert raw == raw_snap
    assert ad["fetched_at"] == "2026-12-15T11:38:59Z"
    assert ad["ok"] is True and ad["x_reads_used"] == 9 and ad["stats"] == {"discovered": 2}
    assert ad["source_by_id"] == {"70002": "watchlist.md"}
    p0, p1 = ad["parents"]["data"]
    assert p0["source"] == "lane:coding-agents" and p1["source"] == "watchlist.md"
    assert p0["created_at"] == "2026-12-15T09:30:01Z"
    assert p0["public_metrics"]["retweet_count"] == 0
    assert p0["referenced_tweets"] == [{"type": "retweeted", "id": "80002"}]
    assert p1["referenced_tweets"] == [{"type": "quoted", "id": "80003"}]
    assert ad["parents"]["includes"]["tweets"] == [{"id": "50001", "text": "canonical"}]
    mr0 = ad["manual_replies"][0]
    assert "referenced_posts" not in mr0
    assert mr0["referenced_tweets"] == [{"type": "replied_to", "id": "80001"}]
    assert ad["threads"]["70001"]["replies"][0]["referenced_tweets"] == [
        {"type": "replied_to", "id": "70001"}]
    assert ad["threads"]["70002"] == {"replies": []}
    assert adapt_cold_bundle(ad) == ad

    failed = {"id": "vps-x", "kind": "cold_hunt_bundle", "ok": False,
              "fetched_at": "2026-12-15T11:38:59+00:00", "error": "boom"}
    failed_out = adapt_cold_bundle(failed)
    assert failed_out["ok"] is False
    for key in ("manual_replies", "parents", "data", "threads"):
        assert key not in failed_out
    empty = {"id": "vps-y", "kind": "cold_hunt_bundle", "ok": True,
             "fetched_at": "2026-12-15T11:38:59Z", "source": "grokbot-x-api",
             "x_reads_used": 0, "stats": {}, "manual_replies": [], "parents": [], "threads": {}}
    assert adapt_cold_bundle(empty)["parents"] == []
    for bad_doc in ({"fetched_at": "2026-12-15T11:38:59"},
                    {"fetched_at": "2026-12-15T11:38:59+03:00"},
                    {"threads": []}):
        try:
            adapt_cold_bundle(bad_doc)
            raise AssertionError(f"accepted {bad_doc!r}")
        except ValueError:
            pass
    try:
        adapt_cold_bundle([])
        raise AssertionError("non-dict bundle accepted")
    except ValueError:
        pass
    both = {"parents": [], "data": []}
    both_out = adapt_cold_bundle(both)
    assert "parents" in both_out and "data" in both_out
    trimmed = {"id": "vps-z", "kind": "cold_hunt_bundle", "ok": True,
               "fetched_at": "2026-12-17T11:38:59+00:00", "source": "grokbot-x-api",
               "x_reads_used": 40, "stats": {"discovery_unique": 900, "gate1_passed": 1},
               "all_discovered_ids": ["70001", "70002", "70003"],
               "manual_replies": [],
               "parents": {"data": [{"id": "70001", "_spec": "breakout", "text": "p",
                                     "created_at": "2026-12-17T10:30:00+00:00"}],
                           "includes": {"users": [{"id": "1", "username": "u"}]}},
               "threads": {}}
    trimmed_out = adapt_cold_bundle(trimmed)
    assert trimmed_out["all_discovered_ids"] == ["70001", "70002", "70003"]
    assert trimmed_out["fetched_at"] == "2026-12-17T11:38:59Z"
    assert trimmed_out["parents"]["data"][0]["source"] == "breakout list"
    assert adapt_cold_bundle(trimmed_out) == trimmed_out

    print("grok_bundle_adapter selfcheck: ok")
    return 0


def main(argv):
    if argv == ["--selfcheck"]:
        return selfcheck()
    sys.stderr.write("usage: grok_bundle_adapter.py --selfcheck\n")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
