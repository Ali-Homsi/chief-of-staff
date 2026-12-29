"""Certify a cold batch in order. Dry runs never write a usable certificate."""

import datetime as dt
import argparse, concurrent.futures, io, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path
from reply_graph import ROOT, RULES, query, digest, active_context

sys.path.insert(0, str(RULES))
import reply_gate_hash as gh

AUDIT = ROOT / "state/reply-gate-audit.jsonl"
STORE = ROOT / "state/reply-receipts"


def pi_json(prompt, data):
    pi = next(
        str(p) for p in sorted((Path.home() / ".nvm/versions/node").glob("*/bin/pi"), reverse=True)
    )
    with tempfile.TemporaryDirectory() as tmp:
        result = subprocess.run(
            [
                pi,
                "--no-session",
                "--no-tools",
                "--no-mcp",
                "--no-context-files",
                "--no-extensions",
                "--no-skills",
                "--model",
                gh.MODEL,
                "--system-prompt",
                prompt,
                "-p",
            ],
            cwd=tmp,
            input=json.dumps(data, ensure_ascii=False),
            text=True,
            capture_output=True,
            timeout=180,
            env={**{k:v for k,v in os.environ.items() if k not in
                    ("REPLY_GATE_KEY_FILE", "NODE_OPTIONS", "NODE_PATH", "PI_CODING_AGENT_DIR")},
                 "PATH": str(Path(pi).parent) + ":/usr/bin:/bin"},
        )
    if result.returncode:
        raise ValueError(f"pi exit {result.returncode}")
    return json.loads(
        result.stdout.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    )


def filler_warning(text):
    matches = list(re.finditer(r"\b(?:just|really|actually|basically|literally|honestly|simply|truly|kind of|sort of)\b", text, re.I))
    if len(matches) >= 2 and all(re.search(r"\w", text[a.end():b.start()]) for a,b in zip(matches,matches[1:])):
        return "Separated fillers: check spoken rhythm in context."


def payload(stage, item, c, tones):
    data = dict(parent=c["text"], draft=item["draft"])
    if stage == "B":
        if c.get("rejected"):
            data["rejected"] = c["rejected"]
        data.update(
            reply_author="Ali_Homsi",
            parent_author=c.get("author"),
            quoted=c.get("quoted"),
            intent=item["intent"],
            context=item["context_pack"],
            facts=item["facts"],
            thread=tones.get(item["tweet_id"], {}).get("replies", []),
        )
    if filler_warning(item["draft"]):
        data["rhythm_warning"] = filler_warning(item["draft"])
    return data


def review(stage, data):
    shape = {
        "checks": {
            k: dict(status="PASS or FAIL", evidence="exact draft excerpt", reason="distinct explanation specific to this check")
            for k in gh.CHECKS[stage]
        }
    }
    if stage == "C":
        shape["weakest_phrase"] = "exact draft excerpt"
    prompt = (
        next(RULES.glob("gate-" + stage.lower() + "-reply-*.md")).read_text()
        + "\nRequired shape "
        + json.dumps(shape)
    )
    return pi_json(prompt, data)


def _parent(c):
    return {k: c.get(k) for k in ("tweet_id", "author", "text", "quoted", "replies")}


def capture(c, entry, kind, when, bundle=None):
    body = dict(entry, tweet_id=c["tweet_id"], evidence_type=kind, read_at=when,
                bundle_id=bundle, parent_hash=digest(_parent(c)))
    return gh.signed("tone", dict(body, snapshot_hash=digest(body)))


def check_hand_read(tone):
    def meaningful(value, minimum):
        if not isinstance(value, str):
            return False
        letters = "".join(ch for ch in value.casefold() if ch.isalnum())
        return (len(letters) >= minimum and len(set(letters)) > 1
                and letters not in {"unknown", "placeholder", "test", "tbd", "none", "na"})

    samples = tone.get("replies")
    count = tone.get("replies_on_post")
    direction = tone.get("direction")
    if (type(count) is not int or not isinstance(samples, list) or not 0 < len(samples) <= count
            or not meaningful(tone.get("reader"), 2) or not meaningful(direction, 6)
            or len(re.findall(r"[^\W\d_]{2,}", direction)) < 2
            or any(not isinstance(r, dict) or not meaningful(r.get("text"), 3) for r in samples)):
        raise ValueError("incomplete hand read")


