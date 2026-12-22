"""Observe public counters for published cold replies from local receipts."""

from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import grok_bridge  # noqa: E402

AUTHOR_ID = "471053515"
BANDS = (
    ("under_2h", 0),
    ("2_to_24h", 2),
    ("24_to_48h", 24),
    ("48h_plus", 48),
)
METRICS = ("impressions", "likes", "reposts", "saves", "quotes", "replies")

_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)$")
_SAFE_ID_RE = grok_bridge.REQ_ID_RE
_ID_RE = re.compile(r"^[0-9]{1,25}$")
_ID_LIMIT = 10 ** 25
_CONFLICT = object()
_GAP_NAMES = frozenset(
    (
        "document_invalid",
        "document_kind",
        "document_id",
        "document_error",
        "document_time",
        "manual_invalid",
        "row_invalid",
        "identity_conflict",
        "staged_missing",
        "staged_invalid",
        "snapshot_invalid",
        "snapshot_unrequested",
        "snapshot_standalone",
        "snapshot_conflict",
    )
)


def utc(value):
    """Return an aware UTC datetime for an explicit UTC timestamp, else None."""
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            return None
        return value.astimezone(timezone.utc)
    if not isinstance(value, str):
        return None
    s = value.strip()
    if _UTC_RE.fullmatch(s) is None:
        return None
    try:
        dt = datetime.fromisoformat(s[:-1] + "+00:00" if s.endswith("Z") else s)
    except ValueError:
        return None
    if dt.tzinfo is None or dt.utcoffset() != timedelta(0):
        return None
    return dt.astimezone(timezone.utc)


def _canonical_id(raw):
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        if raw <= 0 or raw >= _ID_LIMIT:
            return None
        return str(raw)
    if not isinstance(raw, str) or _ID_RE.fullmatch(raw) is None:
        return None
    s = raw.lstrip("0")
    return s or None


def _safe_match(stem, rid):
    return (
        isinstance(stem, str)
        and isinstance(rid, str)
        and stem == rid
        and _SAFE_ID_RE.fullmatch(stem) is not None
    )


def _plain_count(pm, key):
    if key not in pm:
        return None
    value = pm[key]
    if value is None or type(value) is not int or value < 0:
        return None
    return value


def _alias_count(pm, keys):
    values = []
    bad = False
    for key in keys:
        if key not in pm:
            continue
        value = pm[key]
        if value is None:
            continue
        if type(value) is not int or value < 0:
            bad = True
            continue
        values.append(value)
    if bad or not values or len(set(values)) != 1:
        return None
    return values[0]


def _counters(row):
    pm = row.get("public_metrics") if isinstance(row, dict) else None
    if not isinstance(pm, dict):
        pm = {}
    return {
        "impressions": _plain_count(pm, "impression_count"),
        "likes": _plain_count(pm, "like_count"),
        "reposts": _alias_count(pm, ("retweet_count", "repost_count")),
        "saves": _plain_count(pm, "bookmark_count"),
        "quotes": _plain_count(pm, "quote_count"),
        "replies": _plain_count(pm, "reply_count"),
    }


