"""Match observed cold replies to contribution groups and coverage inputs."""
import datetime as dt
import json, os, tempfile
from pathlib import Path
from reply_graph import ALIASES, LEAVES
from reply_observations import BANDS, METRICS, Observations, _canonical_id as _cid, utc, selfcheck as observations_selfcheck
_TOPICS, _INTENTS = frozenset(ALIASES) | {"other"}, frozenset(LEAVES)


def _aware(value): return isinstance(value, dt.datetime) and value.tzinfo is not None and value.utcoffset() is not None


def _cards(replies):
    posted, parent = {}, {}
    for card in (replies if isinstance(replies, (list, tuple)) else ()):
        if not isinstance(card, dict): continue
        pid, rid = _cid(card.get("tweet_id")), _cid(card.get("posted_tweet_id"))
        info = (pid, "cold" if card.get("kind") == "cold" else "other", card.get("status") == "posted")
        if rid is not None: posted.setdefault(rid, []).append(info)
        if pid is not None: parent.setdefault(pid, []).append(info)
    return posted, parent


def _card_match(posted, rid, pid):
    infos = posted.get(rid, [])
    if pid is not None and len(infos) == 1 and infos[0][0] == pid and infos[0][2]:
        return infos[0][1]
    return None


def _row_ok(obs, rid, pid, created, text, rows, row_bad):
    if rid in row_bad or not isinstance(text, str) or not text.strip(): return False, None
    row = rows.get(rid)
    if not isinstance(row, (tuple, list)) or len(row) < 3: return False, None
    if _cid(row[1]) != pid or not isinstance(row[2], str): return False, None
    try: norm = obs.normalize(row[2])
    except Exception: return False, None
    if not isinstance(norm, str) or norm != text: return False, None
    stamp = utc(row[0])
    if stamp is None or stamp > obs.as_of or not _aware(created): return False, None
    if stamp.replace(microsecond=0) != created.replace(microsecond=0): return False, None
    return True, stamp


def _labels(node):
    if node is None or node.get("parent_context") is not True: return None, None
    topic, intent, ts = None, node.get("intent"), node.get("topics")
    if isinstance(ts, (list, tuple)):
        topic = next((x for x in ts if isinstance(x, str) and x in _TOPICS), None)
    if topic is None or not isinstance(intent, str) or intent not in _INTENTS: return None, None
    return topic, intent


def _classify(obs, rid, pid, created, text, bands, sup, posted, by_parent,
              rows, row_bad, nodes, node_dupe, approved):
    row_ok, row_created = (False, None)
    if rid is not None and pid is not None and _aware(created):
        row_ok, row_created = _row_ok(obs, rid, pid, created, text, rows, row_bad)
    node = nodes.get(rid) if rid is not None else None
    node_parent = _cid(node.get("parent")) if isinstance(node, dict) else None
    node_conflict = rid in node_dupe
    node_ok = node is not None and not node_conflict and node_parent == pid
    verified = node_ok and node.get("verified") is True
    bucket, prov = (node.get("bucket"), node.get("provenance")) if node_ok else (None, None)
    edit_ev = verified and bucket == "EDITED_SUBSTANTIVE" and prov == "dashboard_edit"
    manual_ev = verified and bucket == "OFF_DASHBOARD_MANUAL" and prov == "manual_bundle"
    approval_ev = (rid in approved) or (node_ok and bucket == "UNCHANGED_APPROVAL")
    match = _card_match(posted, rid, pid) if rid is not None and pid is not None else None
    bad = (not row_ok or rid is None or pid is None or rid == pid or not _aware(created)
           or node_conflict or (node is not None and node_parent != pid))
    if bad: group = "uncertain"
    elif approval_ev:
        group = "unchanged" if match is not None and (node is None or bucket == "UNCHANGED_APPROVAL") else "uncertain"
    elif edit_ev:
        group = ("cold_edit" if match == "cold" else "other_edit") if match is not None else "uncertain"
    elif manual_ev: group = "manual" if not posted.get(rid) and not by_parent.get(pid) else "uncertain"
    else: group = "uncertain"
    topic, intent = _labels(node) if group in ("cold_edit", "other_edit", "manual") else (None, None)
    return (created, group, topic, intent, bands, sup), row_created


