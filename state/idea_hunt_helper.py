#!/usr/bin/env python3
"""Idea hunt helper (post ideation v2, slice 2a: raw ingestion and context).

Part 1 owns raw ingestion, canonical normalization and freshness/key coverage.
Scoring lanes, fallback and selfcheck are added by later slices. Read-only on X.
Zero em or en dashes in this file. No X writes and no shell interpolation.
"""
from __future__ import annotations

import argparse
import datetime as dt
import errno
import json
import math
import os
import re
import secrets
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from grok_bundle_adapter import adapt_cold_bundle, adapt_includes, adapt_post_row, adapt_thread_value

STATE_DIR = ROOT / "state"
RULES_DIR = ROOT / "rules"
INBOX_DIR = ROOT / "inbox" / "grok"
DEFAULT_OUT = STATE_DIR / "ideas-pool.json"
LAST_XREAD = STATE_DIR / "last-xread.json"
COSCTL = ROOT / "cosctl.py"
GROK_EXPORT = Path("/home/xcreation/Repos/x-creation/scripts/grok_export.py")
ALI_HANDLE = "ali_homsi"
ID_RE = re.compile(r"^[0-9]+$")
FILENAME_ID_RE = re.compile(r"^(?:vps-[0-9]{8}T[0-9]{6}-[a-z0-9]{4}|[0-9]{10,25})\.json$")
BUNDLE_FRESH_H = 12.0
FUTURE_TOLERANCE_S = 0.1 * 3600.0
FALLBACK_MAX_CALLS = 4
X_READ_TIMEOUT_S = 120
TERMINAL_STATUS = ("fresh", "stale", "missing", "partial", "pending", "failed")


def _log(msg: str) -> None:
    print(msg, file=sys.stderr)


