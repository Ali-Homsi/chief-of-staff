"""Read-only post-import comparison. A prior PASS for different text never counts."""

import argparse, datetime as dt, json, re, time
from reply_gate_runner import AUDIT, STORE, digest, gh, records, latest, context
from reply_learn import EXPORT
import importlib.util


def audit(cards, events, start, store=STORE):
    events = list(events)
    states = latest(events)
    history = {}
    # Stable order preserves append order for equal timestamps.
    for event in sorted(events, key=lambda e: e["at"]):
        history.setdefault(event["reply_hash"], []).append(event)
    for c in cards:
        if c["kind"] != "cold" or c.get("ingress") == "verified_ssh":
            continue
        tid = c["tweet_id"]
        if not c.get("draft_at"):
            yield tid
            continue
        posted = dt.datetime.fromisoformat(c["draft_at"]).timestamp()
        if posted < start:
            continue
        try:
            h = c["certification"]
            if states[h]["status"] != "PASS":
                raise ValueError("revoked")
            event = next(e for e in reversed(history[h]) if e["at"] <= posted)
            if (not re.fullmatch("[a-f0-9]{64}", h) or event["status"] != "PASS"
                    or event["tweet_id"] != tid or event["draft_hash"] != digest(c["draft_text"])
                    or not 0 <= posted - event["at"] <= 86400):
                raise ValueError("unverified import")
            ctx = context(store, event)
            item = ctx["item"]
            if (digest(ctx) != event["seal"] or gh.reply_hash(item) != h
                    or item["tweet_id"] != tid or item["draft"] != c["draft_text"]):
                raise ValueError("audit mismatch")
            gh.check_receipt(ctx["receipt"], item, posted)
        except (ValueError, TypeError, KeyError, OSError, StopIteration):
            yield tid


def imported(start):
    # The patched export reads every draft including superseded versions.
    spec = importlib.util.spec_from_file_location("local_export", EXPORT)
    api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)
    return api.cold_audit(api.DEFAULT_DB, dt.datetime.fromtimestamp(start, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--since", default="24h")
    p.add_argument("--selfcheck", action="store_true")
    a = p.parse_args()
    if a.selfcheck:
        assert list(
            audit(
                [
                    dict(
                        kind="cold",
                        draft_model="grok:vps-cos",
                        tweet_id="12345",
                        draft_at="2026-12-18T00:00:00Z",
                        draft_text="hi",
                    )
                ],
                [],
                0,
            )
        ) == ["12345"]
        print("audit PASS")
    else:
        if not re.fullmatch(r"[1-9]\d*[hd]", a.since):
            p.error("expected hours or days")
        start = time.time() - int(a.since[:-1]) * (3600 if a.since[-1] == "h" else 86400)
        bad = list(audit(imported(start), records() if AUDIT.exists() else [], start))
        print(json.dumps(dict(bypasses=bad)))
        raise SystemExit(int(bool(bad)))