def _join(obs, *, replies, rows, nodes, approvals):
    by_posted, by_parent = _cards(replies)
    row_idx, row_bad = {}, set()
    for raw, value in (rows.items() if isinstance(rows, dict) else ()):
        rid = _cid(raw)
        if rid is None: continue
        if rid in row_idx: row_bad.add(rid)
        else: row_idx[rid] = value
    node_idx, node_dupe = {}, set()
    for node in (nodes if isinstance(nodes, (list, tuple)) else ()):
        if not isinstance(node, dict) or node.get("type") != "voice_sample": continue
        nid = node.get("id")
        if not isinstance(nid, str) or not nid.startswith("voice:"): continue
        rid = _cid(nid[6:])
        if rid is not None:
            if rid in node_idx: node_dupe.add(rid)
            else: node_idx[rid] = node
    approved = {rid for raw in (approvals if isinstance(approvals, (set, frozenset, list, tuple)) else ())
                if (rid := _cid(raw)) is not None}
    raw_samples = list(obs.samples())
    counts = {}
    for sample in raw_samples:
        if isinstance(sample, (tuple, list)) and len(sample) == 6:
            rid = _cid(sample[0])
            if rid is not None: counts[rid] = counts.get(rid, 0) + 1
    sample_by_rid, records = {}, []
    for sample in raw_samples:
        if not isinstance(sample, (tuple, list)) or len(sample) != 6: continue
        raw_rid, raw_pid, created, text, bands, sup = sample
        rid, pid = _cid(raw_rid), _cid(raw_pid)
        if rid is not None and counts.get(rid) == 1: sample_by_rid[rid] = sample
        if rid is not None and counts.get(rid, 0) > 1:
            records.append((created, "uncertain", None, None, bands, sup)); continue
        record, _ = _classify(obs, rid, pid, created, text, bands, sup, by_posted, by_parent,
                              row_idx, row_bad, node_idx, node_dupe, approved)
        records.append(record)
    cold_ids = sorted((rid for rid, infos in by_posted.items()
                       if any(i[1] == "cold" and i[2] for i in infos)),
                      key=lambda s: (len(s), s))
    cold = []
    for rid in cold_ids:
        infos = by_posted[rid]
        exact = (len(infos) == 1 and infos[0][1] == "cold" and infos[0][2]
                 and infos[0][0] is not None and infos[0][0] != rid)
        created, bands = None, {}
        if exact:
            card_pid, sample = infos[0][0], sample_by_rid.get(rid)
            if sample is not None:
                sample_pid, stamp, sample_bands = _cid(sample[1]), sample[2], sample[4]
                if sample_pid == card_pid and _aware(stamp) and isinstance(sample_bands, dict):
                    created, bands = stamp, sample_bands
            elif rid not in row_bad and counts.get(rid, 0) == 0:
                row = row_idx.get(rid)
                if isinstance(row, (tuple, list)) and len(row) >= 3:
                    stamp = utc(row[0])
                    if (_cid(row[1]) == card_pid and isinstance(row[2], str) and row[2].strip()
                            and stamp is not None and stamp <= obs.as_of): created = stamp
        cold.append((created, bands))
    return records, cold