def utc_iso(dtobj: datetime) -> str:
    return dtobj.astimezone(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def _iso_precise(dtobj: datetime) -> str:
    return dtobj.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_utc(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    try:
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def whole_nonneg(value) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def canon_id(value) -> str | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        value = str(value)
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not ID_RE.match(text):
        return None
    return text


def _page_item_id(value) -> str | None:
    if not isinstance(value, dict):
        return None
    rid = canon_id(value.get("id"))
    if rid is None:
        rid = canon_id(value.get("rest_id"))
    return rid


def canon_handle(value) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip().lstrip("@").strip().casefold()


def canon_url(handle: str, rid: str) -> str:
    return f"https://x.com/{handle}/status/{rid}"


def _reject_constant(value):
    raise ValueError("non-finite JSON constant")


def _strict_float(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("non-finite JSON number")
    return value


def _strict_json_loads(text: str):
    return json.loads(text, parse_constant=_reject_constant, parse_float=_strict_float)


def _read_json_file(path: Path):
    try:
        raw = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None, "bad_encoding"
    except OSError:
        return None, "unreadable"
    try:
        return _strict_json_loads(raw), None
    except (ValueError, TypeError):
        return None, "bad_json"


def _load_last_xread(nonce: str, now: datetime, *, allow_empty: bool = True, path: Path | None = None,
                     mtime_now: float | None = None):
    target = Path(path) if path is not None else LAST_XREAD
    try:
        st = target.stat()
    except OSError:
        return None
    clock_ts = mtime_now if isinstance(mtime_now, (int, float)) and not isinstance(mtime_now, bool) else now.timestamp()
    if st.st_mtime > clock_ts + 5:
        return None
    try:
        raw = target.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    try:
        payload = _strict_json_loads(raw)
    except (ValueError, TypeError):
        return None
    if not isinstance(payload, dict):
        return None
    if not nonce or payload.get("nonce") != nonce:
        return None
    rows = payload.get("result")
    if not isinstance(rows, list) or (not rows and not allow_empty):
        return None
    return payload


def _metric(container, keys):
    if not isinstance(container, dict):
        return None
    for key in keys:
        if key in container:
            got = whole_nonneg(container.get(key))
            if got is not None:
                return got
    return None


METRIC_ALIASES = {
    "views": ("views", "view_count", "impression_count", "impressions"),
    "replies": ("replies", "reply_count"),
    "likes": ("likes", "like_count", "favorite_count"),
    "bookmarks": ("bookmarks", "bookmark_count"),
    "followers": ("followers", "followers_count"),
}


def extract_metrics(row: dict, users_by_id: dict, author_id: str | None) -> dict:
    pm = row.get("public_metrics")
    pm = pm if isinstance(pm, dict) else {}
    extras = row.get("metrics")
    extras = extras if isinstance(extras, dict) else {}
    user = users_by_id.get(author_id) if author_id else None
    upm = user.get("public_metrics") if isinstance(user, dict) else None
    upm = upm if isinstance(upm, dict) else {}
    out = {}
    for name, aliases in METRIC_ALIASES.items():
        val = _metric(row, aliases)
        if val is None:
            val = _metric(pm, aliases)
        if val is None:
            val = _metric(extras, aliases)
        if name == "followers" and val is None:
            val = _metric(user if isinstance(user, dict) else {}, aliases)
            if val is None:
                val = _metric(upm, aliases)
        out[name] = val
    return out


HANDLE_VALID_RE = re.compile(r"^[a-z0-9_]{1,15}$")


def normalize_row(raw: dict, *, key: str, includes: dict, fetched_at: str,
                  users_by_id: dict, origin: str = "original", now: datetime | None = None) -> dict | None:
    if not isinstance(raw, dict):
        return None
    try:
        row = adapt_post_row(dict(raw))
    except ValueError:
        return None
    rid = _page_item_id(row)
    if rid is None:
        return None
    refs = row.get("referenced_tweets")
    if isinstance(refs, list):
        for ref in refs:
            if isinstance(ref, dict) and ref.get("type") == "retweeted":
                return None
    if row.get("retweeted") is True or row.get("is_retweet") is True:
        return None
    author = row.get("author") if isinstance(row.get("author"), dict) else {}
    user = row.get("user") if isinstance(row.get("user"), dict) else {}
    author_id = row.get("author_id") or author.get("id") or user.get("id")
    author_id = str(author_id) if isinstance(author_id, (str, int)) and not isinstance(author_id, bool) else None
    local = users_by_id.get(author_id) if author_id else None
    handle = (canon_handle(author.get("username") or author.get("screen_name") or row.get("author_handle")
                           or row.get("username") or row.get("handle") or user.get("username")) or
              (canon_handle(local.get("username") or local.get("screen_name")) if isinstance(local, dict) else ""))
    if not handle or not HANDLE_VALID_RE.fullmatch(handle):
        return None
    text = row.get("note_tweet") if isinstance(row.get("note_tweet"), dict) else {}
    text = text.get("text") if isinstance(text.get("text"), str) and text.get("text").strip() else row.get("text")
    text = text if isinstance(text, str) else ""
    text = text.strip()
    if not text:
        return None
    created_raw = row.get("created_at")
    created_dt = parse_utc(created_raw)
    if created_dt is None:
        return None
    ref_now = now if isinstance(now, datetime) and now.tzinfo is not None else parse_utc(fetched_at)
    if ref_now is None:
        ref_now = datetime.now(timezone.utc)
    if (created_dt - ref_now.astimezone(timezone.utc)).total_seconds() > FUTURE_TOLERANCE_S:
        return None
    created_at = _iso_precise(created_dt)
    ref_id = None
    if isinstance(refs, list):
        for ref in refs:
            if isinstance(ref, dict) and ref.get("type") == "replied_to":
                ref_id = canon_id(ref.get("id"))
                break
    if ref_id is None:
        ref_id = canon_id(row.get("replied_to_id") or row.get("in_reply_to_status_id"))
    reply_handle = canon_handle(row.get("replied_to_handle") or row.get("in_reply_to_username"))
    conversation_id = canon_id(row.get("conversation_id"))
    if conversation_id is None and ref_id is not None and ref_id != rid:
        conversation_id = ref_id
    metrics = extract_metrics(row, users_by_id, author_id)
    fetched_dt = parse_utc(fetched_at)
    out = {
        "id": rid,
        "handle": handle,
        "text": text,
        "created_at": created_at,
        "fetched_at": _iso_precise(fetched_dt) if fetched_dt is not None else fetched_at,
        "keys": [key],
        "url": canon_url(handle, rid),
        "followers": metrics["followers"],
        "views": metrics["views"],
        "replies": metrics["replies"],
        "likes": metrics["likes"],
        "bookmarks": metrics["bookmarks"],
    }
    lang = row.get("lang") if isinstance(row.get("lang"), str) else None
    if lang and lang.strip():
        out["lang"] = lang.strip()
    source = row.get("source") if isinstance(row.get("source"), str) else None
    if source and source.strip():
        out["_source"] = source.strip()
    spec = row.get("_spec") if isinstance(row.get("_spec"), str) else None
    if spec and spec.strip():
        out["_spec"] = spec.strip()
    if ref_id is not None:
        out["parent_id"] = ref_id
    if conversation_id is not None:
        out["conversation_id"] = conversation_id
    if reply_handle:
        out["replied_to_handle"] = reply_handle
    out["_author_id"] = author_id
    out["_origin"] = origin
    raw_source_key = row.get("_source_key") if isinstance(row.get("_source_key"), str) else ""
    out["_source_key"] = raw_source_key.strip() or key
    return out


def _safe_adapt_includes(inc):
    if not isinstance(inc, dict):
        return {}
    try:
        adapted = adapt_includes(inc)
    except ValueError:
        return {}
    return adapted if isinstance(adapted, dict) else {}


def _add_users_value(users_by_id: dict, value) -> None:
    if isinstance(value, dict):
        if "users" in value:
            _add_users_value(users_by_id, value.get("users"))
            return
        if value.get("id") is not None:
            users_by_id[str(value.get("id"))] = value
            return
        for item in value.values():
            if isinstance(item, dict) and item.get("id") is not None:
                users_by_id[str(item.get("id"))] = item
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, dict) and item.get("id") is not None:
                users_by_id[str(item.get("id"))] = item


def _apply_include_users(users_by_id: dict, inc: dict, key: str) -> None:
    if not isinstance(inc, dict):
        return
    if key in inc:
        _add_users_value(users_by_id, inc.get(key))
    _add_users_value(users_by_id, inc.get("users"))


def _page_is_leaf(value) -> bool:
    if not isinstance(value, dict):
        return False
    if _page_item_id(value) is None:
        return False
    return not any(field in value for field in ("data", "tweets", "items"))


def _flatten_page(value, key: str, stack: list[dict], depth: int = 0) -> list:
    return _decode_page(value, key, stack, depth)[0]


def _decode_page(value, key: str, stack: list[dict], depth: int = 0):
    if depth > 8:
        return [], True, False
    if isinstance(value, list):
        if not value:
            return [], False, True
        leaves, failed, empty_ok = [], False, False
        for item in value:
            item_leaves, item_failed, item_empty = _decode_page(item, key, stack, depth + 1)
            leaves.extend(item_leaves)
            failed = failed or item_failed
            empty_ok = empty_ok or item_empty
        return leaves, failed, empty_ok
    if not isinstance(value, dict):
        return [], True, False
    failed = False
    if "ok" in value and value.get("ok") is not True:
        failed = True
    for field in ("error", "errors"):
        if field in value and value.get(field) not in (None, False, "", [], {}):
            failed = True
    if _page_is_leaf(value):
        return [(value, stack)], failed, False
    inc = _safe_adapt_includes(value.get("includes")) if isinstance(value.get("includes"), dict) else {}
    next_stack = stack + ([inc] if inc else [])
    seen: set[str] = set()
    for field in ("data", key, "tweets", "items"):
        if not field or field in seen:
            continue
        seen.add(field)
        if field in value:
            leaves, sub_failed, sub_empty = _decode_page(value.get(field), key, next_stack, depth + 1)
            return leaves, failed or sub_failed, sub_empty
    return [], True, False


def normalize_page(page, *, key: str, includes: dict, fetched_at: str,
                   now: datetime | None = None, includes_adapted: bool = False,
                   base_users: dict | None = None) -> list[dict]:
    """Normalize one page (raw list, keyed dict, or {data, includes}) into canonical rows.

    Includes are context only and are never returned as discoveries. Global, keyed and
    page-local users resolve author_id handles, with page-local objects taking precedence.
    """
    global_inc = includes if (includes_adapted and isinstance(includes, dict)) else _safe_adapt_includes(includes)
    entries = _decode_page(page, key, [], 0)[0]
    if base_users is not None:
        base_users_by_id = base_users
    else:
        base_users_by_id = {}
        _apply_include_users(base_users_by_id, global_inc, key)
    out: list[dict] = []
    for item, stack in entries:
        if not isinstance(item, dict):
            continue
        if stack:
            users_by_id: dict = dict(base_users_by_id)
            for inc in stack:
                _apply_include_users(users_by_id, inc, key)
        else:
            users_by_id = base_users_by_id
        norm = normalize_row(item, key=key, includes=global_inc, fetched_at=fetched_at,
                             users_by_id=users_by_id, now=now)
        if norm is not None:
            out.append(norm)
    return out


def _snapshot_time(row: dict) -> datetime:
    parsed = parse_utc(row.get("fetched_at"))
    return parsed if parsed is not None else datetime.fromtimestamp(0, timezone.utc)


def reconcile_snapshot(rows_by_id: dict, entry: dict) -> dict | None:
    """Merge one snapshot into rows_by_id: reject conflicts, keep newest as-is, union keys."""
    if not isinstance(entry, dict):
        return None
    rid = entry.get("id")
    if not isinstance(rid, str) or not rid:
        return None
    existing = rows_by_id.get(rid)
    if existing is None:
        fresh = dict(entry)
        fresh["keys"] = sorted(set(entry.get("keys") or []))
        rows_by_id[rid] = fresh
        return fresh
    if (canon_handle(existing.get("handle")) != canon_handle(entry.get("handle"))
            or existing.get("created_at") != entry.get("created_at")):
        return None
    old_t, new_t = _snapshot_time(existing), _snapshot_time(entry)
    sticky_manual = bool(existing.get("is_manual_reply") or entry.get("is_manual_reply"))
    sticky_outgoing = bool(existing.get("is_outgoing") or entry.get("is_outgoing"))
    if new_t >= old_t:
        merged = dict(entry)
        merged["keys"] = sorted(set(existing.get("keys") or []) | set(entry.get("keys") or []))
        if sticky_manual:
            merged["is_manual_reply"] = True
        if sticky_outgoing:
            merged["is_outgoing"] = True
        rows_by_id[rid] = merged
        return merged
    existing["keys"] = sorted(set(existing.get("keys") or []) | set(entry.get("keys") or []))
    if sticky_manual:
        existing["is_manual_reply"] = True
    if sticky_outgoing:
        existing["is_outgoing"] = True
    return existing


def reconcile_rows(rows: list[dict]) -> list[dict]:
    rows_by_id: dict[str, dict] = {}
    for row in rows or []:
        reconcile_snapshot(rows_by_id, row)
    return list(rows_by_id.values())


def _load_json_file(path: Path):
    return _read_json_file(path)


def read_export(*_args, runner=None):
    """Call slice 3's canonical export reader once, read-only."""
    try:
        import idea_learn_helper as learn
        fn = getattr(learn, "read_export", None)
        if callable(fn):
            return fn(None, runner=runner)
    except Exception:
        return None
    return None


def _doc_meta(doc, path: Path, now: datetime) -> tuple[dict | None, str | None]:
    if not isinstance(doc, dict):
        return None, "not_object"
    req_id = doc.get("id") or doc.get("rid")
    if req_id is not None:
        req_id = str(req_id).strip()
    if not req_id or not FILENAME_ID_RE.match(path.name):
        if req_id is None or not req_id:
            return None, "missing_id"
        if path.name != f"{req_id}.json":
            return None, "filename_id_mismatch"
    if path.name != f"{req_id}.json":
        return None, "filename_id_mismatch"
    kind = doc.get("kind")
    if kind is None and isinstance(doc.get("results"), dict):
        kind = "x_fetch"
    if kind not in ("x_fetch", "cold_hunt_bundle"):
        return None, "unsupported_kind"
    if not isinstance(doc.get("ok"), bool):
        return None, "bad_ok"
    fetched = parse_utc(doc.get("fetched_at"))
    if fetched is None:
        return None, "bad_timestamp"
    if (fetched - now).total_seconds() > FUTURE_TOLERANCE_S:
        return None, "future_timestamp"
    return {"id": req_id, "kind": kind, "fetched_at": _iso_precise(fetched), "doc": doc}, None


def _is_maintenance_reply(doc) -> bool:
    if not isinstance(doc, dict):
        return False
    kind = doc.get("kind")
    if kind in ("message", "reply", "maintenance"):
        return True
    if kind in ("x_fetch", "cold_hunt_bundle"):
        return False
    return any(key in doc for key in ("from", "to", "approved_by", "effective_limits", "thread_order", "output"))


def _read_staged_request(rid: str):
    try:
        import grok_bridge
        fn = getattr(grok_bridge, "read_staged_request", None)
        if callable(fn):
            doc = fn(rid)
            return doc if isinstance(doc, dict) else None
    except Exception:
        return None
    return None


def _staged_keys(doc: dict, kind: str) -> list[str]:
    if not isinstance(doc, dict):
        return []
    if kind == "cold_hunt_bundle":
        discovery = doc.get("discovery")
        if isinstance(discovery, list):
            keys = [item.get("key") for item in discovery if isinstance(item, dict) and isinstance(item.get("key"), str)]
            if keys:
                return _dedup_keys(keys)
    return _requested_keys(doc)


def _dedup_keys(values) -> list[str]:
    out, seen = [], set()
    for value in values or []:
        if not isinstance(value, str):
            continue
        key = value.strip()
        if key and key not in seen:
            seen.add(key)
            out.append(key)
    return out


def _page_item_ok(item, depth: int = 0, key: str = "tweets") -> bool:
    return _page_payload_ok(item, depth, key)


def _page_payload_ok(value, depth: int = 0, key: str = "tweets") -> bool:
    leaves, failed, empty_ok = _decode_page(value, key, [], depth)
    if failed:
        return False
    return bool(leaves) or empty_ok


def _page_payload_failed(value, depth: int = 0) -> bool:
    if depth > 8:
        return False
    if isinstance(value, list):
        return any(_page_payload_failed(item, depth + 1) for item in value)
    if isinstance(value, dict):
        if "ok" in value and value.get("ok") is False:
            return True
        for field in ("error", "errors"):
            if field in value and value.get(field) not in (None, False, "", [], {}):
                return True
        for field in ("data", "tweets", "items"):
            if field in value and _page_payload_failed(value.get(field), depth + 1):
                return True
    return False


def _collect_key_errors(doc: dict) -> dict:
    errors = {}
    for field in ("errors", "key_errors"):
        value = doc.get(field)
        if isinstance(value, dict):
            for key, item in value.items():
                if isinstance(key, str) and item not in (None, False, "", [], {}):
                    errors[key] = item
    top = doc.get("error")
    if isinstance(top, dict):
        for key, item in top.items():
            if isinstance(key, str) and item not in (None, False, "", [], {}) and key not in errors:
                errors[key] = item
    return errors


def _cold_rows(doc: dict, requested: list[str], key: str, includes: dict, fetched_at: str,
               now: datetime) -> tuple[list[dict], set[str]]:
    rows: list[dict] = []
    covered: set[str] = set()
    adapted_includes = _safe_adapt_includes(includes)
    base_users_cache: dict[tuple[str, bool], dict] = {}
    adapted_parent_inc: dict | None = None

    def _users_for(page_key: str, with_parent_inc: bool) -> dict:
        cache_key = (page_key, with_parent_inc)
        cached = base_users_cache.get(cache_key)
        if cached is not None:
            return cached
        users_map: dict = {}
        _apply_include_users(users_map, adapted_includes, page_key)
        if with_parent_inc and isinstance(adapted_parent_inc, dict):
            _apply_include_users(users_map, adapted_parent_inc, page_key)
        base_users_cache[cache_key] = users_map
        return users_map

    def add_page(value, page_key: str, parent_id: str | None = None, use_parent_inc: bool = False) -> list[dict]:
        added = []
        for entry in normalize_page(
            value,
            key=page_key,
            includes=adapted_includes,
            fetched_at=fetched_at,
            now=now,
            includes_adapted=True,
            base_users=_users_for(page_key, use_parent_inc),
        ):
            if parent_id and not entry.get("parent_id"):
                entry["parent_id"] = parent_id
            rows.append(entry)
            added.append(entry)
        return added

    parents = doc.get("parents")
    if isinstance(parents, dict) and "data" in parents:
        parent_inc = parents.get("includes") if isinstance(parents.get("includes"), dict) else None
        if parent_inc:
            adapted_parent_inc = _safe_adapt_includes(parent_inc)
        parent_items = parents.get("data")
        if isinstance(parent_items, dict):
            parent_items = [parent_items]
    else:
        parent_inc = None
        parent_items = parents
    if isinstance(parent_items, list):
        for item in parent_items:
            if not isinstance(item, dict):
                continue
            raw_key = item.get("_source_key") if isinstance(item.get("_source_key"), str) else ""
            raw_key = raw_key.strip()
            verified_key = raw_key if raw_key in requested else ""
            page_key = verified_key or key
            before = len(rows)
            added = add_page([item], page_key, None, adapted_parent_inc is not None)
            if verified_key and any(entry.get("_source_key") == verified_key for entry in added):
                covered.add(verified_key)
            source_text = item.get("_source") if isinstance(item.get("_source"), str) else ""
            if "breakout list" in source_text.casefold() or item.get("_spec") == "breakout":
                for entry in rows[before:]:
                    entry["keys"] = sorted(set(entry.get("keys") or []) | {"2126784361575899343"})
    parent_keys = {}
    for row in rows:
        if row.get("id"):
            raw_key = row.get("_source_key")
            if isinstance(raw_key, str) and raw_key in requested:
                parent_keys[str(row.get("id"))] = raw_key
            else:
                row_keys = row.get("keys") or []
                parent_keys[str(row.get("id"))] = next((k for k in row_keys if k in requested), key)
    threads = doc.get("threads")
    if isinstance(threads, dict):
        for pid, value in threads.items():
            try:
                adapted_thread = adapt_thread_value(value)
            except ValueError:
                continue
            if not isinstance(adapted_thread, dict):
                continue
            replies = adapted_thread.get("replies")
            page_key = parent_keys.get(str(pid), key)
            if isinstance(replies, dict) and "data" in replies:
                if isinstance(replies.get("data"), (list, dict)):
                    add_page(replies, page_key, str(pid))
            elif isinstance(replies, list):
                add_page(replies, page_key, str(pid))
            elif "data" in adapted_thread and isinstance(adapted_thread.get("data"), (list, dict)):
                add_page(adapted_thread, page_key, str(pid))
    manual = doc.get("manual_replies")
    if isinstance(manual, (list, dict)):
        if isinstance(manual, list):
            added = add_page(manual, "manual" if "manual" in requested else key, None)
            for entry in added:
                entry["is_manual_reply"] = True
                entry["is_outgoing"] = True
            if "manual" in requested:
                covered.add("manual")
        elif "data" in manual and isinstance(manual.get("data"), (list, dict)):
            added = add_page(manual, "manual" if "manual" in requested else key, None)
            for entry in added:
                entry["is_manual_reply"] = True
                entry["is_outgoing"] = True
            if "manual" in requested:
                covered.add("manual")
    return rows, covered


def read_bundles(inbox_dir: Path, explicit: Path | None, now: datetime) -> tuple[list[dict], dict]:
    """Read local inbox bundles and optional explicit file into rows plus coverage."""
    inbox = Path(inbox_dir)
    files: list[tuple[Path, bool]] = []
    if inbox.is_dir():
        for p in sorted(inbox.glob("*.json")):
            if FILENAME_ID_RE.match(p.name):
                files.append((p, False))
    if explicit is not None:
        files.append((Path(explicit), True))
    files.sort(key=lambda item: (0 if item[1] else 1, str(item[0])))
    seen_reqs: set[str] = set()
    accepted: dict[str, dict] = {}
    notes: list[str] = []
    rows_by_id: dict[str, dict] = {}
    for path, is_explicit in files:
        doc, load_err = _load_json_file(path)
        if load_err is None and _is_maintenance_reply(doc):
            continue
        if load_err is not None:
            notes.append(f"invalid file {path.name}: {load_err}")
            continue
        meta, err = _doc_meta(doc, path, now)
        if err is not None:
            notes.append(f"invalid file {path.name}: {err}")
            continue
        req_id = meta["id"]
        if req_id in seen_reqs:
            notes.append(f"duplicate request {req_id}")
            continue
        seen_reqs.add(req_id)
        staged = _read_staged_request(req_id)
        staged_keys = _staged_keys(staged, meta["kind"]) if isinstance(staged, dict) else []
        requested = staged_keys if staged_keys else _requested_keys(doc)
        if not requested:
            notes.append(f"invalid file {path.name}: missing_keys")
            continue
        if doc.get("ok") is False:
            accepted[req_id] = {"id": req_id, "kind": meta["kind"], "fetched_at": meta["fetched_at"],
                                "doc": doc, "requested": list(requested), "failed": True,
                                "failed_keys": list(requested), "missing": list(requested), "covered": {},
                                "pending": False, "explicit": is_explicit}
            continue
        if meta["kind"] == "cold_hunt_bundle":
            try:
                adapted = adapt_cold_bundle(json.loads(json.dumps(doc)))
            except Exception:
                notes.append(f"invalid file {path.name}: bad_cold_bundle")
                continue
            if not isinstance(adapted, dict):
                notes.append(f"invalid file {path.name}: bad_cold_bundle")
                continue
            includes = adapted.get("includes") if isinstance(adapted.get("includes"), dict) else {}
            cold_rows, covered_set = _cold_rows(adapted, requested, "cold", includes, meta["fetched_at"], now)
            for entry in cold_rows:
                reconcile_snapshot(rows_by_id, entry)
            missing = [key for key in requested if key not in covered_set]
            pending = "parents" not in adapted and "data" not in adapted and not covered_set
            accepted[req_id] = {"id": req_id, "kind": meta["kind"], "fetched_at": meta["fetched_at"],
                                "doc": doc, "requested": list(requested), "failed": False,
                                "failed_keys": [], "missing": missing,
                                "covered": {key: meta["fetched_at"] for key in covered_set},
                                "pending": pending, "explicit": is_explicit}
            continue
        data = doc.get("data") if isinstance(doc.get("data"), dict) else doc.get("results")
        errors = _collect_key_errors(doc)
        covered: dict[str, str] = {}
        missing: list[str] = []
        failed_keys: list[str] = []
        pending = False
        if not isinstance(data, dict):
            if ("data" not in doc and "results" not in doc) or data is None:
                pending = True
            else:
                missing = list(requested)
            accepted[req_id] = {"id": req_id, "kind": meta["kind"], "fetched_at": meta["fetched_at"],
                                "doc": doc, "requested": list(requested), "failed": False,
                                "failed_keys": failed_keys, "missing": missing, "covered": covered,
                                "pending": pending, "explicit": is_explicit}
            continue
        includes = _safe_adapt_includes(doc.get("includes")) if isinstance(doc.get("includes"), dict) else {}
        for key in requested:
            if key in errors:
                missing.append(key)
                failed_keys.append(key)
                continue
            if key not in data:
                missing.append(key)
                continue
            value = data.get(key)
            if not _page_payload_ok(value, key=key):
                if _page_payload_failed(value):
                    failed_keys.append(key)
                missing.append(key)
                continue
            covered[key] = meta["fetched_at"]
            for entry in normalize_page(value, key=key, includes=includes, fetched_at=meta["fetched_at"],
                                        now=now, includes_adapted=True):
                reconcile_snapshot(rows_by_id, entry)
        accepted[req_id] = {"id": req_id, "kind": meta["kind"], "fetched_at": meta["fetched_at"],
                            "doc": doc, "requested": list(requested), "failed": False,
                            "failed_keys": failed_keys, "missing": missing, "covered": covered,
                            "pending": pending, "explicit": is_explicit}
    coverage = {
        "status": "missing",
        "request_ids": sorted(accepted.keys()),
        "missing_keys": [],
        "needs_bundle": False,
        "notes": notes,
    }
    return _finalize_coverage(list(rows_by_id.values()), accepted, coverage, now)


def _requested_keys(doc: dict) -> list[str]:
    if not isinstance(doc, dict):
        return []
    keys: list[str] = []
    fetch = doc.get("fetch")
    if isinstance(fetch, dict) and isinstance(fetch.get("fetches"), list):
        for item in fetch["fetches"]:
            if isinstance(item, dict) and isinstance(item.get("key"), str):
                keys.append(item["key"])
    if isinstance(doc.get("keys"), list):
        keys.extend(k for k in doc["keys"] if isinstance(k, str))
    discovery = doc.get("discovery")
    if isinstance(discovery, list):
        for item in discovery:
            if isinstance(item, dict) and isinstance(item.get("key"), str):
                keys.append(item["key"])
    return _dedup_keys(keys)


def _finalize_coverage(rows: list[dict], accepted: dict, coverage: dict, now: datetime) -> tuple[list[dict], dict]:
    all_keys: set[str] = set()
    key_state: dict[str, tuple[tuple[float, int, int], str, str]] = {}
    notes = list(coverage.get("notes", []))

    def note(key: str, info: dict, state: str, req_id: str) -> None:
        fetched = parse_utc(info.get("fetched_at"))
        ts = fetched.timestamp() if fetched is not None else float("-inf")
        explicit = 1 if info.get("explicit") else 0
        fail_rank = 1 if state == "failed" else 0
        cand = (ts, explicit, fail_rank)
        prev = key_state.get(key)
        if prev is None or cand > prev[0]:
            key_state[key] = (cand, state, str(req_id))

    for req_id, info in accepted.items():
        doc = info.get("doc") or {}
        req_keys = set(info.get("requested") or _requested_keys(doc))
        all_keys.update(req_keys)
        if info.get("failed"):
            for key in (info.get("failed_keys") or req_keys):
                note(str(key), info, "failed", req_id)
            notes.append(f"failed request {req_id}")
            continue
        if info.get("pending"):
            for key in req_keys:
                note(str(key), info, "pending", req_id)
            continue
        fetched = parse_utc(info.get("fetched_at"))
        fresh = fetched is not None and (now - fetched).total_seconds() <= BUNDLE_FRESH_H * 3600.0
        failed_set = set(info.get("failed_keys") or [])
        covered = set((info.get("covered") or {}).keys())
        for key in req_keys:
            key = str(key)
            if key in failed_set:
                note(key, info, "failed", req_id)
            elif key in covered:
                note(key, info, "fresh" if fresh else "stale", req_id)
            else:
                note(key, info, "missing", req_id)
    fresh_keys = {k for k, (_cand, state, _rid) in key_state.items() if state == "fresh"}
    stale_keys = {k for k, (_cand, state, _rid) in key_state.items() if state == "stale"}
    failed_keys = {k for k, (_cand, state, _rid) in key_state.items() if state == "failed"}
    pending_keys = {k for k, (_cand, state, _rid) in key_state.items() if state == "pending"}
    pending_ids = sorted({rid for _k, (_cand, state, rid) in key_state.items()
                          if state == "pending" and rid})
    missing = sorted(all_keys - fresh_keys)
    if fresh_keys and not missing:
        status = "fresh"
    elif fresh_keys:
        status = "partial"
    elif pending_keys:
        status = "pending"
    elif stale_keys:
        status = "stale"
    elif failed_keys:
        status = "failed"
    else:
        status = "missing"
    if status != "fresh":
        keys_text = ",".join(missing) if missing else "none"
        notes.append(f"missing inbound coverage: status={status} keys={keys_text}")
    coverage.pop("_failures", None)
    coverage["status"] = status if status in TERMINAL_STATUS else "missing"
    coverage["missing_keys"] = missing
    coverage["needs_bundle"] = status != "fresh"
    coverage["notes"] = notes
    if pending_ids:
        coverage["pending_ids"] = pending_ids
    return rows, coverage

WORD_RE = re.compile(r"[a-z0-9_#@]+")
URL_RE = re.compile(r"https?://\S+|www\.\S+")
MENTION_RE = re.compile(r"@[A-Za-z0-9_]+")
STOPWORDS = set("a an the and or but if then than so to of in on at by for with from as is are was were be been "
                "being this that these those it its-reaching its i you he she we they me him her us them my your our his her "
                "their what which who whom when where why how not no nor do does did done have has had having will would "
                "can could should may might must shall just also very too more most much many some any each every no no "
                "new today post posts ai about into out up down over under again further once here there all own same"
                .split())


def clean_text(text: str) -> str:
    value = URL_RE.sub(" ", text or "")
    value = MENTION_RE.sub(" ", value)
    value = value.casefold()
    value = re.sub(r"[^a-z0-9_ ]+", " ", value)
    return value


def tokenize(text: str) -> list[str]:
    words = [w for w in WORD_RE.findall(clean_text(text)) if len(w) > 1 and w not in STOPWORDS]
    return words


def ngrams(tokens: list[str], n: int) -> list[str]:
    if n <= 0 or len(tokens) < n:
        return []
    grams = []
    for idx in range(len(tokens) - n + 1):
        grams.append(" ".join(tokens[idx:idx + n]))
    return grams


def phrase_set(text: str) -> set[str]:
    tokens = tokenize(text)
    out = set(tokens)
    out.update(ngrams(tokens, 2))
    out.update(ngrams(tokens, 3))
    return out


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / float(len(a | b))


REJECTED_SOURCE_MARKER_RE = re.compile(r"rejected_source_id\s*[:=]\s*[\"']?(https?://[^\s\"']+|[0-9]{15,25})", re.I)
REJECTION_HEADING_RE = re.compile(r"^#+.*\b(reject(?:ed|ion)?|retired|excluded|exclusions?|hard exclusions?|never reference)\b.*$", re.I)
ACTIVE_HEADING_RE = re.compile(r"^#+\s*active\s+focus(?:es)?\b", re.I)
NONFOCUS_HEADING_RE = re.compile(r"^#+\s*(?:explicit\s+)?non[-\s]?focus(?:es)?\b", re.I)
X_URL_ID_RE = re.compile(r"https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/[A-Za-z0-9_]{1,15}/status/([0-9]{10,25})", re.I)
X_SOURCE_ID_RE = re.compile(r"(?<!\d)([0-9]{15,25})(?!\d)")
HARD_EXCLUDED_IDS = {"2132846189339181291"}


def _rule_texts(rules_dir: Path) -> dict[str, str]:
    out = {}
    root = Path(rules_dir)
    names = ("ideas/active-focus.md", "ideas/IDEA-RULES.md", "ideas/learned-ideas.md",
             "writer/ideation-playbook.md", "writer/story-bible.md", "competitors/watchlist.md")
    for name in names:
        path = root / name
        try:
            out[name] = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            out[name] = ""
    for sub in ("ideas", "writer", "competitors"):
        base = root / sub
        if not base.is_dir():
            continue
        for path in sorted(base.glob("*.md")):
            rel = path.relative_to(root).as_posix()
            if rel in out:
                continue
            try:
                out[rel] = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                out[rel] = ""
    return out


def _extract_source_refs(value) -> tuple[set[str], set[str]]:
    ids, urls = set(), set()
    items = value if isinstance(value, (list, tuple, set)) else [value]
    for item in items:
        if isinstance(item, dict):
            sub_ids, sub_urls = _extract_source_refs(list(item.values()))
            ids.update(sub_ids)
            urls.update(sub_urls)
            continue
        if not isinstance(item, str):
            continue
        text = item.strip()
        if not text:
            continue
        found_urls = URL_RE.findall(text)
        for url in found_urls:
            urls.add(url)
            match = X_URL_ID_RE.search(url)
            if match:
                ids.add(match.group(1))
        if ID_RE.match(text) and 10 <= len(text) <= 25:
            ids.add(text)
    return ids, urls


def parse_rejection_ids(text: str) -> set[str]:
    ids = set()
    body = text or ""
    for match in REJECTED_SOURCE_MARKER_RE.finditer(body):
        value = match.group(1)
        url_match = X_URL_ID_RE.search(value)
        if url_match:
            ids.add(url_match.group(1))
        elif ID_RE.match(value) and 15 <= len(value) <= 25:
            ids.add(value)
    in_section = False
    for line in body.splitlines():
        if line.lstrip().startswith("#"):
            in_section = bool(REJECTION_HEADING_RE.match(line.strip()))
            continue
        if in_section:
            ids.update(X_URL_ID_RE.findall(line))
            ids.update(X_SOURCE_ID_RE.findall(line))
    return ids


def parse_focus_phrases(text: str) -> tuple[list[str], list[str]]:
    active, non = [], []
    section = None
    for line in (text or "").splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            if NONFOCUS_HEADING_RE.match(stripped):
                section = "non"
            elif ACTIVE_HEADING_RE.match(stripped):
                section = "active"
            else:
                section = None
            continue
        if section not in ("active", "non"):
            continue
        if line[:1].isspace() and stripped.startswith(("-", "*")):
            continue
        cleaned = re.sub(r"^[-*0-9.\s]+", "", stripped).strip()
        cleaned = cleaned.replace("**", "").strip()
        if not cleaned or cleaned.endswith(":"):
            if not cleaned:
                continue
        if not cleaned:
            continue
        (active if section == "active" else non).append(cleaned.casefold())
    active = [p for p in active if not any(p == n or p in n or n in p for n in non)]
    return active, non


def _own_posts(export: dict, now: datetime) -> tuple[list[dict], list[dict]]:
    own, replies, cutoff = [], [], now - dt.timedelta(days=30)
    if not isinstance(export, dict):
        return own, replies
    sources = []
    if isinstance(export.get("own_posts"), list):
        sources.extend(export.get("own_posts") or [])
    if isinstance(export.get("manual_replies"), list):
        for item in export.get("manual_replies") or []:
            if isinstance(item, dict) and not item.get("is_reply"):
                item = dict(item, is_reply=True)
            sources.append(item)
    for item in sources:
        if not isinstance(item, dict):
            continue
        created = parse_utc(item.get("created_at"))
        if created is None or created < cutoff:
            continue
        if (created - now).total_seconds() > FUTURE_TOLERANCE_S:
            continue
        entry = dict(item)
        entry["created_at"] = utc_iso(created)
        if item.get("is_reply") is True:
            replies.append(entry)
        else:
            own.append(entry)
    return own, replies


def _within_window(item: dict, now: datetime, days: int = 30) -> bool:
    cutoff = now - dt.timedelta(days=days)
    for field in ("created_at", "saved", "updated_at", "pushed_at", "posted_at", "date", "timestamp"):
        parsed = parse_utc(item.get(field))
        if parsed is not None and parsed < cutoff:
            return False
    return True


def _load_drafts_doc(drafts_doc):
    if drafts_doc is None:
        doc, err = _read_json_file(STATE_DIR / "drafts.json")
        drafts_doc = doc if err is None else None
    if isinstance(drafts_doc, dict):
        items = drafts_doc.get("drafts") if isinstance(drafts_doc.get("drafts"), list) else []
    elif isinstance(drafts_doc, list):
        items = drafts_doc
    else:
        items = []
    return items


def _load_recent_metrics(export: dict, drafts_doc) -> dict:
    doc, err = _read_json_file(STATE_DIR / "idea-metrics.json")
    metrics = doc if err is None and isinstance(doc, dict) else {}
    if isinstance(export, dict) and isinstance(export.get("metrics"), dict):
        metrics = export["metrics"]
    return metrics


def build_context(export: dict, rules_dir: Path, now: datetime, *, drafts_doc=None,
                  extra_own_posts: list[dict] | None = None) -> dict:
    """Local rules, own history, ideas, drafts, metrics and story bible as ranking context."""
    export = export if isinstance(export, dict) else {}
    texts = _rule_texts(rules_dir)
    active, non = parse_focus_phrases(texts.get("ideas/active-focus.md", ""))
    reject_text = "\n".join((texts.get("ideas/learned-ideas.md", ""),
                              texts.get("ideas/IDEA-RULES.md", ""),
                              texts.get("writer/ideation-playbook.md", "")))
    rejected = parse_rejection_ids(reject_text)
    own, own_replies = _own_posts(export, now)
    extras = [p for p in (extra_own_posts or []) if isinstance(p, dict)]
    unique_posts, seen_post_ids = [], set()
    for post in own + own_replies + extras:
        pid = post.get("id") or post.get("tweet_id") or post.get("rid")
        key = str(pid) if pid is not None and str(pid).strip() else f"text:{len(unique_posts)}:{post.get('text', '')[:40]}"
        if key in seen_post_ids:
            continue
        seen_post_ids.add(key)
        unique_posts.append(post)
    expertise_counts: dict[str, int] = {}
    product_hits = set()
    for post in unique_posts:
        raw_text = str(post.get("text") or "")
        toks = set(tokenize(raw_text))
        for token in toks:
            expertise_counts[token] = expertise_counts.get(token, 0) + 1
        for pattern, name in PRODUCT_PATTERNS:
            if pattern.search(raw_text):
                product_hits.add(name)
        for token in set(_product_tokens(raw_text)):
            if token in PRODUCT_TOKENS or "_" in token:
                product_hits.add(token)
    expertise = {t for t, count in expertise_counts.items() if count >= 2}
    expertise.update(product_hits)
    for token in tokenize(" ".join(active)):
        if token in expertise_counts:
            expertise.add(token)
    own_ids = {str(p.get("id")) for p in own + own_replies if p.get("id") is not None}
    own_texts = [str(p.get("text") or "") for p in unique_posts]
    own_urls = {str(p.get("url")) for p in own + own_replies if p.get("url")}
    parent_ids = {str(p.get("parent_id")) for p in own_replies if p.get("parent_id") is not None}
    ideas = export.get("ideas") if isinstance(export.get("ideas"), list) else []
    drafts_items = _load_drafts_doc(drafts_doc)
    recent_metrics = _load_recent_metrics(export, drafts_doc)
    dismissed_ids = set()
    dismissed_urls = set()
    dismissed_texts = []
    for item in ideas:
        if not isinstance(item, dict):
            continue
        status = str(item.get("status") or "").casefold()
        if status not in ("pending", "dismissed", "rejected", "held", "pushed", "scheduled", "posted"):
            continue
        if not _within_window(item, now):
            continue
        if item.get("id") is not None:
            dismissed_ids.add(str(item.get("id")))
        for field in ("source_id", "source_ids", "source_url", "source_urls", "original_source_url",
                      "original_source_urls", "url", "urls", "parent_id", "replied_to_id",
                      "rejected_source_id", "quote_url", "link", "links", "why", "grok_item"):
            ids, urls = _extract_source_refs(item.get(field))
            dismissed_ids.update(ids)
            dismissed_urls.update(urls)
        for field in ("text", "edited_text"):
            if isinstance(item.get(field), str) and item.get(field).strip():
                dismissed_texts.append(item[field])
                ids, urls = _extract_source_refs(item[field])
                dismissed_ids.update(ids)
                dismissed_urls.update(urls)
    for draft in drafts_items:
        if not isinstance(draft, dict):
            continue
        pushed = (draft.get("pushed") is True or bool(draft.get("pushed_at"))
                  or any(draft.get(k) for k in ("external_id", "tweet_id", "posted_tweet_id", "pushed_id")))
        if not pushed or not _within_window(draft, now):
            continue
        if draft.get("id") is not None:
            dismissed_ids.add(str(draft.get("id")))
        for field in ("source_id", "source_ids", "source_url", "source_urls", "url", "urls",
                      "link", "links", "parent_id", "quote_url", "external_id", "tweet_id"):
            ids, urls = _extract_source_refs(draft.get(field))
            dismissed_ids.update(ids)
            dismissed_urls.update(urls)
        for field in ("text", "edited_text"):
            if isinstance(draft.get(field), str) and draft.get(field).strip():
                dismissed_texts.append(draft[field])
                ids, urls = _extract_source_refs(draft[field])
                dismissed_ids.update(ids)
                dismissed_urls.update(urls)
    return {
        "now": utc_iso(now),
        "expertise_tokens": sorted(expertise),
        "focus_phrases": active,
        "non_focus_phrases": non,
        "rejected_ids": rejected,
        "own_ids": own_ids,
        "own_urls": own_urls,
        "own_texts": own_texts,
        "own_parent_ids": parent_ids,
        "dismissed_ids": dismissed_ids,
        "dismissed_urls": dismissed_urls,
        "dismissed_texts": dismissed_texts,
        "metrics": recent_metrics,
        "story_bible": texts.get("writer/story-bible.md", ""),
        "inbound_reply_count": len(own_replies),
        "rules": texts,
    }


def _hard_exclusion_reason(row: dict, context: dict) -> str | None:
    text = str(row.get("text") or "")
    low = text.casefold()
    rid = str(row.get("id") or "")
    parent = str(row.get("parent_id") or "")
    if rid in HARD_EXCLUDED_IDS or parent in HARD_EXCLUDED_IDS:
        return "excluded_reply_id"
    if rid and rid in context.get("rejected_ids", set()):
        return "rejected_id"
    url = str(row.get("url") or "")
    for src_id in X_URL_ID_RE.findall(url):
        if src_id in context.get("rejected_ids", set()) or src_id in HARD_EXCLUDED_IDS:
            return "rejected_url"
    if re.search(r"\blifetime\s+(?:pricing|deal|plan)\b", low):
        return "lifetime_pricing_example"
    if re.search(r"\b261[.,]9k\b", low) or ("vibe coding" in low and re.search(r"\bnov(?:ember)?\.?\s*10\b", low)):
        return "retired_nov10_post"
    if re.search(r"\bhow i use ai to write (?:better )?hooks\b|\bmeta hook\b|\bwrite better hooks\b|\bhook writing tips\b", low):
        return "meta_hook_tips"
    if re.search(r"\b(?:top|best)\s+\d+\s+(?:github\s+)?(?:repos|repositories|ai\s+tools|tools)\b|\broundup\b|\bround-up\b", low):
        return "roundup"
    if re.search(r"\bconnect[- ]?farm|\bengagement[- ]bait\b|\bbookmark this\b|\brepost to save\b|\bdrop a comment\b|\bfollow for more\b|\bcomment .* (?:below|to get|to receive)\b", low):
        return "connect_bait"
    if re.search(r"\bpura(?:\s+app)?\b|\btiktok\s+slideshow\b|\bmobile ios\b|\bapple search ads\b", low):
        return "parked_topic"
    if re.search(r"\b(?:just launched|launches today|launched today|announcing|just dropped|now available|is here)\b", low):
        evidence = re.search(r"```|\bworkflow\b|\bsetup\b|\bprompt\b|\bstep(?:s)?\b|\bguide\b|\btutorial\b|\btemplate\b|\bbenchmark(?:ed)?\b|\btested\b|\bhow to\b", low)
        if not evidence:
            return "launch_recap_no_workflow"
    if re.search(r"\bbreaking[- ]news\b", low) and not re.search(r"\btested\b|\bbenchmark(?:ed)?\b|\bworkflow\b|\bsetup\b", low):
        return "unverified_breaking_news"
    toks = set(tokenize(text))
    for phrase in context.get("non_focus_phrases") or []:
        if not isinstance(phrase, str):
            continue
        if len(phrase) >= 4 and phrase in low:
            return "non_focus"
        ptoks = set(tokenize(phrase))
        if len(ptoks) >= 2 and ptoks <= toks:
            return "non_focus"
    return None


def is_duplicate(row: dict, context: dict) -> tuple[bool, str | None]:
    rid = str(row.get("id") or "")
    url = str(row.get("url") or "")
    if rid and (rid in context.get("own_ids", set()) or rid in context.get("dismissed_ids", set())
                or rid in context.get("rejected_ids", set()) or rid in HARD_EXCLUDED_IDS):
        return True, "exact_id"
    url_ids = set(X_URL_ID_RE.findall(url)) if url else set()
    if url_ids and (url_ids & set(context.get("rejected_ids", set())) or url_ids & HARD_EXCLUDED_IDS):
        return True, "exact_url"
    if url and (url in context.get("own_urls", set()) or url in context.get("dismissed_urls", set())):
        return True, "exact_url"
    row_tokens_list = tokenize(str(row.get("text") or ""))
    norm = " ".join(row_tokens_list)
    target_tokens = set(row_tokens_list)
    own_texts = context.get("own_texts") or []
    dismissed_texts = context.get("dismissed_texts") or []
    cache_sig = (id(own_texts), len(own_texts), id(dismissed_texts), len(dismissed_texts))
    cache = context.get("_dup_text_cache")
    if not isinstance(cache, tuple) or len(cache) != 3 or cache[0] != cache_sig:
        prior_norms: set[str] = set()
        prior_token_sets: list[set[str]] = []
        for prior in list(own_texts) + list(dismissed_texts):
            ptoks_list = tokenize(prior)
            if ptoks_list:
                prior_norms.add(" ".join(ptoks_list))
                ptoks_set = set(ptoks_list)
                if len(ptoks_set) >= 5:
                    prior_token_sets.append(ptoks_set)
        cache = (cache_sig, prior_norms, prior_token_sets)
        context["_dup_text_cache"] = cache
    _, prior_norms, prior_token_sets = cache
    if norm and norm in prior_norms:
        return True, "normalized_text"
    tlen = len(target_tokens)
    if tlen >= 5:
        for prior_tokens in prior_token_sets:
            plen = len(prior_tokens)
            if plen * 5 < tlen * 4 or tlen * 5 < plen * 4:
                continue
            if jaccard(target_tokens, prior_tokens) >= 0.8:
                return True, "token_jaccard"
    excluded = _hard_exclusion_reason(row, context)
    if excluded:
        return True, excluded
    return False, None


SOURCE_META_RE = re.compile(r"(?:^|[\s(])source\s*[=:]\s*([a-z][a-z0-9_-]{1,30})", re.I)


def _budget_exhausted(payload: dict, budget_left) -> bool:
    def depleted(value) -> bool:
        if isinstance(value, dict):
            for key, item in value.items():
                low = str(key).casefold()
                if any(word in low for word in ("remain", "left", "available")):
                    if isinstance(item, (int, float)) and not isinstance(item, bool) and item <= 0:
                        return True
                if depleted(item):
                    return True
            return False
        return False

    if depleted(budget_left):
        return True
    left = payload.get("left_before") if isinstance(payload, dict) else None
    if isinstance(left, (int, float)) and not isinstance(left, bool) and left <= 0:
        return True
    return False


def _provider_source(payload: dict, stdout: str, stderr: str) -> str | None:
    candidates = set()
    raw_payload = payload.get("source") if isinstance(payload, dict) else None
    if isinstance(raw_payload, str) and raw_payload.strip():
        candidates.add(raw_payload.strip().casefold())
    try:
        parsed = _strict_json_loads(str(stdout or ""))
        if isinstance(parsed, dict) and isinstance(parsed.get("source"), str) and parsed["source"].strip():
            candidates.add(parsed["source"].strip().casefold())
    except (ValueError, TypeError):
        pass
    for line in str(stderr or "").splitlines():
        if "source" not in line.casefold():
            continue
        for match in SOURCE_META_RE.finditer(line):
            candidates.add(match.group(1).casefold())
    if not candidates or len(candidates) > 3:
        return None if not candidates else "ambiguous"
    normalized = set()
    for value in candidates:
        if value in ("monid", "monidread"):
            normalized.add("monid")
        elif value in ("burners-fallback", "burners_fallback"):
            normalized.add("burners-fallback")
        elif value in ("burners", "xread", "burner"):
            normalized.add("burners")
        elif value in ("grokbot-x-api", "local-cache"):
            normalized.add(value)
        else:
            return "ambiguous"
    if normalized == {"burners", "burners-fallback"}:
        return "burners-fallback"
    if len(normalized) == 1:
        return next(iter(normalized))
    return "ambiguous"


FALLBACK_MAX_WINDOW_H = 168.0


def _fallback_window_hours(key: str, since, now: datetime, hours: float | None) -> float | None:
    if since:
        when = parse_utc(since)
        if when is not None:
            horizon = (now - when).total_seconds() / 3600.0
            if horizon < 0:
                horizon = 0.0
            return min(horizon, FALLBACK_MAX_WINDOW_H)
    if key.startswith("idea_format_"):
        return FALLBACK_MAX_WINDOW_H
    if key.startswith("idea_roster_"):
        return 48.0
    if key.startswith("idea_pop_"):
        return 24.0
    if hours is not None:
        return min(float(hours), FALLBACK_MAX_WINDOW_H)
    return FALLBACK_MAX_WINDOW_H


def fallback_search(queries: list, *, reason: str, runner=None, handoff: Path | None = None,
                    now: datetime | None = None, hours: float | None = None,
                    clock=None) -> tuple[list[dict], list[dict]]:
    """Serial fallback via cosctl x search, capped at 4 distinct queries, stops on any terminal signal."""
    now = now if isinstance(now, datetime) and now.tzinfo is not None else datetime.now(timezone.utc)
    now = now.astimezone(timezone.utc)
    wall_clock = clock if callable(clock) else time.time
    attempts: list[dict] = []
    rows: list[dict] = []
    selected: list[tuple[str, str, float | None]] = []
    seen: set[str] = set()
    for raw in queries or []:
        if isinstance(raw, dict):
            q = str(raw.get("query") or "").strip()
            key = str(raw.get("key") or q)
            since = raw.get("since")
        else:
            q = str(raw or "").strip()
            key = q
            since = None
        if not q or q.casefold() in seen:
            continue
        seen.add(q.casefold())
        if since and not re.search(r"since_time:|since:", q, re.I):
            when = parse_utc(since)
            if when is not None:
                q = f"{q} since_time:{max(0, int(when.timestamp()))}"
        if len(q) > 512:
            continue
        window_h = _fallback_window_hours(key, since, now, hours)
        selected.append((key, q, window_h))
        if len(selected) >= FALLBACK_MAX_CALLS:
            break
    if not selected:
        return rows, attempts
    target = Path(handoff) if handoff is not None else LAST_XREAD
    for key, query, window_h in selected:
        nonce = secrets.token_hex(16)
        env = dict(os.environ, TMPDIR="/tmp", COS_XREAD_NONCE=nonce)
        cmd = [sys.executable, str(COSCTL), "x", "search", query, "--source", "auto"]
        attempt = {"key": key, "source": None, "reason": reason, "rows": None, "cost": None,
                   "budget_left": None, "terminal": False}
        attempts.append(attempt)
        try:
            if callable(runner):
                res = runner(cmd, env=env, timeout=X_READ_TIMEOUT_S)
                rc = getattr(res, "returncode", None) if not isinstance(res, dict) else res.get("returncode")
                stdout = getattr(res, "stdout", "") if not isinstance(res, dict) else res.get("stdout", "")
                stderr = getattr(res, "stderr", "") if not isinstance(res, dict) else res.get("stderr", "")
            else:
                proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=X_READ_TIMEOUT_S)
                rc, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
        except subprocess.TimeoutExpired:
            attempt["reason"] = "timeout"
            attempt["terminal"] = True
            attempt["possible_charge"] = True
            break
        except Exception as exc:
            attempt["reason"] = f"runner_error:{type(exc).__name__}"
            attempt["terminal"] = True
            attempt["possible_charge"] = True
            break
        stdout = stdout if isinstance(stdout, str) else ""
        stderr = stderr if isinstance(stderr, str) else ""
        refusal_text = f"{stdout.strip()}\n{stderr.strip()}"
        if any(line.strip().casefold().startswith("refused:") for line in refusal_text.splitlines() if line.strip()):
            attempt["reason"] = "refusal"
            attempt["terminal"] = True
            attempt["possible_charge"] = True
            break
        if isinstance(rc, int) and rc != 0:
            attempt["reason"] = "non_zero"
            attempt["terminal"] = True
            attempt["possible_charge"] = True
            break
        mtime_check = wall_clock()
        payload = _load_last_xread(nonce, now, allow_empty=True, path=target, mtime_now=mtime_check)
        if payload is None:
            attempt["reason"] = "handoff_missing_or_nonce_mismatch"
            attempt["terminal"] = True
            attempt["possible_charge"] = True
            break
        final_source = _provider_source(payload, stdout, stderr)
        if not final_source or final_source == "ambiguous":
            attempt["reason"] = "ambiguous_source"
            attempt["terminal"] = True
            attempt["possible_charge"] = True
            break
        pay_reason = payload.get("reason")
        if final_source == "burners-fallback":
            safe_reason = pay_reason if isinstance(pay_reason, str) and len(pay_reason) <= 120 else reason
            pay_reason = safe_reason
            _log(f"fallback read {key}: source burners-fallback (burner lane served because Monid was refused or empty)")
        fetched_at = _iso_precise(now)
        includes = payload.get("includes") if isinstance(payload.get("includes"), dict) else {}
        page_rows = normalize_page(payload.get("result"), key=key, includes=includes, fetched_at=fetched_at, now=now)
        kept_rows = []
        for row in page_rows:
            created = parse_utc(row.get("created_at"))
            if created is None:
                continue
            if (created - now).total_seconds() > FUTURE_TOLERANCE_S:
                continue
            if window_h is not None and (now - created).total_seconds() > window_h * 3600.0:
                continue
            kept_rows.append(row)
        rows.extend(kept_rows)
        cost = payload.get("cost")
        if isinstance(cost, bool) or not isinstance(cost, (int, float)) or not math.isfinite(float(cost)) or cost < 0:
            cost = None
        budget_left = payload.get("budget_left") if isinstance(payload.get("budget_left"), dict) else None
        attempt.update({"source": final_source, "reason": pay_reason if isinstance(pay_reason, str) else None,
                        "rows": len(kept_rows), "cost": cost, "budget_left": budget_left, "terminal": False})
        if _budget_exhausted(payload, budget_left):
            attempt["terminal"] = True
            attempt["possible_charge"] = True
            attempt["budget_exhausted"] = True
            break
    return rows, attempts

PRODUCT_PATTERNS = [
    (re.compile(r"\bgrok[\s_-]+bot\b", re.I), "grok_bot"),
    (re.compile(r"\bclaude[\s_-]+code\b", re.I), "claude_code"),
    (re.compile(r"\bx[\s_-]+growth\b", re.I), "x_growth"),
    (re.compile(r"\bcontent[\s_-]+os\b", re.I), "content_os"),
    (re.compile(r"\bagent[\s_-]+workflows?\b", re.I), "agent_workflow"),
    (re.compile(r"\bskill[\s_-]+audits?\b", re.I), "skill_audit"),
]
PRODUCT_TOKENS = {"grok_bot", "claude_code", "x_growth", "content_os", "agent_workflow",
                  "grok", "claude", "codex", "agent", "prompt", "workflow", "bot", "harness", "mcp"}
ACTION_RE = re.compile(r"\b(launch(?:es|ed|ing)?|update[sd]?|audit(?:s|ed)?|release[sd]?|drop(?:s|ped)?|ship(?:s|ped)?|fix(?:es|ed)?|setup|workflow|prompt|guide)\b", re.I)
PRIMARY_EVENT_RE = re.compile(r"\b(launch(?:es|ed|ing)?|update[sd]?|audit(?:s|ed)?|release[sd]?|drop(?:s|ped)?)\b", re.I)
BREAKOUT_LIST_ID = "2126784361575899343"
DASH_RE = re.compile(r"[\u2013\u2014]")


def _sanitize_dashes(value):
    if isinstance(value, str):
        return DASH_RE.sub("-", value)
    if isinstance(value, list):
        return [_sanitize_dashes(v) for v in value]
    return value

PAIN_TERM_RE = re.compile(r"\?|\b(how do|anyone know|struggling|broken|issue|help|prompt|setup)\b", re.I)
PRIMARY_BUILDERS = {"poteto", "bcherny", "karpathy", "0xmorlex", "denche2005",
                   "ryangrowthh", "stanleybystan", "tobiadonadon_", "april_wangtong"}
SEED_WEIGHTS = {"pain": 0.35, "wave": 0.30, "format": 0.15, "qt": 0.30, "gem": 0.20}
LANE_PRIORITY = {"wave": 0, "pain": 1, "format": 2, "qt": 3}
GAP_CATEGORIES = [
    ("pain", {"pain", "struggle", "struggling", "hard", "hardest", "annoying"}),
    ("checklist", {"checklist", "checklists", "steps", "step"}),
    ("failure mode", {"failure", "failed", "failing", "broken", "breaks", "error", "errors"}),
    ("verification", {"verify", "verified", "test", "tested", "benchmark", "measured"}),
    ("comparison", {"vs", "versus", "compare", "comparison", "before", "after"}),
]


def _rewrite_products(text: str) -> str:
    out = str(text or "")
    for pattern, repl in PRODUCT_PATTERNS:
        out = pattern.sub(repl, out)
    return out


def _product_tokens(text: str) -> list[str]:
    return tokenize(_rewrite_products(text))


def _ntokens(text: str) -> list[str]:
    out = list(_product_tokens(text))
    for tok in list(out):
        if "_" in tok:
            out.extend(p for p in tok.split("_") if len(p) > 1 and p not in STOPWORDS)
    if not out:
        out = tokenize(text)
    return out


def _age_hours(row: dict, now: datetime) -> float:
    created = parse_utc(row.get("created_at"))
    if created is None:
        return 1e9
    return max(0.0, (now - created).total_seconds() / 3600.0)


def _english_known(text: str, lang=None) -> bool:
    if isinstance(lang, str) and lang.strip():
        base = re.split(r"[-_]", lang.strip().casefold())[0]
        if base not in ("und", "zxx", "", "unknown", "none", "n/a"):
            return base in ("en", "eng", "english")
    letters = [c for c in str(text or "") if c.isalpha()]
    if not letters:
        return True
    return sum(1 for c in letters if ord(c) > 127) / float(len(letters)) <= 0.35


def _originals(rows: list[dict], now: datetime) -> list[dict]:
    out = []
    for row in rows:
        if row.get("parent_id"):
            continue
        if canon_handle(row.get("handle")) == ALI_HANDLE:
            continue
        if not _english_known(str(row.get("text") or ""), row.get("lang")):
            continue
        out.append(row)
    return out


def _rates(row: dict, now: datetime) -> tuple[float, float | None, float | None]:
    age = _age_hours(row, now)
    denom = max(age, 0.05)
    replies, views = row.get("replies"), row.get("views")
    rph = replies / denom if isinstance(replies, (int, float)) and not isinstance(replies, bool) else None
    vph = views / denom if isinstance(views, (int, float)) and not isinstance(views, bool) else None
    return age, rph, vph


def _median(values: list[float]) -> float | None:
    vals = sorted(values)
    if not vals:
        return None
    mid = len(vals) // 2
    return float(vals[mid]) if len(vals) % 2 else (vals[mid - 1] + vals[mid]) / 2.0


def _roster(context: dict) -> set[str]:
    text = (context.get("rules") or {}).get("competitors/watchlist.md", "")
    handles: set[str] = set()
    primary = set(PRIMARY_BUILDERS)
    try:
        import grok_bridge
        fn = getattr(grok_bridge, "idea_roster", None)
        if callable(fn):
            try:
                roster = fn(text or "")
                if isinstance(roster, list):
                    for handle in roster:
                        if isinstance(handle, str) and handle.strip():
                            handles.add(canon_handle(handle))
            except Exception:
                pass
        raw_primary = getattr(grok_bridge, "IDEA_PRIMARY_HANDLES", None)
        if raw_primary:
            for handle in raw_primary:
                if isinstance(handle, str) and handle.strip():
                    primary.add(canon_handle(handle))
    except Exception:
        pass
    if not handles:
        handles = {canon_handle(h) for h in re.findall(r"@([A-Za-z0-9_]+)", text or "")}
    handles.update(primary)
    handles.discard(ALI_HANDLE)
    return handles


def _focus_hits(tokens: set[str], context: dict) -> list[str]:
    hits = []
    for phrase in context.get("focus_phrases") or []:
        ftoks = set(_ntokens(phrase))
        if ftoks and ftoks <= tokens:
            hits.append(phrase)
    return sorted(hits)


def _is_niche(tokens: set[str], context: dict, roster: set[str], handle: str) -> bool:
    if handle in roster:
        return True
    if tokens & set(context.get("expertise_tokens") or []):
        return True
    return bool(_focus_hits(tokens, context))


def _velocity_medians(rows: list[dict], context: dict, now: datetime, hours: int) -> dict:
    cap = min(float(hours), 48.0)
    roster = _roster(context)
    rph_obs, vph_obs = [], []
    for row in _originals(rows, now):
        toks = set(_ntokens(str(row.get("text") or "")))
        if not _is_niche(toks, context, roster, canon_handle(row.get("handle"))):
            continue
        age, rph, vph = _rates(row, now)
        if age >= cap:
            continue
        if rph is not None and rph >= 0:
            rph_obs.append(rph)
        if vph is not None and vph >= 0:
            vph_obs.append(vph)
    return {"median_rph": _median(rph_obs), "median_vph": _median(vph_obs),
            "obs_rph": len(rph_obs), "obs_vph": len(vph_obs)}


def _spike_channels(row: dict, now: datetime, medians: dict) -> list[str]:
    _age, rph, vph = _rates(row, now)
    out = []
    med_r, med_v = medians.get("median_rph"), medians.get("median_vph")

    if (rph is not None and medians.get("obs_rph", 0) >= 3 and med_r and med_r > 0 and rph >= 2.5 * med_r):
        out.append("replies")
    if (vph is not None and medians.get("obs_vph", 0) >= 3 and med_v and med_v > 0 and vph >= 2.5 * med_v):
        out.append("views")
    return out


def _phrase_candidates(text: str) -> list[str]:
    tokens = _product_tokens(text)
    grams = ngrams(tokens, 2) + ngrams(tokens, 3)
    singles = [t for t in tokens if t not in PRODUCT_TOKENS or "_" in t]
    return list(dict.fromkeys(grams + singles))


def _snippet(text: str, limit: int = 140) -> str:
    flat = _sanitize_dashes(re.sub(r"\s+", " ", str(text or "")).strip())
    if len(flat) <= limit:
        return flat
    cut = flat[:limit]
    space = cut.rfind(" ")
    if space > limit // 2:
        cut = cut[:space]
    return cut.rstrip() + "..."


def _two_lines(members: list[dict], now: datetime) -> str:
    ordered = sorted(members, key=lambda r: (_age_hours(r, now), str(r.get("id"))))
    if not ordered:
        return ""
    if len(ordered) >= 2:
        first, second = ordered[0], ordered[1]
        line1 = _sanitize_dashes(_snippet(str(first.get("text") or "")))
        line2 = _sanitize_dashes(_snippet(str(second.get("text") or "")))
        if line1 and line2 and line1 != line2:
            return f"{line1} [id:{first.get('id')}]\n{line2} [id:{second.get('id')}]"
    row = ordered[0]
    flat = _sanitize_dashes(re.sub(r"\s+", " ", str(row.get("text") or "")).strip())
    rid = row.get("id")
    if len(flat) < 60:
        return ""
    if len(flat) > 140:
        cut = flat[:140]
        space = cut.rfind(" ")
        if space > 40:
            cut = cut[:space]
    else:
        half = len(flat) // 2
        space = flat.rfind(" ", 0, half + 10)
        if space <= 0:
            space = flat.find(" ", half)
        if space <= 0:
            return ""
        cut = flat[:space]
    first_text, second_text = cut.strip(), flat[len(cut):].strip()
    if not first_text or not second_text or first_text == second_text:
        return ""
    return f"{first_text} [id:{rid}]\n{second_text} [id:{rid}]"


def _used_angles(members: list[dict], topic: str) -> list[str]:
    counts = {}
    for row in members:
        toks = _product_tokens(str(row.get("text") or ""))
        for gram in set(ngrams(toks, 2) + ngrams(toks, 3)):
            gt = set(gram.split())
            if gt & PRODUCT_TOKENS or any("_" in t for t in gt):
                counts[gram] = counts.get(gram, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))
    out = [_sanitize_dashes(topic)]
    for gram, _n in ranked:
        gram = _sanitize_dashes(gram)
        if gram not in out:
            out.append(gram)
        if len(out) >= 5:
            break
    return out


