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
import hashlib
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

IDEA_LIST_KEY = "idea_list_01"
IDEA_VISUAL_KEY = "idea_visual_01"


def _clean_media_type(value):
    if not isinstance(value, str):
        return None
    text = value.strip().casefold()
    if not text or len(text) > 40 or "://" in text or "/" in text or " " in text:
        return None
    return text


def _media_objects(value) -> list[dict]:
    out: list[dict] = []
    if isinstance(value, dict):
        if any(key in value for key in ("type", "media_type", "media_key", "mediaKey", "id")):
            out.append(value)
        for field in ("media", "photos", "videos", "items", "data"):
            if field in value:
                out.extend(_media_objects(value.get(field)))
    elif isinstance(value, list):
        for item in value:
            out.extend(_media_objects(item))
    return out


def _media_index(inc) -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    if not isinstance(inc, dict):
        return out
    media = inc.get("media")
    if media is None:
        return out
    if isinstance(media, dict) and "data" in media and isinstance(media.get("data"), list):
        media = media.get("data")
    values = media if isinstance(media, list) else ([media] if isinstance(media, dict) else [])
    for obj in values:
        if not isinstance(obj, dict):
            continue
        typ = _clean_media_type(obj.get("type") or obj.get("media_type") or obj.get("kind"))
        keys = []
        for field in ("media_key", "mediaKey", "id", "key"):
            raw = obj.get(field)
            if isinstance(raw, (str, int)) and not isinstance(raw, bool) and str(raw).strip():
                keys.append(str(raw).strip())
        for key in keys:
            if key not in out or (out[key] is None and typ is not None):
                out[key] = typ
        for key in keys:
            out.setdefault(key, typ)
    return out


def _merge_include_media(base_inc, parent_inc) -> dict:
    out = dict(base_inc) if isinstance(base_inc, dict) else {}
    media_items: list = []

    def collect(inc) -> None:
        if not isinstance(inc, dict):
            return
        media = inc.get("media")
        if isinstance(media, dict) and "data" in media and isinstance(media.get("data"), list):
            media = media.get("data")
        if isinstance(media, list):
            media_items.extend(media)
        elif isinstance(media, dict):
            media_items.append(media)

    collect(base_inc)
    collect(parent_inc)
    if media_items:
        out["media"] = media_items
    return out


