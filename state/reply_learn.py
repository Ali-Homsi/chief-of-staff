"""Local only. Fail on incomplete input rather than treating missing drafts as manual."""

import argparse, collections, datetime as dt, difflib, importlib.util, json, re, subprocess, sys, tempfile
from pathlib import Path
from reply_graph import ALIASES, LINKS, ROOT, GRAPH, topics, route, LEAVES, digest

HOME = Path.home() / "cos-agent"
EXPORT = Path.home() / "Repos/x-creation/scripts/grok_export.py"
START = "2026-11-10"


def export(since):
    data = json.loads(subprocess.check_output(["python3", "-B", str(EXPORT), "export", "--since", since]))
    if set(data["truncated"]) & {"own_posts", "replies"}:
        spec = importlib.util.spec_from_file_location("local_export", EXPORT)
        api = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(api)
        api.SECTIONS = ("own_posts", "replies")
        while True:
            api.ROW_CAP *= 2
            data = api.export(api.DEFAULT_DB, api.resolve_since(since))
            if not data["truncated"]:
                break
    return data


def strip(s):
    return re.sub(r"https?://t\.co/\S+", "", re.sub(r"^(?:\s*@\w+\s*)+", "", s)).strip()


def tokens(s):
    return re.findall(r"\w+", re.sub(r"['’]", "", strip(s).casefold()))


def classify(text, drafts):
    s = strip(text)
    words = tokens(s)
    if not words:
        return "UNCERTAIN", ""
    if not drafts:
        return "OFF_DASHBOARD_MANUAL", s
    keep = set(range(len(words)))
    for draft in drafts:
        old = tokens(draft)
        overlap = sum((collections.Counter(words) & collections.Counter(old)).values())
        if overlap >= 0.9 * len(words) or (overlap >= 0.9 * len(old) and len(words) - overlap < 3):
            return "UNCHANGED_APPROVAL", ""
        m = difflib.SequenceMatcher(None, old, words, autojunk=False)
        if (
            m.ratio() >= 0.9
            or difflib.SequenceMatcher(None, "".join(old), "".join(words)).ratio() >= 0.94
        ):
            return "UNCHANGED_APPROVAL", ""
        for _, j, n in m.get_matching_blocks():
            if n >= 2 or (n == len(old) == 1 and j == 0):
                keep.difference_update(range(j, j + n))
    spans = list(re.finditer(r"\w+(?:['’]\w+)*", s))
    parts = []
    for m in re.finditer("1{3,}", "".join("1" if i in keep else "0" for i in range(len(spans)))):
        part = s[spans[m.start()].start() : spans[m.end() - 1].end()]
        if (
            len(
                set(tokens(part))
                - set(
                    "haha lol yeah btw tbh imo lmao bro man thanks thank you just really so very".split()
                )
            )
            >= 3
        ):
            parts.append(part)
    return ("EDITED_SUBSTANTIVE", " ... ".join(parts)) if parts else ("UNCHANGED_APPROVAL", "")