def _unused_angles(members: list[dict], topic: str) -> list[str]:
    local = set()
    for row in members:
        local.update(_ntokens(str(row.get("text") or "")))
    return [_sanitize_dashes(f"hypothesis: add {label} angle for {topic}")
            for label, triggers in GAP_CATEGORIES if not (local & triggers)]


def _primary_handles() -> set[str]:
    out = set(PRIMARY_BUILDERS)
    try:
        import grok_bridge
        raw = getattr(grok_bridge, "IDEA_PRIMARY_HANDLES", None)
        if raw:
            for handle in raw:
                if isinstance(handle, str) and handle.strip():
                    out.add(canon_handle(handle))
    except Exception:
        pass
    return out


def _primary_builder_evidence(row: dict, now: datetime) -> bool:
    if canon_handle(row.get("handle")) not in _primary_handles():
        return False
    if _age_hours(row, now) >= 24.0:
        return False
    text = str(row.get("text") or "")
    if not PRIMARY_EVENT_RE.search(text):
        return False
    has_link = bool(re.search(r"https?://", text))
    has_prompt = "```" in text or bool(re.search(r"\bprompt\b\s*[:=]", text, re.I))
    steps = sum(1 for line in text.splitlines() if re.match(r"^\s*(?:[0-9]{1,3}[.)]|[-*])\s+\S", line))
    return has_link or has_prompt or steps >= 3