def check_tone(c, tones):
    tid = c["tweet_id"]
    tone = gh.authenticate("tone", tones.get(tid, {}))
    if (tone.pop("snapshot_hash", None) != digest(tone) or tone.get("tweet_id") != tid
            or tone.get("parent_hash") != digest(_parent(c)) or tone.get("unread")
            or type(c["replies"]) is not int or c["replies"] < 0
            or tone.get("replies_on_post") != c["replies"]):
        raise ValueError("missing or mismatched thread snapshot")
    kind = tone["evidence_type"]
    meta = tones.get("_meta", {})
    if kind == "bundle":
        if (not tone["bundle_id"] or tone["bundle_id"] != meta.get("bundle_id")
                or tone["read_at"] != meta.get("fetched_at")):
            raise ValueError("wrong tone bundle")
    elif kind == "authorized_hand_read":
        check_hand_read(tone)
        if meta.get("bundle_id"):
            raise ValueError("incomplete hand read")
    elif kind != "search" or meta.get("bundle_id"):
        raise ValueError("unknown thread source")
    at = dt.datetime.fromisoformat(tone["read_at"])
    if not at.tzinfo or not 0 <= time.time() - at.timestamp() <= 43200:
        raise ValueError("refresh thread snapshot")
    samples = tone["replies"]
    if bool(c["replies"]) != bool(samples) or not isinstance(samples, list):
        raise ValueError("reply count mismatch")
    ids = set()
    for r in samples:
        rid = r.get("id")
        if (not isinstance(rid, str) or not re.fullmatch(r"[0-9]+", rid)
                or rid == tid or rid in ids or r.get("direct") is not True
                or not isinstance(r.get("text"), str) or not r["text"].strip()):
            raise ValueError("missing direct reply evidence")
        ids.add(rid)
    return samples


def bind(d, c, tones):
    tid = d["tweet_id"]
    if c["tweet_id"] != tid or c.get("holds") or not c["text"].strip():
        raise ValueError("parent mismatch or held")
    if d["draft"] != d["draft"].strip() or "\r" in d["draft"]:
        raise ValueError("normalize draft first")
    samples = check_tone(c, tones)
    tone = tones[tid]
    pack = query(c, samples)
    proof = digest(
        [
            tid,
            c["text"],
            c.get("author"),
            c.get("quoted"),
            c["replies"],
            c.get("redraft", False),
            c.get("rejected", []),
            tones.get("_meta", {}),
            tone,
        ]
    )
    for key, value in dict(**pack, tone_proof_hash=proof).items():
        if key in d and d[key] != value or key in c and c[key] != value:
            raise ValueError("stale " + key)
    return dict(d, **pack, tone_proof_hash=proof, cold=True)


def gate_a(items, cands, tones):
    with tempfile.TemporaryDirectory() as tmp:
        paths = [Path(tmp) / name for name in ("drafts.json", "candidates.json", "tones.json")]
        for p, obj in zip(paths, [{"items": items}, {"candidates": cands}, tones]):
            p.write_text(json.dumps(obj))
        r = subprocess.run(
            ["bash", RULES / "gate-replies.sh", *paths[:2], "--gate-a-only", "--tone-file", paths[2]],
            text=True,
            capture_output=True,
        )
        if r.returncode:
            raise ValueError((r.stdout + r.stderr).strip())


def _event(item, status, **fields):
    event = dict(tweet_id=item["tweet_id"], draft_hash=digest(item["draft"]),
                 reply_hash=gh.reply_hash(item), status=status, at=time.time(), **fields)
    line = (json.dumps(gh.signed("audit", event), allow_nan=False) + "\n").encode()
    with gh.opened(AUDIT, append=True) as f:
        if f.write(line) != len(line):
            raise OSError("incomplete audit write")
        os.fsync(f.fileno())


