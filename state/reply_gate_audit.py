"""Read-only post-import comparison. A prior PASS for different text never counts."""

import argparse, datetime as dt, json, re, time
from reply_gate_runner import AUDIT, STORE, digest, gh, records
from reply_learn import export


def audit(cards, events, start, store=STORE):
    valid = {}
    for event in events:
        if event["status"] == "PASS":
            valid.setdefault((event["tweet_id"], event["draft_hash"]), []).append(event)
    for c in cards:
        if c["kind"] != "cold" or c["draft_model"] != "grok:vps-cos":
            continue
        posted = dt.datetime.fromisoformat(c["draft_at"]).timestamp()
        if posted < start:
            continue
        tid = c["tweet_id"]
        for event in valid.get((tid, digest(c["draft_text"])), []):
            if not 0 <= posted - int(event["at"]) <= 86400:
                continue
            h = event["reply_hash"]
            if not re.fullmatch("[a-f0-9]{64}", h):
                continue
            try:
                ctx = gh.read(store / (h + ".context"))
                rec = ctx["receipt"]
                item = ctx["item"]
                if digest(ctx) != event["seal"] or rec["reply_hash"] != h or gh.reply_hash(item) != h:
                    continue
                if (
                    item["tweet_id"] != tid
                    or item["draft"] != c["draft_text"]
                    or rec["A"] != "PASS"
                    or rec["model"] != gh.MODEL
                ):
                    continue
                if not 0 <= posted - int(rec["at"]) <= 86400:
                    continue
                for stage in gh.CHECKS:
                    gh.validate(stage, rec[stage], item["draft"])
                break
            except (ValueError, TypeError, KeyError, OSError):
                continue
        else:
            yield tid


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
        data = export(
            min("2026-11-10", dt.datetime.fromtimestamp(start, dt.timezone.utc).date().isoformat())
        )
        bad = list(audit(data["replies"], records() if AUDIT.exists() else [], start))
        print(json.dumps(dict(bypasses=bad)))
        raise SystemExit(int(bool(bad)))
