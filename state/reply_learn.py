"""Local only. Fail on incomplete input rather than treating missing drafts as manual."""

import argparse, collections, datetime as dt, difflib, importlib.util, json, re, subprocess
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
            if n > 1 or (
                n and words[j] not in "a an the and or that to it for is of with in on i you".split()
            ):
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


def sources(data, home=HOME):
    rows = {}
    for f in (home / "inbox/grok").glob("*.json"):
        for r in manual(json.loads(f.read_text())):
            if str(r.get("author_id")) != "471053515":
                continue
            for ref in r.get("referenced_tweets", []):
                if ref["type"] == "replied_to":
                    rows[r["id"]] = (r["created_at"], ref["id"], r["text"])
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


def sync(data, since):
    cards, drafts, steers, edits = history(data)
    nodes = []
    edges = []
    last = {}

    def add(kind, id, text, targets, **extra):
        n = dict(id=id, type=kind, text=text, topics=targets, status="active", **extra)
        nodes.append(n)
        for t in targets:
            edges.append([id, "APPLIES_TO" if kind == "rule" else "ABOUT", t])
        return n

    def stance(id, text, targets, key=None):
        n = add("stance", id, text, targets)
        if key in last:
            last[key]["status"] = "superseded"
            edges.append([id, "SUPERSEDES", last[key]["id"]])
            n["supersedes"] = last[key]["id"]
        if key:
            last[key] = n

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
    for id, (time, p, s) in sorted(sources(data).items()):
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
        if re.search(r"https?://|\b(?:password|secret|api key|token=)|[\u2013\u2014]|--", a, re.I):
            continue
        parent = cards.get(p, {}).get("text", "")
        ts = topics(a) or topics(parent) or ["other"]
        add(
            "voice_sample",
            "voice:" + id,
            a,
            ts,
            parent=p,
            verified=True,
            bucket=k,
            intent=route(parent or a),
            date=time[:10],
        )
        if (
            re.search(
                r"\b(?:i (?:think|prefer|disagree|believe)|better than|worse than|too expensive|overrated|underrated|should be|is better|is worse)\b",
                a,
                re.I,
            )
            and "?" not in a
            and " ... " not in a
            and topics(a)
        ):
            events.append((time, "stance:" + id, a, topics(a)))
    # Explicit human corrections whose scope Ali confirmed beyond one parent.
    # An unrecognized instruction is always local to its card.
    confirmed_opinions = {
        "2132491611544383981": "claude",
        "2132526543398228365": "agents",
        "2132677527173058566": "models",
        "2132885529133777174": "limits",
        "2133279744649257051": "claude",
        "2133871488369668561": "systems",
    }
    for time, id, s in sorted(steers):
        if time[:10] < since or s.startswith(("dropped: leftover native", "bulk_cleared")):
            continue
        counts["EXPLICIT_STEER"] += 1
        key = "steer:" + digest([time, id, s])[:20]
        target = "parent:" + id
        scope = "topic"
        if id == "2132504012784386559":
            target = "deepseek"
        if id == "2126922835851669902":
            scope, target = "intent", LEAVES[1]
        if id in ("2126990523609051566", "2127718448545284253", "2127730932316569624"):
            scope, target = "global", "global"
        if not any(n["id"] == target for n in nodes):
            add("topic", target, id, [])
        add("rule", key, s.strip(), [target], scope=scope, parent=id)
        if id in confirmed_opinions:
            events.append((time, "stance:" + key, s, [confirmed_opinions[id]]))
        elif re.search(r"(?i)\bi (?:prefer|think|believe|disagree)\b", s) and topics(s):
            events.append((time, "stance:" + key, s, [target]))
    for _, id, s, ts in sorted(events):
        comparison = re.search(r"\b(?:prefer|better than)\b", s, re.I)
        stance(
            id,
            s,
            ts,
            (
                tuple(sorted(ts))
                if comparison
                and len(ts) == 2
                and len(set(ts) & {"codex", "claude", "grok", "deepseek"}) == 2
                else None
            ),
        )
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
    import tempfile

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
    lines = [
        "# Reply graph",
        f"{since} through {end} UTC",
        f'Observed replies {sum(counts.values())-counts["EXPLICIT_STEER"]}',
        str(dict(counts)),
        "UNCHANGED_APPROVAL is quarantined. UNCERTAIN has no parent or no usable evidence.",
        "Missing observation days " + (", ".join(gaps) or "none"),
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
        print("learn PASS")
    elif a.action:
        sync(export(a.backfill_since), a.backfill_since)