def _manual_rows(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        if "data" not in value:
            raise ValueError("manual_replies page has no data")
        data = value.get("data")
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return [data]
        raise ValueError("manual_replies data is invalid")
    raise ValueError("manual_replies is not an array or data page")


def _band(created, captured_at):
    age = captured_at - created
    if age < timedelta(hours=2):
        return "under_2h"
    if age < timedelta(hours=24):
        return "2_to_24h"
    if age < timedelta(hours=48):
        return "24_to_48h"
    return "48h_plus"


def _merge_same_time(a, b):
    out = {}
    for metric in METRICS:
        x, y = a.get(metric), b.get(metric)
        if x is _CONFLICT or y is _CONFLICT:
            out[metric] = _CONFLICT
        elif x is None:
            out[metric] = y
        elif y is None:
            out[metric] = x
        elif x == y:
            out[metric] = x
        else:
            out[metric] = _CONFLICT
    return out


def _update_latest(mapping, key, captured_at, counters):
    current = mapping.get(key)
    if current is None or captured_at > current[0]:
        mapping[key] = (captured_at, dict(counters))
    elif captured_at == current[0]:
        mapping[key] = (captured_at, _merge_same_time(current[1], counters))


def _final_counters(counters):
    return {
        metric: None if counters.get(metric) is _CONFLICT else counters.get(metric)
        for metric in METRICS
    }


class _RowError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _row_identity(row, capture, normalize):
    if not isinstance(row, dict):
        raise _RowError("invalid")
    if _canonical_id(row.get("author_id")) != AUTHOR_ID:
        raise _RowError("invalid")
    id_values = []
    for key in ("id", "tweet_id"):
        if key in row:
            cid = _canonical_id(row.get(key))
            if cid is None:
                raise _RowError("invalid")
            id_values.append(cid)
    if not id_values or len(set(id_values)) != 1:
        raise _RowError("invalid")
    reply_id = id_values[0]

    targets = []
    for key in ("referenced_tweets", "referenced_posts"):
        if key not in row or row.get(key) is None:
            continue
        refs = row.get(key)
        if not isinstance(refs, list):
            raise _RowError("invalid")
        for ref in refs:
            if not isinstance(ref, dict):
                raise _RowError("invalid")
            if ref.get("type") == "replied_to":
                parent = _canonical_id(ref.get("id"))
                if parent is None:
                    raise _RowError("invalid")
                targets.append(parent)
    if not targets:
        raise _RowError("no_replied_to")
    if len(targets) != 1:
        raise _RowError("invalid")
    parent_id = targets[0]
    if reply_id == parent_id:
        raise _RowError("invalid")

    explicit = []
    for key in ("in_reply_to_tweet_id", "in_reply_to_status_id"):
        raw = row.get(key)
        if raw is None:
            continue
        if isinstance(raw, str) and raw.strip() == "":
            continue
        parent = _canonical_id(raw)
        if parent is None:
            raise _RowError("invalid")
        explicit.append(parent)
    if explicit and any(parent != parent_id for parent in explicit):
        raise _RowError("invalid")

    created = utc(row.get("created_at"))
    if created is None or created > capture:
        raise _RowError("invalid")

    raw_text = row.get("text")
    if not isinstance(raw_text, str):
        raise _RowError("invalid")
    try:
        text = normalize(raw_text)
    except Exception:
        raise _RowError("invalid")
    if not isinstance(text, str) or not text.strip():
        raise _RowError("invalid")

    return (reply_id, parent_id, created, text), _counters(row)


def _snapshot_candidate(doc):
    results = doc.get("results")
    return (
        isinstance(results, dict)
        and "reply_snapshots" in results
        and results.get("reply_snapshots") is not None
    )


class Observations:
    def __init__(self, as_of, *, req_dir, normalize):
        clock = utc(as_of)
        if clock is None:
            raise ValueError("invalid export clock")
        if not callable(normalize):
            raise TypeError("normalize must be callable")
        self.as_of = clock
        self.req_dir = req_dir
        self.normalize = normalize
        self._gaps = Counter()
        self._records = {}
        self._conflicted = set()
        self._snapshots = {}
        self._snap_conflicted = set()

    def _bump(self, reason):
        if reason not in _GAP_NAMES:
            raise AssertionError("unknown gap reason")
        self._gaps[reason] += 1

    def observe(self, stem, doc):
        if not isinstance(doc, dict):
            self._bump("document_invalid")
            return
        kind = doc.get("kind")
        if kind == "cold_hunt_bundle":
            self._observe_cold(stem, doc)
            return
        if _snapshot_candidate(doc):
            self._observe_fetch(stem, doc)
            return
        if kind == "x_fetch":
            return
        if "manual_replies" in doc:
            self._bump("document_kind")

    def _observe_cold(self, stem, doc):
        if not _safe_match(stem, doc.get("id")):
            self._bump("document_id")
            return
        if doc.get("source") != "grokbot-x-api":
            self._bump("document_kind")
            return
        if doc.get("ok") is not True or doc.get("error") not in (None, ""):
            self._bump("document_error")
            return
        capture = utc(doc.get("fetched_at"))
        if capture is None or capture > self.as_of:
            self._bump("document_time")
            return
        if "manual_replies" not in doc:
            self._bump("manual_invalid")
            return
        try:
            rows = _manual_rows(doc.get("manual_replies"))
        except ValueError:
            self._bump("manual_invalid")
            return
        for row in rows:
            try:
                identity, counters = _row_identity(row, capture, self.normalize)
            except _RowError:
                self._bump("row_invalid")
                continue
            self._add_routine(identity, capture, counters)

    def _add_routine(self, identity, capture, counters):
        reply_id = identity[0]
        if reply_id in self._conflicted:
            return
        record = self._records.get(reply_id)
        if record is not None and record["identity"] != identity:
            del self._records[reply_id]
            self._conflicted.add(reply_id)
            self._bump("identity_conflict")
            return
        if record is None:
            record = {"identity": identity, "bands": {}}
            self._records[reply_id] = record
        created = identity[2]
        band = _band(created, capture)
        _update_latest(record["bands"], band, capture, counters)

    def _add_snapshot(self, identity, capture, counters):
        rid = identity[0]
        if rid in self._snap_conflicted:
            return
        record = self._snapshots.get(rid)
        if record is not None and record["identity"] != identity:
            del self._snapshots[rid]
            self._snap_conflicted.add(rid)
            return
        if record is None:
            record = {"identity": identity, "latest": None}
            self._snapshots[rid] = record
        current = record["latest"]
        if current is None or capture > current[0]:
            record["latest"] = (capture, dict(counters))
        elif capture == current[0]:
            record["latest"] = (capture, _merge_same_time(current[1], counters))

    def _observe_fetch(self, stem, doc):
        results = doc.get("results")
        if not isinstance(results, dict):
            return
        if "reply_snapshots" not in results or results.get("reply_snapshots") is None:
            return
        if "kind" in doc and doc.get("kind") != "x_fetch":
            self._bump("document_kind")
            return
        if "source" in doc and doc.get("source") != "grokbot-x-api":
            self._bump("document_kind")
            return
        if not _safe_match(stem, doc.get("id")):
            self._bump("document_id")
            return
        if doc.get("ok") is not True or doc.get("error") not in (None, ""):
            self._bump("document_error")
            return
        capture = utc(doc.get("fetched_at"))
        if capture is None or capture > self.as_of:
            self._bump("document_time")
            return
        snapshots = results.get("reply_snapshots")
        if not isinstance(snapshots, dict):
            self._bump("snapshot_invalid")
            return
        if "ok" in snapshots and snapshots.get("ok") is not True:
            self._bump("snapshot_invalid")
            return
        if snapshots.get("error") not in (None, ""):
            self._bump("snapshot_invalid")
            return
        if "posts" not in snapshots or snapshots.get("posts") is None:
            return
        posts = snapshots.get("posts")
        if not isinstance(posts, list):
            self._bump("snapshot_invalid")
            return
        if not posts:
            return

        try:
            staged = grok_bridge.read_staged_request(stem, req_dir=self.req_dir)
        except (ValueError, OSError):
            self._bump("staged_missing")
            return
        if not isinstance(staged, dict) or staged.get("kind") != "x_fetch":
            self._bump("staged_invalid")
            return
        fetch = staged.get("fetch")
        if not isinstance(fetch, dict):
            self._bump("staged_invalid")
            return
        fetches = fetch.get("fetches")
        if not isinstance(fetches, list):
            self._bump("staged_invalid")
            return
        matches = [
            entry
            for entry in fetches
            if isinstance(entry, dict) and entry.get("key") == "reply_snapshots"
        ]
        if len(matches) != 1:
            self._bump("staged_invalid")
            return
        raw_ids = matches[0].get("post_ids")
        if not isinstance(raw_ids, list):
            self._bump("staged_invalid")
            return
        requested = set()
        for raw in raw_ids:
            cid = _canonical_id(raw)
            if cid is None:
                self._bump("staged_invalid")
                return
            requested.add(cid)

        for row in posts:
            try:
                identity, counters = _row_identity(row, capture, self.normalize)
            except _RowError as exc:
                if exc.code == "no_replied_to":
                    self._bump("snapshot_standalone")
                else:
                    self._bump("snapshot_invalid")
                continue
            if identity[0] not in requested:
                self._bump("snapshot_unrequested")
                continue
            self._add_snapshot(identity, capture, counters)

    def samples(self):
        out = []
        for reply_id in sorted(self._records, key=int):
            record = self._records[reply_id]
            identity = record["identity"]
            bands = {}
            for name, _hours in BANDS:
                item = record["bands"].get(name)
                if item is not None:
                    bands[name] = (item[0], _final_counters(item[1]))
            supplemental_item = self._snapshots.get(reply_id)
            supplemental = None
            if (
                supplemental_item is not None
                and reply_id not in self._snap_conflicted
                and supplemental_item["identity"] == identity
            ):
                captured_at, counters = supplemental_item["latest"]
                supplemental = (captured_at, _final_counters(counters))
            out.append(
                (identity[0], identity[1], identity[2], identity[3], bands, supplemental)
            )
        return out

    @property
    def gaps(self):
        gaps = Counter(self._gaps)
        routine_ids = set(self._records)
        for rid, record in self._snapshots.items():
            if rid in self._conflicted or (
                rid in routine_ids and record["identity"] != self._records[rid]["identity"]
            ):
                gaps["snapshot_conflict"] += 1
            elif rid not in routine_ids:
                gaps["snapshot_standalone"] += 1
        for _rid in self._snap_conflicted:
            gaps["snapshot_conflict"] += 1
        return gaps


def selfcheck():
    import copy
    import json
    import os
    import tempfile

    assert utc("2026-12-22T13:03:16Z") == datetime(2026, 12, 22, 13, 3, 16, tzinfo=timezone.utc)
    assert utc("2026-12-16T20:54:54.000Z") == datetime(2026, 12, 16, 20, 54, 54, tzinfo=timezone.utc)
    assert utc(datetime(2026, 12, 22, 15, 3, 16, tzinfo=timezone(timedelta(hours=2)))) == datetime(
        2026, 12, 22, 13, 3, 16, tzinfo=timezone.utc
    )
    for bad in (
        None,
        123,
        True,
        "2026-12-22T13:03:16",
        "2026-12-22T13:03:16+03:00",
        "2026-12-22",
    ):
        assert utc(bad) is None
    assert utc(datetime(2026, 12, 22, 13, 3, 16)) is None

    def norm(s):
        return re.sub(r"^(?:\s*@\w+\s*)+", "", s).strip()
    as_of = "2026-12-22T13:03:16Z"

    def cold(stem, fetched, rows, **extra):
        doc = {
            "id": stem,
            "kind": "cold_hunt_bundle",
            "ok": True,
            "error": None,
            "source": "grokbot-x-api",
            "fetched_at": fetched,
            "manual_replies": rows,
            "parents": {},
            "threads": {},
        }
        doc.update(extra)
        return doc

    def mrow(rid, pid, created, text, metrics=None, **extra):
        row = {
            "id": rid,
            "author_id": "471053515",
            "created_at": created,
            "text": text,
            "referenced_tweets": [{"type": "replied_to", "id": pid}],
        }
        if metrics is not None:
            row["public_metrics"] = metrics
        row.update(extra)
        return row

    with tempfile.TemporaryDirectory() as td:
        req_dir = Path(td)
        os.chmod(req_dir, 0o700)

        def stage(rid, payload):
            path = req_dir / (rid + ".json")
            path.write_text(json.dumps(payload), encoding="utf-8")
            os.chmod(path, 0o400)

        obs = Observations(as_of, req_dir=req_dir, normalize=norm)
        assert obs.as_of == utc(as_of) and obs.as_of.tzinfo is not None
        for bad_clock in ("bad", "2026-12-22T13:03:16", "2026-12-22T13:03:16+03:00"):
            try:
                Observations(bad_clock, req_dir=req_dir, normalize=norm)
                raise AssertionError("invalid export clock accepted")
            except ValueError:
                pass

        r1 = mrow(
            "101",
            "201",
            "2026-12-22T12:00:00Z",
            "@x hello",
            {
                "impression_count": 0,
                "like_count": 0,
                "retweet_count": 0,
                "bookmark_count": 0,
                "quote_count": 0,
                "reply_count": 0,
            },
        )
        r1["referenced_tweets"].append({"type": "quoted", "id": "999"})
        doc1 = cold(
            "vps-20261222T130000-c1",
            "2026-12-22T13:00:00Z",
            [
                r1,
                mrow("102", "202", "2026-12-22T11:00:00Z", "a", {"impression_count": 1}),
                mrow("103", "203", "2026-12-21T13:00:00Z", "b", {"impression_count": 1}),
                mrow("104", "204", "2026-12-20T13:00:00Z", "c", {"impression_count": 1}),
                mrow(
                    "105",
                    "205",
                    "2026-12-22T12:00:00Z",
                    "@x metrics",
                    {
                        "impression_count": 10,
                        "like_count": True,
                        "retweet_count": 2,
                        "repost_count": 3,
                        "bookmark_count": -1,
                        "quote_count": "0",
                        "reply_count": 0,
                    },
                ),
                mrow("106", "206", "2026-12-22T12:00:00Z", "alias", {"repost_count": 4}),
                mrow(
                    "107",
                    "207",
                    "2026-12-22T12:00:00Z",
                    "zero alias",
                    {"retweet_count": 0, "repost_count": 0},
                ),
                mrow("108", "208", "2026-12-22T12:00:00Z", "wrong author", author_id="999"),
                mrow(
                    "109",
                    "209",
                    "2026-12-22T12:00:00Z",
                    "wrong explicit",
                    in_reply_to_tweet_id="210",
                ),
                mrow(
                    "110",
                    "210",
                    "2026-12-22T12:00:00Z",
                    "two parents",
                    referenced_tweets=[
                        {"type": "replied_to", "id": "210"},
                        {"type": "replied_to", "id": "211"},
                    ],
                ),
                {
                    "id": "111",
                    "author_id": "471053515",
                    "created_at": "2026-12-22T12:00:00Z",
                    "text": "quote only",
                    "referenced_tweets": [{"type": "quoted", "id": "999"}],
                },
                mrow("112", "112", "2026-12-22T12:00:00Z", "self parent"),
                mrow("113", "213", "2026-12-22T13:00:01Z", "future creation"),
                mrow("114", "214", "2026-12-22T12:00:00Z", "   "),
                copy.deepcopy(r1),
            ],
        )
        doc1_snap = copy.deepcopy(doc1)
        obs.observe("vps-20261222T130000-c1", doc1)
        assert doc1 == doc1_snap
        samples = {s[0]: s for s in obs.samples()}
        assert sorted(samples, key=int) == ["101", "102", "103", "104", "105", "106", "107"]
        s101 = samples["101"]
        assert s101[1] == "201" and s101[2] == utc("2026-12-22T12:00:00Z") and s101[3] == "hello"
        assert list(s101[4]) == ["under_2h"]
        assert s101[4]["under_2h"][0] == utc("2026-12-22T13:00:00Z")
        assert s101[4]["under_2h"][1] == {
            "impressions": 0,
            "likes": 0,
            "reposts": 0,
            "saves": 0,
            "quotes": 0,
            "replies": 0,
        }
        assert s101[5] is None
        assert list(samples["102"][4]) == ["2_to_24h"]
        assert list(samples["103"][4]) == ["24_to_48h"]
        assert list(samples["104"][4]) == ["48h_plus"]
        c105 = samples["105"][4]["under_2h"][1]
        assert c105 == {
            "impressions": 10,
            "likes": None,
            "reposts": None,
            "saves": None,
            "quotes": None,
            "replies": 0,
        }
        assert samples["106"][4]["under_2h"][1]["reposts"] == 4
        assert samples["107"][4]["under_2h"][1]["reposts"] == 0
        assert obs.gaps["row_invalid"] == 7
        assert all(name in _GAP_NAMES for name in obs.gaps)

        page_obs = Observations(as_of, req_dir=req_dir, normalize=norm)
        page_row = mrow("121", "221", "2026-12-22T12:00:00Z", "page")
        page_doc = cold(
            "vps-20261222T130000-c2",
            "2026-12-22T13:00:00Z",
            {"data": [page_row]},
        )
        page_obs.observe("vps-20261222T130000-c2", page_doc)
        assert [s[0] for s in page_obs.samples()] == ["121"]

        shape_obs = Observations(as_of, req_dir=req_dir, normalize=norm)
        for stem, rows in (
            ("vps-20261222T130000-c3", None),
            ("vps-20261222T130001-c4", {"data": None}),
            ("vps-20261222T130002-c5", {"includes": {}}),
        ):
            shape_obs.observe(stem, cold(stem, "2026-12-22T13:00:00Z", rows))
        missing_rows = cold("vps-20261222T130003-c6", "2026-12-22T13:00:00Z", [])
        del missing_rows["manual_replies"]
        shape_obs.observe("vps-20261222T130003-c6", missing_rows)
        assert shape_obs.gaps["manual_invalid"] == 4

        receipt_obs = Observations(as_of, req_dir=req_dir, normalize=norm)
        receipt_obs.observe(
            "vps-20261222T130000-r1",
            cold("vps-20261222T130000-r1", "2026-12-22T13:00:00Z", [], id="other"),
        )
        receipt_obs.observe(
            "vps-20261222T130000-r2",
            cold("vps-20261222T130000-r2", "2026-12-22T13:00:00Z", [], source="other"),
        )
        receipt_obs.observe(
            "vps-20261222T130000-r3",
            cold("vps-20261222T130000-r3", "2026-12-22T13:00:00Z", [], ok=False),
        )
        receipt_obs.observe(
            "vps-20261222T130000-r4",
            cold("vps-20261222T130000-r4", "2026-12-22T13:00:00Z", [], ok="true"),
        )
        receipt_obs.observe(
            "vps-20261222T130000-r5",
            cold("vps-20261222T130000-r5", "2026-12-22T13:00:00Z", [], error="boom"),
        )
        receipt_obs.observe(
            "vps-20261222T130000-r6",
            cold("vps-20261222T130000-r6", "2026-12-22T13:00:00", []),
        )
        receipt_obs.observe(
            "vps-20261222T130000-r7",
            cold("vps-20261222T130000-r7", "2026-12-22T13:03:17Z", []),
        )
        assert receipt_obs.gaps == Counter(
            {
                "document_id": 1,
                "document_kind": 1,
                "document_error": 3,
                "document_time": 2,
            }
        )

        def band_obs(order):
            result = Observations("2026-12-22T13:06:00Z", req_dir=req_dir, normalize=norm)
            docs = [
                (
                    "vps-20261222T130000-l1",
                    cold(
                        "vps-20261222T130000-l1",
                        "2026-12-22T13:00:00Z",
                        [mrow("301", "401", "2026-12-22T12:00:00Z", "one", {"impression_count": 10, "like_count": 1})],
                    ),
                ),
                (
                    "vps-20261222T130500-l2",
                    cold(
                        "vps-20261222T130500-l2",
                        "2026-12-22T13:05:00Z",
                        [mrow("301", "401", "2026-12-22T12:00:00Z", "one", {"impression_count": 12, "like_count": 2})],
                    ),
                ),
                (
                    "vps-20261222T130500-l3",
                    cold(
                        "vps-20261222T130500-l3",
                        "2026-12-22T13:05:00Z",
                        [mrow("301", "401", "2026-12-22T12:00:00Z", "one", {"impression_count": 12, "like_count": 9})],
                    ),
                ),
            ]
            if order == "reverse":
                docs.reverse()
            for stem, doc in docs:
                result.observe(stem, doc)
            return result

        forward = band_obs("forward")
        reverse = band_obs("reverse")
        assert forward.samples() == reverse.samples()
        assert forward.gaps == reverse.gaps
        assert forward.samples() == forward.samples()
        band = forward.samples()[0][4]["under_2h"]
        assert band[0] == utc("2026-12-22T13:05:00Z")
        assert band[1]["impressions"] == 12 and band[1]["likes"] is None
        assert forward.gaps == Counter()

        def conflict_obs(order):
            result = Observations(as_of, req_dir=req_dir, normalize=norm)
            docs = [
                (
                    "vps-20261222T130000-x1",
                    cold(
                        "vps-20261222T130000-x1",
                        "2026-12-22T13:00:00Z",
                        [mrow("501", "601", "2026-12-22T12:00:00Z", "same")],
                    ),
                ),
                (
                    "vps-20261222T130100-x2",
                    cold(
                        "vps-20261222T130100-x2",
                        "2026-12-22T13:01:00Z",
                        [mrow("501", "602", "2026-12-22T12:00:00Z", "same")],
                    ),
                ),
            ]
            if order == "reverse":
                docs.reverse()
            for stem, doc in docs:
                result.observe(stem, doc)
            return result

        conflict_f = conflict_obs("forward")
        conflict_r = conflict_obs("reverse")
        assert conflict_f.samples() == [] and conflict_r.samples() == []
        assert conflict_f.gaps == Counter({"identity_conflict": 1})
        assert conflict_r.gaps == Counter({"identity_conflict": 1})

        partial = Observations("2026-12-22T13:06:00Z", req_dir=req_dir, normalize=norm)
        partial.observe(
            "vps-20261222T130000-p1",
            cold(
                "vps-20261222T130000-p1",
                "2026-12-22T13:00:00Z",
                [mrow("701", "801", "2026-12-22T12:00:00Z", "partial")],
            ),
        )
        partial.observe(
            "vps-20261222T130500-p2",
            cold(
                "vps-20261222T130500-p2",
                "2026-12-22T13:05:00Z",
                [mrow("701", "801", "2026-12-22T12:00:00Z", "partial", {"impression_count": 5})],
            ),
        )
        assert partial.samples()[0][4]["under_2h"][1]["impressions"] == 5
        assert partial.samples()[0][4]["under_2h"][1]["likes"] is None

        f1 = "vps-20261222T130004-f1"
        stage(
            f1,
            {
                "id": f1,
                "kind": "x_fetch",
                "fetch": {
                    "fetches": [
                        {
                            "key": "reply_snapshots",
                            "post_ids": ["701", "702", "703", "705", "706"],
                        }
                    ]
                },
            },
        )

        def snap_doc(stem, fetched, posts, **extra):
            doc = {
                "id": stem,
                "ok": True,
                "error": None,
                "fetched_at": fetched,
                "results": {
                    "reply_analytics": {"unsupported": True},
                    "reply_snapshots": {"posts": posts},
                },
            }
            doc.update(extra)
            return doc

        snap_posts = [
            {
                "id": "701",
                "author_id": "471053515",
                "created_at": "2026-12-22T12:00:00Z",
                "text": "@z hello",
                "referenced_tweets": [
                    {"type": "replied_to", "id": "801"},
                    {"type": "quoted", "id": "999"},
                ],
                "public_metrics": {
                    "impression_count": 50,
                    "like_count": 5,
                    "retweet_count": 1,
                    "bookmark_count": 2,
                    "quote_count": 0,
                    "reply_count": 1,
                },
            },
            {
                "id": "702",
                "author_id": "471053515",
                "created_at": "2026-12-22T12:00:00Z",
                "text": "wrong text",
                "referenced_tweets": [{"type": "replied_to", "id": "802"}],
                "public_metrics": {"impression_count": 1},
            },
            {
                "id": "703",
                "author_id": "471053515",
                "created_at": "2026-12-22T12:00:00Z",
                "text": "standalone",
                "referenced_tweets": [{"type": "replied_to", "id": "803"}],
                "public_metrics": {"impression_count": 1},
            },
            {
                "id": "704",
                "author_id": "471053515",
                "created_at": "2026-12-22T12:00:00Z",
                "text": "unrequested",
                "referenced_tweets": [{"type": "replied_to", "id": "804"}],
                "public_metrics": {"impression_count": 1},
            },
            {
                "id": "705",
                "author_id": "999",
                "created_at": "2026-12-22T12:00:00Z",
                "text": "wrong author",
                "referenced_tweets": [{"type": "replied_to", "id": "805"}],
            },
            {
                "id": "706",
                "author_id": "471053515",
                "created_at": "2026-12-22T12:00:00Z",
                "text": "quote only",
                "referenced_tweets": [{"type": "quoted", "id": "999"}],
            },
        ]
        routine_doc = cold(
            "vps-20261222T130000-s1",
            "2026-12-22T13:00:00Z",
            [
                mrow("701", "801", "2026-12-22T12:00:00Z", "@x hello"),
                mrow("702", "802", "2026-12-21T12:00:00Z", "older"),
            ],
        )

        def staged_obs(reverse):
            result = Observations(as_of, req_dir=req_dir, normalize=norm)
            docs = [(f1, snap_doc(f1, "2026-12-22T13:00:04Z", snap_posts)),
                    ("vps-20261222T130000-s1", routine_doc)]
            if reverse:
                docs.reverse()
            for stem, doc in docs:
                result.observe(stem, doc)
            return result

        so1 = staged_obs(False)
        so2 = staged_obs(True)
        assert so1.samples() == so2.samples()
        assert so1.gaps == so2.gaps
        by_id = {s[0]: s for s in so1.samples()}
        assert set(by_id) == {"701", "702"}
        sup = by_id["701"][5]
        assert sup is not None and sup[0] == utc("2026-12-22T13:00:04Z")
        assert sup[1] == {
            "impressions": 50,
            "likes": 5,
            "reposts": 1,
            "saves": 2,
            "quotes": 0,
            "replies": 1,
        }
        assert by_id["702"][5] is None
        assert so1.gaps == Counter(
            {
                "snapshot_invalid": 1,
                "snapshot_unrequested": 1,
                "snapshot_standalone": 2,
                "snapshot_conflict": 1,
            }
        )

        f2 = "vps-20261222T130104-f2"
        stage(
            f2,
            {
                "id": f2,
                "kind": "x_fetch",
                "fetch": {
                    "fetches": [
                        {"key": "reply_snapshots", "post_ids": ["701"]},
                    ]
                },
            },
        )
        later = Observations(as_of, req_dir=req_dir, normalize=norm)
        later.observe(f1, snap_doc(f1, "2026-12-22T13:00:04Z", snap_posts))
        later.observe("vps-20261222T130000-s1", routine_doc)
        later.observe(
            f2,
            snap_doc(
                f2,
                "2026-12-22T13:01:04Z",
                [
                    {
                        "id": "701",
                        "author_id": "471053515",
                        "created_at": "2026-12-22T12:00:00Z",
                        "text": "@q hello",
                        "referenced_tweets": [{"type": "replied_to", "id": "801"}],
                        "public_metrics": {
                            "impression_count": 60,
                            "like_count": 6,
                            "repost_count": 2,
                            "bookmark_count": 3,
                            "quote_count": 1,
                            "reply_count": 2,
                        },
                    }
                ],
                kind="x_fetch",
                source="grokbot-x-api",
            ),
        )
        assert later.samples()[0][5][0] == utc("2026-12-22T13:01:04Z")
        assert later.samples()[0][5][1]["impressions"] == 60
        assert later.samples()[0][5][1]["likes"] == 6

        bad_stage = Observations(as_of, req_dir=req_dir, normalize=norm)
        fmiss = "vps-20261222T130005-fm"
        bad_stage.observe(
            fmiss,
            snap_doc(
                fmiss,
                "2026-12-22T13:00:05Z",
                [snap_posts[0]],
            ),
        )

        fkind = "vps-20261222T130006-fk"
        stage(fkind, {"id": fkind, "kind": "cold_hunt_bundle", "manual_replies": []})
        bad_stage.observe(
            fkind,
            snap_doc(fkind, "2026-12-22T13:00:06Z", [snap_posts[0]]),
        )

        fdup = "vps-20261222T130007-fd"
        stage(
            fdup,
            {
                "id": fdup,
                "kind": "x_fetch",
                "fetch": {
                    "fetches": [
                        {"key": "reply_snapshots", "post_ids": ["701"]},
                        {"key": "reply_snapshots", "post_ids": ["701"]},
                    ]
                },
            },
        )
        bad_stage.observe(
            fdup,
            snap_doc(fdup, "2026-12-22T13:00:07Z", [snap_posts[0]]),
        )

        fsrc = "vps-20261222T130008-fs"
        bad_stage.observe(
            fsrc,
            snap_doc(
                fsrc,
                "2026-12-22T13:00:08Z",
                [snap_posts[0]],
                kind="x_fetch",
                source="other",
            ),
        )

        ftime = "vps-20261222T130009-ft"
        bad_stage.observe(
            ftime,
            snap_doc(
                ftime,
                "2026-12-22T13:03:17Z",
                [snap_posts[0]],
            ),
        )
        assert bad_stage.gaps == Counter(
            {
                "staged_missing": 1,
                "staged_invalid": 2,
                "document_kind": 1,
                "document_time": 1,
            }
        )
        assert all(name in _GAP_NAMES for name in (so1.gaps | bad_stage.gaps | obs.gaps))

        edge_stem = "vps-20261222T130317-edge"
        above = Observations("2026-12-22T13:03:16Z", req_dir=req_dir, normalize=norm)
        above.observe(edge_stem, cold(edge_stem, "2026-12-22T13:03:17Z", []))
        assert above.gaps == Counter({"document_time": 1})
        below = Observations("2026-12-22T13:03:18Z", req_dir=req_dir, normalize=norm)
        below.observe(edge_stem, cold(edge_stem, "2026-12-22T13:03:17Z", []))
        assert below.gaps == Counter()

        stem_obs = Observations(as_of, req_dir=req_dir, normalize=norm)
        stem_obs.observe("not-vps-1", cold("not-vps-1", "2026-12-22T13:00:00Z", []))
        assert stem_obs.gaps == Counter({"document_id": 1})

        id_obs = Observations(as_of, req_dir=req_dir, normalize=norm)
        id_stem = "vps-20261222T130317-ids"
        long_ok = "9" * 25
        id_obs.observe(
            id_stem,
            cold(
                id_stem,
                "2026-12-22T13:00:00Z",
                [
                    mrow(long_ok, "2", "2026-12-22T12:00:00Z", "long ok"),
                    mrow("9" * 26, "3", "2026-12-22T12:00:00Z", "long bad"),
                    mrow("0", "4", "2026-12-22T12:00:00Z", "zero"),
                    mrow("\uff15\uff10\uff11", "5", "2026-12-22T12:00:00Z", "unicode"),
                    mrow("121", "6", "2026-12-22T12:00:00Z", "alias ok", tweet_id="121"),
                    mrow("122", "7", "2026-12-22T12:00:00Z", "alias bad", tweet_id="123"),
                    mrow(
                        "124",
                        "8",
                        "2026-12-22T12:00:00Z",
                        "parent alias",
                        in_reply_to_status_id="9",
                    ),
                    mrow("8", "9", "2026-12-22T12:00:00Z", "short"),
                ],
            ),
        )
        assert {sample[0] for sample in id_obs.samples()} == {"121", "8", long_ok}
        assert id_obs.gaps == Counter({"row_invalid": 5})

        supp_err = Observations(as_of, req_dir=req_dir, normalize=norm)
        for i, extra in enumerate(
            ({"kind": None}, {"source": None}, {"kind": "other"}, {"source": "other"})
        ):
            se_stem = f"vps-20261222T13001{i}-se"
            supp_err.observe(
                se_stem,
                snap_doc(se_stem, "2026-12-22T13:00:11Z", [snap_posts[0]], **extra),
            )
        fail_stem = "vps-20261222T130014-se"
        fail_doc = snap_doc(fail_stem, "2026-12-22T13:00:14Z", [snap_posts[0]])
        fail_doc["results"]["reply_snapshots"]["ok"] = False
        supp_err.observe(fail_stem, fail_doc)
        err_stem = "vps-20261222T130015-se"
        err_doc = snap_doc(err_stem, "2026-12-22T13:00:15Z", [snap_posts[0]])
        err_doc["results"]["reply_snapshots"]["error"] = "boom"
        supp_err.observe(err_stem, err_doc)
        assert supp_err.gaps == Counter({"document_kind": 4, "snapshot_invalid": 2})

        cap_obs = Observations(as_of, req_dir=req_dir, normalize=norm)
        cap_doc = snap_doc(f1, "2026-12-22T13:00:04Z", [snap_posts[0]])
        cap_doc["field_errors"] = {"user_profile_clicks": "unauthorized"}
        cap_doc["results"]["reply_snapshots"]["field_errors"] = {"follows": "unauthorized"}
        cap_obs.observe(f1, cap_doc)
        cap_obs.observe("vps-20261222T130000-s1", routine_doc)
        assert [sample[0] for sample in cap_obs.samples()] == ["701", "702"]
        cap_sup = cap_obs.samples()[0][5]
        assert cap_sup is not None and cap_sup[1]["impressions"] == 50
        assert cap_obs.gaps == Counter()

        def supp_conflict(reverse):
            result = Observations(as_of, req_dir=req_dir, normalize=norm)
            r_doc = cold(
                "vps-20261222T130000-s1",
                "2026-12-22T13:00:00Z",
                [mrow("701", "801", "2026-12-22T12:00:00Z", "@x hello")],
            )
            d_a = snap_doc(f1, "2026-12-22T13:00:04Z", [snap_posts[0]])
            d_b = snap_doc(
                f1,
                "2026-12-22T13:00:05Z",
                [dict(snap_posts[0], text="@q changed")],
            )
            docs = [(f1, d_a), (f1, d_b), ("vps-20261222T130000-s1", r_doc)]
            if reverse:
                docs.reverse()
            for stem, doc in docs:
                result.observe(stem, doc)
            return result

        sup_f = supp_conflict(False)
        sup_r = supp_conflict(True)
        for result in (sup_f, sup_r):
            samples = result.samples()
            assert len(samples) == 1 and samples[0][0] == "701"
            assert samples[0][5] is None
            assert result.gaps == Counter({"snapshot_conflict": 1})
        assert all(
            name in _GAP_NAMES
            for name in (stem_obs.gaps | id_obs.gaps | supp_err.gaps | cap_obs.gaps | sup_f.gaps)
        )