def _row_media_evidence(row: dict, includes: dict, media_lookup: dict | None) -> dict:
    keys: list[str] = []
    objs: list[dict] = []
    raw_keys = row.get("media_keys")
    if isinstance(raw_keys, list):
        keys.extend(str(k) for k in raw_keys if isinstance(k, (str, int)) and not isinstance(k, bool))
    attachments = row.get("attachments")
    if isinstance(attachments, dict):
        ak = attachments.get("media_keys") or attachments.get("mediaKeys")
        if isinstance(ak, list):
            keys.extend(str(k) for k in ak if isinstance(k, (str, int)) and not isinstance(k, bool))
        objs.extend(_media_objects(attachments.get("media")))
        for field in ("photos", "videos"):
            objs.extend(_media_objects(attachments.get(field)))
    elif isinstance(attachments, list):
        objs.extend(_media_objects(attachments))
    for field in ("media", "extended_entities", "entities"):
        value = row.get(field)
        if isinstance(value, dict) and field in ("extended_entities", "entities"):
            objs.extend(_media_objects(value.get("media")))
        else:
            objs.extend(_media_objects(value))
    if isinstance(row.get("photos"), list):
        objs.extend(_media_objects(row.get("photos")))
    index = dict(includes and _media_index(includes) or {})
    if isinstance(media_lookup, dict):
        for key, val in media_lookup.items():
            if key not in index or (index[key] is None and val is not None):
                index[key] = val
    types: list[str] = []
    from_includes = False
    from_raw = bool(keys)
    for obj in objs:
        if not isinstance(obj, dict):
            continue
        from_raw = True
        typ = _clean_media_type(obj.get("type") or obj.get("media_type") or obj.get("kind"))
        if typ:
            types.append(typ)
        for field in ("media_key", "mediaKey", "id", "key"):
            raw = obj.get(field)
            if isinstance(raw, (str, int)) and not isinstance(raw, bool) and str(raw).strip():
                keys.append(str(raw).strip())
    for key in keys:
        if key in index:
            from_includes = True
            typ = index.get(key)
            if typ:
                types.append(typ)
    has_media = bool(objs or keys)
    types = sorted(set(types))
    if not has_media:
        return {"has_media": False, "media_type": None, "media_types": [], "media_source": None}
    if from_raw and from_includes:
        source = "raw_attachments+includes_media"
    elif from_includes:
        source = "includes_media"
    else:
        source = "raw_attachments"
    media_type = types[0] if len(types) == 1 else ("+".join(types) if types else "unknown")
    return {"has_media": True, "media_type": media_type, "media_types": types, "media_source": source}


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
                  users_by_id: dict, origin: str = "original", now: datetime | None = None,
                  media_lookup: dict | None = None) -> dict | None:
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
    media = _row_media_evidence(row, includes, media_lookup)
    out["has_media"] = bool(media["has_media"])
    out["media_type"] = media["media_type"]
    if media["media_types"]:
        out["media_types"] = media["media_types"]
    if media["media_source"]:
        out["media_source"] = media["media_source"]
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
    base_media = _media_index(global_inc)
    out: list[dict] = []
    for item, stack in entries:
        if not isinstance(item, dict):
            continue
        media_lookup: dict = dict(base_media)
        if stack:
            users_by_id: dict = dict(base_users_by_id)
            for inc in stack:
                _apply_include_users(users_by_id, inc, key)
                for mk, mv in _media_index(inc).items():
                    if mk not in media_lookup or (media_lookup[mk] is None and mv is not None):
                        media_lookup[mk] = mv
        else:
            users_by_id = base_users_by_id
        norm = normalize_row(item, key=key, includes=global_inc, fetched_at=fetched_at,
                             users_by_id=users_by_id, now=now, media_lookup=media_lookup)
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
    existing_root = existing.get("_thread_root")
    entry_root = entry.get("_thread_root")
    if new_t >= old_t:
        merged = dict(entry)
        merged["keys"] = sorted(set(existing.get("keys") or []) | set(entry.get("keys") or []))
        if sticky_manual:
            merged["is_manual_reply"] = True
        if sticky_outgoing:
            merged["is_outgoing"] = True
        if existing_root and not merged.get("_thread_root"):
            merged["_thread_root"] = existing_root
        rows_by_id[rid] = merged
        return merged
    existing["keys"] = sorted(set(existing.get("keys") or []) | set(entry.get("keys") or []))
    if sticky_manual:
        existing["is_manual_reply"] = True
    if sticky_outgoing:
        existing["is_outgoing"] = True
    if entry_root and not existing.get("_thread_root"):
        existing["_thread_root"] = entry_root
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
    combined_parent_includes = adapted_includes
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
        page_includes = combined_parent_includes if (use_parent_inc and adapted_parent_inc) else adapted_includes
        for entry in normalize_page(
            value,
            key=page_key,
            includes=page_includes,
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
            combined_parent_includes = _merge_include_media(adapted_includes, adapted_parent_inc)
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
            added = []
            if isinstance(replies, dict) and "data" in replies:
                if isinstance(replies.get("data"), (list, dict)):
                    added = add_page(replies, page_key, str(pid))
            elif isinstance(replies, list):
                added = add_page(replies, page_key, str(pid))
            elif "data" in adapted_thread and isinstance(adapted_thread.get("data"), (list, dict)):
                added = add_page(adapted_thread, page_key, str(pid))
            for entry in added:
                if not entry.get("_thread_root"):
                    entry["_thread_root"] = str(pid)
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


def _fetch_spec_map(*containers) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for container in containers:
        if not isinstance(container, dict):
            continue
        fetch = container.get("fetch")
        if not isinstance(fetch, dict):
            continue
        fetches = fetch.get("fetches")
        if not isinstance(fetches, list):
            continue
        for item in fetches:
            if not isinstance(item, dict):
                continue
            key = item.get("key")
            if isinstance(key, str) and key.strip() and key.strip() not in out:
                out[key.strip()] = item
    return out


def _is_list_spec(key: str, spec: dict | None) -> bool:
    if key == IDEA_LIST_KEY:
        return True
    if isinstance(spec, dict):
        list_id = spec.get("list_id")
        if list_id is not None and str(list_id).strip() == BREAKOUT_LIST_ID:
            return True
        source = str(spec.get("source") or "").strip().casefold()
        if source == "breakout list":
            return True
        if spec.get("_spec") == "breakout":
            return True
    return False


def _is_verified_visual_spec(spec: dict | None) -> bool:
    if not isinstance(spec, dict):
        return False
    query = spec.get("query")
    if not isinstance(query, str):
        return False
    return bool(re.search(r"(?:^|\s)has:images(?:$|\s)", query, re.I))


def _freeze_evidence(entry: dict) -> dict:
    preserved = {}
    for field in ("has_media", "media_type", "media_types", "media_source",
                  "_spec", "_source", "_list_id"):
        val = entry.get(field)
        if val not in (None, False, "", []):
            preserved[field] = val
    return preserved


def _restore_evidence(entry: dict, preserved: dict, *, is_list: bool, verified_visual: bool) -> None:
    for field in ("has_media", "media_type", "media_types", "media_source"):
        old = preserved.get(field)
        if old in (None, False, "", []):
            continue
        cur = entry.get(field)
        if field == "has_media":
            if cur is not True:
                entry[field] = old
        elif field == "media_type":
            if cur in (None, "unknown") and old not in (None, "unknown"):
                entry[field] = old
            elif cur is None:
                entry[field] = old
        elif field == "media_types":
            if not cur:
                entry[field] = old
        elif field == "media_source":
            if cur is None and old is not None:
                entry[field] = old
            elif cur in (None, "verified_visual_search") and old not in (None, "verified_visual_search"):
                entry[field] = old
    for field in ("_spec", "_source", "_list_id"):
        old = preserved.get(field)
        if old is None or entry.get(field) is not None:
            continue
        entry[field] = old
    if is_list:
        entry["_spec"] = "breakout"
        if entry.get("_source") is None:
            entry["_source"] = "breakout list"
        entry["_list_id"] = BREAKOUT_LIST_ID
    if verified_visual and not entry.get("has_media"):
        entry["has_media"] = True
        entry["media_type"] = "unknown"
        entry["media_source"] = "verified_visual_search"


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
        fetch_specs = _fetch_spec_map(staged, doc)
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
            spec = fetch_specs.get(key)
            is_list = _is_list_spec(key, spec)
            verified_visual = _is_verified_visual_spec(spec) and not is_list
            for entry in normalize_page(value, key=key, includes=includes, fetched_at=meta["fetched_at"],
                                        now=now, includes_adapted=True):
                old = rows_by_id.get(str(entry.get("id"))) if entry.get("id") is not None else None
                preserved = _freeze_evidence(old) if isinstance(old, dict) else {}
                _restore_evidence(entry, preserved, is_list=is_list, verified_visual=verified_visual)
                stored = reconcile_snapshot(rows_by_id, entry)
                if isinstance(stored, dict):
                    _restore_evidence(stored, preserved, is_list=is_list, verified_visual=verified_visual)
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
    if key.startswith("idea_format_") or key.startswith("idea_visual_"):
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
    selected: list[tuple[str, str, float | None, bool]] = []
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
        verified_visual = bool(str(key).strip().startswith("idea_visual_")
                               and _is_verified_visual_spec({"query": q}))
        if since and not re.search(r"since_time:|since:", q, re.I):
            when = parse_utc(since)
            if when is not None:
                q = f"{q} since_time:{max(0, int(when.timestamp()))}"
        if len(q) > 512:
            continue
        window_h = _fallback_window_hours(key, since, now, hours)
        selected.append((key, q, window_h, verified_visual))
        if len(selected) >= FALLBACK_MAX_CALLS:
            break
    if not selected:
        return rows, attempts
    target = Path(handoff) if handoff is not None else LAST_XREAD
    for key, query, window_h, verified_visual in selected:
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
            if verified_visual and not row.get("has_media"):
                row["has_media"] = True
                row["media_type"] = "unknown"
                row["media_source"] = "verified_visual_search"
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
LANE_PRIORITY = {"wave": 0, "pain": 1, "format": 2, "qt": 3, "visual": 4}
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


QUESTION_PRODUCT_RULES = [
    (re.compile(r"\bgrok[\s_-]*(?:bot|bots|agent|agents)\b", re.I), "grok_bot"),
    (re.compile(r"\bgrokbot\b", re.I), "grok_bot"),
    (re.compile(r"\bclaude[\s_-]*code\b", re.I), "claude_code"),
    (re.compile(r"\bclaudecode\b", re.I), "claude_code"),
    (re.compile(r"\bx[\s_-]*growth\b", re.I), "x_growth"),
    (re.compile(r"\bxgrowth\b", re.I), "x_growth"),
    (re.compile(r"\bcontent[\s_-]*os\b", re.I), "content_os"),
    (re.compile(r"\bagent(?:ic)?[\s_-]*workflows?\b", re.I), "agent_workflow"),
    (re.compile(r"\bskill[\s_-]*audits?\b", re.I), "skill_audit"),
    (re.compile(r"\bchat[\s_-]*gpt\b", re.I), "chatgpt"),
    (re.compile(r"\bchatgpt\b", re.I), "chatgpt"),
    (re.compile(r"\bopen[\s_-]*ai\b", re.I), "openai"),
    (re.compile(r"\bapi[\s_-]*key\b", re.I), "api_key"),
    (re.compile(r"\bapikey\b", re.I), "api_key"),
    (re.compile(r"\bset\s*[\s_-]\s*up\b|\bsetup\b|\bconfigure\b|\bconfig\b|\binstall\b|\bintegrate\b|\bconnect\b", re.I), " setup "),
    (re.compile(r"\b(?:using|use|run|running)\b", re.I), " use "),
]

QUESTION_SPELLING = {
    "claud": "claude", "cluade": "claude", "gork": "grok", "grokt": "grok",
    "threds": "threads", "promt": "prompt", "promts": "prompt", "prompting": "prompt",
    "prompts": "prompt", "setup": "setup", "setups": "setup", "config": "setup",
    "configuration": "setup", "configs": "setup", "installing": "setup",
    "dont": "do not", "cant": "can not", "wont": "will not", "isnt": "is not",
    "doesnt": "does not", "didnt": "did not", "whats": "what is", "what's": "what is",
    "colour": "color", "analyse": "analyze", "organise": "organize",
}

QUESTION_STOPWORDS = set(STOPWORDS) | set(
    "how why what whats which when where who whom whose can could should would will shall do does did done "
    "is are was were am be been being i im me my we our you your u ur the a an to for of in on at by with "
    "from as and or but if then so this that these those it its get getting got make making need needs want wants "
    "please pls help anyone someone somebody any advice advise recommend recommendation suggest suggestion best top "
    "good better vs versus compare comparison difference between possible way ways thing things more most much many "
    "some every all also just really actually fine ok okay yet still now here there about into out up down over "
    "under again once off only own same too very fix fixing broken break breaks fail failing failed error errors "
    "issue issues problem problems bug bugs stuck crash crashing free price pricing cost costs costing cheap paid "
    "subscription subscribe plan plans worth afford working work works not no none cannot couldn't doesn't "
    "don't didn't isn't aren't wasn't weren't won't can't couldn't shouldn't wouldn't comment comments".split()
)

RHETORICAL_QUESTION_RE = re.compile(
    r"\b(?:who else|am i (?:the only|alone)|is it just me|can we (?:talk|all)|is anyone else|why is (?:everyone|nobody)|"
    r"what(?:'s| is)? even|what even is|who cares|does it get any|how is this (?:real|possible|even)|"
    r"is this a joke|really\?|right\?|isn't it|aren't they|don't you|doesn't it|wouldn't you|shouldn't we|"
    r"what could go wrong|who asked|who wants to tell)\b", re.I)

PROMO_QUESTION_RE = re.compile(
    r"\b(?:giveaway|promo code|coupon|discount code|buy (?:now|my)|order now|subscribe to my|join my|dm me|"
    r"message me|link in bio|check out my|check my (?:post|page|product|shop|profile)|follow me|"
    r"like and subscribe|repost to|affiliate link|sponsored|telegram|whatsapp|onlyfans|crypto|nft|"
    r"link below|click here|sign up now|register now|limited offer|act now)\b", re.I)

QUESTION_TOPIC_RE = re.compile(
    r"\bgrok[\s_-]*(?:bot|bots|agent|agents)\b|\bgrokbot\b|\bgrok\b|"
    r"\bclaude[\s_-]*code\b|\bclaudecode\b|\bclaude\b|"
    r"\bcodex\b|\bcursor\b|\bwindsurf\b|\bcopilot\b|"
    r"\bchat[\s_-]*gpt\b|\bchatgpt\b|\bopen[\s_-]*ai\b|\bmcp\b|\bapi[\s_-]*keys?\b|"
    r"\bcoding[\s_-]*agents?\b|\bagent(?:ic)?[\s_-]*workflows?\b|\bai[\s_-]*agents?\b|"
    r"\b(?:system|prompt)[\s_-]*(?:prompt|workflow|template|engineering)s?\b|"
    r"\bx[\s_-]*growth\b|\bxgrowth\b|\b(?:x|twitter)[\s_-]*(?:algorithm|growth)\b|"
    r"\bgrow(?:ing)?\s+(?:on|your)\s+(?:x|twitter)\b|"
    r"\bcontent[\s_-]*os\b|\bskill[\s_-]*audits?\b|\bsub[\s_-]*agents?\b", re.I)

QUESTION_BANTER_RE = re.compile(
    r"\b(?:lol|lmao|lmfao|haha+|hehe+|rofl|jk|kidding|joking|joke|jokes|meme|memes|"
    r"trolling?|shitpost(?:ing)?|bruh|wtf|smh|meh|huh|eh|hmm+|what is this|what's this|"
    r"whats this|knock knock|walks? into a bar)\b", re.I)

QUESTION_ROOT_LIMIT = 80


def _has_question_topic(text: str, handle: str, roster: set[str]) -> bool:
    if handle and handle in roster:
        return True
    return bool(QUESTION_TOPIC_RE.search(str(text or "")))


def _is_banter_question(text: str) -> bool:
    return bool(QUESTION_BANTER_RE.search(text or ""))


def _row_author_key(row: dict) -> str:
    author = str(row.get("_author_id") or "").strip()
    if author:
        return author
    handle = canon_handle(row.get("handle"))
    if handle:
        return handle
    return str(row.get("id") or "")


def _question_intent(low: str) -> str:
    if re.search(r"\b(?:broken|not working|doesn.t work|does not work|error|errors|failing|failed|fail|issue|issues|"
                 r"problem|problems|bug|bugs|stuck|crash|crashing|too slow|rate limit|quota|banned|suspended)\b", low):
        return "troubleshoot"
    if re.search(r"\b(?:vs\.?|versus|compare|compared|comparison|difference|better than)\b", low):
        return "comparison"
    if re.search(r"\b(?:price|pricing|cost|costs|costing|free|paid|subscription|subscribe|plan|plans|cheap|cheaper|worth|afford)\b", low) or re.search(r"\bhow much\b", low):
        return "pricing"
    if re.search(r"\b(?:best|recommend|recommendation|suggest|suggestion|top|should i)\b", low):
        return "recommend"
    if re.search(r"\bwhy\b", low):
        return "why"
    if re.search(r"\bwhich\b", low):
        return "which"
    if re.search(r"\bwhere\b", low):
        return "where"
    if re.search(r"\bwhen\b", low):
        return "when"
    if re.search(r"\bwho\b", low):
        return "who"
    if re.search(r"\bwhat\b", low):
        return "what"
    if re.search(r"\bhow\b", low) or re.search(r"\b(?:setup|configure|config|install|integrate|connect)\b", low):
        return "howto"
    if re.match(r"^(?:is|are|can|does|do|will|should|has|have|was|were)\b", low):
        return "yesno"
    if re.search(r"\b(?:anyone|any advice|anyone know|someone)\b", low):
        return "ask"
    return "question"


def _stem_question_token(tok: str) -> str:
    if "_" in tok:
        return tok
    if tok in ("using", "used", "uses", "use", "run", "running", "ran"):
        return "use"
    if len(tok) > 4 and tok.endswith("ies"):
        return tok[:-3] + "y"
    if len(tok) > 4 and tok.endswith("es") and not tok.endswith(("ses", "xes", "zes")):
        tok = tok[:-2]
    elif len(tok) > 3 and tok.endswith("s") and not tok.endswith("ss"):
        tok = tok[:-1]
    if len(tok) > 5 and tok.endswith("ing"):
        tok = tok[:-3]
    elif len(tok) > 4 and tok.endswith("ed"):
        tok = tok[:-2]
    return tok


def _question_profile(text: str) -> tuple[str, str, list[str], str]:
    raw = str(text or "")
    clean = URL_RE.sub(" ", raw)
    clean = MENTION_RE.sub(" ", clean)
    low = clean.casefold()
    for bad, good in (("what's", "what is"), ("don't", "do not"), ("doesn't", "does not"),
                      ("didn't", "did not"), ("isn't", "is not"), ("can't", "can not"),
                      ("won't", "will not"), ("i'm", "i am"), ("i've", "i have"),
                      ("dont", "do not"), ("cant", "can not"), ("wont", "will not"),
                      ("isnt", "is not"), ("doesnt", "does not"), ("didnt", "did not"),
                      ("whats", "what is"), ("im", "i am")):
        low = re.sub(r"(?<![a-z0-9])" + re.escape(bad) + r"(?![a-z0-9])", good, low)
    for bad, good in sorted(QUESTION_SPELLING.items(), key=lambda kv: -len(kv[0])):
        low = re.sub(r"(?<![a-z0-9])" + re.escape(bad) + r"(?![a-z0-9])", good, low)
    rewritten = low
    rewritten = re.sub(r"'s\b", " ", rewritten)
    for pattern, repl in QUESTION_PRODUCT_RULES:
        rewritten = pattern.sub(" " + repl + " ", rewritten)
    intent = _question_intent(rewritten)
    pricing_filler: set[str] = set()
    if intent == "pricing":
        pricing_filler = {"month", "monthly", "year", "yearly", "annual", "annually", "per",
                          "billing", "bill", "fee", "fees", "charge", "charges", "rate", "rates"}
    tokens: list[str] = []
    for raw_tok in re.findall(r"[a-z0-9_]+", rewritten):
        tok = QUESTION_SPELLING.get(raw_tok, raw_tok)
        if tok in QUESTION_STOPWORDS or tok in pricing_filler:
            continue
        if "_" not in tok:
            tok = _stem_question_token(tok)
        if not tok or tok in QUESTION_STOPWORDS or tok in pricing_filler:
            continue
        tokens.append(tok)
    tokens = sorted(set(tokens))
    key = intent + "|" + " ".join(tokens)
    return intent, key, tokens, low


def _is_rhetorical_question(text: str, low: str) -> bool:
    if RHETORICAL_QUESTION_RE.search(text or "") or RHETORICAL_QUESTION_RE.search(low or ""):
        return True
    stripped = re.sub(r"\s+", " ", (text or "").strip().casefold())
    if re.search(r"\b(?:thoughts|agree|am i right|crazy|insane|wild)\s*\?\s*$", stripped):
        return True
    return False


def _is_promo_question(text: str) -> bool:
    return bool(PROMO_QUESTION_RE.search(text or ""))


def _looks_like_question(text: str, intent: str) -> bool:
    if not text or not text.strip():
        return False
    low = text.casefold()
    if "?" in text:
        return True
    if re.match(r"^(?:how|why|what|which|where|when|who|can|could|should|does|do|is|are|will|would|anyone|any advice|help)\b", low):
        return True
    if re.search(r"\b(?:how (?:to|do|can|should|would)|does anyone|anyone know|is there|can i|"
                 r"any advice|help with|need help)\b", low):
        return True
    return False


def _question_root(row: dict, rows_by_id: dict) -> str:
    cur = row
    seen: set[str] = set()
    last_parent = None
    thread_root = row.get("_thread_root") if row.get("_thread_root") is not None else None
    while isinstance(cur, dict):
        rid = cur.get("id")
        pid = cur.get("parent_id")
        if not pid:
            return str(rid) if rid is not None else (str(thread_root) if thread_root else (str(last_parent) if last_parent else ""))
        last_parent = str(pid)
        if rid is not None:
            seen.add(str(rid))
        parent = rows_by_id.get(str(pid))
        if parent is None:
            if thread_root:
                return str(thread_root)
            conv = cur.get("conversation_id") or row.get("conversation_id")
            if conv is not None and str(conv) in rows_by_id:
                return str(conv)
            if conv is not None and str(conv) not in seen:
                return str(conv)
            return last_parent
        if parent is cur:
            break
        if str(parent.get("id")) in seen:
            break
        cur = parent
        if thread_root is None and cur.get("_thread_root"):
            thread_root = cur.get("_thread_root")
    return str(thread_root) if thread_root else (last_parent or (str(row.get("id")) if row.get("id") is not None else ""))


def _select_question_roots(rows: list[dict], context: dict, now: datetime, hours: float = 48) -> tuple[set[str], dict]:
    rows_by_id: dict[str, dict] = {}
    for row in rows:
        if isinstance(row, dict) and row.get("id") is not None:
            rid = str(row.get("id"))
            existing = rows_by_id.get(rid)
            if existing is None or _snapshot_time(row) >= _snapshot_time(existing):
                rows_by_id[rid] = row
    local_counts: dict[str, int] = {}
    for row in rows_by_id.values():
        if not row.get("parent_id") or _age_hours(row, now) > hours:
            continue
        if row.get("is_manual_reply") or row.get("is_outgoing"):
            continue
        if canon_handle(row.get("handle")) == ALI_HANDLE:
            continue
        if not str(row.get("text") or "").strip():
            continue
        if is_duplicate(row, context)[0]:
            continue
        root = _question_root(row, rows_by_id)
        if root and root != str(row.get("id")):
            local_counts[root] = local_counts.get(root, 0) + 1
    roster = _roster(context)
    candidates = []
    for rid, row in rows_by_id.items():
        if row.get("parent_id"):
            continue
        handle = canon_handle(row.get("handle"))
        text = str(row.get("text") or "")
        if not _english_known(text, row.get("lang")):
            continue
        if _hard_exclusion_reason(row, context):
            continue
        if not _has_question_topic(text, handle, roster) and not _is_niche(
                set(_ntokens(text)) - {"setup", "workflow", "prompt", "use"}, context, roster, handle):
            continue
        local = local_counts.get(rid, 0)
        if local <= 0:
            continue
        likes = whole_nonneg(row.get("likes")) or 0
        bookmarks = whole_nonneg(row.get("bookmarks")) or 0
        views = whole_nonneg(row.get("views")) or 0
        engagement = local + likes + bookmarks + views
        candidates.append(((-engagement, -local, rid), rid))
    candidates.sort(key=lambda item: item[0])
    selected = {rid for _key, rid in candidates[:QUESTION_ROOT_LIMIT]}
    return selected, rows_by_id


def _question_clusters(rows: list[dict], context: dict, now: datetime, hours: int) -> list[dict]:
    limit_hours = float(hours) if isinstance(hours, (int, float)) and hours > 0 else 48.0
    selected_roots, rows_by_id = _select_question_roots(rows, context, now, limit_hours)
    if not selected_roots:
        return []
    expertise = set(context.get("expertise_tokens") or [])
    roster = _roster(context)
    groups: dict[str, dict] = {}

    def _strip_surface(value: str) -> str:
        cleaned = URL_RE.sub(" ", str(value or ""))
        cleaned = MENTION_RE.sub(" ", cleaned)
        cleaned = re.sub(r"\b(?:[a-z0-9-]+\.)+(?:com|co|io|org|net|ai)\b(?:/\S*)?", " ", cleaned, flags=re.I)
        return cleaned

    def _topic_tokens_from_text(value: str) -> list[str]:
        low = _strip_surface(value).casefold()
        for bad, good in sorted(QUESTION_SPELLING.items(), key=lambda kv: -len(kv[0])):
            low = re.sub(r"(?<![a-z0-9])" + re.escape(bad) + r"(?![a-z0-9])", good, low)
        products: list[str] = []
        for pattern, repl in QUESTION_PRODUCT_RULES:
            name = repl.strip()
            if name in ("setup", "use"):
                continue
            if pattern.search(low) and name not in products:
                products.append(name)
        if products:
            return sorted(products)
        topics: list[str] = []
        for match in QUESTION_TOPIC_RE.finditer(low):
            for raw_tok in re.findall(r"[a-z0-9_]+", match.group(0)):
                tok = QUESTION_SPELLING.get(raw_tok, raw_tok)
                if tok in QUESTION_STOPWORDS:
                    continue
                if "_" not in tok:
                    tok = _stem_question_token(tok)
                if tok and tok not in QUESTION_STOPWORDS and tok not in topics:
                    topics.append(tok)
        return sorted(topics)

    def _context_category(text: str, intent: str) -> str | None:
        low = text.casefold()
        if intent == "pricing" or re.search(
                r"\b(?:cost|costs|price|pricing|paid|free|plan|plans|subscription|subscribe|"
                r"worth|afford|cheap|cheaper|trial|billing|bill|quota|credits?)\b", low) or re.search(r"\bhow much\b", low):
            return "pricing"
        if re.search(
                r"\b(?:setup|set up|configure|config|install|integrate|connect|schedule|"
                r"routine|routines|automation|automate|deploy|template|workflow)\b", low):
            return "setup"
        if intent == "troubleshoot" or re.search(
                r"\b(?:broken|not working|does not work|error|errors|fail|failing|failed|"
                r"issue|issues|problem|problems|bug|bugs|stuck|crash|crashing|fix|debug|"
                r"troubleshoot|rate limit|banned|suspended)\b", low):
            return "debugging"
        if re.search(
                r"\b(?:use|using|run|running|schedule|routine|routines|start|operate|"
                r"works|working)\b", low):
            return "use"
        if re.search(
                r"\b(?:followers?|audience|growth|grow|growing|reach|impressions|views|"
                r"engagement|post|posts|posting|thread|threads|content|hook|hooks|viral|algorithm)\b", low):
            return "growth"
        return None

    def _root_is_niche(root: str) -> bool:
        root_row = rows_by_id.get(str(root))
        if not isinstance(root_row, dict):
            return False
        root_handle = canon_handle(root_row.get("handle"))
        root_clean = _strip_surface(str(root_row.get("text") or ""))
        if root_handle in roster or bool(QUESTION_TOPIC_RE.search(root_clean)):
            return True
        return _is_niche(set(_ntokens(root_clean)), context, roster, root_handle)

    def _context_parent_tokens(row: dict, root: str) -> list[str]:
        seen_parents: set[str] = set()
        cur = row.get("parent_id")
        while cur is not None and str(cur) not in seen_parents:
            seen_parents.add(str(cur))
            parent = rows_by_id.get(str(cur))
            if not isinstance(parent, dict):
                break
            parent_text = _strip_surface(str(parent.get("text") or ""))
            if parent_text.strip():
                toks = _topic_tokens_from_text(parent_text)
                if toks:
                    return toks
            cur = parent.get("parent_id")
        return _topic_tokens_from_text(rows_by_id[root].get("text") or [])

    for row in rows_by_id.values():
        pid = row.get("parent_id")
        if not pid:
            continue
        if row.get("is_manual_reply") or row.get("is_outgoing"):
            continue
        handle = canon_handle(row.get("handle"))
        if handle == ALI_HANDLE:
            continue
        dup, _reason = is_duplicate(row, context)
        if dup:
            continue
        age = _age_hours(row, now)
        if age > limit_hours:
            continue
        root = _question_root(row, rows_by_id)
        if not root or root not in selected_roots:
            continue
        raw_text = str(row.get("text") or "").strip()
        if not raw_text:
            continue
        text = _strip_surface(raw_text).strip()
        if not text:
            continue
        intent, key, tokens, low = _question_profile(text)
        if not _looks_like_question(text, intent):
            continue
        if _is_rhetorical_question(text, low) or _is_promo_question(text):
            continue
        if _is_banter_question(text):
            continue
        if QUESTION_TOPIC_RE.search(text):
            if not tokens:
                continue
        else:
            if not _context_category(text, intent):
                continue
            if not _root_is_niche(root):
                continue
            parent_tokens = _context_parent_tokens(row, root)
            if parent_tokens:
                tokens = sorted(set(tokens) | set(parent_tokens))
            elif not tokens:
                tokens = ["thread_" + root]
            key = intent + "|" + " ".join(tokens)
        author_key = _row_author_key(row)
        url = row.get("url") if isinstance(row.get("url"), str) and row.get("url") else canon_url(handle or "i", str(row.get("id")))
        entry = {"row": row, "root": root, "author": author_key, "url": url, "intent": intent,
                 "key": key, "tokens": tokens, "age": age, "text": text}
        groups.setdefault(key, {"intent": intent, "key": key, "records": []})["records"].append(entry)
    clusters: list[dict] = []
    for key, group in groups.items():
        records = group["records"]
        if not records:
            continue
        users = sorted({str(r["author"]) for r in records if r["author"]})
        roots = sorted({str(r["root"]) for r in records if r["root"]})
        reps = sorted(records, key=lambda r: (str(r["row"].get("created_at") or ""), str(r["row"].get("id") or "")))
        rep = reps[0]
        rep_text = _snippet(re.sub(r"\s+", " ", rep["text"]).strip(), 240)
        urls = sorted({r["url"] for r in records if isinstance(r["url"], str) and r["url"]})
        ids = sorted({str(r["row"].get("id")) for r in records if r["row"].get("id") is not None})
        token_union = set()
        for rec in records:
            token_union.update(rec["tokens"])
        digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
        signals = ["question:cluster", "question:intent_" + group["intent"],
                   "question:users_" + str(len(users)), "question:threads_" + str(len(roots))]
        cluster = {
            "id": "question-" + digest,
            "cluster_key": key,
            "normalized_key": key,
            "intent": group["intent"],
            "distinct_users": len(users),
            "users": len(users),
            "author_ids": users,
            "distinct_threads": len(roots),
            "threads": len(roots),
            "root_count": len(roots),
            "root_ids": roots,
            "question_count": len(records),
            "representative_text": _sanitize_dashes(rep_text),
            "representative_reply_url": rep["url"],
            "representative_source_url": rep["url"],
            "source_reply_urls": urls,
            "source_reply_ids": ids,
            "source_ids": ids,
            "signals": _sanitize_dashes(signals),
            "expertise": sorted(token_union & expertise),
            "focus": _focus_hits(token_union, context),
            "source_age_h": min((r["age"] for r in records), default=0.0),
        }
        clusters.append(cluster)
    clusters.sort(key=lambda c: (-c["distinct_users"], -c["distinct_threads"], c["cluster_key"]))
    return clusters


def _engine_visual(rows: list[dict], context: dict, now: datetime) -> list[dict]:
    roster = _roster(context)
    expertise = set(context.get("expertise_tokens") or [])
    out: list[dict] = []
    for row in _originals(rows, now):
        dup, _reason = is_duplicate(row, context)
        if dup:
            continue
        age = _age_hours(row, now)
        if age > 168.0:
            continue
        if row.get("has_media") is not True:
            continue
        handle = canon_handle(row.get("handle"))
        text = str(row.get("text") or "")
        tokens = set(_ntokens(text))
        if not _is_niche(tokens, context, roster, handle):
            continue
        followers = whole_nonneg(row.get("followers"))
        views = whole_nonneg(row.get("views"))
        bookmarks = whole_nonneg(row.get("bookmarks"))
        if followers is None or followers <= 0 or views is None or bookmarks is None:
            continue
        bookmark_rate = bookmarks / float(followers)
        view_rate = views / float(followers)
        media_type = row.get("media_type") if isinstance(row.get("media_type"), str) and row.get("media_type") else "unknown"
        score = 4.0 + bookmark_rate + view_rate
        url = row.get("url") if isinstance(row.get("url"), str) and row.get("url") else canon_url(handle, str(row.get("id")))
        out.append({"id": "visual-" + str(row.get("id")), "lane": "visual", "score": float(score),
                    "source_ids": [str(row.get("id"))], "original_source_url": url,
                    "source_age_h": age, "topic": media_type,
                    "excerpt": _snippet(text), "signals": _sanitize_dashes(["visual:" + media_type, "visual:niche_media"]),
                    "expertise": sorted(tokens & expertise), "focus": _focus_hits(tokens, context),
                    "wave_caught": False, "media_type": media_type, "has_media": True,
                    "followers": followers, "views": views, "likes": whole_nonneg(row.get("likes")),
                    "replies": whole_nonneg(row.get("replies")), "bookmarks": bookmarks,
                    "bookmark_rate": bookmark_rate, "view_rate": view_rate,
                    "canonical_url": url, "handle": handle})
    out.sort(key=lambda c: (-c["score"], -c["bookmark_rate"], -c["view_rate"], str(c["id"])))
    return out


def _active_conversations(rows: list[dict], context: dict, now: datetime) -> list[dict]:
    roster = _roster(context)
    out: list[dict] = []
    for row in _originals(rows, now):
        dup, _reason = is_duplicate(row, context)
        if dup:
            continue
        handle = canon_handle(row.get("handle"))
        text = str(row.get("text") or "")
        tokens = set(_ntokens(text))
        if not _is_niche(tokens, context, roster, handle):
            continue
        age = _age_hours(row, now)
        replies = whole_nonneg(row.get("replies"))
        likes = whole_nonneg(row.get("likes"))
        bookmarks = whole_nonneg(row.get("bookmarks"))
        views = whole_nonneg(row.get("views"))
        followers = whole_nonneg(row.get("followers"))
        reasons = []
        if replies is not None and replies >= 50 and age <= 48.0:
            reasons.append("replies>=50_age<=48h")
        if likes is not None and likes >= 500 and age <= 168.0:
            reasons.append("likes>=500_age<=168h")
        if bookmarks is not None and bookmarks >= 200 and age <= 168.0:
            reasons.append("bookmarks>=200_age<=168h")
        if not reasons:
            continue
        url = row.get("url") if isinstance(row.get("url"), str) and row.get("url") else canon_url(handle, str(row.get("id")))
        media_type = row.get("media_type") if isinstance(row.get("media_type"), str) and row.get("media_type") else "unknown"
        out.append({"source_id": str(row.get("id")), "id": "active-" + str(row.get("id")),
                    "url": url, "canonical_url": url, "author": handle, "handle": handle,
                    "visual_type": media_type, "media_type": media_type,
                    "has_media": bool(row.get("has_media")),
                    "reason": ";".join(reasons), "reasons": reasons,
                    "age_h": age, "replies": replies, "likes": likes, "bookmarks": bookmarks,
                    "views": views, "followers": followers, "text": _snippet(text)})
    out.sort(key=lambda c: (-max(c["replies"] or 0, c["likes"] or 0, c["bookmarks"] or 0), c["age_h"], c["source_id"]))
    return out


def _engine_pain(rows: list[dict], context: dict, now: datetime, hours: int,
                 question_clusters: list[dict] | None = None) -> list[dict]:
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
        asker = _row_author_key(rec["row"])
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
        askers = sorted({_row_author_key(i["row"]) for i in items if _row_author_key(i["row"])})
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
    if question_clusters is None:
        question_clusters = _question_clusters(rows, context, now, hours)
    for cluster in question_clusters:
        users = int(cluster.get("distinct_users") or 0)
        threads = int(cluster.get("distinct_threads") or 0)
        if users < 2:
            continue
        score = 4 + min(3, users) + (1 if threads >= 2 else 0)
        signals = ["pain:question_cluster", "pain:recurring_need",
                   "pain:cluster_users_" + str(users), "pain:cluster_threads_" + str(threads)]
        out.append({"id": "pain-cluster-" + str(cluster.get("id", "")).replace("question-", ""),
                    "lane": "pain", "score": float(score),
                    "source_ids": list(cluster.get("source_ids") or []),
                    "original_source_url": cluster.get("representative_reply_url"),
                    "source_age_h": cluster.get("source_age_h"),
                    "topic": _sanitize_dashes(str(cluster.get("cluster_key") or "question")),
                    "excerpt": cluster.get("representative_text"),
                    "signals": _sanitize_dashes(signals),
                    "expertise": list(cluster.get("expertise") or []),
                    "focus": list(cluster.get("focus") or []),
                    "wave_caught": False, "askers": users,
                    "cluster_key": cluster.get("cluster_key"),
                    "distinct_users": users, "distinct_threads": threads,
                    "source_reply_urls": list(cluster.get("source_reply_urls") or []),
                    "representative_text": cluster.get("representative_text")})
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
        breakout = breakout or row.get("_spec") == "breakout" or "breakout" in str(row.get("_source") or "").casefold()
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
        if cand.get("lane") == "visual":
            _sanitize_candidate(cand)
            continue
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

def _score_details(rows: list[dict], context: dict, *, now: datetime, hours: int) -> dict:
    rows = reconcile_rows(rows)
    originals = _originals(rows, now)
    medians = _velocity_medians(rows, context, now, hours)
    clusters = _question_clusters(rows, context, now, hours)
    candidates = []
    candidates.extend(_engine_pain(rows, context, now, hours, question_clusters=clusters))
    candidates.extend(_engine_wave(rows, context, now, hours, medians))
    candidates.extend(_engine_format(originals, context, now))
    candidates.extend(_engine_qt(originals, context, now, medians))
    visual = _engine_visual(originals, context, now)
    candidates.extend(visual)
    candidates = _apply_boosts(candidates, context)
    visual_sorted = sorted(visual, key=lambda c: (-float(c["score"]), -float(c["bookmark_rate"]), -float(c["view_rate"]), str(c["id"])))
    merged = _merge_candidates(candidates)
    active = _active_conversations(originals, context, now)
    return {"candidates": merged, "visual_winners": visual_sorted,
            "active_conversations": active, "question_clusters": clusters}


def score_candidates(rows: list[dict], context: dict, *, now: datetime, hours: int) -> list[dict]:
    return _score_details(rows, context, now=now, hours=hours)["candidates"]


def score_pool(rows: list[dict], context: dict, *, now: datetime, hours: int) -> dict:
    return _score_details(rows, context, now=now, hours=hours)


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
                 STATE_DIR / "grok-requests",
                 RULES_DIR / "ideas" / "swipe-file.md",
                 STATE_DIR / "idea-swipe.lock"]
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
        if not isinstance(key, str) or key not in missing:
            continue
        spec_key = key.strip()
        if _is_list_spec(spec_key, item):
            continue
        if item.get("list_id") is not None or query is None or not isinstance(query, str):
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
        elif key.startswith("idea_visual_"):
            priority = 5
        elif key.startswith("idea_format_"):
            priority = 6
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
        ranked.append((priority, idx, {"key": spec_key, "query": q, "since": since}))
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