def _mechanics(drafts, candidates, tones, dry=False):
    items = []
    by_id = {}
    try:
        by_id = {c["tweet_id"]: c for c in candidates}
        for d in drafts:
            items.append(bind(d, by_id[d["tweet_id"]], tones))
        if not items or len(candidates) != len(by_id) or len({d["tweet_id"] for d in drafts}) != len(drafts):
            raise ValueError("empty batch or duplicate ids")
        gate_a(items, candidates, tones)
        return items
    except Exception as exc:
        if not dry:
            for index, draft in enumerate(drafts):
                if index < len(items):
                    bound = items[index]
                else:
                    # An invalid tone file may prevent rebinding a previously certified draft.
                    try:
                        gh.reply_hash(draft)
                        bound = draft
                    except (KeyError, ValueError, TypeError):
                        try:
                            bound = lookup(draft["tweet_id"], draft["draft"])["item"]
                        except (OSError, KeyError, ValueError, TypeError):
                            continue  # no canonical certificate to revoke
                _event(bound, "FAIL", stage="A")
        raise ValueError("A: " + str(exc)) from exc


def _review_bound(item, c, tones, folder):
    h = gh.reply_hash(item)
    rec = dict(reply_hash=h, model=gh.MODEL, at=time.time(), A="PASS")
    stage = "B"
    try:
        for stage in ("B", "C"):
            rec[stage] = review(stage, payload(stage, item, c, tones))
            gh.validate(stage, rec[stage], item["draft"])
        receipt = gh.signed("receipt", rec)
        data = dict(item=item, candidate=c, tones=tones, receipt=receipt)
        for dest in {STORE, Path(folder)}:
            gh.write(dest / (h + ".json"), receipt)
        gh.write(STORE / (digest(data) + ".context"), data)
        _event(item, "PASS", seal=digest(data), stamp=stamp(item))
    except Exception as exc:
        _event(item, "FAIL", stage=stage)
        raise ValueError(f"{stage}: {exc}") from exc


def certify(item, c, tones, folder, *, dry=False):
    bound, = _mechanics([item], [c], tones, dry)
    if dry:
        return "A PASS (dry)"
    _review_bound(bound, c, tones, folder)
    return "A+B+C PASS"


def run(drafts, candidates, tones, folder, workers=6, dry=False):
    items = _mechanics(drafts, candidates, tones, dry)
    by_id = {c["tweet_id"]: c for c in candidates}

    def one(item):
        tid = item["tweet_id"]
        try:
            if not dry:
                evidence = {k:v for k,v in tones.items() if k in ("_meta", tid)}
                _review_bound(item, by_id[tid], evidence, folder)
            print(tid, "A PASS (dry)" if dry else "A+B+C PASS")
            return True
        except ValueError as exc:
            print(tid, "FAIL", str(exc))
            return False

    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        return all(list(pool.map(one, items)))


def _audit_records(f):
    with io.BufferedReader(f) as reader:
        for line in reader:
            event = json.loads(line)
            if not isinstance(event, dict):
                raise ValueError("invalid audit record")
            yield gh.authenticate("audit", event)


def records():
    with gh.opened(AUDIT) as f:
        yield from _audit_records(f)


def latest(events):
    states = {}
    for event in events:
        # Append order breaks timestamp ties and survives wall clock corrections.
        states[event["reply_hash"]] = event
    return states


def lookup(tid, draft=None, *, certification=None):
    events = list(records())
    r = next((e for e in reversed(events) if e["status"] == "PASS" and e["tweet_id"] == tid
              and (draft is None or e["draft_hash"] == digest(draft))
              and (certification is None or e["reply_hash"] == certification)), None)
    if not r:
        raise ValueError("missing review audit for " + tid)
    h = r["reply_hash"]
    if not re.fullmatch("[a-f0-9]{64}", h) or latest(events)[h]["status"] != "PASS":
        raise ValueError("invalid or revoked review " + tid)
    data = context(STORE, r)
    return data