def _engine_pain(rows: list[dict], context: dict, now: datetime, hours: int) -> list[dict]:
    expertise = set(context.get("expertise_tokens") or [])
    own_ids = {str(x) for x in (context.get("own_ids") or [])}
    ali_thread_ids = {str(r.get("id")) for r in rows
                      if isinstance(r, dict) and r.get("id") is not None
                      and canon_handle(r.get("handle")) == ALI_HANDLE}
    records = []
    for row in rows:
        if row.get("is_manual_reply") or row.get("is_outgoing"):
            continue
        if canon_handle(row.get("handle")) == ALI_HANDLE:
            continue
        pid = row.get("parent_id")
        if not pid:
            continue
        age = _age_hours(row, now)
        if age > float(hours):
            continue
        text = str(row.get("text") or "")
        if not PAIN_TERM_RE.search(text):
            continue
        toks = set(_ntokens(text))
        matched = sorted(toks & expertise)
        if not matched:
            continue
        phrases = [cand for cand in sorted(_phrase_candidates(text), key=lambda p: (-len(p.split()), p))
                   if set(cand.split()) & (expertise | set(matched))]
        if not phrases:
            phrases = list(matched)
        confirmed = (str(pid) in own_ids or str(pid) in ali_thread_ids
                     or canon_handle(row.get("replied_to_handle")) == ALI_HANDLE)
        records.append({"row": row, "matched": matched, "age": age, "confirmed": confirmed,
                        "phrases": phrases, "toks": toks})
    phrase_askers = {}
    for rec in records:
        asker = canon_handle(rec["row"].get("handle"))
        for ph in rec["phrases"]:
            phrase_askers.setdefault(ph, set()).add(asker)
    ranked = sorted(phrase_askers, key=lambda p: (-len(phrase_askers[p]), -len(p.split()), -len(p), p))
    assigned = [False] * len(records)
    grouped = []
    for ph in ranked:
        ph_toks = set(ph.split())
        idxs = [i for i, rec in enumerate(records)
                if not assigned[i] and (ph in rec["phrases"] or ph_toks <= rec["toks"])]
        if not idxs:
            continue
        for i in idxs:
            assigned[i] = True
        grouped.append((ph, [records[i] for i in idxs]))
    out = []
    for phrase, items in sorted(grouped, key=lambda kv: kv[0]):
        askers = sorted({canon_handle(i["row"].get("handle")) for i in items if canon_handle(i["row"].get("handle"))})
        confirmed = any(i["confirmed"] for i in items)
        score = 4 + min(3, len(askers)) + (1 if confirmed else 0)
        origin = sorted(items, key=lambda i: (i["age"], str(i["row"].get("id"))))[0]["row"]
        token_union = set()
        for item in items:
            token_union.update(_ntokens(str(item["row"].get("text") or "")))
        signals = ["pain:question", "pain:expertise_match"] + (["pain:confirmed_parent"] if confirmed else [])
        out.append({"id": f"pain-{origin.get('id')}", "lane": "pain", "score": float(score),
                    "source_ids": sorted(str(i["row"].get("id")) for i in items),
                    "original_source_url": origin.get("url"), "source_age_h": _age_hours(origin, now),
                    "topic": _sanitize_dashes(phrase), "excerpt": _snippet(str(origin.get("text") or "")),
                    "signals": _sanitize_dashes(signals), "expertise": sorted(token_union & expertise),
                    "focus": _focus_hits(token_union, context), "wave_caught": False, "askers": len(askers)})
    return out


def _engine_wave(rows: list[dict], context: dict, now: datetime, hours: int, medians: dict) -> list[dict]:
    cap = min(float(hours), 48.0)
    roster = _roster(context)
    expertise = set(context.get("expertise_tokens") or [])
    eligible = []
    for row in _originals(rows, now):
        if _age_hours(row, now) > cap:
            continue
        handle = canon_handle(row.get("handle"))
        breakout = any(str(k) == BREAKOUT_LIST_ID or "breakout" in str(k).casefold()
                      for k in (row.get("keys") or []))
        if handle in roster or handle in _primary_handles() or breakout:
            eligible.append(row)
    if not eligible:
        return []
    groups = {}
    for row in eligible:
        toks = _product_tokens(str(row.get("text") or ""))
        for gram in set(ngrams(toks, 2) + ngrams(toks, 3)):
            gt = set(gram.split())
            is_product = bool(gt & PRODUCT_TOKENS) or any("_" in t for t in gt) or bool(gt & expertise)
            if not is_product:
                continue
            substantive = any(t in expertise or ACTION_RE.search(t) or (len(t) >= 4 and t not in PRODUCT_TOKENS) for t in gt)
            if substantive:
                groups.setdefault(gram, set()).add(str(row.get("id")))
    if not groups:
        return []
    if not isinstance(groups, dict):
        return []
    by_id = {str(r.get("id")): r for r in eligible}
    collapsed = {}
    for gram, ids in groups.items():
        key = frozenset(ids)
        prev = collapsed.get(key)
        if prev is None or (-len(gram), gram) < (-len(prev), prev):
            collapsed[key] = gram
    out = []
    for ids, gram in collapsed.items():
        members = [by_id[i] for i in sorted(ids) if i in by_id]
        if not members:
            continue
        handles = sorted({canon_handle(m.get("handle")) for m in members if canon_handle(m.get("handle"))})
        primary_rows = [m for m in members if _primary_builder_evidence(m, now)]
        spike_rows = [m for m in members if _spike_channels(m, now, medians)]
        signals = []
        if len(handles) >= 3:
            signals.append("wave:three_handles")
        if spike_rows:
            signals.append("wave:velocity_spike")
        if primary_rows:
            signals.append("wave:primary_builder")
        if not signals:
            continue
        score = 3 * len(signals) + min(3, len(handles))
        if primary_rows:
            origin = sorted(primary_rows, key=lambda r: (str(r.get("created_at") or ""), str(r.get("id"))))[0]
            certainty = "primary"
        else:
            origin = sorted(members, key=lambda r: (str(r.get("created_at") or ""), str(r.get("id"))))[0]
            certainty = "observed"
        token_union = set()
        for member in members:
            token_union.update(_ntokens(str(member.get("text") or "")))
        two_lines = _two_lines(members, now)
        unused = _unused_angles(members, gram)
        if not two_lines or len(unused) < 2:
            continue
        o_age, o_rph, o_vph = _rates(origin, now)
        out.append({"id": f"wave-{origin.get('id')}", "lane": "wave", "score": float(score),
                    "source_ids": sorted(str(m.get("id")) for m in members),
                    "original_source_url": origin.get("url"), "source_age_h": o_age,
                    "topic": _sanitize_dashes(gram), "excerpt": _snippet(str(origin.get("text") or "")),
                    "signals": _sanitize_dashes(signals + (["primary_gem"] if primary_rows else [])),
                    "expertise": sorted(token_union & expertise), "focus": _focus_hits(token_union, context),
                    "wave_caught": True, "primary_gem": bool(primary_rows),
                    "what_happened": two_lines, "convergence_accounts": handles,
                    "reply_velocity": {"replies_per_hour": o_rph, "views_per_hour": o_vph,
                                       "median_rph": medians.get("median_rph"), "median_vph": medians.get("median_vph")},
                    "used_angles_in_cluster": _used_angles(members, gram),
                    "unused_angles": unused, "origin_certainty": certainty})
    return out


FORMAT_CLASSES = ("prompt_sheet", "recipe", "receipt_breakdown", "comparison", "listicle", "question_hook", "contrarian_one_liner")


def _has_actionable_artifact(text: str) -> bool:
    if "```" in text or re.search(r"https?://", text) or re.search(r"\bprompt\b\s*[:=]", text, re.I):
        return True
    steps = sum(1 for line in text.splitlines() if re.match(r"^\s*(?:[0-9]{1,3}[.)]|[-*])\s+\S", line))
    return steps >= 3


def _classify_format(text: str) -> str | None:
    t = str(text or "")
    low = t.casefold()
    lines = [ln.strip() for ln in t.splitlines() if ln.strip()]
    if "prompt" in low and ("```" in t or "copy" in low or "template" in low or "code block" in low or "code:" in low):
        return "prompt_sheet"
    ordered = sum(1 for ln in lines if re.match(r"^[0-9]{1,2}[.)]\s+\S", ln))
    if ordered >= 2:
        return "recipe"
    metric_words = ("views", "followers", "impressions", "bookmarks", "likes", "clicks", "revenue", "mrr")
    if any(w in low for w in metric_words) and re.search(r"[0-9]", t) and len(t) > 90:
        return "receipt_breakdown"
    if re.search(r"\b(vs|versus|before|after)\b", low):
        return "comparison"
    bullets = sum(1 for ln in lines if re.match(r"^[-*]\s+\S", ln) or re.match(r"^[0-9]{1,2}[.)]\s+\S", ln))
    if bullets >= 3:
        return "listicle"
    if lines and lines[0].endswith("?"):
        return "question_hook"
    reversal = r"\b(unpopular|contrarian|stop|actually|wrong|overrated|nobody|everyone)\b"
    if len(lines) == 1 and re.search(reversal, low):
        return "contrarian_one_liner"
    return None


def _engine_format(originals: list[dict], context: dict, now: datetime) -> list[dict]:
    expertise = set(context.get("expertise_tokens") or [])
    groups = {}
    for row in originals:
        if _age_hours(row, now) > 168.0:
            continue
        followers = row.get("followers")
        views = row.get("views")
        bookmarks = row.get("bookmarks")
        likes = row.get("likes")
        if isinstance(followers, bool) or not isinstance(followers, (int, float)):
            continue
        if not (0 < followers < 10000):
            continue
        if isinstance(views, bool) or not isinstance(views, (int, float)) or views < 0:
            continue
        if views / followers < 3:
            continue
        if isinstance(bookmarks, bool) or not isinstance(bookmarks, (int, float)) or bookmarks <= 0:
            continue
        likes_known = isinstance(likes, (int, float)) and not isinstance(likes, bool)
        bookmarks_gt_likes = bool(likes_known and bookmarks > likes)
        ratio_ok = (bookmarks / max(views, 1.0)) >= 0.005
        if not (bookmarks_gt_likes or ratio_ok):
            continue
        cls = _classify_format(str(row.get("text") or ""))
        if cls is None:
            continue
        groups.setdefault(cls, []).append(row)
    out = []
    for cls, members in sorted(groups.items()):
        ids = sorted({str(m.get("id")) for m in members})
        authors = {canon_handle(m.get("handle")) for m in members if canon_handle(m.get("handle"))}
        repeat_count = len(ids)
        bookmarks_all_gt = any(isinstance(m.get("likes"), (int, float)) and not isinstance(m.get("likes"), bool)
                               and isinstance(m.get("bookmarks"), (int, float)) and m.get("bookmarks") > m.get("likes")
                               for m in members)
        score = 4 + (3 if repeat_count >= 3 else 0) + (1 if bookmarks_all_gt else 0)
        origin = sorted(members, key=lambda r: (str(r.get("created_at") or ""), str(r.get("id"))))[0]
        token_union = set()
        for member in members:
            token_union.update(_ntokens(str(member.get("text") or "")))
        signals = ["format:outlier", f"format:{cls}"]
        signals.append("format:repeat" if repeat_count >= 3 else "format:single")
        if bookmarks_all_gt:
            signals.append("format:bookmarks_gt_likes")
        out.append({"id": f"format-{cls}-{origin.get('id')}", "lane": "format", "score": float(score),
                    "source_ids": ids, "original_source_url": origin.get("url"),
                    "source_age_h": _age_hours(origin, now), "topic": cls,
                    "excerpt": _snippet(str(origin.get("text") or "")), "signals": signals,
                    "expertise": sorted(token_union & expertise), "focus": _focus_hits(token_union, context),
                    "wave_caught": False, "format_class": cls, "repeat_count": repeat_count,
                    "author_count": len(authors)})
    return out


def _engine_qt(originals: list[dict], context: dict, now: datetime, medians: dict) -> list[dict]:
    expertise = set(context.get("expertise_tokens") or [])
    roster = _roster(context)
    out = []
    for row in originals:
        age = _age_hours(row, now)
        if age >= 12.0:
            continue
        text = str(row.get("text") or "")
        tokens = set(_ntokens(text))
        if not _is_niche(tokens, context, roster, canon_handle(row.get("handle"))):
            continue
        spikes = _spike_channels(row, now, medians)
        if not spikes:
            continue
        matched = sorted(tokens & expertise)
        artifact = _has_actionable_artifact(text)
        if not matched and not artifact:
            continue
        score = 5 + len(spikes)
        signals = [f"qt:spike_{ch}" for ch in spikes]
        if artifact:
            signals.append("qt:artifact")
        if matched:
            signals.append("qt:expertise_match")
        out.append({"id": f"qt-{row.get('id')}", "lane": "qt", "score": float(score),
                    "source_ids": [str(row.get("id"))], "original_source_url": row.get("url"),
                    "source_age_h": age, "topic": _sanitize_dashes(spikes[0]), "excerpt": _snippet(text),
                    "signals": _sanitize_dashes(signals), "expertise": matched,
                    "focus": _focus_hits(tokens, context), "wave_caught": False})
    return out