def _join_selfcheck():
    as_of, t = utc("2026-12-23T13:00:00Z"), utc("2026-12-22T13:05:00Z")
    ts, later = "2026-12-22T13:05:00Z", "2026-12-22T14:00:00Z"
    bands, sup = {"under_2h": (as_of, {m: 10 for m in METRICS})}, (as_of, {m: 7 for m in METRICS})
    texts = ["cold edit", "other edit", "manual", "approved", "conflict",
             "collision", "manual card", "bad parent", "unverified", "bad labels"]
    samples = [(str(101 + i), str(1 + i), t, txt, bands if i == 0 else {}, sup if i == 0 else None)
               for i, txt in enumerate(texts)]
    cards = [{"tweet_id": str(i + 1), "posted_tweet_id": str(101 + i), "kind": "cold" if i == 0 else "other", "status": "posted"}
             for i in (0, 1, 3, 4, 7, 9)]
    cards += [{"tweet_id": "6", "posted_tweet_id": "106", "kind": "cold", "status": "posted"},
              {"tweet_id": "60", "posted_tweet_id": "106", "kind": "cold", "status": "posted"},
              {"tweet_id": "7", "posted_tweet_id": "999", "kind": "other", "status": "posted"}]
    for rid, pid in (("201", "20"), ("202", "21"), ("204", "22"), ("205", "23")):
        cards.append({"tweet_id": pid, "posted_tweet_id": rid, "kind": "cold", "status": "posted",
                      "created_at": "2020-01-01T00:00:00Z"})
    cards += [{"tweet_id": "24", "posted_tweet_id": "206", "kind": "cold", "status": "posted"},
              {"tweet_id": "24", "posted_tweet_id": "206", "kind": "cold", "status": "posted"},
              {"tweet_id": "25", "posted_tweet_id": "207", "kind": "other", "status": "posted"}]
    rows = {str(101 + i): (ts, str(1 + i), "@x " + txt) for i, txt in enumerate(texts)}
    rows.update({"201": (later, "20", "plain"), "202": (later, "29", "bad"),
                 "204": ("2026-12-24T00:00:00Z", "22", "future"),
                 "205": ("2026-12-22T15:00:00Z", "23", "row created")})

    def node(rid, pid, bucket, prov, verified=True, ctx=True, topics=("codex",), intent=LEAVES[0], parent=None):
        return {"id": "voice:" + rid, "type": "voice_sample", "parent": parent or pid,
                "verified": verified, "provenance": prov, "bucket": bucket,
                "parent_context": ctx, "topics": list(topics), "intent": intent}
    nodes = [node("101", "1", "EDITED_SUBSTANTIVE", "dashboard_edit"),
             node("102", "2", "EDITED_SUBSTANTIVE", "dashboard_edit", ctx=False),
             node("103", "3", "OFF_DASHBOARD_MANUAL", "manual_bundle", topics=("other",), intent=LEAVES[2]),
             node("105", "5", "EDITED_SUBSTANTIVE", "dashboard_edit"),
             node("106", "6", "EDITED_SUBSTANTIVE", "dashboard_edit"),
             node("107", "7", "OFF_DASHBOARD_MANUAL", "manual_bundle"),
             node("108", "8", "EDITED_SUBSTANTIVE", "dashboard_edit", parent="9"),
             node("109", "9", "OFF_DASHBOARD_MANUAL", "cardless_unconfirmed", verified=False),
             node("110", "10", "EDITED_SUBSTANTIVE", "dashboard_edit", topics=("bogus",), intent="bogus")]
    class Stub:
        def __init__(self, items): self.as_of, self._items = as_of, items
        def normalize(self, s): return s[3:].strip() if s.startswith("@x ") else s.strip()
        def samples(self): return list(self._items)

    assert all(hasattr(dt, name) for name in ("datetime", "timedelta", "timezone"))
    records, cold = _join(Stub(samples), replies=cards, rows=rows, nodes=nodes, approvals={"104", "105"})
    assert records[0] == (t, "cold_edit", "codex", LEAVES[0], bands, sup)
    assert records[1] == (t, "other_edit", None, None, {}, None)
    assert records[2] == (t, "manual", "other", LEAVES[2], {}, None)
    assert records[3] == (t, "unchanged", None, None, {}, None)
    for rec in records[4:9]: assert rec[1] == "uncertain" and rec[2:4] == (None, None)
    assert records[9] == (t, "other_edit", None, None, {}, None)
    assert cold == [(t, bands), (None, {}), (utc(later), {}), (None, {}), (None, {}),
                    (utc("2026-12-22T15:00:00Z"), {}), (None, {})]
    assert _join(Stub(samples), replies=cards, rows=rows, nodes=nodes, approvals={"104", "105"}) == (records, cold)

    def card(tid, pid, kind="other", status="posted"):
        return {"tweet_id": tid, "posted_tweet_id": pid, "kind": kind, "status": status}
    def join(items, cards_, rows_, nodes_=(), approvals_=()):
        return _join(Stub(items), replies=list(cards_), rows=rows_, nodes=list(nodes_), approvals=set(approvals_))
    frac = utc("2026-12-22T13:05:00.750Z")
    rec, cov = join([("111", "11", frac, "fraction", {}, None)], [card("11", "111", "cold")],
                    {"111": ("2026-12-22T13:05:00Z", "11", "fraction")},
                    [node("111", "11", "EDITED_SUBSTANTIVE", "dashboard_edit")])
    assert rec == [(frac, "cold_edit", "codex", LEAVES[0], {}, None)] and cov == [(frac, {})]
    off = utc("2026-12-22T13:05:01Z")
    b = {"under_2h": (as_of, {m: 5 for m in METRICS})}
    rec, cov = join([("112", "12", off, "discrepancy", b, None)], [card("12", "112", "cold")],
                    {"112": ("2026-12-22T13:05:00Z", "12", "discrepancy")},
                    [node("112", "12", "EDITED_SUBSTANTIVE", "dashboard_edit")])
    assert rec == [(off, "uncertain", None, None, b, None)] and cov == [(off, b)]
    assert join([], [card("13", "113", "cold", "draft")], {}) == ([], [])
    for c, rid in ((card("14", "114", "cold", "draft"), "114"),
                   ({"tweet_id": "15", "posted_tweet_id": "", "kind": "other"}, "115")):
        pid = c["tweet_id"]
        rec, cov = join([(rid, pid, t, "manual", {}, None)], [c],
                        {rid: (ts, pid, "manual")},
                        [node(rid, pid, "OFF_DASHBOARD_MANUAL", "manual_bundle")])
        assert rec[0][1] == "uncertain" and cov == []
    rec, _ = join([("116", "16", t, "approval", {}, None)], [], {"116": (ts, "16", "approval")}, [], {"116"})
    assert rec[0][1] == "uncertain"
    rec, _ = join([("117", "17", t, "approval", {}, None)], [card("18", "117")],
                  {"117": (ts, "17", "approval")}, [], {"117"})
    assert rec[0][1] == "uncertain"
    rec, _ = join([("118", "18", t, "approval", {}, None)], [card("18", "118"), card("18", "118")],
                  {"118": (ts, "18", "approval")}, [], {"118"})
    assert rec[0][1] == "uncertain"
    long_id = "9" * 26
    rec, cov = join([(long_id, "1", t, "long", {}, None)], [card("1", long_id, "cold")],
                    {long_id: (ts, "1", "long")}, [node(long_id, "1", "EDITED_SUBSTANTIVE", "dashboard_edit")])
    assert rec[0][1] == "uncertain" and cov == []