SWIPE_TOP_LIMIT = 10


def _import_update_swipe():
    try:
        import idea_learn_helper as learn
    except ImportError:
        from state import idea_learn_helper as learn
    fn = getattr(learn, "update_swipe", None)
    if not callable(fn):
        raise RuntimeError("update_swipe unavailable")
    return fn


def _swipe_tweet_id(item: dict) -> str | None:
    raw = item.get("source_id")
    if raw is None:
        raw = item.get("tweet_id")
    if raw is None:
        raw = item.get("source_ids")
        if isinstance(raw, list):
            raw = raw[0] if raw else None
    if raw is None:
        rid = item.get("id")
        if isinstance(rid, str):
            for prefix in ("visual-", "active-", "pain-"):
                if rid.startswith(prefix):
                    raw = rid[len(prefix):]
                    break
        else:
            raw = rid
    return canon_id(raw)


def _swipe_line(item: dict) -> tuple[str, str] | None:
    if not isinstance(item, dict):
        return None
    tid = _swipe_tweet_id(item)
    if tid is None:
        return None
    handle = canon_handle(item.get("handle") or item.get("author"))
    if not handle or not HANDLE_VALID_RE.fullmatch(handle):
        return None
    counters = {}
    for field in ("followers", "views", "likes", "replies", "bookmarks"):
        val = whole_nonneg(item.get(field))
        if val is None:
            return None
        counters[field] = val
    raw_url = item.get("canonical_url") or item.get("url") or item.get("original_source_url")
    if not isinstance(raw_url, str) or not raw_url.strip():
        return None
    canonical = canon_url(handle, tid)
    visual_type = item.get("media_type") if isinstance(item.get("media_type"), str) and item.get("media_type").strip() else None
    if visual_type is None:
        visual_type = item.get("visual_type") if isinstance(item.get("visual_type"), str) and item.get("visual_type").strip() else None
    visual_type = _sanitize_dashes(visual_type) if visual_type else "unknown"
    visual_type = re.sub(r"[^A-Za-z0-9_.+-]+", "-", visual_type).strip("-") or "unknown"
    line = (f"- @{handle} | followers {counters['followers']} | views {counters['views']} | "
            f"likes {counters['likes']} | replies {counters['replies']} | "
            f"bookmarks {counters['bookmarks']} | visual {visual_type} | {canonical}")
    line = line.replace("\r", " ").replace("\n", " ")
    return tid, line