def _learned_weights(context: dict) -> dict:
    text = (context.get("rules") or {}).get("ideas/learned-ideas.md", "") or ""
    out: dict[str, float] = {}

    def assign(lane: str, val) -> None:
        if val is None or not math.isfinite(val) or val <= 0 or val > 1.0:
            return
        out.setdefault(lane, float(val))

    weight_re = re.compile(r"(\d+(?:\.\d+)?)\s*%|(?<![\d.])(0?\.\d+|1\.0+)(?![\d])")
    for seg in re.split(r"(?:[\n;,]|(?<!\d)\.(?!\d))+", text):
        m = weight_re.search(seg)
        if not m:
            continue
        try:
            val = float(m.group(1)) / 100.0 if m.group(1) else float(m.group(2))
        except ValueError:
            continue
        low = seg.casefold()
        if "pain" in low:
            assign("pain", val)
        if any(k in low for k in ("trend", "wave", "popping", "qt")):
            assign("wave", val)
            assign("qt", val)
        if any(k in low for k in ("gem", "primary", "blueprint")):
            assign("gem", val)
        if "format" in low:
            assign("format", val)
    fallback = {
        "pain": r"\bpain\b",
        "wave": r"\b(?:wave|trend catcher|trend)\b",
        "qt": r"\b(?:qt|popping qt)\b",
        "gem": r"\b(?:gem|primary[- ]source|blueprint)\b",
        "format": r"\bformat\b",
    }
    for lane, word in fallback.items():
        if lane in out:
            continue
        pat = r"%s[^\n0-9%%]{0,40}?(\d+(?:\.\d+)?)\s*%%|%s[^\n0-9]{0,40}?(0?\.\d+|1\.0+)" % (word, word)
        m = re.search(pat, text, re.I)
        if not m:
            continue
        try:
            val = float(m.group(1)) / 100.0 if m.group(1) else float(m.group(2))
        except ValueError:
            val = None
        if val is not None:
            assign(lane, val)
    if "wave" in out and "qt" not in out:
        out["qt"] = out["wave"]
    return out


def _sanitize_candidate(cand: dict) -> dict:
    for key in ("excerpt", "what_happened", "topic"):
        if key in cand:
            cand[key] = _sanitize_dashes(cand[key])
    for key in ("signals", "used_angles_in_cluster", "unused_angles"):
        if key in cand:
            cand[key] = _sanitize_dashes(cand[key])
    return cand


def _apply_boosts(candidates: list[dict], context: dict) -> list[dict]:
    learned = _learned_weights(context)
    for cand in candidates:
        cand["score"] = cand["score"] + (2 if cand.get("focus") else 0) + (1 if cand.get("expertise") else 0)
        weight_key = "gem" if cand.get("primary_gem") else str(cand.get("lane"))
        seed = SEED_WEIGHTS.get(weight_key)
        lw = learned.get(weight_key)
        cand["score"] *= (lw / seed) if (lw and seed) else 1.0
        _sanitize_candidate(cand)
    return candidates


def _merge_wave_metadata(winner: dict, items: list[dict]) -> None:
    winner["signals"] = sorted({s for item in items for s in (item.get("signals") or [])})
    winner["expertise"] = sorted({t for item in items for t in (item.get("expertise") or [])})
    winner["focus"] = sorted({f for item in items for f in (item.get("focus") or [])})
    wave_items = [item for item in items if item.get("wave_caught")]
    if wave_items and winner.get("lane") != "wave":
        winner["wave_caught"] = True
    for item in wave_items:
        for key in ("what_happened", "convergence_accounts", "reply_velocity", "used_angles_in_cluster",
                    "unused_angles", "origin_certainty", "primary_gem"):
            if key in item and item[key] is not None and (key not in winner or winner.get(key) in (None, [], "")):
                winner[key] = item[key]


def _merge_candidates(candidates: list[dict]) -> list[dict]:
    ordered = sorted(candidates, key=lambda c: (-c["score"], LANE_PRIORITY.get(c["lane"], 9), str(c["id"])))
    owner_lane = {}
    for cand in ordered:
        for sid in cand.get("source_ids") or []:
            sid = str(sid)
            if sid not in owner_lane:
                owner_lane[sid] = cand.get("lane")
    kept: list[tuple[dict, list[str], list[str]]] = []
    absorbed: list[tuple[dict, list[str]]] = []
    for cand in ordered:
        srcs = [str(s) for s in (cand.get("source_ids") or [])]
        if not srcs:
            kept.append((dict(cand), [], []))
            continue
        owned = sorted({s for s in srcs if owner_lane.get(s) == cand.get("lane")})
        secondary = sorted({s for s in srcs if owner_lane.get(s) != cand.get("lane")})
        if owned:
            kept.append((dict(cand), owned, secondary))
        else:
            absorbed.append((cand, secondary))
    clusters: list[dict] = []
    for cand, primary, secondary in kept:
        match_set = set(primary)
        if not match_set:
            clusters.append({"sources": set(), "items": [(cand, primary, secondary)], "absorbed": []})
            continue
        match = [cl for cl in clusters if cl["sources"] & match_set]
        if not match:
            clusters.append({"sources": set(match_set), "items": [(cand, primary, secondary)], "absorbed": []})
            continue
        base = match[0]
        base["sources"] |= match_set
        base["items"].append((cand, primary, secondary))
        for other in match[1:]:
            base["sources"] |= other["sources"]
            base["items"].extend(other["items"])
            base["absorbed"].extend(other["absorbed"])
            clusters.remove(other)
    for cand, secondary in absorbed:
        srcs = {str(s) for s in (cand.get("source_ids") or [])}
        target = next((cl for cl in clusters if cl["sources"] & srcs), None)
        if target is None:
            clusters.append({"sources": set(), "items": [(cand, [], secondary)], "absorbed": []})
        else:
            target["absorbed"].append((cand, secondary))
    out = []
    for cluster in clusters:
        entries = sorted(cluster["items"],
                         key=lambda item: (-item[0]["score"], LANE_PRIORITY.get(item[0]["lane"], 9), str(item[0]["id"])))
        winner = dict(entries[0][0])
        primary = sorted(s for s in cluster["sources"] if owner_lane.get(s) == winner.get("lane"))
        secondary = set()
        for _cand, _owned, extra in entries:
            secondary.update(extra)
        for _cand, extra in cluster["absorbed"]:
            secondary.update(extra)
        secondary -= set(primary)
        if primary:
            winner["source_ids"] = primary
        elif "source_ids" in winner:
            winner["source_ids"] = []
        if secondary:
            winner["secondary_source_ids"] = sorted(secondary)
        _merge_wave_metadata(winner, [item[0] for item in entries] + [item[0] for item in cluster["absorbed"]])
        _sanitize_candidate(winner)
        out.append(winner)
    out.sort(key=lambda c: (-c["score"], c.get("source_age_h") if isinstance(c.get("source_age_h"), (int, float)) else 1e9, str(c.get("id"))))
    return out

def score_candidates(rows: list[dict], context: dict, *, now: datetime, hours: int) -> list[dict]:
    originals = _originals(rows, now)
    medians = _velocity_medians(rows, context, now, hours)
    candidates = []
    candidates.extend(_engine_pain(rows, context, now, hours))
    candidates.extend(_engine_wave(rows, context, now, hours, medians))
    candidates.extend(_engine_format(originals, context, now))
    candidates.extend(_engine_qt(originals, context, now, medians))
    candidates = _apply_boosts(candidates, context)
    return _merge_candidates(candidates)


def score_pool(rows: list[dict], context: dict, *, now: datetime, hours: int) -> dict:
    candidates = score_candidates(rows, context, now=now, hours=hours)
    return {"candidates": candidates}


def _resolve_user_path(value, *, base: Path | None = None) -> Path:
    base = Path(base) if base is not None else ROOT
    path = Path(value) if isinstance(value, Path) else Path(str(value))
    if not path.is_absolute():
        path = base / path
    return Path(os.path.abspath(str(path)))


def _reject_symlink_ancestors(path: Path) -> None:
    abs_path = _resolve_user_path(path)
    current = Path(abs_path.anchor)
    for part in abs_path.parts[1:]:
        current = current / part
        try:
            info = os.lstat(current)
        except FileNotFoundError:
            continue
        except OSError:
            raise ValueError("path cannot be checked safely")
        if stat.S_ISLNK(info.st_mode):
            raise ValueError("symlink ancestor rejected")


def _same_or_inside(child: Path, parent: Path) -> bool:
    c, p = _resolve_user_path(child), _resolve_user_path(parent)
    if c == p:
        return True
    try:
        c.relative_to(p)
        return True
    except ValueError:
        pass
    try:
        if c.exists() and p.exists() and os.path.samefile(c, p):
            return True
    except OSError:
        pass
    return False


def _same_inode(a: Path, b: Path) -> bool:
    try:
        sa = os.stat(a)
        sb = os.stat(b)
    except OSError:
        return False
    if (sa.st_dev, sa.st_ino) == (sb.st_dev, sb.st_ino):
        return True
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def _protected_input_paths(inbox: Path, explicit: Path | None) -> list[Path]:
    protected = [Path(inbox), RULES_DIR, GROK_EXPORT,
                 STATE_DIR / "drafts.json", STATE_DIR / "idea-metrics.json",
                 LAST_XREAD, STATE_DIR / "grok-bridge-requests.jsonl",
                 STATE_DIR / "grok-requests"]
    if explicit is not None:
        protected.append(Path(explicit))
    try:
        import grok_bridge
        for attr in ("REQ_DIR", "INBOX", "LOG"):
            value = getattr(grok_bridge, attr, None)
            if value is not None:
                protected.append(Path(value))
    except Exception:
        pass
    return protected