_A2Y_START = dt.datetime(2026, 12, 22, 13, 0, 0, tzinfo=dt.timezone.utc)
_A2Y_END = dt.datetime(2027, 1, 5, 13, 0, 0, tzinfo=dt.timezone.utc)
_A2Y_PERIODS = ("baseline", "in_period", "after_period", "unknown_date")
_A2Y_GROUPS = ("cold_edit", "other_edit", "manual", "unchanged", "uncertain")
_A2Y_VERIFIED = ("cold_edit", "other_edit", "manual")
_A2Y_BANDS = tuple(name for name, _hours in BANDS)
_A2Y_TOPICS = frozenset(ALIASES) | {"other"}
_A2Y_INTENTS = frozenset(LEAVES)


def _a2y_iso(v):
    return v.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def _a2y_period(created):
    c = utc(created)
    return "unknown_date" if c is None else "baseline" if c < _A2Y_START else "in_period" if c < _A2Y_END else "after_period"


def _a2y_count(v):
    return type(v) is int and v >= 0


def _a2y_snap(s):
    if not isinstance(s, (tuple, list)) or len(s) != 2:
        return None
    captured, counters = s
    return (captured, counters) if utc(captured) is not None and isinstance(counters, dict) else None


def _a2y_latest(bands):
    best = None
    for i, name in enumerate(_A2Y_BANDS):
        s = _a2y_snap(bands.get(name)) if isinstance(bands, dict) else None
        if s is not None:
            item = (utc(s[0]), i, s[1])
            if best is None or (item[0], item[1]) > (best[0], best[1]):
                best = item
    return best[2] if best is not None else None