def _swipe_entries(pool: dict) -> dict[str, str]:
    entries: dict[str, str] = {}
    if not isinstance(pool, dict):
        return entries
    active = pool.get("active_conversations") if isinstance(pool.get("active_conversations"), list) else []
    visual = pool.get("visual_winners") if isinstance(pool.get("visual_winners"), list) else []
    for item in list(active)[:SWIPE_TOP_LIMIT]:
        built = _swipe_line(item)
        if built is not None:
            entries[built[0]] = built[1]
    for item in list(visual)[:SWIPE_TOP_LIMIT]:
        built = _swipe_line(item)
        if built is not None:
            entries[built[0]] = built[1]
    return entries


def _record_niche_swipes(root: Path, pool: dict) -> int:
    entries = _swipe_entries(pool)
    if not entries:
        return 0
    updater = _import_update_swipe()
    added = updater(Path(root), "niche", entries)
    return int(added) if isinstance(added, int) and not isinstance(added, bool) else 0


def _should_record_production(inbox: Path, explicit: Path | None, out: Path) -> bool:
    if explicit is not None:
        return False
    try:
        return (_resolve_user_path(inbox) == _resolve_user_path(INBOX_DIR)
                and _resolve_user_path(out) == _resolve_user_path(DEFAULT_OUT))
    except Exception:
        return False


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
    visual_winners = scored.get("visual_winners", []) if isinstance(scored, dict) else []
    active_conversations = scored.get("active_conversations", []) if isinstance(scored, dict) else []
    question_clusters = scored.get("question_clusters", []) if isinstance(scored, dict) else []
    return {
        "version": 2,
        "generated_at": utc_iso(now),
        "coverage": coverage,
        "usage": usage,
        "candidates": candidates if isinstance(candidates, list) else [],
        "visual_winners": visual_winners if isinstance(visual_winners, list) else [],
        "active_conversations": active_conversations if isinstance(active_conversations, list) else [],
        "question_clusters": question_clusters if isinstance(question_clusters, list) else [],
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

    def make_runner(*, source="monid", rows=None, rc=0, stdout=None, stderr="", nonce_override=None, do_timeout=False, cost=None, budget=None, reason=None, write=True, includes=None):
        calls = []

        def runner(cmd, env=None, timeout=None):
            calls.append(list(cmd))
            env = env or {}
            if do_timeout:
                raise subprocess.TimeoutExpired(cmd, 120)
            if write and isinstance(rc, int) and rc == 0:
                doc = {"nonce": nonce_override if nonce_override is not None else env.get("COS_XREAD_NONCE"),
                       "source": source, "result": result_rows if rows is None else rows,
                       "includes": includes if includes is not None else {}}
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
        check({"visual_winners", "active_conversations", "question_clusters"} <= set(pool_local)
              and all(isinstance(pool_local[k], list) for k in ("visual_winners", "active_conversations", "question_clusters")), "mine persists new pool fields even empty")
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
        {"key": IDEA_LIST_KEY, "list_id": BREAKOUT_LIST_ID, "max_results": 50},
        {"key": "idea_roster_a", "query": "roster alpha"},
        {"key": "idea_roster_b", "query": "roster beta"},
        {"key": "idea_roster_c", "query": "roster gamma"},
        {"key": "idea_roster_d", "query": "roster delta"},
        {"key": "idea_grok_bot", "query": "Grok Bot updates"},
        {"key": "idea_x_growth", "query": "X growth small creators"},
        {"key": "idea_pop_1", "query": "popping threads"},
        {"key": "idea_code", "query": "coding agents"},
        {"key": IDEA_VISUAL_KEY, "query": '(builder OR "Grok Bot") has:images',
         "since": utc_iso(fixed_now - dt.timedelta(hours=168))},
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
        check(len(fb_queries) == FALLBACK_MAX_CALLS and all(q["key"] != IDEA_LIST_KEY for q in fb_queries), "fallback skips list specs and keeps cap")
        check(_fallback_window_hours(IDEA_VISUAL_KEY, None, fixed_now, 1) == FALLBACK_MAX_WINDOW_H
              and _fallback_window_hours("idea_format_01", None, fixed_now, 1) == FALLBACK_MAX_WINDOW_H, "visual fallback horizon matches format")
        visual_old = [{"id": "1503", "text": "old visual post", "created_at": "2026-12-10T00:00:00Z",
                       "author": {"username": "bob"}, "public_metrics": {"impression_count": 100, "reply_count": 2}}]
        vis_runner, _ = make_runner(rows=visual_old)
        vis_rows, vis_attempts = run_fallback([{"key": IDEA_VISUAL_KEY, "query": "visual query"}],
                                              reason="missing", runner=vis_runner, handoff=handoff, hours=24)
        check(len(vis_rows) == 1 and vis_attempts[0]["rows"] == 1, "visual fallback keeps 7 day horizon")
        visual_fresh = [{"id": "1504", "text": "fresh visual post", "created_at": "2026-12-15T11:00:00Z",
                         "author": {"username": "bob"}, "public_metrics": {"impression_count": 100, "reply_count": 2}}]
        vis_new_runner, _ = make_runner(rows=visual_fresh)
        vis_new_rows, _ = run_fallback([{"key": IDEA_VISUAL_KEY, "query": '(builder OR "Grok Bot") has:images'}],
                                       reason="missing", runner=vis_new_runner, handoff=handoff, hours=24)
        check(len(vis_new_rows) == 1 and vis_new_rows[0].get("has_media") is True
              and vis_new_rows[0].get("media_type") == "unknown"
              and vis_new_rows[0].get("media_source") == "verified_visual_search",
              "fallback verified visual search fills unknown media")
        visual_with_media = [{"id": "1505", "text": "fresh visual post", "created_at": "2026-12-15T11:00:00Z",
                              "author": {"username": "bob"}, "public_metrics": {"impression_count": 100, "reply_count": 2},
                              "attachments": {"media_keys": ["3_1"]}}]
        vis_media_runner, _ = make_runner(rows=visual_with_media,
                                          includes={"media": [{"media_key": "3_1", "type": "photo"}]})
        vis_media_rows, _ = run_fallback([{"key": IDEA_VISUAL_KEY, "query": "has:images builder"}],
                                         reason="missing", runner=vis_media_runner, handoff=handoff, hours=24)
        check(len(vis_media_rows) == 1 and vis_media_rows[0].get("has_media") is True
              and vis_media_rows[0].get("media_type") == "photo"
              and vis_media_rows[0].get("media_source") != "verified_visual_search",
              "fallback verified visual keeps actual attachment media type")
        vis_nonkey_runner, _ = make_runner(rows=visual_fresh)
        vis_nonkey_rows, _ = run_fallback([{"key": "idea_format_01", "query": "builder has:images"}],
                                           reason="missing", runner=vis_nonkey_runner, handoff=handoff, hours=24)
        check(len(vis_nonkey_rows) == 1 and vis_nonkey_rows[0].get("has_media") is False,
              "non visual key does not gain visual evidence")
        vis_noimages_runner, _ = make_runner(rows=visual_fresh)
        vis_noimages_rows, _ = run_fallback([{"key": IDEA_VISUAL_KEY, "query": "builder images"}],
                                            reason="missing", runner=vis_noimages_runner, handoff=handoff, hours=24)
        check(len(vis_noimages_rows) == 1 and vis_noimages_rows[0].get("has_media") is False,
              "visual key without has images query not marked")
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
            _selfcheck_upgrades(tmp)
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
        "threads": {"3011": [
            {"id": "3012", "text": "how do prompt workflow?", "created_at": ago(0.5), "author": {"username": "bob"}, "referenced_posts": [{"type": "replied_to", "id": "3011"}]},
            {"id": "3014", "text": "how do prompt workflow nested?", "created_at": ago(0.4), "author": {"username": "dave"}, "referenced_posts": [{"type": "replied_to", "id": "9999"}]},
        ]},
        "manual_replies": [{"id": "3013", "text": "manual reply", "created_at": ago(0.5), "author": {"username": "cara"}, "referenced_posts": [{"type": "replied_to", "id": "3011"}]}],
        "includes": {},
    }
    cold_rows, cold_covered = _cold_rows(cold_adapted, ["k1", "manual"], "cold", {}, ft, now)
    cold_by_id = {r["id"]: r for r in cold_rows}
    check("3011" in cold_by_id and BREAKOUT_LIST_ID in (cold_by_id["3011"].get("keys") or []), "cold breakout parent tagged")
    check(cold_by_id.get("3012", {}).get("parent_id") == "3011", "cold thread reply parent")
    check("3013" in cold_by_id and "manual" in cold_covered, "cold manual replies read")
    check(cold_by_id.get("3013", {}).get("is_manual_reply") is True and cold_by_id.get("3013", {}).get("is_outgoing") is True, "cold manual replies tagged outgoing")
    check(cold_by_id.get("3014", {}).get("parent_id") == "9999"
          and _question_root(cold_by_id["3014"], cold_by_id) == "3011",
          "cold nested reply keeps thread root when intermediate parent absent")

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
    check(pool == {"candidates": [], "visual_winners": [], "active_conversations": [],
                  "question_clusters": []}, "score pool empty")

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


