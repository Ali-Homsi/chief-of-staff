"""Certify a cold batch in order. Dry runs never write a usable certificate."""

import argparse, concurrent.futures, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from reply_graph import ROOT, RULES, query, digest

sys.path.insert(0, str(RULES))
import reply_gate_hash as gh

AUDIT = ROOT / "state/reply-gate-audit.jsonl"
STORE = ROOT / "state/reply-receipts"


def pi_json(prompt, data):
    pi = shutil.which("pi") or next(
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
            env=dict(os.environ, PATH=str(Path(pi).parent) + ":" + os.environ["PATH"]),
        )
    if result.returncode:
        raise ValueError(f"pi exit {result.returncode}")
    return json.loads(
        result.stdout.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    )


def review(stage, data):
    shape = {
        "checks": {
            k: dict(status="PASS or FAIL", evidence="exact draft excerpt", reason="why")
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


def bind(d, c, tones):
    tid = d["tweet_id"]
    if c["tweet_id"] != tid or c.get("holds") or not c["text"].strip():
        raise ValueError("parent mismatch or held")
    if d["draft"] != d["draft"].strip() or "\r" in d["draft"]:
        raise ValueError("normalize draft first")
    tone = tones.get(tid, {})
    samples = tone.get("replies", [])
    if type(c["replies"]) != int or c["replies"] < 0:
        raise ValueError("invalid reply count")
    if (
        tone.get("unread")
        or c["replies"]
        and (not samples or not all(isinstance(r, dict) and r.get("text", "").strip() for r in samples))
    ):
        raise ValueError("missing tone proof")
    if tone.get("replies_on_post", 0) > 0 and not c["replies"]:
        raise ValueError("conflicting reply count")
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


def certify(item, c, tones, folder, reviewer=review, dry=False):
    if any(p.is_symlink() for p in (folder.absolute(), *folder.absolute().parents, STORE, AUDIT)):
        raise ValueError("unsafe audit or receipt directory")
    h = gh.reply_hash(item)
    rec = dict(reply_hash=h, model=gh.MODEL, at=time.time(), A="PASS")
    stage = "A"
    try:
        if not dry:
            for stage in ("B", "C"):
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
                rec[stage] = reviewer(stage, data)
                gh.validate(stage, rec[stage], item["draft"])
            folder.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=folder, mode="w", delete=False) as f:
                json.dump(rec, f)
            os.replace(f.name, folder / (h + ".json"))
            gh.verify(folder, item)
        return "A PASS (dry)" if dry else "A+B+C PASS"
    except Exception as exc:
        raise ValueError(f"{stage}: {exc}") from exc


def append(event):
    # One O_APPEND write for each event, including parallel workers.
    line = (json.dumps(dict(event, at=time.time()), separators=(",", ":")) + "\n").encode()
    fd = os.open(AUDIT, os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    try:
        if os.write(fd, line) != len(line):
            raise OSError("incomplete audit write")
        os.fsync(fd)
    finally:
        os.close(fd)


def snapshot(item, c, tones, folder):
    rec = gh.verify(folder, item)
    h = gh.reply_hash(item)
    STORE.mkdir(exist_ok=True)
    data = dict(item=item, candidate=c, tones=tones, receipt=rec)
    if folder.resolve() != STORE.resolve():
        with tempfile.NamedTemporaryFile(dir=STORE, mode="w", delete=False) as f:
            json.dump(rec, f)
        os.replace(f.name, STORE / (h + ".json"))
    path = STORE / (h + ".context")
    with tempfile.NamedTemporaryFile(dir=STORE, mode="w", delete=False) as f:
        json.dump(data, f)
    os.replace(f.name, path)
    append(
        dict(
            tweet_id=item["tweet_id"],
            draft_hash=digest(item["draft"]),
            reply_hash=h,
            seal=digest(data),
            status="PASS",
            stamp=stamp(item),
        )
    )


def run(drafts, candidates, tones, folder, workers=6, dry=False):
    by_id = {c["tweet_id"]: c for c in candidates}
    if len(candidates) != len(by_id) or len({d["tweet_id"] for d in drafts}) != len(drafts):
        raise ValueError("duplicate ids")
    try:
        items = [bind(d, by_id[d["tweet_id"]], tones) for d in drafts]
        gate_a(items, candidates, tones)
    except Exception:
        if not dry:
            append(dict(status="FAIL", stage="A", ids=[d.get("tweet_id") for d in drafts]))
        raise

    def one(item):
        tid = item["tweet_id"]
        c = by_id[tid]
        evidence = {k: v for k, v in tones.items() if k in ("_meta", tid)}
        try:
            result = certify(item, c, evidence, folder, dry=dry)
            if not dry:
                snapshot(item, c, evidence, folder)
            print(tid, result)
            return True
        except Exception as e:
            if not dry:
                append(
                    dict(tweet_id=tid, reply_hash=gh.reply_hash(item), status="FAIL", stage=str(e)[:1])
                )
            print(tid, "FAIL", str(e))
            return False

    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        return all(list(pool.map(one, items)))


def records():
    if AUDIT.is_symlink():
        raise ValueError("unsafe audit")
    with AUDIT.open() as f:
        for line in f:
            yield json.loads(line)


def lookup(tid, draft=None):
    events = list(records())
    rows = [
        r
        for r in events
        if r["status"] == "PASS"
        and r["tweet_id"] == tid
        and (draft is None or r["draft_hash"] == digest(draft))
    ]
    if not rows:
        raise ValueError("missing review audit for " + tid)
    r = rows[-1]
    h = r["reply_hash"]
    if not re.fullmatch("[a-f0-9]{64}", h):
        raise ValueError("malformed audit id")
    if any(e.get("reply_hash") == h and e["status"] == "FAIL" and e["at"] >= r["at"] for e in events):
        raise ValueError("superseded by failed review " + tid)
    data = gh.read(STORE / (h + ".context"))
    if digest(data) != r["seal"] or gh.reply_hash(data["item"]) != h:
        raise ValueError("audit seal mismatch")
    return data


def stamp(item):
    pack = item["context_pack"]
    return f"| v3:A+B+C [{item['intent']} | {len(pack['stances'])}s/{len(pack['rules'])}r]"


def verify_push(drafts, candidates, tones, folder):
    items = [bind(d, candidates[d["tweet_id"]], tones) for d in drafts]
    gate_a(items, list(candidates.values()), tones)
    notes = {}
    for item in items:
        tid = item["tweet_id"]
        receipt = gh.verify(folder, item)
        data = lookup(tid, item["draft"])
        if receipt != data["receipt"]:
            raise ValueError("unregistered receipt " + tid)
        notes[tid] = stamp(item)
    return notes


def verify_envelope(doc):
    if not doc["items"] or len(set(i["tweet_id"] for i in doc["items"])) != len(doc["items"]):
        raise ValueError("empty or duplicate batch")
    items = []
    parents = []
    tones = {}
    for card in doc["items"]:
        data = lookup(card["tweet_id"], card["draft"])
        c = data["candidate"]
        if card.get("redraft", False) is not c.get("redraft", False):
            raise ValueError("wrong submission mode")
        if not card.get("redraft") and any(
            c.get(k) != card.get(k) for k in ("text", "author", "quoted", "replies")
        ):
            raise ValueError("changed parent")
        item = bind(data["item"], c, data["tones"])
        if card["draft"] != item["draft"] or not card["note"].endswith(stamp(item)):
            raise ValueError("changed card")
        if gh.verify(STORE, item) != data["receipt"]:
            raise ValueError("receipt mismatch")
        if tones and tones.get("_meta") != data["tones"].get("_meta"):
            raise ValueError("mixed waves")
        items.append(item)
        parents.append(c)
        tones.update(data["tones"])
    gate_a(items, parents, tones)


def redraft_context(row):
    c = dict(
        redraft=True,
        tweet_id=str(row["tweet_id"]),
        author=row["author"],
        text=row["text"],
        replies=row["replies"],
        quoted=json.loads(row["quoted"]) if row["quoted"] else None,
    )
    tones = {}
    if c["replies"]:
        try:
            prior = lookup(c["tweet_id"], row["current_text"])
        except (FileNotFoundError, ValueError):
            # Legacy cards can only use locally saved direct evidence for this parent.
            for path in sorted((ROOT / "state").glob("cold-*/tones.json"), reverse=True):
                wave = gh.read(path)
                if c["tweet_id"] in wave:
                    tones = {k: v for k, v in wave.items() if k in ("_meta", c["tweet_id"])}
                    break
            if not tones:
                raise ValueError("missing tone proof for redraft")
        else:
            if prior["candidate"]["text"] != c["text"]:
                raise ValueError("changed parent")
            tones = prior["tones"]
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
    instructions = "\n".join(
        p.read_text()
        for p in (
            RULES / "REPLY-ROUTER.md",
            RULES / "REPLY-VOICE.md",
            RULES / "intents" / (pack["intent"] + ".md"),
        )
    )
    return c, tones, instructions + "\n" + json.dumps(dict(**pack, thread=samples), ensure_ascii=False)


def redraft_check(c, tones, draft):
    from reply_learn import tokens

    if any(tokens(draft["draft"]) == tokens(old) for old in c["rejected"]):
        raise ValueError("repeated rejection")
    item = bind(dict(draft, tweet_id=c["tweet_id"]), c, tones)
    if not run([item], [c], tones, STORE):
        raise ValueError("review failed")
    return stamp(item)


def selfcheck():
    calls = []

    def mock(stage, data):
        calls.append(stage)
        if stage == "C":
            assert set(data) == {"parent", "draft"}
        return dict(
            checks={k: dict(status="PASS", reason="ok", evidence="test") for k in gh.CHECKS[stage]},
            weakest_phrase="test",
        )

    c = dict(tweet_id="12345", text="what broke?", replies=0)
    item = bind(dict(tweet_id="12345", draft="test", facts=[]), c, {})
    with tempfile.TemporaryDirectory() as tmp:
        certify(item, c, {}, Path(tmp), mock)
        assert calls == ["B", "C"]
        calls.clear()
        try:
            certify(dict(item, draft="changed"), c, {}, Path(tmp), mock)
        except ValueError:
            pass
        assert calls == ["B"]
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