def _a2y_metrics(counters_list):
    n = len(counters_list)
    out = {}
    for m in METRICS:
        good = [c.get(m) for c in counters_list if _a2y_count(c.get(m))]
        entry = {"known": len(good), "unknown": n - len(good), "total": sum(good) if good else None, "per_1k": None}
        if m != "impressions":
            pairs = [(c.get("impressions"), c.get(m)) for c in counters_list]
            pairs = [(i, v) for i, v in pairs if _a2y_count(i) and i > 0 and _a2y_count(v)]
            denom = sum(i for i, _ in pairs)
            entry["paired"] = len(pairs)
            if denom > 0:
                entry["per_1k"] = round(1000.0 * sum(v for _, v in pairs) / denom, 4)
        out[m] = entry
    return {"samples": n, "metrics": out}


def _a2y_rec(r):
    if not isinstance(r, (tuple, list)) or len(r) != 6:
        return None
    c, g, t, i, b, s = r
    return (c, g if g in _A2Y_GROUPS else "uncertain", t, i, b if isinstance(b, dict) else {}, s)


def _a2y_cold(cold, as_of):
    cov = {}
    for name, hours in BANDS:
        eligible = sum(1 for c, _b in cold if utc(c) is not None and as_of - utc(c) >= dt.timedelta(hours=hours))
        sampled = sum(1 for _c, b in cold if isinstance(b, dict) and _a2y_snap(b.get(name)) is not None)
        missing = max(0, eligible - sampled)
        label = "none" if not eligible else "missing" if not sampled else "sparse" if sampled < eligible or sampled < 5 else "complete"
        cov[name] = {"eligible": eligible, "sampled": sampled, "missing": missing, "label": label}
    observed = sum(1 for _c, b in cold if isinstance(b, dict) and any(_a2y_snap(b.get(n)) is not None for n in _A2Y_BANDS))
    return {"cards": len(cold), "observed": observed, "unobserved": len(cold) - observed, "by_band": cov}


def _a2y_block(rows):
    by_band = {}
    for name in _A2Y_BANDS:
        counters = [s[1] for r in rows for s in [_a2y_snap(r[4].get(name))] if s is not None]
        by_band[name] = _a2y_metrics(counters)
    overall = [c for r in rows for c in [_a2y_latest(r[4])] if c is not None]
    return {"samples": len(rows), "by_band": by_band, "overall": _a2y_metrics(overall)}


def _a2y_context(rows, index, allowed):
    rows = [r for r in rows if r[1] in _A2Y_VERIFIED and r[2] is not None and r[3] is not None]
    by_band = {}
    for name in _A2Y_BANDS:
        buckets = {}
        for r in rows:
            key = r[index]
            s = _a2y_snap(r[4].get(name)) if key in allowed else None
            if s is not None:
                buckets.setdefault(key, []).append(s[1])
        by_band[name] = {k: _a2y_metrics(v) for k, v in sorted(buckets.items())}
    buckets = {}
    for r in rows:
        key = r[index]
        c = _a2y_latest(r[4]) if key in allowed else None
        if c is not None:
            buckets.setdefault(key, []).append(c)
    return {"by_band": by_band, "overall": {k: _a2y_metrics(v) for k, v in sorted(buckets.items())}}