def _expand_protected_paths(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    for path in paths:
        out.append(path)
        try:
            is_dir = path.is_dir()
        except OSError:
            is_dir = False
        if not is_dir:
            continue
        try:
            for root, _dirs, files in os.walk(path, followlinks=False):
                root_path = Path(root)
                for name in files:
                    out.append(root_path / name)
        except OSError:
            continue
    return out


def _check_out_safe(out: Path, protected: list[Path]) -> None:
    _reject_symlink_ancestors(out)
    for path in _expand_protected_paths(protected):
        if _same_or_inside(out, path) or _same_or_inside(path, out) or _same_inode(out, path):
            raise ValueError("output path aliases an input or protected path")


def _prepare_paths(args) -> tuple[Path, Path | None, Path]:
    inbox = _resolve_user_path(getattr(args, "inbox_dir", None) or INBOX_DIR)
    explicit = _resolve_user_path(args.idea_bundle) if getattr(args, "idea_bundle", None) else None
    out = _resolve_user_path(getattr(args, "out", None) or DEFAULT_OUT)
    checked = [inbox, out, RULES_DIR, GROK_EXPORT]
    if explicit is not None:
        checked.append(explicit)
    for path in checked:
        _reject_symlink_ancestors(path)
    protected = _protected_input_paths(inbox, explicit)
    _check_out_safe(out, protected)
    return inbox, explicit, out


def _pending_relevant_requests(inbox: Path, coverage: dict, now: datetime) -> list[str]:
    missing_keys = set(coverage.get("missing_keys") or [])
    pending_ids = {rid for rid in (coverage.get("pending_ids") or []) if isinstance(rid, str) and rid}
    pending = sorted(pending_ids)
    known_results = set(coverage.get("request_ids") or [])
    log_path = STATE_DIR / "grok-bridge-requests.jsonl"
    latest = {}
    try:
        raw_lines = log_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        raw_lines = []
    for line in raw_lines:
        line = line.strip()
        if not line:
            continue
        try:
            entry = _strict_json_loads(line)
        except (ValueError, TypeError):
            continue
        if isinstance(entry, dict) and isinstance(entry.get("id"), str):
            latest[entry["id"]] = entry
    for rid, entry in latest.items():
        kind = entry.get("kind")
        if kind not in ("x_fetch", "cold_hunt_bundle"):
            continue
        err = entry.get("err")
        http = entry.get("http")
        if err not in (None, "") or not isinstance(http, int) or not (200 <= http < 300):
            continue
        ts = entry.get("ts")
        if isinstance(ts, (int, float)) and not isinstance(ts, bool):
            if now.timestamp() - float(ts) > max(BUNDLE_FRESH_H, 24.0) * 3600.0:
                continue
        if rid in pending_ids:
            continue
        inbox_file = inbox / f"{rid}.json"
        if inbox_file.exists() or rid in known_results:
            inbox_status = ""
            if inbox_file.exists():
                inbox_doc, inbox_err = _load_json_file(inbox_file)
                if inbox_err is None and isinstance(inbox_doc, dict):
                    inbox_status = str(inbox_doc.get("status") or "").casefold()
            if inbox_status != "pending":
                continue
        staged = _read_staged_request(rid)
        keys = _staged_keys(staged, kind) if isinstance(staged, dict) else []
        if missing_keys and keys and not (set(keys) & missing_keys):
            continue
        pending.append(rid)
    return sorted(set(x for x in pending if isinstance(x, str)))


def _fallback_queries_from_bundle(coverage: dict, now: datetime) -> list[dict]:
    try:
        import grok_bridge
    except Exception:
        return []
    builder = getattr(grok_bridge, "build_idea_bundle", None)
    if not callable(builder):
        return []
    try:
        watch_text = (RULES_DIR / "competitors" / "watchlist.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    rid = "vps-" + now.strftime("%Y%m%dT%H%M%S") + "-" + secrets.token_hex(2)
    try:
        payload = builder(rid, watch_text, days=7, max_results=50, now=now)
    except Exception:
        return []
    fetch = payload.get("fetch") if isinstance(payload, dict) else None
    fetches = fetch.get("fetches") if isinstance(fetch, dict) else None
    if not isinstance(fetches, list):
        return []
    full_keys = set()
    for item in fetches:
        if isinstance(item, dict):
            key = item.get("key")
            if isinstance(key, str) and key.strip():
                full_keys.add(key.strip())
    missing = set(coverage.get("missing_keys") or [])
    if coverage.get("status") == "missing":
        missing = set(full_keys)
        if missing:
            coverage["missing_keys"] = sorted(missing)
    elif not missing:
        missing = set(full_keys)
        if missing:
            coverage["missing_keys"] = sorted(missing)
    ranked = []
    roster_seen = 0
    grok_seen = False
    xgrowth_seen = False
    pop_seen = False
    for idx, item in enumerate(fetches):
        if not isinstance(item, dict):
            continue
        key, query, since = item.get("key"), item.get("query"), item.get("since")
        if not isinstance(key, str) or key not in missing or not isinstance(query, str):
            continue
        q = query.strip()
        if not q:
            continue
        if since and not re.search(r"since_time:|since:", q, re.I):
            when = parse_utc(since)
            if when is not None:
                q = f"{q} since_time:{max(0, int(when.timestamp()))}"
        if len(q) > 512:
            continue
        low = query.casefold()
        if key.startswith("idea_roster_"):
            priority = 0 if roster_seen == 0 else 4
            roster_seen += 1
        elif key.startswith("idea_pop_"):
            priority = 3 if not pop_seen else 6
            pop_seen = True
        elif "grok bot" in low or "grok agents" in low:
            priority = 1 if not grok_seen else 6
            grok_seen = True
        elif "x growth" in low or "small creators" in low:
            priority = 2 if not xgrowth_seen else 6
            xgrowth_seen = True
        elif any(word in low for word in ("claude code", "codex", "coding agents", "agent", "workflow")):
            priority = 5
        else:
            priority = 6
        ranked.append((priority, idx, {"key": key, "query": q, "since": since}))
    ranked.sort(key=lambda item: (item[0], item[1]))
    out, seen = [], set()
    for _priority, _idx, item in ranked:
        qkey = item["query"].casefold()
        if qkey in seen:
            continue
        seen.add(qkey)
        out.append(item)
        if len(out) >= FALLBACK_MAX_CALLS:
            break
    return out


def _open_pinned_dir(path: Path) -> int:
    abs_path = _resolve_user_path(path)
    parts = abs_path.parts
    if not parts or parts[0] != os.sep:
        raise ValueError("path cannot be checked safely")
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(os.sep, flags)
    try:
        for part in parts[1:]:
            if part in ("", "."):
                continue
            try:
                next_fd = os.open(part, flags, dir_fd=fd)
            except FileNotFoundError:
                try:
                    os.mkdir(part, 0o700, dir_fd=fd)
                except FileExistsError:
                    pass
                try:
                    next_fd = os.open(part, flags, dir_fd=fd)
                except OSError as exc:
                    if exc.errno in (errno.ELOOP, errno.ENOTDIR):
                        raise ValueError("symlink ancestor rejected") from exc
                    raise
            except OSError as exc:
                if exc.errno in (errno.ELOOP, errno.ENOTDIR):
                    raise ValueError("symlink ancestor rejected") from exc
                raise
            try:
                os.close(fd)
            except OSError:
                pass
            fd = next_fd
    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        raise
    return fd


def _atomic_write_json(path: Path, doc: dict) -> None:
    target = _resolve_user_path(path)
    if not target.name or target.name in (".", ".."):
        raise ValueError("invalid output path")
    dir_fd = _open_pinned_dir(target.parent)
    tmp_name = None
    try:
        try:
            info = os.lstat(target.name, dir_fd=dir_fd)
        except FileNotFoundError:
            info = None
        if info is not None:
            if stat.S_ISLNK(info.st_mode):
                raise ValueError("output path is a symlink")
            if stat.S_ISDIR(info.st_mode):
                raise ValueError("output path is a directory")
        tmp_name = f".{target.name}.{secrets.token_hex(8)}.tmp"
        open_flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(tmp_name, open_flags, 0o600, dir_fd=dir_fd)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                fd = -1
                json.dump(doc, handle, ensure_ascii=False, indent=2, allow_nan=False)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            if fd >= 0:
                try:
                    os.close(fd)
                except OSError:
                    pass
        os.replace(tmp_name, target.name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
        tmp_name = None
        os.fsync(dir_fd)
    except BaseException:
        if tmp_name is not None:
            try:
                os.unlink(tmp_name, dir_fd=dir_fd)
            except OSError:
                pass
        raise
    finally:
        try:
            os.close(dir_fd)
        except OSError:
            pass


def mine(args, *, now: datetime, runner=None) -> dict:
    inbox, explicit, out = _prepare_paths(args)
    _check_out_safe(out, _protected_input_paths(inbox, explicit))
    export = read_export(runner=runner)
    if not isinstance(export, dict):
        raise RuntimeError("export_load_failed")
    rows, coverage = read_bundles(inbox, explicit, now)
    manual_rows = [r for r in rows if isinstance(r, dict) and r.get("is_manual_reply")]
    context = build_context(export, RULES_DIR, now, extra_own_posts=manual_rows)
    hours = int(getattr(args, "hours", 48) or 48)
    usage = {"bridge_requests": None, "x_reads_used": None, "attempts": [], "source": "local-cache"}
    if explicit is not None and coverage.get("status") == "fresh":
        usage["source"] = "grokbot-x-api"
    if getattr(args, "fallback_fetch", False) and coverage.get("status") != "fresh":
        pending = _pending_relevant_requests(inbox, coverage, now)
        pending = sorted(set(pending) | {rid for rid in (coverage.get("pending_ids") or [])
                                         if isinstance(rid, str) and rid})
        if pending:
            coverage["notes"].append("fallback suppressed: pending request(s) " + ",".join(pending))
            if coverage.get("status") in ("missing", "stale"):
                coverage["status"] = "pending"
                coverage["needs_bundle"] = True
        else:
            queries = _fallback_queries_from_bundle(coverage, now)
            if queries:
                _check_out_safe(out, _protected_input_paths(inbox, explicit))
                fb_rows, attempts = fallback_search(queries, reason=f"coverage_{coverage.get('status')}",
                                                    runner=runner, now=now, hours=float(hours))
                rows.extend(fb_rows)
                usage["attempts"].extend(attempts)
                if attempts:
                    usage["x_reads_used"] = len(attempts)
                    last_source = attempts[-1].get("source")
                    if isinstance(last_source, str) and last_source:
                        usage["source"] = last_source
                terminal = [a for a in attempts if isinstance(a, dict) and a.get("terminal")]
                verified = [a.get("key") for a in attempts
                            if isinstance(a, dict) and not a.get("terminal") and a.get("source")]
                if verified:
                    missing = set(coverage.get("missing_keys") or [])
                    for key in verified:
                        missing.discard(key)
                    coverage["missing_keys"] = sorted(missing)
                    if not terminal:
                        coverage["status"] = "fresh" if not missing else "partial"
                        coverage["needs_bundle"] = bool(missing)
                if terminal:
                    coverage["status"] = "partial"
                    coverage["needs_bundle"] = True
                    coverage["notes"].append("fallback stopped on terminal signal; partial coverage")
                    charged = [str(a.get("key")) for a in terminal if a.get("possible_charge")]
                    if charged:
                        coverage["notes"].append("possible charge on terminal fallback attempt(s): " + ",".join(charged))
    rows = reconcile_rows(rows)
    inbound_parents = set(context.get("own_ids") or set())
    has_inbound = any(str(r.get("parent_id")) in inbound_parents
                      for r in rows
                      if isinstance(r, dict) and r.get("parent_id")
                      and not (r.get("is_manual_reply") or r.get("is_outgoing")))
    if not has_inbound:
        coverage["notes"].append("missing inbound coverage: no confirmed inbound replies")
    pool_rows = []
    for row in rows:
        dup, _ = is_duplicate(row, context)
        if dup:
            continue
        pool_rows.append(row)
    scored = score_pool(pool_rows, context, now=now, hours=hours)
    candidates = scored.get("candidates", []) if isinstance(scored, dict) else []
    return {
        "version": 2,
        "generated_at": utc_iso(now),
        "coverage": coverage,
        "usage": usage,
        "candidates": candidates if isinstance(candidates, list) else [],
    }


def _selfcheck_fallback(tmp: Path) -> None:
    handoff = tmp / "last-xread.json"
    result_rows = [{"id": "1500", "text": "Grok Bot workflow prompt", "created_at": "2026-12-15T11:00:00Z", "author": {"username": "bob"}, "public_metrics": {"impression_count": 100, "reply_count": 2}}]

    fixed_now = datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)

    def fixed_clock() -> float:
        return fixed_now.timestamp()

    def check(cond, msg):
        if not cond:
            raise AssertionError(msg)

    def run_fallback(queries, *, reason, runner=None, handoff=None, now=None, hours=None, clock=None):
        return fallback_search(queries, reason=reason, runner=runner, handoff=handoff,
                               now=fixed_now, hours=hours, clock=fixed_clock)

    def make_runner(*, source="monid", rows=None, rc=0, stdout=None, stderr="", nonce_override=None, do_timeout=False, cost=None, budget=None, reason=None, write=True):
        calls = []

        def runner(cmd, env=None, timeout=None):
            calls.append(list(cmd))
            env = env or {}
            if do_timeout:
                raise subprocess.TimeoutExpired(cmd, 120)
            if write and isinstance(rc, int) and rc == 0:
                doc = {"nonce": nonce_override if nonce_override is not None else env.get("COS_XREAD_NONCE"),
                       "source": source, "result": result_rows if rows is None else rows, "includes": {}}
                if cost is not None:
                    doc["cost"] = cost
                if budget is not None:
                    doc["budget_left"] = budget
                if reason is not None:
                    doc["reason"] = reason
                handoff.write_text(json.dumps(doc), encoding="utf-8")
                os.utime(handoff, (fixed_clock(), fixed_clock()))
            out = stdout if stdout is not None else json.dumps({"ok": True})
            return {"returncode": rc, "stdout": out, "stderr": stderr}
        return runner, calls

    runner, calls = make_runner(cost=0.25, budget={"remaining": 5}, reason="ok")
    rows, attempts = run_fallback([{"key": "q1", "query": "query one"}], reason="missing", runner=runner, handoff=handoff)
    check(len(calls) == 1 and len(attempts) == 1 and len(rows) == 1, "monid fallback one row")
    a = attempts[0]
    check(a["source"] == "monid" and a["rows"] == 1 and a["cost"] == 0.25 and a["budget_left"] == {"remaining": 5}, "monid usage reported")
    check(a.get("terminal") is False and rows[0]["id"] == "1500" and rows[0]["handle"] == "bob", "monid row normalized")

    truncated = make_runner(stdout='{"truncated": true', rows=result_rows)[0]
    rows_t, attempts_t = run_fallback([{"key": "q1", "query": "query one"}], reason="missing", runner=truncated, handoff=handoff)
    check(len(rows_t) == 1 and rows_t[0]["id"] == "1500" and attempts_t[0]["rows"] == 1 and attempts_t[0]["source"] == "monid", "truncated stdout never used for rows")

    mismatch = make_runner(nonce_override="bad-nonce")[0]
    rows_n, attempts_n = run_fallback([{"key": "q1", "query": "query one"}, {"key": "q2", "query": "query two"}], reason="missing", runner=mismatch, handoff=handoff)
    check(rows_n == [] and len(attempts_n) == 1 and attempts_n[0].get("terminal") is True and attempts_n[0]["reason"] == "handoff_missing_or_nonce_mismatch" and attempts_n[0]["possible_charge"] is True, "nonce mismatch terminal")

    refusal_runner, refusal_calls = make_runner(rc=3, stdout="", stderr="terminal refusal: budget limit reached")
    rows_r, attempts_r = run_fallback([{"key": "q1", "query": "query one"}, {"key": "q2", "query": "query two"}], reason="missing", runner=refusal_runner, handoff=handoff)
    check(rows_r == [] and len(refusal_calls) == 1 and len(attempts_r) == 1, "terminal nonzero stops no retries")
    check(attempts_r[0].get("terminal") is True and attempts_r[0]["reason"] == "non_zero" and attempts_r[0]["possible_charge"] is True, "terminal refusal marked")

    amb_runner, amb_calls = make_runner(source=None)
    rows_a, attempts_a = run_fallback([{"key": "q1", "query": "query one"}], reason="missing", runner=amb_runner, handoff=handoff)
    check(rows_a == [] and len(amb_calls) == 1 and len(attempts_a) == 1 and attempts_a[0]["reason"] == "ambiguous_source" and attempts_a[0].get("terminal") is True, "ambiguous source terminal")

    timeout_runner, timeout_calls = make_runner(do_timeout=True)
    rows_to, attempts_to = run_fallback([{"key": "q1", "query": "query one"}], reason="missing", runner=timeout_runner, handoff=handoff)
    check(rows_to == [] and len(timeout_calls) == 1 and attempts_to[0]["reason"] == "timeout" and attempts_to[0].get("terminal") is True and attempts_to[0]["possible_charge"] is True, "timeout terminal possible charge")

    queries = [{"key": f"q{i}", "query": f"query number {i}"} for i in range(1, 7)]
    cap_runner, cap_calls = make_runner(rows=[])
    rows_c, attempts_c = run_fallback(queries, reason="missing", runner=cap_runner, handoff=handoff)
    check(len(cap_calls) == FALLBACK_MAX_CALLS and len(attempts_c) == FALLBACK_MAX_CALLS, "four call ceiling")
    check([x["key"] for x in attempts_c] == ["q1", "q2", "q3", "q4"], "first four distinct keys only")
    check(all(not x.get("terminal") for x in attempts_c), "all four attempts ok")
    dup_runner, dup_calls = make_runner(rows=[])
    _rows_d, attempts_d = run_fallback([{"key": "q1", "query": "same query"}, {"key": "q2", "query": "same query"}], reason="missing", runner=dup_runner, handoff=handoff)
    check(len(dup_calls) == 1 and len(attempts_d) == 1, "duplicate query skipped")
    long_queries = [{"key": "long", "query": "word " * 200}]
    long_runner, long_calls = make_runner(rows=[])
    _rows_l, attempts_l = run_fallback(long_queries, reason="missing", runner=long_runner, handoff=handoff)
    check(long_calls == [] and attempts_l == [], "over length query skipped")

    tag_runner, _tag_calls = make_runner(source="burners", stderr="source: burners-fallback\n", reason="monid empty wallet")
    rows_g, attempts_g = run_fallback([{"key": "q1", "query": "query one"}], reason="missing", runner=tag_runner, handoff=handoff)
    check(len(rows_g) == 1 and len(attempts_g) == 1 and attempts_g[0]["source"] == "burners-fallback", "burners fallback tagged")
    check(attempts_g[0]["reason"] == "monid empty wallet" and attempts_g[0]["rows"] == 1, "burners safe reason preserved")
    untag_runner, _ = make_runner(source="burners", stderr="")
    _rows_u, attempts_u = run_fallback([{"key": "q1", "query": "query one"}], reason="missing", runner=untag_runner, handoff=handoff)
    check(attempts_u[0]["source"] == "burners", "untagged burners source kept")
    nohand_runner, _ = make_runner(write=False)
    if handoff.exists():
        handoff.unlink()
    _rows_m, attempts_m = run_fallback([{"key": "q1", "query": "query one"}], reason="missing", runner=nohand_runner, handoff=handoff)
    check(attempts_m[0].get("terminal") is True and attempts_m[0]["reason"] == "handoff_missing_or_nonce_mismatch", "missing handoff terminal")

    since_runner, since_calls = make_runner(rows=[])
    _rows_s, attempts_s = run_fallback([{"key": "q1", "query": "query one", "since": "2026-12-15T10:00:00Z"}], reason="missing", runner=since_runner, handoff=handoff)
    check(len(since_calls) == 1 and any("since_time:" in str(part) for part in since_calls[0]), "fallback since time appended")
    check(attempts_s[0]["rows"] == 0 and attempts_s[0].get("terminal") is False, "since query attempt recorded")
    old_result = [{"id": "1501", "text": "old row", "created_at": "2026-12-10T00:00:00Z", "author": {"username": "bob"}, "public_metrics": {"impression_count": 100, "reply_count": 2}}]
    age_runner, _ = make_runner(rows=old_result)
    rows_age, attempts_age = run_fallback([{"key": "q1", "query": "query one"}], reason="missing", runner=age_runner, handoff=handoff, now=fixed_now, hours=24)
    check(rows_age == [] and attempts_age[0]["rows"] == 0, "fallback age filtering drops old rows")
    fresh_result = [{"id": "1502", "text": "fresh row", "created_at": "2026-12-15T11:00:00Z", "author": {"username": "bob"}, "public_metrics": {"impression_count": 100, "reply_count": 2}}]
    age_runner2, _ = make_runner(rows=fresh_result)
    rows_age2, attempts_age2 = run_fallback([{"key": "q1", "query": "query one"}], reason="missing", runner=age_runner2, handoff=handoff, now=fixed_now, hours=24)
    check(len(rows_age2) == 1 and attempts_age2[0]["rows"] == 1, "fallback keeps rows inside age window")
    be_runner, be_calls = make_runner(rows=[], budget={"remaining": 0})
    rows_be, attempts_be = run_fallback([{"key": "q1", "query": "query one"}, {"key": "q2", "query": "query two"}], reason="missing", runner=be_runner, handoff=handoff)
    check(rows_be == [] and len(be_calls) == 1 and len(attempts_be) == 1 and attempts_be[0].get("terminal") is True and attempts_be[0].get("budget_exhausted") is True and attempts_be[0].get("possible_charge") is True, "budget exhausted terminal stops")

    old_mine = globals()["mine"]
    old_rules = globals().get("RULES_DIR")
    old_grok_export = globals().get("GROK_EXPORT")
    try:
        globals()["mine"] = lambda args, now=None, runner=None: {"coverage": {"status": "partial"}, "candidates": [], "usage": {"attempts": [{"key": "q1", "terminal": True}]}}
        globals()["RULES_DIR"] = tmp / "norules"
        globals()["GROK_EXPORT"] = tmp / "grok_export.py"
        term_inbox = tmp / "term_inbox"
        term_inbox.mkdir()
        old_stdout = sys.stdout
        try:
            sys.stdout = open(os.devnull, "w")
            rc_term = main(["mine", "--inbox-dir", str(term_inbox), "--out", str(tmp / "term_out.json")])
        finally:
            sys.stdout.close()
            sys.stdout = old_stdout
        check(rc_term == 1, "terminal attempt returns nonzero exit")
    finally:
        globals()["mine"] = old_mine
        if old_rules is not None:
            globals()["RULES_DIR"] = old_rules
        if old_grok_export is not None:
            globals()["GROK_EXPORT"] = old_grok_export

    old_export = globals()["read_export"]
    try:
        globals()["read_export"] = lambda *a, **k: {"own_posts": [], "manual_replies": []}
        globals()["RULES_DIR"] = tmp / "norules"
        globals()["GROK_EXPORT"] = tmp / "grok_export.py"
        usage_now = datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)
        usage_inbox = tmp / "usage_inbox"
        usage_inbox.mkdir()
        ns_local = argparse.Namespace(inbox_dir=str(usage_inbox), idea_bundle=None, hours=48, out=str(tmp / "usage1.json"), fallback_fetch=False)
        pool_local = mine(ns_local, now=usage_now)
        u_local = pool_local.get("usage") or {}
        check(u_local.get("source") == "local-cache" and {"bridge_requests", "x_reads_used", "attempts", "source"} <= set(u_local), "mine usage local-cache schema")
        fresh_doc = {"id": "1717171717", "kind": "x_fetch", "fetched_at": utc_iso(usage_now - dt.timedelta(hours=0.1)), "ok": True, "keys": ["k1"], "data": {"k1": []}}
        explicit_path = tmp / "1717171717.json"
        explicit_path.write_text(json.dumps(fresh_doc), encoding="utf-8")
        ns_api = argparse.Namespace(inbox_dir=str(usage_inbox), idea_bundle=str(explicit_path), hours=48, out=str(tmp / "usage2.json"), fallback_fetch=False)
        pool_api = mine(ns_api, now=usage_now)
        u_api = pool_api.get("usage") or {}
        check(u_api.get("source") == "grokbot-x-api" and {"bridge_requests", "x_reads_used", "attempts", "source"} <= set(u_api), "mine usage grokbot-x-api schema")
        manual_doc = {
            "id": "1818181818", "kind": "cold_hunt_bundle",
            "fetched_at": "2026-12-15T11:30:00Z", "ok": True, "keys": ["manual_replies"],
            "manual_replies": [{
                "id": "900", "text": "manual reply", "created_at": "2026-12-15T11:00:00Z",
                "author": {"username": "ali_homsi"},
                "referenced_tweets": [{"type": "replied_to", "id": "500"}],
            }],
        }
        manual_path = usage_inbox / "1818181818.json"
        manual_path.write_text(json.dumps(manual_doc), encoding="utf-8")
        globals()["read_export"] = lambda *a, **k: {
            "own_posts": [{"id": "500", "text": "prompt setup workflow",
                           "created_at": "2026-12-15T11:00:00Z",
                           "url": "https://x.com/ali_homsi/status/500"}],
            "manual_replies": []}
        ns_manual = argparse.Namespace(inbox_dir=str(usage_inbox), idea_bundle=None, hours=48,
                                       out=str(tmp / "manual_out.json"), fallback_fetch=False)
        pool_manual = mine(ns_manual, now=usage_now)
        manual_notes = (pool_manual.get("coverage") or {}).get("notes") or []
        check("missing inbound coverage: no confirmed inbound replies" in manual_notes,
              "outgoing manual reply with Ali as parent is not inbound coverage")
    finally:
        globals()["read_export"] = old_export
        if old_rules is not None:
            globals()["RULES_DIR"] = old_rules
        if old_grok_export is not None:
            globals()["GROK_EXPORT"] = old_grok_export

    rules_tmp = tmp / "fb_rules"
    (rules_tmp / "competitors").mkdir(parents=True, exist_ok=True)
    (rules_tmp / "competitors" / "watchlist.md").write_text("watch", encoding="utf-8")
    fetch_doc = {"fetch": {"fetches": [
        {"key": "idea_roster_a", "query": "roster alpha"},
        {"key": "idea_roster_b", "query": "roster beta"},
        {"key": "idea_roster_c", "query": "roster gamma"},
        {"key": "idea_roster_d", "query": "roster delta"},
        {"key": "idea_grok_bot", "query": "Grok Bot updates"},
        {"key": "idea_x_growth", "query": "X growth small creators"},
        {"key": "idea_pop_1", "query": "popping threads"},
        {"key": "idea_code", "query": "coding agents"},
    ]}}
    old_rules_fb = globals().get("RULES_DIR")
    try:
        import grok_bridge
        old_builder = getattr(grok_bridge, "build_idea_bundle", None)
        grok_bridge.build_idea_bundle = lambda rid, watch_text, days=7, max_results=50, now=None: fetch_doc
        globals()["RULES_DIR"] = rules_tmp
        try:
            fb_queries = _fallback_queries_from_bundle({"status": "missing", "missing_keys": []}, fixed_now)
        finally:
            if old_builder is not None:
                grok_bridge.build_idea_bundle = old_builder
            else:
                try:
                    del grok_bridge.build_idea_bundle
                except AttributeError:
                    pass
        check([q["key"] for q in fb_queries] == ["idea_roster_a", "idea_grok_bot", "idea_x_growth", "idea_pop_1"], "fallback priority diversity")
    finally:
        if old_rules_fb is not None:
            globals()["RULES_DIR"] = old_rules_fb

    old_export_err = globals()["read_export"]
    old_rules_err = globals().get("RULES_DIR")
    old_grok_err = globals().get("GROK_EXPORT")
    try:
        globals()["read_export"] = lambda *a, **k: None
        globals()["RULES_DIR"] = tmp / "norules"
        globals()["GROK_EXPORT"] = tmp / "grok_export.py"
        err_inbox = tmp / "err_inbox"
        err_inbox.mkdir(exist_ok=True)
        ns_err = argparse.Namespace(inbox_dir=str(err_inbox), idea_bundle=None, hours=48, out=str(tmp / "err_out.json"), fallback_fetch=False)
        try:
            mine(ns_err, now=fixed_now)
            check(False, "export failure must raise RuntimeError")
        except RuntimeError as exc:
            check(str(exc) == "export_load_failed", "export failure error message")
        old_stderr = sys.stderr
        try:
            sys.stderr = open(os.devnull, "w")
            rc_err = main(["mine", "--inbox-dir", str(err_inbox), "--out", str(tmp / "err_out.json")])
        finally:
            sys.stderr.close()
            sys.stderr = old_stderr
        check(rc_err == 1, "export failure exits 1")
    finally:
        globals()["read_export"] = old_export_err
        if old_rules_err is not None:
            globals()["RULES_DIR"] = old_rules_err
        if old_grok_err is not None:
            globals()["GROK_EXPORT"] = old_grok_err


def selfcheck() -> int:
    try:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            _selfcheck_core(tmp)
            _selfcheck_fallback(tmp)
    except AssertionError as exc:
        _log(f"selfcheck failed: {exc}")
        return 1
    print("selfcheck ok")
    return 0


def _selfcheck_core(tmp: Path) -> None:
    now = datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)

    def ago(hours: float) -> str:
        return utc_iso(now - dt.timedelta(hours=hours))

    def check(cond, msg):
        if not cond:
            raise AssertionError(msg)

    ft = ago(0.1)
    page = {"data": [{"id": "100", "author_id": "u1", "text": "Grok Bot workflow prompt: ship it", "created_at": ago(0.5), "public_metrics": {"impression_count": 300, "reply_count": 5, "like_count": 10, "bookmark_count": 11}}], "includes": {"users": [{"id": "u1", "username": "Ali_Homsi", "public_metrics": {"followers_count": 9999}}], "tweets": [{"id": "999", "author_id": "u1", "text": "include only", "created_at": ago(0.5)}]}}
    rows = normalize_page(page, key="k", includes=page["includes"], fetched_at=ft)
    check(len(rows) == 1, "includes must not surface as rows")
    check(canon_handle(rows[0]["handle"]) == "ali_homsi", "include user resolves handle")
    check(canon_handle("Ali_Homsi") == "ali_homsi" and canon_handle("@ALI_HOMSI") == "ali_homsi", "canon handle casefold")
    check(rows[0]["followers"] == 9999 and rows[0]["views"] == 300 and rows[0]["bookmarks"] == 11, "metrics extracted")
    raw_dec15 = {"id": "200", "author": {"username": "alice"}, "text": "Reply prompt: do x", "created_at": ago(1.0), "referenced_posts": [{"type": "replied_to", "id": "100"}], "public_metrics": {"reply_count": 1}}
    r2 = normalize_page([raw_dec15], key="k2", includes={}, fetched_at=ft)
    check(len(r2) == 1 and r2[0]["parent_id"] == "100", "dec15 referenced_posts reply shape")
    bad_row = {"id": "201", "author": {"username": "alice"}, "text": "quote", "created_at": ago(1.0), "referenced_posts": [{"type": "quoted", "id": "100"}]}
    check("parent_id" not in normalize_page([bad_row], key="k2", includes={}, fetched_at=ft)[0], "quote is not inbound")

    def write_doc(dir_name: str, doc: dict, fname: str | None = None):
        d = tmp / dir_name
        d.mkdir(parents=True, exist_ok=True)
        name = fname or f"{doc.get('id', 'x')}.json"
        p = d / name
        p.write_text(json.dumps(doc), encoding="utf-8")
        return p

    d_empty = tmp / "empty_inbox"
    d_empty.mkdir()

    def case_doc(doc: dict, tag: str):
        p = write_doc(f"case_{tag}", doc)
        return read_bundles(tmp / f"inbox_{tag}", None) if False else read_bundles(d_empty / tag, p, now)

    base_row = {"id": "300", "text": "prompt workflow guide", "created_at": ago(1.0), "author": {"username": "bob"}}
    doc_fresh = {"id": "1111111111", "kind": "x_fetch", "fetched_at": ft, "ok": True, "keys": ["k1"], "data": {"k1": [base_row]}}
    rows_c, cov = case_doc(doc_fresh, "fresh")
    check(cov["status"] == "fresh" and cov["needs_bundle"] is False and not cov["missing_keys"], "fresh coverage")
    check(len(rows_c) == 1 and rows_c[0]["handle"] == "bob", "fresh rows")
    doc_empty = {"id": "1111111112", "kind": "x_fetch", "fetched_at": ft, "ok": True, "keys": ["k1"], "data": {"k1": []}}
    rows_e, cov_e = case_doc(doc_empty, "valid_empty")
    check(rows_e == [] and cov_e["status"] == "fresh" and cov_e["needs_bundle"] is False, "valid empty is final")
    doc_part = {"id": "1111111113", "kind": "x_fetch", "fetched_at": ft, "ok": True, "fetch": {"fetches": [{"key": "k1"}, {"key": "k2"}]}, "keys": ["k1", "k1"], "data": {"k1": [base_row]}}
    rows_p, cov_p = case_doc(doc_part, "partial")
    check(cov_p["status"] == "partial" and cov_p["missing_keys"] == ["k2"] and cov_p["needs_bundle"], "partial coverage")
    doc_pend = {"id": "1111111114", "kind": "x_fetch", "fetched_at": ft, "ok": True, "keys": ["k1"]}
    rows_pd, cov_pd = case_doc(doc_pend, "pending")
    check(rows_pd == [] and cov_pd["status"] == "pending" and cov_pd["needs_bundle"], "pending accepted coverage")
    old_ft = ago(12.001)
    doc_stale = {"id": "1111111115", "kind": "x_fetch", "fetched_at": old_ft, "ok": True, "keys": ["k1"], "data": {"k1": [base_row]}}
    rows_s, cov_s = case_doc(doc_stale, "stale")
    check(cov_s["status"] == "stale" and "k1" in cov_s["missing_keys"] and cov_s["needs_bundle"], "stale coverage")
    doc_boundary = {"id": "1111111116", "kind": "x_fetch", "fetched_at": ago(12.0), "ok": True, "keys": ["k1"], "data": {"k1": [base_row]}}
    _rb, cov_b = case_doc(doc_boundary, "boundary")
    check(cov_b["status"] == "fresh", "exact 12h is fresh")
    doc_failed = {"id": "1111111117", "kind": "x_fetch", "fetched_at": ft, "ok": False, "error": "boom", "keys": ["k1"]}
    _rf, cov_f = case_doc(doc_failed, "failed")
    check(cov_f["status"] == "failed" and cov_f["missing_keys"] == ["k1"], "failed coverage")
    rows_m, cov_m = read_bundles(d_empty, None, now)
    check(rows_m == [] and cov_m["status"] == "missing" and cov_m["needs_bundle"], "missing coverage")

    d_mal = tmp / "malformed_inbox"
    d_mal.mkdir()
    (d_mal / "vps-20261215T110000-aaaa.json").write_text("{not json", encoding="utf-8")
    write_doc("malformed_inbox", {"id": "2222222222", "kind": "x_fetch", "fetched_at": ft, "keys": ["k"]}, "1111111111.json")
    write_doc("malformed_inbox", {"kind": "x_fetch", "fetched_at": ft, "keys": ["k"]}, "vps-20261215T110001-bbbb.json")
    write_doc("malformed_inbox", {"id": "4444444444", "kind": "x_fetch", "fetched_at": "not-a-date", "ok": True, "keys": ["k"]})
    write_doc("malformed_inbox", {"id": "5555555555", "kind": "x_fetch", "fetched_at": ago(-0.2), "ok": True, "keys": ["k"]})
    write_doc("malformed_inbox", {"id": "6666666666", "kind": "other_kind", "fetched_at": ft, "keys": ["k"]})
    write_doc("malformed_inbox", {"id": "7777777777", "kind": "x_fetch", "fetched_at": ago(-0.05), "ok": True, "keys": ["k"], "data": {"k": []}})
    _rm, cov_mal = read_bundles(d_mal, None, now)
    notes = " | ".join(cov_mal["notes"])
    check("bad_json" in notes, "malformed json noted")
    check("filename_id_mismatch" in notes and "missing_id" in notes and "bad_timestamp" in notes and "future_timestamp" in notes and "unsupported_kind" in notes, "all malformed reasons noted")
    check(cov_mal["status"] == "fresh", "future within tolerance accepted fresh alongside failures")
    check(cov_mal["request_ids"] == ["7777777777"], "valid within-tolerance file only accepted")

    d_conf = tmp / "conflict_inbox"
    d_conf.mkdir()
    r_old = dict(base_row, id="301", text="old prompt text", likes=1)
    r_new = dict(base_row, id="301", text="new prompt text", likes=2)
    write_doc("conflict_inbox", {"id": "8888888888", "kind": "x_fetch", "fetched_at": ago(0.2), "ok": True, "keys": ["k1"], "data": {"k1": [r_old]}})
    write_doc("conflict_inbox", {"id": "9999999999", "kind": "x_fetch", "fetched_at": ago(0.1), "ok": True, "keys": ["k1"], "data": {"k1": [r_new]}})
    rows_cf, cov_cf = read_bundles(d_conf, None, now)
    check(len(rows_cf) == 1 and rows_cf[0]["text"] == "new prompt text", "later conflicting snapshot wins")
    check(cov_cf["status"] == "fresh", "conflicting snapshots keep key fresh")
    dup_doc = {"id": "1212121212", "kind": "x_fetch", "fetched_at": ft, "ok": True, "keys": ["k1", "k2"], "data": {"k1": [dict(base_row, id="302")], "k2": [dict(base_row, id="302")]}}
    rows_du, _ = case_doc(dup_doc, "dupids")
    check(len(rows_du) == 1 and rows_du[0]["keys"] == ["k1", "k2"], "duplicate row ids merge keys")
    cold_doc = {"id": "1313131313", "kind": "cold_hunt_bundle", "fetched_at": ago(0.1).replace("Z", "+00:00"), "ok": True, "keys": ["k1"], "parents": [dict(base_row, _source_key="k1")], "threads": {"301": [{"id": "301", "text": "x"}]}}
    rows_co, cov_co = case_doc(cold_doc, "cold")
    check(len(rows_co) == 1 and cov_co["status"] == "fresh", "cold hunt bundle raw shape")
    try:
        adapt_cold_bundle({"parents": [{"id": "1", "_spec": "breakout", "source": "lane:x:1"}]})
        check(False, "conflicting parent spec must raise")
    except ValueError:
        pass

    export = {"own_posts": [
        {"id": "500", "text": "prompt setup workflow", "created_at": ago(1), "url": "https://x.com/ali_homsi/status/500"},
        {"id": "501", "text": "prompt setup workflow reply", "created_at": ago(2), "is_reply": True, "parent_id": "400"},
        {"id": "502", "text": "prompt setup workflow old", "created_at": ago(40 * 24)}]}
    own, reps = _own_posts(export, now)
    check([p["id"] for p in own] == ["500"] and [p["id"] for p in reps] == ["501"], "own posts split inbound replies and drop old")
    ctx = build_context(export, tmp / "norules", now)
    check(is_duplicate({"id": "500", "text": "new"}, ctx)[1] == "exact_id", "own id duplicate")
    check(is_duplicate({"id": "777", "text": "Prompt setup workflow!"}, ctx)[1] == "normalized_text", "normalized text duplicate")
    check(is_duplicate({"id": "778", "text": "other", "url": "https://x.com/ali_homsi/status/500"}, ctx)[1] == "exact_url", "own url duplicate")
    check("prompt" in ctx["expertise_tokens"] and "workflow" in ctx["expertise_tokens"], "expertise threshold")
    active, non = parse_focus_phrases("# Active focus\n- launch threads\n- ai agents\n# Non-focus\n- politics\n- ai agents\n")
    check(active == ["launch threads"] and non == ["politics", "ai agents"], "non-focus excludes active")
    fctx = {"focus_phrases": active}
    check(_focus_hits({"launch", "threads", "extra"}, fctx) == ["launch threads"], "focus hit")
    check(_focus_hits({"launch"}, fctx) == [], "focus needs all tokens")

    def mkrow(rid, handle, text, age_h, replies=None, views=None, followers=None, likes=None, bookmarks=None, parent_id=None, keys=None, replied_to_handle=None):
        row = {"id": rid, "handle": handle, "text": text, "created_at": ago(age_h), "url": f"https://x.com/{handle}/status/{rid}"}
        for k, v in (("replies", replies), ("views", views), ("followers", followers), ("likes", likes), ("bookmarks", bookmarks), ("parent_id", parent_id), ("replied_to_handle", replied_to_handle)):
            if v is not None:
                row[k] = v
        row["keys"] = list(keys) if keys else ["k1"]
        return row

    octx = {"focus_phrases": ["launch threads"], "expertise_tokens": ["prompt", "workflow"], "rules": {}, "own_ids": {"500"}, "own_parent_ids": {"501"}}
    origs = _originals([mkrow("601", "ali_homsi", "prompt", 1), mkrow("603", "bob", "prompt", 1, parent_id="500"), mkrow("604", "bob", "prompt", 1)], now)
    check([r["id"] for r in origs] == ["604"], "originals drop ali and replies")
    pain_conf = _engine_pain([mkrow("605", "bob", "how do prompt workflow?", 1, parent_id="500", replied_to_handle="alihomsi")], octx, now, 48)
    check(len(pain_conf) == 1 and "pain:confirmed_parent" in pain_conf[0]["signals"] and pain_conf[0]["focus"] == [], "inbound reply confirms pain")
    check(pain_conf[0]["expertise"] == ["prompt", "workflow"], "pain expertise")
    pain_out = _engine_pain([mkrow("606", "bob", "how do prompt workflow?", 1, parent_id="999", replied_to_handle="other")], octx, now, 48)
    check(len(pain_out) == 1 and "pain:confirmed_parent" not in pain_out[0]["signals"], "outbound reply not confirmed")
    pain_parent = _engine_pain([mkrow("607", "bob", "how do prompt workflow?", 1, parent_id="501", replied_to_handle="other")], octx, now, 48)
    check(len(pain_parent) == 1 and "pain:confirmed_parent" not in pain_parent[0]["signals"], "parent of Ali outgoing reply is not Ali parent")
    pain_group = _engine_pain([
        mkrow("608", "bob", "how do prompt workflow?", 1, parent_id="999"),
        mkrow("609", "cara", "prompt workflow broken?", 1, parent_id="999"),
    ], octx, now, 48)
    check(len(pain_group) == 1 and pain_group[0]["askers"] == 2 and pain_group[0]["source_ids"] == ["608", "609"], "strongest shared phrase groups independent askers")

    wtext = "Grok Bot workflow update prompt guide"
    r_a = mkrow("701", "alice", wtext + " alpha", 1, keys=["breakout"])
    r_b = mkrow("702", "bob", wtext + " beta", 1, keys=["breakout"])
    r_c = mkrow("703", "cara", wtext + " gamma", 1, keys=["breakout"])
    wctx = {"focus_phrases": [], "expertise_tokens": ["prompt", "workflow"], "rules": {}}
    waves3 = _engine_wave([r_a, r_b, r_c], wctx, now, 48, {"obs_rph": 0, "median_rph": None, "obs_vph": 0, "median_vph": None})
    check(len(waves3) >= 1 and any("wave:three_handles" in w["signals"] for w in waves3), "three handles wave")
    w = waves3[0]
    check(w["wave_caught"] is True and w["convergence_accounts"] == ["alice", "bob", "cara"], "wave accounts")
    check(w["primary_gem"] is False and w["origin_certainty"] == "observed", "observed origin")
    one_handle = [mkrow(str(710 + i), "bob", wtext + f" extra{i}", 1 + i * 0.1, keys=["breakout"]) for i in range(3)]
    waves1 = _engine_wave(one_handle, wctx, now, 48, {"obs_rph": 0, "median_rph": None, "obs_vph": 0, "median_vph": None})
    check(not any("wave:three_handles" in x["signals"] for x in waves1), "3 posts by one is not a three handle wave")
    check(_median([]) is None and _median([2.0, 4.0]) == 3.0, "median values")
    vctx = {"focus_phrases": [], "expertise_tokens": ["prompt", "workflow"], "rules": {}}
    vrows = [mkrow(str(720 + i), f"u{i}", "prompt workflow", 1.0 + i * 0.1, replies=0, views=0) for i in range(3)]
    vmed = _velocity_medians(vrows, vctx, now, 48)
    check(vmed["obs_rph"] == 3 and vmed["median_rph"] == 0.0 and vmed["obs_vph"] == 3 and vmed["median_vph"] == 0.0, "zero rates stay in velocity population")
    oldv = [mkrow(str(730 + i), f"v{i}", "prompt workflow", 48.0, replies=5, views=50) for i in range(3)]
    check(_velocity_medians(oldv, vctx, now, 48)["obs_rph"] == 0, "velocity population strict age cutoff")
    breakout_id_rows = [mkrow("741", "alice", wtext + " one", 1, keys=[BREAKOUT_LIST_ID]),
                        mkrow("742", "bob", wtext + " two", 1, keys=[BREAKOUT_LIST_ID]),
                        mkrow("743", "cara", wtext + " three", 1, keys=[BREAKOUT_LIST_ID])]
    breakout_waves = _engine_wave(breakout_id_rows, wctx, now, 48, {"obs_rph": 0, "median_rph": None, "obs_vph": 0, "median_vph": None})
    check(any("wave:three_handles" in x["signals"] for x in breakout_waves), "numeric breakout list id recognized")
    long_row = mkrow("744", "bob", wtext + " " + "with many extra words to split cleanly across two extractive lines " * 2, 1)
    split_lines = _two_lines([long_row], now).split("\n")
    check(len(split_lines) == 2 and split_lines[0] != split_lines[1] and all(ln.strip() for ln in split_lines), "single long source splits at word boundary")
    check(_two_lines([mkrow("745", "bob", "short prompt", 1)], now) == "", "single short source holds wave")
    present_angles = _unused_angles([mkrow("746", "bob", "prompt workflow hard struggle checklist steps failure verify", 1)], "topic")
    check(not any("pain" in a or "checklist" in a or "failure mode" in a or "verification" in a for a in present_angles), "unused angles never claim present category absent")
    held_rows = [mkrow("747", "alice", "prompt workflow hard steps failure verify alpha", 1, keys=[BREAKOUT_LIST_ID]),
                 mkrow("748", "bob", "prompt workflow hard steps failure verify beta", 1, keys=[BREAKOUT_LIST_ID]),
                 mkrow("749", "cara", "prompt workflow hard steps failure verify gamma", 1, keys=[BREAKOUT_LIST_ID])]
    check(_engine_wave(held_rows, wctx, now, 48, {"obs_rph": 0, "median_rph": None, "obs_vph": 0, "median_vph": None}) == [], "wave held when fewer than two genuine unused angles")
    spin_row = mkrow("801", "bob", "prompt workflow", 2.0, replies=50, views=100)
    check(_spike_channels(spin_row, now, {"obs_rph": 0, "median_rph": None, "median_vph": None, "obs_vph": 0}) == [], "zero medians no spike")
    check(_spike_channels(spin_row, now, {"obs_rph": 3, "median_rph": 0.0, "obs_vph": 0, "median_vph": None}) == [], "zero median no div zero")
    exact = _spike_channels(spin_row, now, {"obs_rph": 3, "median_rph": 10.0, "obs_vph": 3, "median_vph": 20.0})
    check(exact == ["replies", "views"], "exact 2.5x spike counts")
    below = mkrow("802", "bob", "prompt workflow", 2.0, replies=49, views=99)
    check(_spike_channels(below, now, {"obs_rph": 3, "median_rph": 10.0, "obs_vph": 3, "median_vph": 20.0}) == [], "just below 2.5x no spike")

    pctx = {"focus_phrases": [], "expertise_tokens": ["prompt", "workflow", "grok"], "rules": {}}
    p_row = mkrow("810", "poteto", "Grok Bot workflow update https://x.com/poteto/status/810", 1.0, keys=["breakout"])
    check(_primary_builder_evidence(p_row, now), "primary builder evidence true")
    check(not _primary_builder_evidence(mkrow("811", "poteto", "Grok Bot workflow update", 1.0, keys=["breakout"]), now), "primary needs artifact")
    check(not _primary_builder_evidence(mkrow("812", "poteto", "Grok Bot workflow update https://x.com/p/status/812", 25.0, keys=["breakout"]), now), "primary over 24h")
    check(not _primary_builder_evidence(mkrow("813", "nobody", "Grok Bot workflow update https://x.com/p/status/813", 1.0, keys=["breakout"]), now), "non roster not primary")
    check(not _primary_builder_evidence(mkrow("815", "poteto", "Grok Bot workflow guide https://x.com/p/status/815", 1.0, keys=["breakout"]), now), "primary needs release event verb")
    p_rows = [p_row, mkrow("814", "bob", wtext + " partner", 1.2, keys=["breakout"])]
    p_waves = _engine_wave(p_rows, pctx, now, 48, {"obs_rph": 0, "median_rph": None, "vph": None, "obs_vph": 0, "median_vph": None})
    gem = [x for x in p_waves if "wave:primary_builder" in x["signals"]]
    check(len(gem) == 1 and gem[0]["primary_gem"] is True and gem[0]["origin_certainty"] == "primary" and gem[0]["id"] == "wave-810" and gem[0]["source_ids"] == ["810", "814"], "single primary builder gem")
    for req in ("what_happened", "convergence_accounts", "reply_velocity", "used_angles_in_cluster", "unused_angles"):
        check(req in gem[0] and gem[0][req] is not None, f"wave field {req}")
    check(len([ln for ln in gem[0]["what_happened"].split("\n") if ln.strip()]) >= 2, "wave two extractive lines")

    fmt_cases = [
        ("prompt_sheet", "Prompt copy this template"),
        ("recipe", "1. one step\n2. two step"),
        ("receipt_breakdown", "I got 12000 views and 300 followers from this post with 45 likes and 67 bookmarks in one week of work"),
        ("comparison", "before and after setup"),
        ("listicle", "- a\n- b\n- c"),
        ("question_hook", "Why does this work?"),
        ("contrarian_one_liner", "Stop posting daily"),
    ]
    for exp_cls, exp_txt in fmt_cases:
        check(_classify_format(exp_txt) == exp_cls, f"format class {exp_cls}")
    check(_classify_format("Prompt ```\n1. one\n2. two") == "prompt_sheet", "format order prompt first")
    check(_classify_format("1. views 1000 revenue\n2. done") == "recipe", "format order recipe before receipt")
    check(_classify_format("before vs after 12000 views 300 followers 45 likes 67 bookmarks in one week of work today posted") == "receipt_breakdown", "format order receipt before comparison")

    rej_text = "# Rejected IDs\n- https://x.com/bob/status/1234567890123456789\n# Never reference\n- 2234567890123456789\nrejected_source_id: 3234567890123456789\n"
    rej = parse_rejection_ids(rej_text)
    check({"1234567890123456789", "2234567890123456789", "3234567890123456789"} <= rej, "rejection ids parsed")
    rctx = dict(octx, rejected_ids=rej, non_focus_phrases=["politics"])
    check(is_duplicate({"id": "1234567890123456789", "text": "x"}, rctx)[1] == "exact_id", "rejection id duplicate")
    check(is_duplicate({"id": "999", "text": "x", "url": "https://x.com/bob/status/1234567890123456789"}, rctx)[1] == "exact_url", "rejection url duplicate")
    genre_cases = [
        ("lifetime pricing deal", "lifetime_pricing_example"),
        ("261.9k views today", "retired_nov10_post"),
        ("how i use ai to write better hooks", "meta_hook_tips"),
        ("top 10 github repos", "roundup"),
        ("bookmark this post", "connect_bait"),
        ("pura app launch", "parked_topic"),
        ("just launched today", "launch_recap_no_workflow"),
        ("breaking news update", "unverified_breaking_news"),
        ("politics talk today", "non_focus"),
    ]
    for gtext, greason in genre_cases:
        check(is_duplicate({"id": "9001", "text": gtext}, rctx)[1] == greason, f"genre rejection {greason}")
    lw_text = "Follower-pain workflow (35%), Trend Catcher / Popping QT (30%), Primary-source 1-sheet blueprint (20%), Small-account repeating format outlier (15%)."
    lw = _learned_weights({"rules": {"ideas/learned-ideas.md": lw_text}})
    check(all(abs(lw.get(k, -1) - v) < 1e-6 for k, v in {"pain": 0.35, "wave": 0.30, "qt": 0.30, "gem": 0.20, "format": 0.15}.items()), "learned weights percent parsed all lanes")
    lw_dec = _learned_weights({"rules": {"ideas/learned-ideas.md": "pain 0.4, wave 0.25, gem 0.2, format 0.1"}})
    check(abs(lw_dec["pain"] - 0.4) < 1e-6 and abs(lw_dec["wave"] - 0.25) < 1e-6 and abs(lw_dec["qt"] - 0.25) < 1e-6 and abs(lw_dec["gem"] - 0.2) < 1e-6 and abs(lw_dec["format"] - 0.1) < 1e-6, "learned decimal weights all lanes")
    qt_boost = _apply_boosts([{"id": "q", "lane": "qt", "score": 5.0, "signals": [], "wave_caught": False}], {"rules": {"ideas/learned-ideas.md": "popping qt (60%)"}})[0]
    check(abs(qt_boost["score"] - 10.0) < 1e-6, "qt learned multiplier applied")
    gem_boost = _apply_boosts([{"id": "g", "lane": "wave", "primary_gem": True, "score": 5.0, "signals": [], "wave_caught": True}], {"rules": {"ideas/learned-ideas.md": "primary-source blueprint (40%)"}})[0]
    check(abs(gem_boost["score"] - 10.0) < 1e-6, "gem learned multiplier applied")

    try:
        import grok_bridge
        req_dir = tmp / "grok-requests"
        req_dir.mkdir(mode=0o700)
        staged_id = "vps-staged-1"
        staged_doc = {"id": staged_id, "kind": "x_fetch", "keys": ["ks"]}
        sp = req_dir / f"{staged_id}.json"
        sp.write_text(json.dumps(staged_doc), encoding="utf-8")
        os.chmod(sp, 0o400)
        old_req_dir = getattr(grok_bridge, "REQ_DIR", None)
        grok_bridge.REQ_DIR = req_dir
        try:
            got_staged = _read_staged_request(staged_id)
            check(isinstance(got_staged, dict) and got_staged.get("id") == staged_id, "staged request read")
            check(_staged_keys(got_staged, "x_fetch") == ["ks"], "staged requested keys")
            check(_staged_keys({"discovery": [{"key": "breakout"}]}, "cold_hunt_bundle") == ["breakout"], "staged cold breakout discovery key")
        finally:
            if old_req_dir is not None:
                grok_bridge.REQ_DIR = old_req_dir
    except AssertionError:
        raise
    except Exception as exc:
        check(False, f"staged request fixture {type(exc).__name__}")

    cold_adapted = {
        "parents": [{"id": "3011", "text": "Grok Bot workflow prompt", "created_at": ago(1), "author": {"username": "poteto"}, "_source": "breakout list"}],
        "threads": {"3011": [{"id": "3012", "text": "how do prompt workflow?", "created_at": ago(0.5), "author": {"username": "bob"}, "referenced_posts": [{"type": "replied_to", "id": "3011"}]}]},
        "manual_replies": [{"id": "3013", "text": "manual reply", "created_at": ago(0.5), "author": {"username": "cara"}, "referenced_posts": [{"type": "replied_to", "id": "3011"}]}],
        "includes": {},
    }
    cold_rows, cold_covered = _cold_rows(cold_adapted, ["k1", "manual"], "cold", {}, ft, now)
    cold_by_id = {r["id"]: r for r in cold_rows}
    check("3011" in cold_by_id and BREAKOUT_LIST_ID in (cold_by_id["3011"].get("keys") or []), "cold breakout parent tagged")
    check(cold_by_id.get("3012", {}).get("parent_id") == "3011", "cold thread reply parent")
    check("3013" in cold_by_id and "manual" in cold_covered, "cold manual replies read")
    check(cold_by_id.get("3013", {}).get("is_manual_reply") is True and cold_by_id.get("3013", {}).get("is_outgoing") is True, "cold manual replies tagged outgoing")

    d_fp = tmp / "failed_precedence"
    d_fp.mkdir()
    write_doc("failed_precedence", {"id": "1414141414", "kind": "x_fetch", "fetched_at": ft, "ok": False, "error": "boom", "keys": ["k1"]})
    write_doc("failed_precedence", {"id": "1515151515", "kind": "x_fetch", "fetched_at": ft, "ok": True, "keys": ["k1"], "data": {"k1": [base_row]}})
    _rfp, cov_fp = read_bundles(d_fp, None, now)
    check(cov_fp["status"] == "failed" and "k1" in cov_fp["missing_keys"] and cov_fp["needs_bundle"], "failed bundle beats fresh coverage")

    dash_row = mkrow("1111", "bob", "Grok \u2014 Bot workflow update prompt guide https://x.com/b/status/1111 alpha", 1, keys=[BREAKOUT_LIST_ID])
    dash_row2 = mkrow("1112", "alice", "Grok \u2013 Bot workflow update prompt guide https://x.com/a/status/1112 beta", 1.1, keys=[BREAKOUT_LIST_ID])
    dash_row3 = mkrow("1113", "cara", "Grok \u2014 Bot workflow update prompt guide https://x.com/c/status/1113 gamma", 1.2, keys=[BREAKOUT_LIST_ID])
    check("\u2014" in dash_row["text"] and "\u2013" in dash_row2["text"], "raw source text preserved")
    dash_waves = _engine_wave([dash_row, dash_row2, dash_row3], wctx, now, 48, {"obs_rph": 0, "median_rph": None, "obs_vph": 0, "median_vph": None})
    check(len(dash_waves) >= 1, "dash fixture wave built")
    for cand in dash_waves:
        blob = json.dumps(cand, ensure_ascii=False)
        check("\u2014" not in blob and "\u2013" not in blob, "generated pool fields sanitized")

    fmt_text = "Prompt: ``` ship the guide ```"
    f_row = mkrow("901", "bob", fmt_text, 1.0, views=30000, followers=9999, likes=50, bookmarks=100)
    fmts = _engine_format([f_row], pctx, now)
    check(len(fmts) == 1 and fmts[0]["format_class"] == "prompt_sheet" and fmts[0]["repeat_count"] == 1, "9999 followers included")
    check(_engine_format([mkrow("902", "bob", fmt_text, 1.0, views=30000, followers=10000, likes=50, bookmarks=100)], pctx, now) == [], "10000 followers excluded")
    check(_engine_format([mkrow("903", "bob", fmt_text, 1.0, views=30000, followers=9999, likes=50, bookmarks=None)], pctx, now) == [], "missing bookmarks excluded")
    ratio_row = mkrow("904", "bob", fmt_text, 1.0, views=10000, followers=100, likes=None, bookmarks=100)
    check(len(_engine_format([ratio_row], pctx, now)) == 1, "bookmark ratio path")
    repeated = [mkrow(str(910 + i), f"user{i}", fmt_text, 1.0 + i, views=30000, followers=9999, likes=50, bookmarks=100) for i in range(3)]
    rep_f = _engine_format(repeated, pctx, now)
    check(len(rep_f) == 1 and rep_f[0]["repeat_count"] == 3 and "format:repeat" in rep_f[0]["signals"] and rep_f[0]["author_count"] == 3, "three repeats flagged")
    check(_engine_format([mkrow("920", "bob", fmt_text, 168.01, views=30000, followers=9999, likes=50, bookmarks=100)], pctx, now) == [], "older than seven days excluded")
    check(len(_engine_format([mkrow("921", "bob", fmt_text, 168.0, views=30000, followers=9999, likes=50, bookmarks=100)], pctx, now)) == 1, "exact seven day boundary included")

    med = {"obs_rph": 3, "median_rph": 1.0, "obs_vph": 3, "median_vph": 1.0}
    qt_text = "Prompt: ship https://x.com/bob/status/1001"
    qt_in = mkrow("1001", "bob", qt_text, 11.9, replies=100, views=100)
    check(len(_engine_qt([qt_in], pctx, now, med)) == 1 and "qt:artifact" in _engine_qt([qt_in], pctx, now, med)[0]["signals"], "QT inside 12h")
    qt_out = mkrow("1002", "bob", qt_text, 12.0, replies=100, views=100)
    check(_engine_qt([qt_out], pctx, now, med) == [], "QT exact 12h cutoff")
    qt_unrelated = mkrow("1003", "stranger", "buy cheap shoes https://x.com/s/status/1003", 1.0, replies=100, views=100)
    check(_engine_qt([qt_unrelated], pctx, now, med) == [], "QT niche check before spike and artifact")
    qt_old = mkrow("1004", "bob", qt_text, 11.99, replies=100, views=100)
    check(len(_engine_qt([qt_old], pctx, now, med)) == 1, "QT just under 12h")

    tie1 = {"id": "b", "lane": "format", "score": 5.0, "source_ids": ["1"], "signals": ["s1"], "source_age_h": 2.0}
    tie2 = {"id": "a", "lane": "qt", "score": 5.0, "source_ids": ["2"], "signals": ["s2"], "source_age_h": 1.0}
    tie3 = {"id": "c", "lane": "wave", "score": 5.0, "source_ids": ["3"], "signals": ["s3"], "source_age_h": 3.0}
    merged = _merge_candidates([tie1, tie2, tie3])
    check([c["id"] for c in merged] == ["a", "b", "c"], "equal score sorted ascending age")
    merged_rev = _merge_candidates([tie3, tie2, tie1])
    check([c["id"] for c in merged_rev] == ["a", "b", "c"], "shuffle invariant age ties")
    shared_lane = _merge_candidates([
        {"id": "sp", "lane": "pain", "score": 5.0, "source_ids": ["77"], "signals": ["p"]},
        {"id": "sq", "lane": "qt", "score": 5.0, "source_ids": ["77"], "signals": ["q"]},
        {"id": "sf", "lane": "format", "score": 5.0, "source_ids": ["77"], "signals": ["f"]},
        {"id": "sw", "lane": "wave", "score": 5.0, "source_ids": ["77"], "signals": ["w"], "wave_caught": True, "what_happened": "x\ny"},
    ])
    check(len(shared_lane) == 1 and shared_lane[0]["lane"] == "wave" and shared_lane[0]["id"] == "sw", "shared source primary lane priority wave")
    check(sorted(shared_lane[0]["signals"]) == ["f", "p", "q", "w"], "shared source merged evidence")
    no_wave = _merge_candidates([
        {"id": "sp", "lane": "pain", "score": 5.0, "source_ids": ["78"], "signals": ["p"]},
        {"id": "sq", "lane": "qt", "score": 5.0, "source_ids": ["78"], "signals": ["q"]},
        {"id": "sf", "lane": "format", "score": 5.0, "source_ids": ["78"], "signals": ["f"]},
    ])
    check(no_wave[0]["lane"] == "pain", "shared source lane priority pain over format and qt")
    bridge = _merge_candidates([
        {"id": "w1", "lane": "wave", "score": 8.0, "source_ids": ["A", "B"], "signals": ["w1"], "wave_caught": True, "what_happened": "a\nb"},
        {"id": "f1", "lane": "format", "score": 7.0, "source_ids": ["B", "C"], "signals": ["f1"]},
        {"id": "w2", "lane": "wave", "score": 6.0, "source_ids": ["C", "D"], "signals": ["w2"], "wave_caught": True, "what_happened": "c\nd"},
    ])
    bridge_ids = {c["id"] for c in bridge}
    check(len(bridge) == 3 and {"w1", "w2"} <= bridge_ids, "no transitive collapse through shared format")
    w2_item = next(c for c in bridge if c["id"] == "w2")
    check(w2_item["source_ids"] == ["D"] and "C" in (w2_item.get("secondary_source_ids") or []), "wave primary source stays lane-owned with secondary metadata")
    cluster = _merge_candidates([
        {"id": "f1", "lane": "format", "score": 6.0, "source_ids": ["55"], "signals": ["a"]},
        {"id": "w1", "lane": "wave", "score": 7.0, "source_ids": ["55"], "signals": ["b"], "wave_caught": True, "what_happened": "x\ny", "convergence_accounts": ["a"]}])
    check(len(cluster) == 1 and cluster[0]["id"] == "w1" and cluster[0]["signals"] == ["a", "b"] and cluster[0]["wave_caught"] is True, "dedupe shared source ids merges cluster")
    check(_merge_candidates([tie1, dict(tie1, lane="qt")]).__len__() == 1, "dedupe same source")

    scored = score_candidates([spin_row, qt_in, f_row], pctx, now=now, hours=48)
    check(isinstance(scored, list) and all("lane" in c and "score" in c for c in scored), "score candidates shape")
    pool = score_pool([], pctx, now=now, hours=48)
    check(pool == {"candidates": []}, "score pool empty")

    d_ps = tmp / "pending_superseded"
    d_ps.mkdir()
    write_doc("pending_superseded", {"id": "1616161616", "kind": "x_fetch", "fetched_at": ago(0.2), "ok": True, "keys": ["k1", "k2"]})
    write_doc("pending_superseded", {"id": "1717171718", "kind": "x_fetch", "fetched_at": ago(0.1), "ok": True, "keys": ["k1"], "data": {"k1": [base_row]}})
    _rps, cov_ps = read_bundles(d_ps, None, now)
    check(cov_ps["status"] == "partial" and cov_ps.get("pending_ids") == ["1616161616"], "partially superseded pending request still tracked")

    frac_rows = normalize_page([{"id": "205", "author": {"username": "alice"}, "text": "frac", "created_at": "2026-12-15T10:00:00.123456Z"}], key="k", includes={}, fetched_at="2026-12-15T11:59:59.654321Z", now=now)
    check(frac_rows[0]["created_at"] == "2026-12-15T10:00:00.123456Z" and frac_rows[0]["fetched_at"] == "2026-12-15T11:59:59.654321Z", "normalize preserves sub-second timestamps")
    check(_iso_precise(datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)) == "2026-12-15T12:00:00Z", "iso precise whole second")
    check(_iso_precise(datetime(2026, 12, 15, 12, 0, 0, 123456, tzinfo=timezone.utc)) == "2026-12-15T12:00:00.123456Z", "iso precise fractional")
    snap_old = {"id": "303", "handle": "bob", "created_at": ago(1.0), "fetched_at": "2026-12-15T11:59:59.100000Z", "keys": ["k1"], "text": "old"}
    snap_new = dict(snap_old, fetched_at="2026-12-15T11:59:59.900000Z", text="new")
    for order in ([snap_old, snap_new], [snap_new, snap_old]):
        by_id = {}
        for entry in order:
            reconcile_snapshot(by_id, entry)
        check(by_id["303"]["text"] == "new", "sub-second snapshot precedence")
    snap_manual_old = {"id": "304", "handle": "bob", "created_at": ago(1.0),
                       "fetched_at": "2026-12-15T11:59:59.100000Z", "keys": ["k1"], "text": "manual",
                       "is_manual_reply": True, "is_outgoing": True}
    snap_plain_new = {"id": "304", "handle": "bob", "created_at": snap_manual_old["created_at"],
                      "fetched_at": "2026-12-15T11:59:59.900000Z", "keys": ["k2"], "text": "new plain"}
    snap_manual_new = dict(snap_manual_old, fetched_at="2026-12-15T11:59:59.950000Z", text="new manual")
    by_id_entry = {}
    reconcile_snapshot(by_id_entry, snap_manual_old)
    reconcile_snapshot(by_id_entry, snap_plain_new)
    check(by_id_entry["304"]["text"] == "new plain"
          and by_id_entry["304"].get("is_manual_reply") is True
          and by_id_entry["304"].get("is_outgoing") is True, "reconcile keeps manual flags when newer plain snapshot wins")
    by_id_existing = {}
    reconcile_snapshot(by_id_existing, snap_plain_new)
    reconcile_snapshot(by_id_existing, snap_manual_new)
    check(by_id_existing["304"]["text"] == "new manual"
          and by_id_existing["304"].get("is_manual_reply") is True
          and by_id_existing["304"].get("is_outgoing") is True, "reconcile keeps manual flags when manual snapshot wins")

    manual_pain = mkrow("3014", "cara", "how do prompt workflow?", 0.5, parent_id="500", replied_to_handle="alihomsi")
    manual_pain["is_manual_reply"] = True
    manual_pain["is_outgoing"] = True
    check(_engine_pain([manual_pain], octx, now, 48) == [], "manual reply excluded from pain")
    exp_ctx = build_context({"own_posts": [{"id": "510", "text": "prompt setup", "created_at": ago(1), "url": "https://x.com/ali_homsi/status/510"}]}, tmp / "norules", now, extra_own_posts=[{"id": "3013", "text": "prompt setup reply", "created_at": ago(0.5)}])
    check("prompt" in exp_ctx["expertise_tokens"] and "setup" in exp_ctx["expertise_tokens"], "manual reply included in expertise")

    atomic_out = tmp / "atomic_out.json"
    _atomic_write_json(atomic_out, {"ok": True})
    check((atomic_out.stat().st_mode & 0o777) == 0o600, "atomic write mode 0600")
    check(not list(tmp.glob(".atomic_out.json.*.tmp")), "atomic write leaves no temp file")
    atomic_target = tmp / "atomic_target.json"
    atomic_target.write_text("{}", encoding="utf-8")
    atomic_link = tmp / "atomic_link.json"
    atomic_link.symlink_to(atomic_target)
    try:
        _atomic_write_json(atomic_link, {"ok": False})
        check(False, "atomic write must reject symlink destination")
    except ValueError:
        pass
    check(atomic_target.read_text(encoding="utf-8") == "{}", "atomic write symlink target untouched")
    atomic_real = tmp / "atomic_real_dir"
    atomic_real.mkdir()
    atomic_link_dir = tmp / "atomic_link_dir"
    atomic_link_dir.symlink_to(atomic_real)
    try:
        _atomic_write_json(atomic_link_dir / "out.json", {"ok": False})
        check(False, "atomic write must reject symlink ancestor")
    except ValueError:
        pass
    check(not (atomic_real / "out.json").exists(), "atomic write symlink ancestor untouched")