def _audit_version(f):
    st = os.fstat(f.fileno())
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def _audit_batch(requests):
    selected = {}
    states = {}
    with gh.opened(AUDIT) as f:
        version = _audit_version(f)
        for event in _audit_records(f):
            h = event["reply_hash"]
            status = event["status"]
            tid = event["tweet_id"]
            draft_hash = event["draft_hash"]
            if status not in ("PASS", "FAIL"):
                raise ValueError("invalid audit status")
            states[h] = status
            if status == "PASS" and tid in requests:
                wanted, certification = requests[tid]
                if draft_hash == wanted and (certification is None or h == certification):
                    selected[tid] = event
    # Keep the newest matching PASS even if its hash has since been revoked.
    return version, {tid: (event, states[event["reply_hash"]]) for tid, event in selected.items()}


def _audit_context(tid, matches):
    if tid not in matches:
        raise ValueError("missing review audit for " + tid)
    event, status = matches[tid]
    if not re.fullmatch("[a-f0-9]{64}", event["reply_hash"]) or status != "PASS":
        raise ValueError("invalid or revoked review " + tid)
    return context(STORE, event)


def _current_audit_version():
    with gh.opened(AUDIT) as f:
        return _audit_version(f)


def _confirm_audit_batch(requests, version, matches):
    if _current_audit_version() == version:
        return
    new_version, new_matches = _audit_batch(requests)
    if digest(new_matches) != digest(matches) or _current_audit_version() != new_version:
        raise ValueError("review audit changed during verification")


def context(store, r):
    h = r["reply_hash"]
    if not re.fullmatch("[a-f0-9]{64}", r["seal"]):
        raise ValueError("invalid seal")
    data = gh.read(store / (r["seal"] + ".context"))
    if digest(data) != r["seal"] or gh.reply_hash(data["item"]) != h:
        raise ValueError("audit seal mismatch")
    return data


def stamp(item):
    pack = item["context_pack"]
    return f"| v3:A+B+C [{item['intent']} | {len(pack['stances'])}s/{len(pack['rules'])}r]"


def verify_push(drafts, candidates, tones, folder):
    items = _mechanics(drafts, list(candidates.values()), tones)
    notes = {}
    for index, item in enumerate(items):
        tid = item["tweet_id"]
        receipt = gh.verify(folder, item)
        if index == 0:
            requests = {d["tweet_id"]: (digest(d["draft"]), gh.reply_hash(d)) for d in items}
            version, matches = _audit_batch(requests)
        data = _audit_context(tid, matches)
        if receipt != data["receipt"]:
            raise ValueError("unregistered receipt " + tid)
        notes[tid] = stamp(item)
    _confirm_audit_batch(requests, version, matches)
    return notes


def verify_envelope(doc):
    if not doc["items"] or len(set(i["tweet_id"] for i in doc["items"])) != len(doc["items"]):
        raise ValueError("empty or duplicate batch")
    requests = {i["tweet_id"]: (digest(i["draft"]), None) for i in doc["items"]}
    version, matches = _audit_batch(requests)
    items = []
    parents = []
    tones = {}
    for card in doc["items"]:
        data = _audit_context(card["tweet_id"], matches)
        c = data["candidate"]
        if card.get("redraft", False) is not c.get("redraft", False):
            raise ValueError("wrong submission mode")
        if not card.get("redraft") and any(
            c.get(k) != card.get(k) for k in ("text", "author", "quoted", "replies")
        ):
            raise ValueError("changed parent")
        item = data["item"]
        if card["draft"] != item["draft"]:
            raise ValueError("changed card")
        if gh.verify(STORE, item) != data["receipt"]:
            raise ValueError("receipt mismatch")
        if tones and tones.get("_meta") != data["tones"].get("_meta"):
            raise ValueError("mixed waves")
        items.append(item)
        parents.append(c)
        tones.update(data["tones"])
    _mechanics(items, parents, tones)
    certifications = {i["tweet_id"]: gh.reply_hash(i) for i in items}
    _confirm_audit_batch(requests, version, matches)
    return certifications