def _a2y_period_report(rows, cold, as_of):
    groups = {g: 0 for g in _A2Y_GROUPS}
    for r in rows:
        groups[r[1]] += 1
    verified = {g: _a2y_block([r for r in rows if r[1] == g]) for g in _A2Y_VERIFIED}
    verified["combined"] = _a2y_block([r for r in rows if r[1] in _A2Y_VERIFIED])
    return {
        "samples": len(rows),
        "groups": groups,
        "manual_coverage": {"observed": groups["manual"], "unobserved": None},
        "cold_coverage": _a2y_cold(cold, as_of),
        "verified_metrics": verified,
        "topic_summaries": _a2y_context(rows, 2, _A2Y_TOPICS),
        "intent_summaries": _a2y_context(rows, 3, _A2Y_INTENTS),
    }


def _a2y_supplemental(rows):
    by_group = {g: 0 for g in _A2Y_VERIFIED}
    by_period = {k: 0 for k in _A2Y_PERIODS}
    counters = []
    for r in rows:
        s = _a2y_snap(r[5]) if r[1] in _A2Y_VERIFIED else None
        if s is not None:
            period = _a2y_period(r[0])
            by_period[period] += 1
            if period in ("baseline", "in_period"):
                by_group[r[1]] += 1
                counters.append(s[1])
    return {"verified_samples": len(counters), "by_group": by_group, "by_period": by_period, "metrics": _a2y_metrics(counters)}


def _a2y_build(as_of, records, cold, gaps):
    clock = utc(as_of)
    if clock is None:
        raise ValueError("invalid export clock")
    rows = [r for r in (_a2y_rec(item) for item in records) if r is not None]
    cold_items = [(item[0], item[1] if isinstance(item[1], dict) else {}) for item in cold if isinstance(item, (tuple, list)) and len(item) == 2]
    rec_buckets = {key: [] for key in _A2Y_PERIODS}
    for record in rows:
        rec_buckets[_a2y_period(record[0])].append(record)
    cold_buckets = {key: [] for key in _A2Y_PERIODS}
    for item in cold_items:
        cold_buckets[_a2y_period(item[0])].append(item)
    totals = {key: {"samples": len(rec_buckets[key]), "cold_cards": len(cold_buckets[key])} for key in _A2Y_PERIODS}
    return {
        "as_of": _a2y_iso(clock),
        "period": {"start": _a2y_iso(_A2Y_START), "end": _a2y_iso(_A2Y_END), "end_exclusive": True, "review_due": clock >= _A2Y_END},
        "unavailable": {"follows": None, "profile_visits": None, "follower_conversion": None, "like_follow_pairs": None},
        "gaps": dict(sorted((gaps or {}).items())),
        "totals": totals,
        "baseline": _a2y_period_report(rec_buckets["baseline"], cold_buckets["baseline"], clock),
        "in_period": _a2y_period_report(rec_buckets["in_period"], cold_buckets["in_period"], clock),
        "supplemental": _a2y_supplemental(rows),
    }


def _a2y_atomic(path, text):
    target = Path(path)
    fd, tmp = tempfile.mkstemp(prefix=".reply-outcomes-", suffix=".tmp", dir=str(target.parent))
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            fd = None
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, target)
    except BaseException:
        if fd is not None:
            os.close(fd)
        os.unlink(tmp)
        raise


class Outcomes(Observations):
    def write(self, path, *, replies, rows, nodes, approvals):
        records, cold = _join(self, replies=replies, rows=rows, nodes=nodes, approvals=approvals)
        payload = _a2y_build(self.as_of, records, cold, self.gaps)
        text = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False) + "\n"
        _a2y_atomic(Path(path), text)
        totals = payload["totals"]
        in_period = payload["in_period"]
        verified_samples = in_period["verified_metrics"]["combined"]["samples"]
        observed_cold = in_period["cold_coverage"]["observed"]
        return (
            f"outcomes as_of={payload['as_of']} baseline_samples={totals['baseline']['samples']} "
            f"baseline_cold={totals['baseline']['cold_cards']} period_samples={totals['in_period']['samples']} "
            f"period_cold={totals['in_period']['cold_cards']} period_verified_samples={verified_samples} "
            f"period_observed_cold={observed_cold} "
            f"excluded_samples={totals['after_period']['samples']} "
            f"excluded_cold={totals['after_period']['cold_cards']} "
            f"unknown_samples={totals['unknown_date']['samples']} "
            f"unknown_cold={totals['unknown_date']['cold_cards']} "
            f"review_due={str(payload['period']['review_due']).lower()} gaps={sum(payload['gaps'].values())}"
        )