def _parse_args(argv: list[str]):
    parser = argparse.ArgumentParser(prog="idea_hunt_helper.py", allow_abbrev=False)
    parser.add_argument("--selfcheck", action="store_true")
    sub = parser.add_subparsers(dest="command")
    mine_p = sub.add_parser("mine", allow_abbrev=False)
    mine_p.add_argument("--inbox-dir", default=str(INBOX_DIR))
    mine_p.add_argument("--idea-bundle", default=None)
    mine_p.add_argument("--hours", type=str, default="48")
    mine_p.add_argument("--fallback-fetch", action="store_true")
    mine_p.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args(argv)
    return parser, args


def _parse_positive_hours(raw) -> int | None:
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw if raw > 0 else None
    if not isinstance(raw, str) or not re.fullmatch(r"[0-9]+", raw.strip()):
        return None
    value = int(raw.strip())
    return value if value > 0 else None


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser, args = _parse_args(argv)
    if getattr(args, "selfcheck", False):
        if len(argv) != 1 or argv[0] != "--selfcheck":
            print("error: --selfcheck must be used standalone", file=sys.stderr)
            return 2
        return selfcheck()
    if args.command != "mine":
        parser.print_usage(sys.stderr)
        return 2
    hours = _parse_positive_hours(args.hours)
    if hours is None:
        print("error: hours must be a positive whole number", file=sys.stderr)
        return 2
    args.hours = hours
    now = datetime.now(timezone.utc)
    try:
        _inbox, _explicit, out = _prepare_paths(args)
        pool = mine(args, now=now, runner=None)
        _check_out_safe(out, _protected_input_paths(_inbox, _explicit))
        _atomic_write_json(out, pool)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"error: runtime failure: {type(exc).__name__}", file=sys.stderr)
        return 1
    attempts = (pool.get("usage") or {}).get("attempts") or []
    terminal_failure = any(isinstance(a, dict) and a.get("terminal") for a in attempts)
    print(json.dumps({"status": pool["coverage"]["status"], "candidates": len(pool["candidates"]),
                      "out": str(out)}, ensure_ascii=False))
    return 1 if terminal_failure else 0


if __name__ == "__main__":
    sys.exit(main())