def redraft_context(row):
    c = dict(
        redraft=True,
        tweet_id=str(row["tweet_id"]),
        author=row["author"],
        text=row["text"],
        replies=row["replies"],
        quoted=json.loads(row["quoted"]) if row["quoted"] else None,
    )
    try:
        prior = lookup(c["tweet_id"], row["current_text"])
        tones = prior["tones"]
        check_tone(c, tones)
    except (OSError, ValueError):
        state = ROOT / "state"
        waves = [*state.glob("cold*/*tone*.json"), *state.glob("cold-replies-*.json")]
        for path in sorted(waves, reverse=True):
            wave = gh.read(path)
            if c["tweet_id"] in wave:
                tones = {k:v for k,v in wave.items() if k in ("_meta", c["tweet_id"])}
                try:
                    check_tone(c, tones)
                    break
                except ValueError:
                    continue
        else:
            raise ValueError("refresh tone proof for redraft")
    rejected = [row["current_text"]]
    history = ROOT / "state/redraft-log.jsonl"
    if history.exists():
        for line in history.read_text().splitlines():
            entry = json.loads(line)
            if entry["surface"] == "reply" and str(entry["target_id"]) == c["tweet_id"]:
                rejected.extend([entry["old_text"], entry["new_text"]])
    c["rejected"] = list(dict.fromkeys(t for t in rejected if t))
    samples = tones.get(c["tweet_id"], {}).get("replies", [])
    pack = query(c, samples)
    return c, tones, active_context(pack)


def redraft_check(c, tones, draft):
    from reply_learn import tokens

    if any(tokens(draft["draft"]) == tokens(old) for old in c["rejected"]):
        raise ValueError("repeated rejection")
    certify(dict(draft, tweet_id=c["tweet_id"]), c, tones, STORE)