def manual(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "manual_replies" and isinstance(v, list):
                yield from v
            elif isinstance(v, (dict, list)):
                yield from manual(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from manual(v)


CREDENTIAL = re.compile(
    r"\b(?:sk-|ghp_|xox[baprs]-)[\w-]{8,}|\bAKIA[0-9A-Z]{16}\b|"
    r"(?i:\bbearer\s+[\w.~+/=-]{8,}|\b(?:password|secret|(?:api[_ -]?)?key|token)\s*[:=]\s*['\"]?[^\s'\"]{8,})"
)
OPINION = re.compile(
    r"\b(?:i (?:don.t think|think|hate to say|prefer|disagree|believe|doubt|would argue)|"
    r"it looks like|nah i disagree|better than|worse than|too (?:expensive|harsh)|"
    r"overrated|underrated|should (?:be|have)|(?:is|are) (?:way |much |a )?"
    r"(?:better|worse|more complicated|bad|great|useless)|nerf(?:ed|ing)|"
    r"(?:kills|ruins|makes no sense|is worth|is a waste|needs to be))\b", re.I
)
GLOBAL = re.compile(r"\b(?:ever|never|always|stop it with|stop using|ban (?:this|such)|clear AI slop sign|all replies|from now on)\b", re.I)


def parent_texts(obj, *, manual_rows=None):
    if isinstance(obj, list):
        for v in obj:
            yield from parent_texts(v, manual_rows=manual_rows)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("parents", "threads", "tweets", "includes") or str(k).isdigit() or isinstance(v, (list, dict)):
                if str(k).isdigit() and isinstance(v, dict) and v.get("text"):
                    yield str(k), v["text"]
                if manual_rows is not None and k == "manual_replies" and isinstance(v, list):
                    # The manual walk yields these rows directly and skips their descendants.
                    manual_rows.extend(v)
                    yield from parent_texts(v)
                else:
                    yield from parent_texts(v, manual_rows=manual_rows)
        tid = obj.get("id") or obj.get("tweet_id")
        if tid and obj.get("text"):
            yield str(tid), obj["text"]


def sources(data, home=HOME, parents=None, verified=None, observer=None):
    rows = {}
    for f in sorted((home / "inbox/grok").glob("*.json")):
        doc = json.loads(f.read_text())
        if parents is None:
            manual_rows = manual(doc)
        else:
            manual_rows = []
            parents.update(parent_texts(doc, manual_rows=manual_rows))
        for r in manual_rows:
            if str(r.get("author_id")) != "471053515":
                continue
            for ref in r.get("referenced_tweets", []):
                if ref["type"] == "replied_to":
                    if verified is not None:
                        verified[r["id"]] = (ref["id"], strip(r["text"]), f.name)
                    rows[r["id"]] = (r["created_at"], ref["id"], r["text"])
        if observer is not None:
            observer(f.stem, doc)
    for r in data["own_posts"]:
        if r["is_reply"] and r["in_reply_to_tweet_id"]:
            rows[r["tweet_id"]] = (r["created_at"], r["in_reply_to_tweet_id"], r["text"])
    posted = {r["posted_tweet_id"]: r["tweet_id"] for r in data["replies"] if r["posted_tweet_id"]}
    for r in json.loads((home / "data/shadowban-check-20261213.json").read_text())["posts"] + json.loads(
        (home / "state/voice-5d-dec13.json").read_text()
    ):
        if r.get("category", "reply") == "reply" and (r.get("category") or r["text"].startswith("@")):
            rows.setdefault(r["id"], (r.get("date") or r["created_at"], posted.get(r["id"]), r["text"]))
    return rows


def history(data):
    cards = {r["tweet_id"]: r for r in data["replies"]}
    drafts = collections.defaultdict(list)
    steers = []
    edits = set()
    for id, r in cards.items():
        if r["draft_text"]:
            drafts[id].append(r["draft_text"])
        if (r["dismiss_note"] or "").strip():
            steers.append((r["draft_at"] or r["first_seen_at"], id, r["dismiss_note"]))
    for line in (HOME / "state/redraft-log.jsonl").read_text().splitlines():
        r = json.loads(line)
        if r["surface"] != "reply":
            continue
        id = str(r["target_id"])
        edits.add(id)
        drafts[id].extend(t for t in (r["old_text"], r["new_text"]) if t)
        if (r["instruction"] or "").strip():
            steers.append((r["at"], id, r["instruction"]))
    return cards, drafts, steers, edits


def clean(s):
    return re.sub(r"[\u2013\u2014]|-{2,}", ", ", s)


def _guarded_observer(outcomes, warn):
    failed = False

    def observe(stem, doc):
        nonlocal failed
        if failed:
            return
        try:
            outcomes.observe(stem, doc)
        except Exception:
            failed = True
            warn()

    return observe, lambda: failed


def sync(data, since):
    cards, drafts, steers, edits = history(data)
    nodes = []
    edges = []
    last = {}

    def add(kind, id, text, targets, **extra):
        n = dict(id=id, type=kind, text=clean(text), topics=targets, status="active", **extra)
        nodes.append(n)
        for t in targets:
            edges.append([id, "APPLIES_TO" if kind == "rule" else "ABOUT", t])
        return n

    for t in [*ALIASES, *LEAVES, "global", "other"]:
        add("entity" if t in ("codex", "grok", "claude", "pura", "deepseek", "t3") else "topic", t, t, [])
    for a, b in LINKS.items():
        edges.append([a, "IS_PART_OF", b])
    edges.extend([["hosting", "RELATED_TO", "t3"], ["agents", "RELATED_TO", "coding"]])
    pref = ROOT / "rules/reply-bot/learned-preferences.md"
    feedback = pref.read_text()
    if "Direct feedback and selection" not in feedback:
        feedback += (ROOT / "rules/archive/reply-rules-v2/learned-preferences.md").read_text()
    for anchor, scope, target, rule in [
        ("Blank Redraft", "global", "global", "Blank redraft rejects the whole thought for this card."),
        ("never ask a very general question", "global", "global", "No generic model behavior questions."),
        ("messenger", "intent", LEAVES[0], "Do not ask messengers for implementation details."),
        ("migration", "topic", "t3", "Give setup details only when relevant to the move."),
        ("F28 is disputed", "global", "global", "Avoid freelancing claims and F28."),
        ("model showcases", "topic", "models", "Skip model showcase previews."),
    ]:
        if anchor in feedback:
            add("rule", "preference:" + anchor, rule, [target], scope=scope)
    counts = collections.Counter()
    days = set()
    events = []
    rejects = []
    approvals = set()
    parents, verified, filtered = {}, {}, []
    outcomes = None
    observer = None
    observe_failed = None
    if since == START:
        try:
            from reply_outcomes import Outcomes

            outcomes = Outcomes(
                data["generated_at"],
                req_dir=HOME / "state/grok-requests",
                normalize=strip,
            )
        except Exception:
            print("warning: reply outcomes observer unavailable; report not replaced", file=sys.stderr)
        else:
            observer, observe_failed = _guarded_observer(
                outcomes,
                lambda: print(
                    "warning: reply outcomes observation failed; report not replaced",
                    file=sys.stderr,
                ),
            )
    rows = sources(data, parents=parents, verified=verified, observer=observer)
    for id, (time, p, s) in sorted(rows.items()):
        if time[:10] < max(since, START):
            continue
        days.add(time[:10])
        k, a = classify(s, drafts[p]) if p and (p not in cards or drafts[p]) else ("UNCERTAIN", "")
        counts[k] += 1
        if k == "UNCHANGED_APPROVAL":
            approvals.add(id)
        if not a:
            continue
        if k == "EDITED_SUBSTANTIVE":
            rejects.append(dict(parent=p, rejected=drafts[p], reply=id))
        if CREDENTIAL.search(a) or re.search(r"https?://", a):
            filtered.append((id, "credential" if CREDENTIAL.search(a) else "URL"))
            continue
        a = clean(a)
        parent = cards.get(p, {}).get("text") or parents.get(p, "")
        bundle = verified.get(id)
        confirmed = bundle and bundle[:2] == (p, strip(s))
        provenance = ("dashboard_edit" if k == "EDITED_SUBSTANTIVE" else
                      "manual_bundle" if confirmed else "cardless_unconfirmed")
        ts = topics(a) or topics(parent) or ["other"]
        add(
            "voice_sample",
            "voice:" + id,
            a,
            ts,
            parent=p,
            verified=provenance != "cardless_unconfirmed",
            provenance=provenance,
            bundle=bundle[2] if confirmed else None,
            parent_context=bool(parent),
            bucket=k,
            intent=route(parent or a),
            date=time[:10],
        )
        if OPINION.search(a):
            events.append((time, "stance:" + id, a, ts, "voice:" + id, provenance))
    del parents
    for time, id, s in sorted(steers):
        if time[:10] < since or s.startswith(("dropped: leftover native", "bulk_cleared")):
            continue
        counts["EXPLICIT_STEER"] += 1
        key = "steer:" + digest([time, id, s])[:20]
        target = "parent:" + id
        scope = "topic"
        if CREDENTIAL.search(s):
            filtered.append((id, "credential steer"))
            continue
        s = clean(s)
        if "launch post" in s.lower():
            scope, target = "intent", LEAVES[1]
        elif (re.search(r"\b(?:full name|call it|refer to|name it)\b", s, re.I)
              and (products := [t for t in topics(s) if t in ("codex", "claude", "grok", "deepseek", "t3", "pura")])):
            target = products[0]
        elif GLOBAL.search(s):
            scope, target = "global", "global"
        if not any(n["id"] == target for n in nodes):
            add("topic", target, id, [])
        add("rule", key, s.strip(), [target], scope=scope, parent=id)
        if OPINION.search(s):
            ts = topics(s) or topics(cards.get(id, {}).get("text", "")) or [target]
            events.append((time, "stance:" + key, s, ts, key, "explicit_steer"))
    reviews = json.loads(GRAPH.with_name("stance-reviews.json").read_text())
    for at, sid, text, ts, source, provenance in sorted(events):
        n = add("stance", sid, text, ts, source=source, provenance=provenance, observed=at)
        edges.append([sid, "DERIVED_FROM", source])
        review = reviews.get(digest([sid, text, ts]))
        n["status"] = "candidate"
        if not review:
            continue
        n["review"] = review
        n["status"] = review["status"]
        if n["status"] != "active":
            continue
        key = review["claim"]
        if key in last:
            old = last[key]
            old["status"] = "superseded"
            edges.append([sid, "SUPERSEDES", old["id"]])
            if old["review"]["position"] != review["position"]:
                edges.append([sid, "CONTRADICTS", old["id"]])
        last[key] = n
    for line in (ROOT / "rules/reply-bot/numbers-bank.md").read_text().splitlines():
        m = re.match(r"- \[(F\d+)\] (.*)", line)
        if not m:
            continue
        fid, body = m.groups()
        claim = body.split(" |")[0]
        flags = dict(
            stale="STALE" in body or "HISTORICAL" in body or fid == "F06",
            disputed=fid == "F28" or "disputed" in body.lower(),
            private=bool(re.search("private|do not quote|do not use|ask Ali", claim, re.I)),
        )
        n = add("fact", fid, claim, topics(claim) or ["other"], flags=flags)
        if any(flags.values()):
            n["status"] = "blocked"
    GRAPH.parent.mkdir(exist_ok=True)

    with tempfile.NamedTemporaryFile(mode="w", dir=GRAPH.parent, delete=False) as tmp:
        tmp.write(json.dumps(dict(nodes=nodes, edges=edges), ensure_ascii=True, indent=1) + "\n")
    Path(tmp.name).replace(GRAPH)
    end = dt.date.fromisoformat(data["generated_at"][:10])
    start = dt.date.fromisoformat(since)
    gaps = [
        str(start + dt.timedelta(days=i))
        for i in range((end - start).days + 1)
        if str(start + dt.timedelta(days=i)) not in days
    ]
    manual = [n for n in nodes if n.get("bucket") == "OFF_DASHBOARD_MANUAL"]
    lines = [
        "# Reply graph",
        f"{since} through {end} UTC",
        f'Observed replies {sum(counts.values())-counts["EXPLICIT_STEER"]}',
        str(dict(counts)),
        "UNCHANGED_APPROVAL is quarantined. UNCERTAIN has no parent or no usable evidence.",
        "Missing observation days " + (", ".join(gaps) or "none"),
        "Filtered items " + (str(filtered) if filtered else "none"),
        "Pending stance review " + str(sum(n["status"] == "candidate" for n in nodes)),
        "Voice provenance " + str(dict(collections.Counter(n["provenance"] for n in nodes if n["type"] == "voice_sample"))),
        f"Off dashboard {len(manual)}, verified bundle {sum(n['verified'] for n in manual)}, "
        f"parent context {sum(n['parent_context'] for n in manual)}, "
        f"both {sum(n['verified'] and n['parent_context'] for n in manual)}.",
        "Stances reviewed in stance-reviews.json retain their reviewed status independently of voice eligibility.",
        "## Topic distribution",
        str(
            dict(
                collections.Counter(t for n in nodes if n["type"] == "voice_sample" for t in n["topics"])
            )
        ),
    ]
    for kind in ("voice_sample", "stance", "rule", "fact"):
        group = [n for n in nodes if n["type"] == kind and n["status"] == "active"]
        lines.append(f"## Active {kind} ({len(group)})")
        if kind in ("stance", "rule"):
            lines.extend(f"* {n.get('scope','')} {','.join(n['topics'])} {n['text']}" for n in group)
    summary = "\n\n".join(lines).replace(chr(8212), ", ").replace(chr(8211), " to ").replace("--", ", ")
    GRAPH.with_name("GRAPH-SUMMARY.md").write_text(summary + "\n")
    print("\n".join(l for l in lines if not l.startswith("*")))
    (ROOT / "state/reply-rejected.json").write_text(json.dumps(rejects))
    heavy = {r["parent"] for r in rejects}
    with (ROOT / "state/reply-quality-metrics.jsonl").open("a") as f:
        for day in sorted({r["first_seen_at"][:10] for r in cards.values()}):
            group = [r for r in cards.values() if r["first_seen_at"][:10] == day and r["draft_text"]]
            if not group:
                continue

            def rate(fn):
                return round(sum(fn(r) for r in group) / len(group), 4)

            print(
                json.dumps(
                    dict(
                        day=day,
                        as_of=data["generated_at"],
                        n=len(group),
                        first_pass=rate(
                            lambda r: r["status"] == "posted"
                            and r["posted_tweet_id"] in approvals
                            and r["tweet_id"] not in edits | heavy
                        ),
                        redraft=rate(lambda r: r["tweet_id"] in edits),
                        heavy_edit=rate(lambda r: r["tweet_id"] in heavy),
                        dismissal=rate(lambda r: r["status"] == "dismissed"),
                        short=rate(lambda r: len(r["draft_text"]) <= 70),
                        long=rate(lambda r: len(r["draft_text"]) > 120),
                    )
                ),
                file=f,
            )
    if outcomes is not None and not observe_failed():
        try:
            summary = outcomes.write(
                HOME / "state/reply-outcomes.json",
                replies=data["replies"],
                rows=rows,
                nodes=nodes,
                approvals=approvals,
            )
        except Exception:
            print("warning: reply outcomes write failed; existing report preserved", file=sys.stderr)
        else:
            print(summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["sync"], nargs="?")
    p.add_argument("--backfill-since", default=START)
    p.add_argument("--selfcheck", action="store_true")
    a = p.parse_args()
    if a.selfcheck:
        assert classify("@x HELLO.. https://t.co/a", ["wrong", "hello!"])[1] == ""
        assert classify("hello, I prefer compiling locally", ["hello"])[1] == "I prefer compiling locally"
        assert classify("hello", [])[0] == "OFF_DASHBOARD_MANUAL"
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            (home / "inbox/grok").mkdir(parents=True)
            (home / "data").mkdir()
            (home / "state").mkdir()
            (home / "data/shadowban-check-20261213.json").write_text('{"posts":[]}')
            (home / "state/voice-5d-dec13.json").write_text("[]")
            at = "2026-11-10T00:00:00Z"
            reply = {
                "id": "11",
                "author_id": "471053515",
                "created_at": at,
                "text": "@x hi",
                "referenced_tweets": [{"type": "replied_to", "id": "10"}],
            }
            hidden = dict(reply, id="12", text="nested reply")
            other = dict(reply, id="13", author_id="other")
            early = {
                "includes": [[{"manual_replies": [
                    dict(reply, includes=[[{"manual_replies": [hidden]}]]),
                    other,
                ]}]],
                "10": {"text": "earlier parent"},
                "20": {
                    "id": "20",
                    "text": "key and object parent",
                    "threads": [{"tweet_id": "20", "text": "child parent"}],
                },
                "30": {"text": "export-only parent"},
            }
            newer = dict(reply, text="@x newer bundle")
            later = dict(reply, id="14", text="@x later reply")
            late = [
                {"manual_replies": {"wrapped": [{"manual_replies": [newer, later]}]}},
                {"tweet_id": "20", "text": "latest parent"},
            ]
            docs = [("a", early), ("z", late)]
            expected_parents = {}
            for stem, doc in reversed(docs):
                (home / "inbox/grok" / (stem + ".json")).write_text(json.dumps(doc))
            for _, doc in docs:
                manual_rows = []
                pairs = list(parent_texts(doc, manual_rows=manual_rows))
                assert pairs == list(parent_texts(doc))
                assert manual_rows == list(manual(doc))
                expected_parents.update(pairs)
            assert [text for tid, text in parent_texts(early) if tid == "20"] == [
                "key and object parent", "child parent", "key and object parent",
            ]

            data = {"own_posts": [{
                "tweet_id": "14", "is_reply": True, "in_reply_to_tweet_id": "30",
                "created_at": at, "text": "exported reply",
            }], "replies": []}
            parents = {}
            for parent_map in (None, parents):
                verified, seen = {}, []
                rows = sources(data, home=home, parents=parent_map, verified=verified,
                               observer=lambda stem, doc: seen.append((stem, doc)))
                assert seen == docs
                assert list(rows.items()) == [
                    ("11", (at, "10", "@x newer bundle")),
                    ("14", (at, "30", "exported reply")),
                ]
                assert verified == {
                    "11": ("10", "newer bundle", "z.json"),
                    "14": ("10", "later reply", "z.json"),
                }
            assert parents == expected_parents
            assert parents["10"] == "earlier parent"
            assert parents["12"] == "nested reply"
            assert parents["20"] == "latest parent"
            assert parents["30"] == "export-only parent"

        class Good:
            def __init__(self):
                self.seen = []

            def observe(self, stem, doc):
                self.seen.append(stem)

        good = Good()
        observe, failed = _guarded_observer(good, lambda: None)
        observe("one", {})
        assert good.seen == ["one"] and not failed()

        class Bad:
            def __init__(self):
                self.seen = []

            def observe(self, stem, doc):
                self.seen.append(stem)
                raise RuntimeError("secret detail")

        bad = Bad()
        warnings = []
        observe, failed = _guarded_observer(bad, lambda: warnings.append("warn"))
        observe("two", {})
        observe("three", {})
        assert bad.seen == ["two"] and failed() and warnings == ["warn"]
        from reply_outcomes import selfcheck as outcomes_selfcheck

        outcomes_selfcheck()
        print("learn PASS")
    elif a.action:
        sync(export(a.backfill_since), a.backfill_since)