def selfcheck():
    observations_selfcheck()
    _join_selfcheck()
    with tempfile.TemporaryDirectory() as td:
        req_dir = Path(td)
        os.chmod(req_dir, 0o700)
        out = Outcomes("2026-12-23T13:00:00Z", req_dir=req_dir, normalize=lambda s: s.strip())
        assert isinstance(out, Observations) and out.as_of == utc("2026-12-23T13:00:00Z")
        assert [_a2y_period(x) for x in (None, "2026-12-22T12:59:59Z", "2026-12-22T13:00:00Z", "2027-01-05T12:59:59Z", "2027-01-05T13:00:00Z")] == ["unknown_date", "baseline", "in_period", "in_period", "after_period"]

        def c(imp, likes, reposts=None, saves=0, quotes=0, replies=0):
            return {"impressions": imp, "likes": likes, "reposts": reposts, "saves": saves, "quotes": quotes, "replies": replies}

        a = ("2026-12-22T14:00:00Z", "cold_edit", "agents", LEAVES[0], {"under_2h": (utc("2026-12-22T15:00:00Z"), c(100, 5, 1, 2)), "2_to_24h": (utc("2026-12-23T12:00:00Z"), c(150, 7, None, 2, 0, 1))}, (utc("2026-12-22T15:30:00Z"), c(120, 6, 0, 2)))
        b = ("2026-12-21T13:00:00Z", "manual", "models", LEAVES[1], {"under_2h": (utc("2026-12-21T14:00:00Z"), c(50, 2, 0, 1, None))}, (utc("2026-12-21T15:00:00Z"), c(60, 3, 0, 1)))
        u = ("2026-12-22T14:00:00Z", "unchanged", None, None, {"under_2h": (utc("2026-12-22T15:00:00Z"), c(10, 1, 0))}, (utc("2026-12-22T15:30:00Z"), c(10, 1, 0)))
        d = ("2026-12-22T14:00:00Z", "other_edit", None, None, {"under_2h": (utc("2026-12-22T15:00:00Z"), c(0, 1, 1))}, None)
        cold = [("2026-12-22T14:00:00Z", {"under_2h": (utc("2026-12-22T15:00:00Z"), c(1, 0))}), ("2026-12-22T14:00:00Z", {}), ("2026-12-22T13:00:00Z", {}), ("2026-12-20T13:00:00Z", {"under_2h": (utc("2026-12-20T14:00:00Z"), c(1, 0))}), ("2027-01-05T13:00:00Z", {}), (None, {})]
        report = _a2y_build("2026-12-23T13:00:00Z", [a, b, u, d], cold, {"row_invalid": 2})
        assert report["period"]["review_due"] is False and report["period"]["end_exclusive"] is True
        assert all(v is None for v in report["unavailable"].values()) and len(report["unavailable"]) == 4
        assert report["gaps"] == {"row_invalid": 2}
        assert report["totals"] == {"baseline": {"samples": 1, "cold_cards": 1}, "in_period": {"samples": 3, "cold_cards": 3}, "after_period": {"samples": 0, "cold_cards": 1}, "unknown_date": {"samples": 0, "cold_cards": 1}}
        p = report["in_period"]
        assert p["groups"] == {"cold_edit": 1, "other_edit": 1, "manual": 0, "unchanged": 1, "uncertain": 0}
        assert p["manual_coverage"] == {"observed": 0, "unobserved": None}
        cov = p["cold_coverage"]
        assert (cov["cards"], cov["observed"], cov["unobserved"]) == (3, 1, 2)
        assert cov["by_band"]["under_2h"]["eligible"] == 3 and cov["by_band"]["under_2h"]["label"] == "sparse"
        assert cov["by_band"]["24_to_48h"] == {"eligible": 1, "sampled": 0, "missing": 1, "label": "missing"}
        assert cov["by_band"]["48h_plus"]["label"] == "none"
        vm = p["verified_metrics"]["combined"]["overall"]["metrics"]
        assert vm["likes"] == {"known": 2, "unknown": 0, "total": 8, "paired": 1, "per_1k": 46.6667}
        assert vm["reposts"] == {"known": 1, "unknown": 1, "total": 1, "paired": 0, "per_1k": None}
        assert p["verified_metrics"]["other_edit"]["overall"]["metrics"]["impressions"]["total"] == 0
        assert report["baseline"]["verified_metrics"]["manual"]["overall"]["metrics"]["likes"]["total"] == 2
        ts = p["topic_summaries"]
        assert list(ts["overall"]) == ["agents"] and ts["by_band"]["under_2h"]["agents"]["metrics"]["likes"]["total"] == 5
        assert p["intent_summaries"]["overall"][LEAVES[0]]["metrics"]["likes"]["total"] == 7
        sup = report["supplemental"]
        assert sup["verified_samples"] == 2 and sup["by_group"] == {"cold_edit": 1, "other_edit": 0, "manual": 1}
        assert sup["by_period"] == {"baseline": 1, "in_period": 1, "after_period": 0, "unknown_date": 0}
        assert sup["metrics"]["metrics"]["likes"]["total"] == 9
        after_pub = ("2027-01-05T13:00:00Z", "manual", None, None, {}, (utc("2027-01-05T14:30:00Z"), c(25, 3)))
        late_read = ("2026-12-23T10:00:00Z", "cold_edit", None, None, {}, (utc("2027-01-10T00:00:00Z"), c(90, 5)))
        r2 = _a2y_build("2027-01-06T13:00:00Z", [after_pub, late_read], [], {})
        s2 = r2["supplemental"]
        assert r2["period"]["review_due"] is True
        assert s2["verified_samples"] == 1 and s2["metrics"]["metrics"]["likes"]["total"] == 5
        assert s2["by_group"] == {"cold_edit": 1, "other_edit": 0, "manual": 0}
        assert s2["by_period"] == {"baseline": 0, "in_period": 1, "after_period": 1, "unknown_date": 0}
        assert _a2y_build("2027-01-05T13:00:00Z", [], [], {})["period"]["review_due"] is True
        t1 = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        t2 = json.dumps(_a2y_build("2026-12-23T13:00:00Z", [a, b, u, d], cold, {"row_invalid": 2}), sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        assert t1 == t2
        target = req_dir / "report.json"
        _a2y_atomic(target, "one\n")
        assert target.read_text() == "one\n" and (os.stat(target).st_mode & 0o777) == 0o600
        _a2y_atomic(target, t1 + "\n")
        assert target.read_text() == t1 + "\n" and (os.stat(target).st_mode & 0o777) == 0o600
        before = sorted(os.listdir(req_dir))
        bad = req_dir / "not-file"
        bad.mkdir()
        try:
            _a2y_atomic(bad, "x\n")
            raise AssertionError("directory target accepted")
        except OSError:
            pass
        assert sorted(os.listdir(req_dir)) == sorted(before + ["not-file"])
        summary = out.write(target, replies=[], rows={}, nodes=[], approvals=set())
        assert isinstance(summary, str) and "\n" not in summary
        assert "period_verified_samples=0 period_observed_cold=0" in summary
        assert "excluded_samples=0 excluded_cold=0" in summary
        assert "unknown_samples=0 unknown_cold=0" in summary
        empty = json.loads(target.read_text())
        assert empty["period"]["review_due"] is False and empty["totals"]["in_period"]["samples"] == 0
        assert (os.stat(target).st_mode & 0o777) == 0o600