def selfcheck():
    from unittest.mock import Mock, patch

    def refused(call, message):
        try:
            call()
        except ValueError as exc:
            assert message in str(exc), str(exc)
        else:
            raise AssertionError(message)

    def authenticate(domain, event):
        if domain == "audit" and event.get("unauthenticated"):
            raise ValueError("authentication failed")
        return event

    assert latest([dict(reply_hash="a", status=s) for s in ("PASS", "FAIL")])["a"]["status"] == "FAIL"
    with patch.object(gh, "authenticate", side_effect=authenticate) as auth:
        refused(lambda: check_tone(dict(tweet_id="123", replies=0), {}), "thread snapshot")
        with tempfile.TemporaryDirectory() as tmp:
            audit = Path(tmp).resolve() / "audit.jsonl"
            store = audit.parent / "receipts"
            receipts = {}

            def certified(tid, revision):
                item = dict(tweet_id=tid, draft="fixture " + tid, intent="fixture", facts=[],
                            context_pack=dict(stances=[], rules=[]),
                            graph_pack_hash=digest(revision), tone_proof_hash=digest(tid))
                h = gh.reply_hash(item)
                receipts[h] = {"fixture": h}
                data = dict(item=item, candidate=dict(tweet_id=tid), tones={}, receipt=receipts[h])
                seal = digest(data)
                gh.write(store / (seal + ".context"), data)
                return item, dict(tweet_id=tid, draft_hash=digest(item["draft"]), reply_hash=h,
                                  status="PASS", at=1, seal=seal)

            def lines(*events):
                return "".join(json.dumps(event) + "\n" for event in events).encode()

            def verified(folder, item):
                return receipts[gh.reply_hash(item)]

            old, old_pass = certified("101", 1)
            new, new_pass = certified("101", 2)
            other, other_pass = certified("102", 1)
            revoke = dict(new_pass, status="FAIL")
            unrelated = dict(revoke, tweet_id="103", reply_hash=digest("unrelated"))
            events = [old_pass, dict(old_pass, status="FAIL"), old_pass, other_pass, new_pass]
            baseline = lines(*events)
            doc = {"items": [new, other]}
            expected = {item["tweet_id"]: gh.reply_hash(item) for item in doc["items"]}
            candidates = {item["tweet_id"]: item for item in doc["items"]}

            def push():
                return verify_push([old, other], candidates, {}, store)

            def envelope():
                return verify_envelope(doc)

            def during_verification(change):
                def verify(folder, item):
                    if item["tweet_id"] == other["tweet_id"]:
                        change()
                    return verified(folder, item)
                return patch.object(gh, "verify", side_effect=verify)

            def append(tail):
                with audit.open("ab") as f:
                    f.write(tail)

            def replace(contents):
                replacement = audit.with_suffix(".new")
                replacement.write_bytes(contents)
                replacement.replace(audit)

            mechanics = Mock(side_effect=lambda items, *_: items)
            with (patch.dict(globals(), AUDIT=audit, STORE=store, _mechanics=mechanics),
                  patch.object(gh, "verify", side_effect=verified)):
                audit.write_bytes(baseline)
                auth.reset_mock()
                assert envelope() == expected
                assert auth.call_count == len(events)
                auth.reset_mock()
                assert push() == {item["tweet_id"]: stamp(item) for item in (old, other)}
                assert auth.call_count == len(events)

                append(lines(revoke))
                refused(envelope, "revoked review 101")
                refused(lambda: lookup("101", new["draft"]), "revoked review 101")
                assert lookup("101", old["draft"], certification=gh.reply_hash(old))["item"] == old

                with patch.object(gh, "verify", return_value={"mismatch": True}):
                    audit.write_bytes(baseline)
                    refused(push, "unregistered receipt")
                    refused(envelope, "receipt mismatch")

                for tail, message in ((b"{\n", "Expecting property name"),
                                      (b"[]\n", "invalid audit record"),
                                      (lines(dict(unrelated, status="unknown")), "invalid audit status"),
                                      (lines(dict(unrelated, unauthenticated=True)), "authentication failed")):
                    audit.write_bytes(baseline + tail)
                    refused(envelope, message)
                    audit.write_bytes(baseline)
                    with during_verification(lambda: append(tail)):
                        refused(envelope, message)

                audit.write_bytes(baseline)
                auth.reset_mock()
                mechanics.reset_mock()
                with during_verification(lambda: append(lines(unrelated))):
                    assert envelope() == expected
                assert auth.call_count == 2 * len(events) + 1
                assert mechanics.call_count == 1

                audit.write_bytes(baseline)
                with during_verification(lambda: append(lines(revoke))):
                    refused(envelope, "review audit changed during verification")

                audit.write_bytes(baseline)
                with during_verification(lambda: replace(lines(*events[:-1]))):
                    refused(envelope, "review audit changed during verification")

                audit.write_bytes(baseline)
                auth.reset_mock()
                with during_verification(lambda: replace(baseline)):
                    assert envelope() == expected
                assert auth.call_count == 2 * len(events)

                current_version = _current_audit_version

                def changing_version():
                    append(lines(unrelated))
                    return current_version()

                with patch.dict(globals(), _current_audit_version=changing_version):
                    refused(envelope, "review audit changed during verification")

    print("runner PASS")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for arg in ("drafts", "candidates", "tone-file", "gate-dir"):
        p.add_argument("--" + arg, type=Path)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--selfcheck", action="store_true")
    a = p.parse_args()
    if a.selfcheck:
        selfcheck()
    else:
        d = json.loads(a.drafts.read_text())
        c = json.loads(a.candidates.read_text())
        t = json.loads(a.tone_file.read_text())
        if c.get("bundle_id") and c["bundle_id"] != t.get("_meta", {}).get("bundle_id"):
            raise SystemExit("wrong tone bundle")
        raise SystemExit(
            0 if run(d["items"], c["candidates"], t, a.gate_dir or STORE, a.workers, a.dry_run) else 1
        )