def _selfcheck_upgrades(tmp: Path) -> None:
    now = datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)

    def ago(hours: float) -> str:
        return utc_iso(now - dt.timedelta(hours=hours))

    def check(cond, msg):
        if not cond:
            raise AssertionError(msg)

    def qrow(rid, handle, text, age_h, parent_id=None, author_id=None, replies=None, views=None,
             followers=None, likes=None, bookmarks=None, keys=None, has_media=None, media_type=None,
             media_source=None, url=None):
        row = {"id": str(rid), "handle": handle, "text": text, "created_at": ago(age_h),
               "url": url if url is not None else f"https://x.com/{handle}/status/{rid}",
               "keys": list(keys) if keys else ["k1"]}
        for field, val in (("replies", replies), ("views", views), ("followers", followers),
                          ("likes", likes), ("bookmarks", bookmarks), ("parent_id", parent_id),
                          ("_author_id", author_id), ("media_source", media_source)):
            if val is not None:
                row[field] = val
        if has_media is not None:
            row["has_media"] = has_media
        if media_type is not None:
            row["media_type"] = media_type
        return row

    # New idea bundle spec coverage, list breakout marking and provenance.
    d_spec = tmp / "idea_spec_inbox"
    d_spec.mkdir()
    list_row = {"id": "191", "author": {"username": "poteto"}, "text": "Grok Bot workflow prompt guide",
                "created_at": ago(1.0), "public_metrics": {"impression_count": 500, "like_count": 20}}
    spec_doc = {
        "id": "1919191919", "kind": "x_fetch", "fetched_at": ago(0.1), "ok": True,
        "fetch": {"fetches": [
            {"key": IDEA_LIST_KEY, "list_id": BREAKOUT_LIST_ID, "max_results": 50},
            {"key": IDEA_VISUAL_KEY, "query": '(builder OR "Grok Bot") has:images',
             "since": ago(168.0), "max_results": 50},
        ]},
        "keys": [IDEA_LIST_KEY, IDEA_VISUAL_KEY],
        "data": {"idea_list_01": [list_row]},
    }
    (d_spec / "1919191919.json").write_text(json.dumps(spec_doc), encoding="utf-8")
    spec_rows, spec_cov = read_bundles(d_spec, None, now)
    check(spec_cov["status"] == "partial" and spec_cov["missing_keys"] == [IDEA_VISUAL_KEY],
          "idea bundle coverage tracks both keys")
    check(len(spec_rows) == 1 and spec_rows[0]["keys"] == [IDEA_LIST_KEY], "list rows keep list key provenance")
    check(spec_rows[0].get("_spec") == "breakout" and spec_rows[0].get("_source") == "breakout list"
          and spec_rows[0].get("_list_id") == BREAKOUT_LIST_ID, "list rows marked Breakout")
    d_spec2 = tmp / "idea_spec_inbox2"
    d_spec2.mkdir()
    both_doc = dict(spec_doc, id="1919191920",
                    data={"idea_list_01": [list_row], "idea_visual_01": [dict(list_row)]})
    (d_spec2 / "1919191920.json").write_text(json.dumps(both_doc), encoding="utf-8")
    both_rows, both_cov = read_bundles(d_spec2, None, now)
    check(both_cov["status"] == "fresh" and both_cov["missing_keys"] == [], "fresh idea bundle covers both keys")
    check(len(both_rows) == 1 and set(both_rows[0]["keys"]) == {IDEA_LIST_KEY, IDEA_VISUAL_KEY},
          "same row carries both keys")
    check(both_rows[0].get("_spec") == "breakout" and both_rows[0].get("_source") == "breakout list",
          "breakout provenance survives merge")
    check(both_rows[0].get("has_media") is True and both_rows[0].get("media_type") == "unknown"
          and both_rows[0].get("media_source") == "verified_visual_search",
          "verified visual search is retained as unknown media type")

    # Media evidence from raw attachments and matching includes.media, never link text.
    inc_media = {"media": [{"media_key": "3_1", "type": "photo"}, {"media_key": "7_2", "type": "video"}]}
    raw_media = {"id": "201", "author": {"username": "poteto"}, "text": "see https://t.co/abc photo",
                 "created_at": ago(1.0), "public_metrics": {"like_count": 1},
                 "attachments": {"media_keys": ["3_1"]}}
    mrows = normalize_page([raw_media], key="k", includes=inc_media, fetched_at=ago(0.1), now=now)
    check(mrows[0]["has_media"] is True and mrows[0]["media_type"] == "photo"
          and "includes_media" in str(mrows[0].get("media_source")), "attachments resolve includes media type")
    raw_entity = {"id": "202", "author": {"username": "poteto"}, "text": "clip", "created_at": ago(1.0),
                  "extended_entities": {"media": [{"type": "animated_gif"}]}}
    erows = normalize_page([raw_entity], key="k", includes={}, fetched_at=ago(0.1), now=now)
    check(erows[0]["has_media"] is True and erows[0]["media_type"] == "animated_gif", "raw entities media type")
    raw_unknown = {"id": "203", "author": {"username": "poteto"}, "text": "attachment", "created_at": ago(1.0),
                   "attachments": {"media_keys": ["8_9"]}}
    urows = normalize_page([raw_unknown], key="k", includes={}, fetched_at=ago(0.1), now=now)
    check(urows[0]["has_media"] is True and urows[0]["media_type"] == "unknown"
          and urows[0]["media_source"] == "raw_attachments", "unmatched attachment is explicit unknown type")
    raw_link = {"id": "204", "author": {"username": "poteto"},
                "text": "https://x.com/p/status/204 photo image video", "created_at": ago(1.0),
                "entities": {"urls": [{"expanded_url": "https://x.com/p/status/204"}]}}
    lrows = normalize_page([raw_link], key="k", includes={}, fetched_at=ago(0.1), now=now)
    check(lrows[0]["has_media"] is False and lrows[0].get("media_type") is None, "link text never guessed as media")
    d_cold_media = tmp / "cold_media_inbox"
    d_cold_media.mkdir()
    cold_media_doc = {
        "id": "2020202021", "kind": "cold_hunt_bundle", "fetched_at": ago(0.1), "ok": True, "keys": ["k1"],
        "parents": {
            "data": [{"id": "4021", "_source_key": "k1", "text": "Grok Bot workflow photo",
                      "created_at": ago(1.0), "author": {"username": "poteto"},
                      "attachments": {"media_keys": ["3_1"]}}],
            "includes": {
                "users": [{"id": "u1", "username": "poteto"}],
                "media": [{"media_key": "3_1", "type": "photo"}],
            },
        },
        "threads": {},
    }
    (d_cold_media / "2020202021.json").write_text(json.dumps(cold_media_doc), encoding="utf-8")
    cm_rows, _cm_cov = read_bundles(d_cold_media, None, now)
    cm_row = next(r for r in cm_rows if r["id"] == "4021")
    check(cm_row.get("has_media") is True and cm_row.get("media_type") == "photo"
          and "includes_media" in str(cm_row.get("media_source")), "cold parents includes media resolves type")

    # Visual winner and active conversation boundaries, metrics nulls and deterministic ties.
    vctx = {"focus_phrases": [], "expertise_tokens": ["prompt", "workflow", "grok", "grok_bot"],
            "rules": {}, "own_ids": set(), "dismissed_ids": set(), "rejected_ids": set(),
            "own_urls": set(), "dismissed_urls": set(), "own_texts": [], "dismissed_texts": []}
    vis_in = qrow("900", "poteto", "Grok Bot prompt workflow photo", 168.0, replies=1, views=10000,
                  followers=1000, likes=50, bookmarks=200, has_media=True, media_type="photo")
    vis_tie = qrow("899", "poteto", "Grok Bot prompt workflow photo", 168.0, replies=1, views=10000,
                   followers=1000, likes=50, bookmarks=200, has_media=True, media_type="photo")
    vis_old = qrow("901", "poteto", "Grok Bot prompt workflow photo", 168.01, replies=1, views=90000,
                   followers=1000, likes=50, bookmarks=500, has_media=True, media_type="photo")
    vis_zero_f = qrow("902", "poteto", "Grok Bot prompt workflow photo", 1.0, replies=1, views=10000,
                      followers=0, likes=50, bookmarks=200, has_media=True, media_type="photo")
    vis_null = qrow("903", "poteto", "Grok Bot prompt workflow photo", 1.0, replies=1, views=10000,
                    followers=1000, likes=None, bookmarks=None, has_media=True, media_type="video")
    vis_nomedia = qrow("904", "poteto", "Grok Bot prompt workflow photo", 1.0, replies=1, views=50000,
                       followers=1000, likes=50, bookmarks=500, has_media=False)
    act_first = qrow("910", "poteto", "Grok Bot prompt workflow", 0.5, replies=50, views=100, followers=100, likes=1, bookmarks=0)
    act_48 = qrow("911", "poteto", "Grok Bot prompt workflow", 48.0, replies=50, views=100, followers=100, likes=1, bookmarks=0)
    act_48_out = qrow("912", "poteto", "Grok Bot prompt workflow", 48.01, replies=50, views=100, followers=100, likes=1, bookmarks=0)
    act_likes = qrow("913", "poteto", "Grok Bot prompt workflow", 100.0, replies=1, views=500, followers=100, likes=500, bookmarks=0)
    act_book = qrow("914", "poteto", "Grok Bot prompt workflow", 168.0, replies=1, views=500, followers=100, likes=499, bookmarks=200)
    act_168_out = qrow("915", "poteto", "Grok Bot prompt workflow", 168.01, replies=1, views=500, followers=100, likes=999, bookmarks=999)
    act_low = qrow("916", "poteto", "Grok Bot prompt workflow", 1.0, replies=1, views=500,
                   followers=100, likes=499, bookmarks=199)
    demo = score_pool([vis_in, vis_tie, vis_old, vis_zero_f, vis_null, vis_nomedia,
                       act_first, act_48, act_48_out, act_likes, act_book, act_168_out, act_low],
                      vctx, now=now, hours=24)
    check([w["source_ids"][0] for w in demo["visual_winners"]] == ["899", "900"],
          "visual winners boundary and deterministic tie")
    check(all(w["lane"] == "visual" and "bookmark_rate" in w and "view_rate" in w
              for w in demo["visual_winners"]), "visual winner fields")
    check(any(c["lane"] == "visual" and c["source_ids"] == ["900"] for c in demo["candidates"]),
          "visual lane merged into candidates")
    act_ids = {a["source_id"] for a in demo["active_conversations"]}
    check({"910", "911", "913", "914"} <= act_ids and not ({"912", "915", "916"} & act_ids),
          "active conversation windows and first 24h")
    check(all({"reason", "source_id", "url", "author", "visual_type", "replies", "likes", "bookmarks"}
              <= set(a) for a in demo["active_conversations"]), "active conversation slice fields")
    likes_row = next(a for a in demo["active_conversations"] if a["source_id"] == "913")
    check("likes>=500_age<=168h" in likes_row["reasons"], "viral window not truncated by hours 24")

    # Question clusters: repeated users, equivalent questions, nested roots, spam, intents, top 20 parents.
    qrows = [
        qrow("r1", "poteto", "Grok Bot workflow prompt guide", 1.0, replies=10, likes=100, views=1000),
        qrow("r2", "poteto", "Grok Bot workflow prompt guide two", 2.0, replies=6, likes=50, views=500),
        qrow("r3", "poteto", "Grok Bot workflow prompt guide spare", 2.0, replies=2),
        qrow("a1", "alice", "reply setup", 0.5, parent_id="r1", replies=0),
        qrow("b1", "bob", "How do I setup Grok Bot?", 0.4, parent_id="a1", replies=0),
        qrow("b2", "carol", "how to set up grokbot?", 0.4, parent_id="r2", replies=0),
        qrow("b3", "bob", "How can I set up Grok Bot", 0.3, parent_id="r2", replies=0),
        qrow("qwhy", "dave", "Why is Grok Bot broken?", 0.3, parent_id="r1", replies=0),
        qrow("qspam", "promo", "Check out my Grok Bot course link in bio?", 0.3, parent_id="r1", replies=0),
        qrow("qrhet", "eve", "Why is everyone sleeping on Grok Bot?", 0.3, parent_id="r1", replies=0),
        qrow("qempty", "eve", "?", 0.3, parent_id="r1", replies=0),
        qrow("qown", "ali_homsi", "How do I setup Grok Bot?", 0.3, parent_id="r1", replies=0),
        qrow("qout", "bob", "How do I setup Grok Bot?", 0.3, parent_id="r1", replies=0),
        qrow("qbanter", "frank", "Grok Bot lol what?", 0.3, parent_id="r1", replies=0),
        qrow("qjoke", "frank", "Why is Grok Bot a joke?", 0.3, parent_id="r1", replies=0),
        qrow("qunrelated", "eve", "How do I bake sourdough bread?", 0.3, parent_id="r3", replies=0),
        qrow("qtool", "frank", "Grok Bot?", 0.3, parent_id="r3", replies=0),
    ]
    for row in qrows:
        if row["id"] == "qout":
            row["is_outgoing"] = True
    qctx = dict(vctx, dismissed_ids=set())
    clusters = _question_clusters(qrows, qctx, now, 48)
    setup_cluster = next((c for c in clusters if c["intent"] == "howto" and c["distinct_users"] >= 2), None)
    check(setup_cluster is not None, "equivalent setup questions cluster across roots")
    check(setup_cluster["distinct_users"] == 2 and setup_cluster["distinct_threads"] == 2
          and setup_cluster["root_count"] == 2 and setup_cluster["question_count"] == 3,
          "setup cluster counts distinct users and roots")
    check(setup_cluster["author_ids"] == ["bob", "carol"] and "r1" in setup_cluster["root_ids"]
          and "r2" in setup_cluster["root_ids"], "nested reply keeps thread root and handle fallback")
    check(setup_cluster["representative_text"] and len(set(setup_cluster["source_reply_urls"])) == 3,
          "cluster representative and reply URLs")
    skipped_ids = {"qspam", "qrhet", "qempty", "qown", "qout", "qbanter", "qjoke", "qunrelated"}
    check(all(sid not in skipped_ids for c in clusters for sid in c["source_ids"]),
          "spam, rhetorical, empty, banter, joke, irrelevant, own and outgoing skipped")
    check(any(c["intent"] == "troubleshoot" and c["cluster_key"] != setup_cluster["cluster_key"]
              for c in clusters), "distinct intent stays apart")
    check(all("sourdough" not in c["cluster_key"] and "bread" not in c["cluster_key"] for c in clusters),
          "sourdough filtered out")
    check(any("qtool" in c["source_ids"] for c in clusters), "genuine short tool question kept")
    check([c["distinct_users"] for c in clusters] == sorted([c["distinct_users"] for c in clusters], reverse=True),
          "clusters sorted by distinct users")
    aid_rows = [
        qrow("ar1", "poteto", "Grok Bot workflow prompt guide", 1.0, replies=2),
        qrow("au1", "bob", "How do I use Grok Bot?", 0.5, parent_id="ar1", author_id="uid1"),
        qrow("au2", "carol", "How do I use Grok Bot?", 0.5, parent_id="ar1", author_id="uid1"),
    ]
    aclusters = _question_clusters(aid_rows, vctx, now, 48)
    use_cluster = next((c for c in aclusters if "use" in c["cluster_key"]), None)
    check(use_cluster is not None and use_cluster["distinct_users"] == 1
          and use_cluster["author_ids"] == ["uid1"], "distinct author IDs group with handle fallback")
    top_rows = []
    for i in range(21):
        rid = "p" + str(i).zfill(2)
        top_rows.append(qrow(rid, "poteto", "Grok Bot workflow prompt guide " + rid, 1.0,
                             replies=100 + i, likes=1000 + i, views=5000))
        top_rows.append(qrow("t" + rid, "asker" + rid, "How do I use Grok Bot workflow?", 0.5, parent_id=rid))
    top_decoy = qrow("decoy01", "poteto", "Grok Bot workflow prompt guide decoy", 1.0,
                     replies=9999, likes=9999, views=999999)
    top_rows.append(top_decoy)
    top_rows.append(qrow("expired", "bob", "How do I use Grok Bot?", 49, parent_id="decoy01"))
    top_selected, _ = _select_question_roots(top_rows, vctx, now)
    check("p00" in top_selected and "decoy01" not in top_selected,
          "decoy high view root without cached replies excluded")
    top_clusters = _question_clusters(top_rows, vctx, now, 48)
    top_use = next((c for c in top_clusters if c["intent"] == "howto"), None)
    check(top_use is not None and top_use["distinct_threads"] == 21 and "p00" in top_use["root_ids"],
          "selection wider than top 20 parents by engagement")
    weak_root = qrow("weakroot", "stranger", "How do I fix workflow setup?", 1.0, replies=50, views=5000)
    weak_reply = qrow("weakreply", "bob", "How do I fix workflow setup?", 0.5, parent_id="weakroot")
    weak_selected, _ = _select_question_roots([weak_root, weak_reply], vctx, now)
    check("weakroot" not in weak_selected, "weak generic topic root not selected")
    tracked_root = qrow("trackedroot", "poteto", "weekly notes", 1.0, replies=5)
    tracked_reply = qrow("trackedreply", "bob", "Grok Bot?", 0.5, parent_id="trackedroot")
    tracked_selected, _ = _select_question_roots([tracked_root, tracked_reply], vctx, now)
    check("trackedroot" in tracked_selected, "tracked creator root kept")

    # Question relevance: strip handles and links, no roster-only bypass, context replies.
    rel_rows = [
        qrow("relroot", "poteto", "Grok Bot workflow prompt guide", 1.0, replies=10),
        qrow("relvalid", "poteto", "How much does Grok Bot cost?", 0.4, parent_id="relroot"),
        qrow("relbrand", "poteto", "is it your brand?", 0.3, parent_id="relroot"),
        qrow("relchang", "poteto", "Chanching?", 0.3, parent_id="relroot"),
        qrow("reldid", "poteto", "did you check here?", 0.3, parent_id="relroot"),
        qrow("relyess", "poteto", "Yess and how did it go?", 0.3, parent_id="relroot"),
        qrow("relgrok", "poteto", "@grok is this real footage ?", 0.3, parent_id="relroot"),
        dict(qrow("relctx", "bob", "How much does it cost?", 0.4, parent_id="missing"), _thread_root="relroot"),
    ]
    rel_clusters = _question_clusters(rel_rows, vctx, now, 48)
    rel_ids = {sid for c in rel_clusters for sid in c.get("source_ids") or []}
    check("relvalid" in rel_ids and "relctx" in rel_ids,
          "roster valid price question and context price kept")
    check(not ({"relbrand", "relchang", "reldid", "relyess", "relgrok"} & rel_ids),
          "roster off topic and banter replies skipped")
    rel_price = next((c for c in rel_clusters if "relvalid" in (c.get("source_ids") or [])), None)
    check(rel_price is not None and rel_price["intent"] == "pricing"
          and rel_price["distinct_users"] == 2 and "relctx" in rel_price["source_ids"],
          "context price joins same product pricing cluster")

    price_rows = [
        qrow("proot1", "poteto", "Grok Bot workflow prompt guide", 1.0, replies=5),
        qrow("proot2", "poteto", "Claude Code setup guide", 1.0, replies=5),
        qrow("pbob", "bob", "How much does Grok Bot cost?", 0.4, parent_id="proot1"),
        qrow("pcarol", "carol", "What's the price of Grokbot?", 0.4, parent_id="proot1"),
        qrow("pdave", "dave", "How much does Claude Code cost?", 0.4, parent_id="proot2"),
        qrow("perin", "erin", "How much does it cost?", 0.4, parent_id="proot2"),
    ]
    price_clusters = _question_clusters(price_rows, vctx, now, 48)
    grok_price = next((c for c in price_clusters if c["intent"] == "pricing"
                       and set(c["source_ids"]) == {"pbob", "pcarol"}), None)
    claude_price = next((c for c in price_clusters if c["intent"] == "pricing"
                         and set(c["source_ids"]) == {"pdave", "perin"}), None)
    check(grok_price is not None and grok_price["distinct_users"] == 2,
          "distinct authors price variants normalize to one pricing cluster")
    check(claude_price is not None and grok_price["cluster_key"] != claude_price["cluster_key"],
          "pricing of different products stays separate")

    context_rows = [
        qrow("croot_grok", "poteto", "Grok Bot workflow prompt guide", 1.0, replies=8),
        qrow("croot_x", "poteto", "X growth notes for small accounts", 1.0, replies=8),
        qrow("ccost", "bob", "How much does it cost?", 0.4, parent_id="croot_grok"),
        qrow("cplan", "carol", "What plan are you on?", 0.4, parent_id="croot_grok"),
        qrow("croutine", "dave", "How do I schedule a routine?", 0.4, parent_id="croot_grok"),
        qrow("cdebug", "frank", "How do I fix this error?", 0.4, parent_id="croot_grok"),
        qrow("cuse", "grace", "How do I use it?", 0.4, parent_id="croot_grok"),
        qrow("cfollowers", "erin", "How did you get your first followers?", 0.4, parent_id="croot_x"),
    ]
    context_clusters = _question_clusters(context_rows, vctx, now, 48)
    context_ids = {sid for c in context_clusters for sid in c.get("source_ids") or []}
    check({"ccost", "cplan", "croutine", "cdebug", "cuse", "cfollowers"} <= context_ids,
          "context setup pricing use growth debugging questions kept")

    # Recurring needs surface to pain scoring while existing singles stay.
    solo = qrow("solo1", "poteto", "Grok Bot workflow prompt guide", 1.0, replies=1)
    pain_rows = [solo, qrow("pans", "bob", "how do prompt workflow?", 0.5, parent_id="solo1")]
    single_out = _engine_pain(pain_rows, vctx, now, 48)
    check(len([c for c in single_out if c["lane"] == "pain" and not str(c["id"]).startswith("pain-cluster-")]) == 1,
          "existing single pain remains")
    rec_root = qrow("rr1", "poteto", "Grok Bot workflow prompt guide", 1.0, replies=5)
    rec_rows = [rec_root,
                qrow("ra1", "bob", "How do I setup Grok Bot?", 0.5, parent_id="rr1"),
                qrow("ra2", "carol", "How to setup grokbot?", 0.5, parent_id="rr1")]
    rec_out = _engine_pain(rec_rows, vctx, now, 48)
    check(any(str(c["id"]).startswith("pain-cluster-") and "pain:recurring_need" in c["signals"]
              for c in rec_out), "recurring question cluster surfaces to pain scoring")
    rec_clusters = _question_clusters(rec_rows, vctx, now, 48)
    check(any(c["question_count"] == 2 and c["distinct_users"] == 2 for c in rec_clusters),
          "repetition grouped for recurring need")
    one_author_rows = [
        qrow("oa_r1", "poteto", "Grok Bot workflow prompt guide", 1.0, replies=2),
        qrow("oa_r2", "poteto", "Grok Bot workflow prompt guide two", 2.0, replies=2),
        qrow("oa1", "bob", "How do I setup Grok Bot?", 0.5, parent_id="oa_r1", author_id="uid_same"),
        qrow("oa2", "bob", "How to setup grokbot?", 0.5, parent_id="oa_r2", author_id="uid_same"),
    ]
    oa_clusters = _question_clusters(one_author_rows, vctx, now, 48)
    oa_setup = next((c for c in oa_clusters if c["intent"] == "howto"), None)
    check(oa_setup is not None and oa_setup["distinct_users"] == 1 and oa_setup["distinct_threads"] == 2,
          "one author across two threads stays one distinct user")
    oa_pain = _engine_pain(one_author_rows, vctx, now, 48)
    check(not any(str(c["id"]).startswith("pain-cluster-") or "pain:recurring_need" in (c.get("signals") or [])
                  for c in oa_pain), "one author on two threads stays unpromoted")

    # Swipe recording against a temp root, idempotence, skip incomplete and unsafe aliases.
    swipe_root = tmp / "swipe_root"
    (swipe_root / "rules" / "ideas").mkdir(parents=True)
    (swipe_root / "state").mkdir(parents=True)
    swipe_file = swipe_root / "rules" / "ideas" / "swipe-file.md"
    swipe_file.write_text("# Swipe file\n\n## Ali's Winning Posts (2x+ Rolling Median)\n- existing own\n\n"
                          "## Niche Breakout & Visual Winners\n- existing niche\n", encoding="utf-8")
    swipe_pool = {
        "active_conversations": [
            {"source_id": "7001", "handle": "bob", "followers": 1200, "views": 9000, "likes": 300,
             "replies": 60, "bookmarks": 80, "visual_type": "unknown",
             "url": "https://x.com/bob/status/7001"},
            {"source_id": "7002", "handle": "carol", "followers": 1200, "views": 9000, "likes": None,
             "replies": 60, "bookmarks": 80, "visual_type": "unknown",
             "url": "https://x.com/carol/status/7002"},
            {"source_id": "7003", "handle": "dave", "followers": 1200, "views": 9000, "likes": 30,
             "replies": 60, "bookmarks": 80, "visual_type": "unknown", "url": None},
        ],
        "visual_winners": [
            {"id": "visual-7004", "source_ids": ["7004"], "handle": "poteto", "followers": 5000,
             "views": 40000, "likes": 900, "replies": 100, "bookmarks": 600,
             "media_type": "photo", "original_source_url": "https://x.com/poteto/status/7004"},
        ],
    }
    before_swipe = swipe_file.read_text(encoding="utf-8")
    score_pool([], vctx, now=now, hours=48)
    check(swipe_file.read_text(encoding="utf-8") == before_swipe, "score_pool never writes swipe file")
    added = _record_niche_swipes(swipe_root, swipe_pool)
    swipe_text = swipe_file.read_text(encoding="utf-8")
    check(added == 2 and "- existing niche" in swipe_text and "- existing own" in swipe_text,
          "niche recording appends after output")
    check(all(part in swipe_text for part in ("@bob", "followers 1200", "views 9000", "likes 300",
                                             "replies 60", "bookmarks 80", "visual unknown",
                                             "https://x.com/bob/status/7001")),
          "swipe line includes exact metrics, visual unknown and canonical URL")
    check("7002" not in swipe_text and "7003" not in swipe_text, "incomplete metrics and missing URL skipped")
    check(all(part in swipe_text for part in ("@poteto", "followers 5000", "views 40000", "likes 900",
                                             "replies 100", "bookmarks 600", "visual photo",
                                             "https://x.com/poteto/status/7004")),
          "visual winner recorded with actual media type")
    added_again = _record_niche_swipes(swipe_root, swipe_pool)
    check(added_again == 0 and swipe_file.read_text(encoding="utf-8") == swipe_text,
          "niche swipe recording is idempotent")
    old_rules_up = globals().get("RULES_DIR")
    old_state_up = globals().get("STATE_DIR")
    try:
        globals()["RULES_DIR"] = swipe_root / "rules"
        globals()["STATE_DIR"] = swipe_root / "state"
        protected = _protected_input_paths(tmp / "inbox", None)
        for bad_out in (swipe_file, swipe_root / "state" / "idea-swipe.lock"):
            try:
                _check_out_safe(bad_out, protected)
                check(False, "output alias of swipe file or lock must fail")
            except ValueError:
                pass
        check(not _should_record_production(tmp / "inbox", tmp / "explicit.json", tmp / "pool.json"),
              "explicit fixture input never triggers production swipe write")
    finally:
        if old_rules_up is not None:
            globals()["RULES_DIR"] = old_rules_up
        if old_state_up is not None:
            globals()["STATE_DIR"] = old_state_up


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
        attempts = (pool.get("usage") or {}).get("attempts") or []
        terminal_failure = any(isinstance(a, dict) and a.get("terminal") for a in attempts)
        if not terminal_failure and _should_record_production(_inbox, _explicit, out):
            try:
                _record_niche_swipes(ROOT, pool)
            except Exception as exc:
                _log(f"swipe update skipped: {type(exc).__name__}")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"error: runtime failure: {type(exc).__name__}", file=sys.stderr)
        return 1
    print(json.dumps({"status": pool["coverage"]["status"], "candidates": len(pool["candidates"]),
                      "out": str(out)}, ensure_ascii=False))
    return 1 if terminal_failure else 0


if __name__ == "__main__":
    sys.exit(main())

