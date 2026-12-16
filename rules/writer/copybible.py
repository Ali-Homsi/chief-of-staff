#!/usr/bin/env python3
"""Stanley copywriting bible gate (Ali, Dec 8, 2026). Offline. Shared by lint-posts.py, lint-ideas.py, lint-replies.py.

Source (law): https://x.com/stanleybystan/status/2129954372952244384 ("Why Everything Written With AI Sounds the Same")
Rules: rules/writer/stanley-copywriting-bible.md. Audit: from-x/stanley-copywriting-bible/GAP-AUDIT.md.

API
  text_tells(text, kind, iid)   -> list[str] FAILs for the 12 AI tells and stock openers (WARNs print to stderr)
  process_fails(item, kind)     -> list[str] FAILs for the process rules (story bible, style, 5 versions, tells check ...)
  batch_fails(texts, kind)      -> list[str] FAILs for sameness across one batch (13 of 20 opened the same)
  selfcheck()                   -> 0 on success

kind: "post" (posts, threads, articles, hooks), "idea" (grok.ideas.v1 cards), "reply" (cold and own replies).
Ali's standing bans still win over the bible where they are stricter: zero em dashes (bible allows one), no "I'd <verb>",
no vague benefit claims without a sourced number, no invented numbers, no http(s) in a public post body.
"""
import re, sys

# ---------------------------------------------------------------- helpers
def _norm(text):
    t = text.replace("\r", "")
    t = re.sub(r"\.{2,}", "\u2026", t)          # ".." is Ali's pause, not a sentence end
    return t

LIST_MARK = re.compile(r"^\s*(\d+[.)]|[-*>\u2022])\s+")

def _units(text):
    """Return list of (sentence, terminal, is_list_line, line_no). Splits lines, then sentences on . ! ? followed by space."""
    out = []
    for ln_no, line in enumerate(_norm(text).split("\n")):
        if not line.strip():
            out.append(None); continue
        is_list = bool(LIST_MARK.match(line))
        body = LIST_MARK.sub("", line).strip()
        parts = re.findall(r"[^.!?]+(?:[.!?]+|$)", body)
        for p in parts:
            p = p.strip()
            if not p:
                continue
            term = p[-1] if p[-1] in ".!?" else ""
            out.append((p.rstrip(".!? "), term, is_list, ln_no))
    return out

def _wc(s):
    return len(re.findall(r"[\w'\u2019$%]+", s))

def _warn(iid, msg):
    print(f"WARN {iid}: {msg}", file=sys.stderr)

# ---------------------------------------------------------------- the 12 tells (+ stock openers)
NOT_X_ITS_Y = re.compile(
    r"\b(?:it|that|this)(?:['\u2019]s|\s+is)\s+not\s+(?:about\s+)?[^.\n\u2026]{1,60}[.,;\u2026]\s*(?:it|that|this)(?:['\u2019]s|\s+is)\b"
    r"|\b(?:it|that|this)\s+(?:isn['\u2019]t|wasn['\u2019]t)\s+(?:about\s+)?[^.\n\u2026]{1,60}[.,;\u2026]\s*(?:it|that|this)(?:['\u2019]s|\s+is)\b"
    r"|\bnot\s+(?:just\s+)?\w+(?:\s+\w+)?,\s+(?:it['\u2019]s|but)\b"
    r"|(?:^|\n)\s*not\s+[^.\n]{1,30}\.\s+[A-Za-z][^.\n]{1,30}\.", re.I)
TRIAD_ADJ = set("""clear concise compelling fast simple easy powerful smart effective efficient scalable secure reliable authentic
engaging impactful actionable relevant consistent creative bold strategic seamless robust innovative intuitive flexible practical
proven authentic genuine meaningful memorable valuable""".split())
TRIAD = re.compile(r"\b([a-z]{3,}),\s+([a-z]{3,}),?\s+(?:and|or)\s+([a-z]{3,})\b", re.I)
HERES_THING = re.compile(r"\b(?:here['\u2019]s the (?:thing|kicker|catch|truth|secret|deal|hard truth)|the thing is|let that sink in|read that again)\b", re.I)
THATS_GAME = re.compile(r"\b(?:that['\u2019]s|this is) (?:the|the whole|your) (?:game|secret|magic|formula)\b|\bwelcome to the game\b|\bthat['\u2019]s how (?:you win|winners)\b"
                        r"|\b(?:there you have it|that['\u2019]s a wrap|the rest is history|simple as that|game over|and that['\u2019]s (?:the|a) (?:point|difference))\b", re.I)
AI_WORDS = re.compile(r"\b(delv(?:e|es|ed|ing)|leverag(?:e|es|ed|ing)|unlock(?:s|ed|ing)?|elevat(?:e|es|ed|ing)|utili[sz](?:e|es|ed|ing)|"
                      r"tapestry|testament|seamless(?:ly)?|supercharg(?:e|es|ed|ing)|harness(?:es|ed|ing)?|game[- ]chang(?:er|ing|ers)|"
                      r"empower(?:s|ed|ing)?|moreover|furthermore|in today['\u2019]s|fast-paced|cutting-edge|ever-evolving)\b", re.I)
FILLER = re.compile(r"\b(just|really|actually|basically|literally|honestly|simply|truly|kind of|sort of)\b", re.I)
FILLER_STACK = re.compile(r"\b(?:just|really|actually|basically|literally|simply|truly)\s+(?:just|really|actually|basically|literally|simply|truly)\b", re.I)
LESSON = re.compile(r"^(?:and |so |which is )?(?:that['\u2019]s|this is|which is)(?: exactly| precisely)? why\b"
                    r"|\b(?:the (?:real |key )?(?:lesson|takeaway|moral)|key takeaway|bottom line|in (?:short|summary|conclusion)|to sum (?:it )?up|"
                    r"at the end of the day|so remember|remember[:,]|the (?:key|secret) is|(?:consistency|showing up|patience|trust) (?:is|always|matters|wins)\b|"
                    r"(?:matters|wins|pays off) in the (?:long run|end))", re.I)
SUMMARY_OPEN = re.compile(r"^\s*(?:in (?:short|summary|conclusion)|to sum (?:it )?up|tl;?dr|bottom line)\b", re.I)
BIG_CLAIM = re.compile(r"\b(?:change[sd]? everything|chang(?:e|es|ing) the game|blow[s]? your mind|mind-blowing|never (?:be|look) the same|"
                       r"revolutioni[sz](?:e|es|ed|ing)|the (?:only|last) \w+ you['\u2019]ll ever need|guaranteed|best \w+ ever|"
                       r"(?:nobody|no one) (?:is )?talking about|everything you know about)\b", re.I)
STOCK_OPEN = [
    re.compile(r"^(?:nobody|no one) (?:remembers|is watching|follows|cares|reads)\b", re.I),
    re.compile(r"^most (?:\w+\s+){0,2}(?:people|\w+s)\b[^.\n]{0,40}"
               r"\b(?:don['\u2019]t|do not|post|fail|think|wait|ignore|never|just|are|aren['\u2019]t|only|miss|know|struggle)\b", re.I),
    re.compile(r"^(?:posting|consistency|growth|content|writing)\b[^.\n]{0,30}\b(?:doesn['\u2019]t|isn['\u2019]t|means|is key)\b", re.I),
    re.compile(r"^(?:in today['\u2019]s|ever wondered|are you tired|have you ever|let['\u2019]s (?:talk|dive|break))\b", re.I),
]
PLACEHOLDER = re.compile(r"\[[A-Za-z][^\]\n]{2,40}\]")
LONG_QUOTE = re.compile(r"[\"\u201c]([^\"\u201d\n]{20,})[\"\u201d]")

def text_tells(text, kind="post", iid="?"):
    f = []
    text = text or ""
    if not text.strip():
        return f
    low = text
    nt = _norm(text)
    # 1 not X, it's Y
    m = NOT_X_ITS_Y.search(nt)
    if m:
        f.append(f"tell T01 'not X, it's Y': {' '.join(m.group(0).split())!r}")
    # 2 groups of three
    for m in TRIAD.finditer(nt):
        ws = [w.lower() for w in m.groups()]
        if sum(w in TRIAD_ADJ for w in ws) >= 2:
            f.append(f"tell T02 group of three: {m.group(0)!r}")
        else:
            _warn(iid, f"tell T02 possible group of three (check by hand): {m.group(0)!r}")
    # 3 same-length sentences (list lines exempt), 8 choppy fragments, 9 runs of questions
    units = _units(text)
    seqs = [[]]
    for u in units:
        if u is None or u[2]:
            seqs.append([]); continue
        seqs[-1].append(_wc(u[0]))
    flagged = False
    for seq in seqs:
        for i in range(len(seq)):
            for n in (4, 3):
                w = seq[i:i + n]
                if len(w) == n and min(w) >= 3 and max(w) - min(w) <= 1:
                    if n == 4 and not flagged:
                        f.append(f"tell T03 same-length sentences: 4 or more in a row of about {w[0]} words")
                        flagged = True
                    elif n == 3 and not flagged:
                        _warn(iid, f"tell T03 three same-length sentences in a row (about {w[0]} words)")
                        flagged = True
                    break
            if flagged:
                break
        if flagged:
            break
    frag = 0
    q = 0
    for u in units:
        if u is None or u[2]:
            frag = 0; q = 0; continue
        s, term, _, _ = u
        if term in (".", "!") and 0 < _wc(s) <= 3:
            frag += 1
            if frag == 2:
                f.append(f"tell T08 choppy fragments (two or more 1 to 3 word sentences in a row): {s!r}")
        else:
            frag = 0
        if term == "?":
            q += 1
            if q == 3:
                f.append("tell T09 run of questions (3 or more in a row)")
            elif q == 2:
                _warn(iid, "tell T09 two questions in a row")
        else:
            q = 0
    # 4 here's the thing
    m = HERES_THING.search(nt)
    if m:
        f.append(f"tell T04 stock opener / 'here's the thing' family: {m.group(0)!r}")
    # 5 that's the game
    m = THATS_GAME.search(nt)
    if m:
        f.append(f"tell T05 summary closer / 'that's the game' family: {m.group(0)!r}")
    # 6 delve, leverage, unlock (favorite AI words)
    m = AI_WORDS.search(nt)
    if m:
        f.append(f"tell T06 favorite AI word: {m.group(0)!r}")
    # 7 just, really, actually (filler)
    fills = FILLER.findall(nt)
    if FILLER_STACK.search(nt) or len(fills) >= 2:
        f.append(f"tell T07 filler words ({', '.join(x.lower() for x in fills[:4])}); cut them")
    elif len(fills) == 1:
        _warn(iid, f"tell T07 one filler word ({fills[0].lower()!r}); cut it if the line reads the same without it")
    # 10 em dashes: Ali bans all of them (bible allows one); also '--'
    if re.search(r"[\u2014\u2013]", text) or re.search(r"\s--\s", text):
        f.append("tell T10 em/en dash or '--' (Ali's ban is zero; the bible's 'one is fine' does not apply)")
    # 11 lesson tacked on / summary closer
    lines = [l for l in nt.split("\n") if l.strip() and not LIST_MARK.match(l)]
    if lines:
        last = lines[-1].strip()
        last_sent = (re.findall(r"[^.!?]+[.!?]*", last) or [last])[-1].strip()
        if LESSON.search(last_sent) or LESSON.search(last):
            f.append(f"tell T11 lesson tacked on / summary closer: {last_sent!r} (cut it, end on the last real line)")
    for l in lines:
        if SUMMARY_OPEN.search(l):
            f.append(f"tell T11 summary closer line: {l.strip()!r}")
            break
    # 12 big claims
    m = BIG_CLAIM.search(nt)
    if m:
        f.append(f"tell T12 big claim nobody can check: {m.group(0)!r}")
    # stock opener (first line)
    first = next((l.strip() for l in nt.split("\n") if l.strip()), "")
    first = LIST_MARK.sub("", first)
    for r in STOCK_OPEN:
        m = r.search(first)
        if m:
            f.append(f"stock opener: {first[:60]!r} (the line an AI writes from a topic alone; open on a real story, number or opinion)")
            break
    # unfilled placeholders (the cold email with 5 blanks)
    pm = PLACEHOLDER.search(text)
    if pm:
        if kind == "reply":
            f.append(f"unfilled placeholder {pm.group(0)!r} (a draft with blanks to fill in is the 'topic only' draft)")
        else:
            _warn(iid, f"bracket placeholder {pm.group(0)!r} (fine only inside a copy-paste prompt card)")
    return f


# ---------------------------------------------------------------- process rules
def _s(v):
    return str(v).strip() if v is not None else ""

def _first3(t):
    w = re.findall(r"[a-z0-9']+", (t or "").lower())
    return " ".join(w[:3])

def process_fails(it, kind="post"):
    """kind post/idea: needs a copy_bible block. kind reply: versions_n and pick_why."""
    f = []
    if kind == "reply":
        try:
            n = int(it.get("versions_n") or (it.get("copy_bible") or {}).get("versions_n") or 0)
        except (TypeError, ValueError):
            n = 0
        if n < 5:
            f.append("CB-10 reply needs versions_n >= 5 (write 5 versions, each from a different angle, then pick)")
        if not _s(it.get("pick_why") or (it.get("copy_bible") or {}).get("pick_why")):
            f.append("CB-13 reply needs pick_why (which version sounds most like Ali and why)")
        return f
    cb = it.get("copy_bible")
    if not isinstance(cb, dict):
        return ["CB-23 copy_bible block missing (point, audience, story_bible, style_profile, versions>=5, unusual>=2, pick, tells_check, ali_last_10)"]
    for k, why in (("point", "the one thing the reader walks away with"), ("audience", "who this is for"),
                   ("style_profile", "path/date of Ali's style profile used (rules/writer/voice-doc.md)"),
                   ("ali_last_10", "what is left for Ali's last 10% (cut fluff, polish rhythm)")):
        if not _s(cb.get(k)):
            f.append(f"{ {'point':'CB-01','audience':'CB-01','style_profile':'CB-07','ali_last_10':'CB-19'}[k] } copy_bible.{k} missing ({why})")
    sb = cb.get("story_bible")
    if not (isinstance(sb, list) and sb and all(_s(x) for x in sb)):
        f.append("CB-02 copy_bible.story_bible must list the story-bible entries used (ids from rules/writer/story-bible.md; a topic alone is not a brief)")
    ex = cb.get("examples")
    if not (isinstance(ex, list) and ex and all(_s(x) for x in ex)):
        f.append("CB-04 copy_bible.examples missing (every point needs an example or source; a point with no example gets cut)")
    su = cb.get("stories_used")
    if not isinstance(su, list):
        f.append("CB-12 copy_bible.stories_used missing (list of stories in the post; 0 or 1, never 3 crammed in)")
    elif len(su) > 1:
        f.append(f"CB-12 {len(su)} stories in one post (crams stories); keep one story or angle per post")
    vs = cb.get("versions")
    if not (isinstance(vs, list) and len(vs) >= 5):
        f.append("CB-10 copy_bible.versions needs 5 or more versions, each {angle, text} built on a different story or angle")
    else:
        angles = [_s(v.get("angle")) if isinstance(v, dict) else "" for v in vs]
        texts = [_s(v.get("text")) if isinstance(v, dict) else _s(v) for v in vs]
        if not all(angles) or len({a.lower() for a in angles}) < len(angles):
            f.append("CB-10 every version needs its own distinct angle (a different story or angle in each)")
        if not all(texts):
            f.append("CB-10 every version needs its text")
        firsts = [_first3(t) for t in texts if t]
        for fw in set(firsts):
            if fw and firsts.count(fw) >= 3:
                f.append(f"CB-14 {firsts.count(fw)} versions open with the same first 3 words ({fw!r}); sameness is baked in")
                break
        un = cb.get("unusual")
        if not (isinstance(un, list) and len({str(x) for x in un}) >= 2 and all(str(x).isdigit() and 1 <= int(x) <= len(vs) for x in un)):
            f.append("CB-11 copy_bible.unusual must list at least 2 version numbers (1-based) that are unusual")
        pk = cb.get("pick")
        if not (isinstance(pk, dict) and str(pk.get("index", "")).isdigit() and 1 <= int(pk["index"]) <= len(vs) and _s(pk.get("why"))):
            f.append("CB-13 copy_bible.pick needs {index, why} (which version sounds most like Ali, and why)")
        # every version is checked for tells (mega prompt step 4: check each one)
        for i, t in enumerate(texts, 1):
            if t and re.search(r"[\u2014\u2013]", t):
                f.append(f"CB-20 version {i} contains an em/en dash")
                break
    tc = cb.get("tells_check")
    if not isinstance(tc, dict):
        f.append("CB-15 copy_bible.tells_check missing {checked_versions, lines: [{line, tell, fix}], final_pass}")
    else:
        try:
            cv = int(tc.get("checked_versions") or 0)
        except (TypeError, ValueError):
            cv = 0
        need = len(vs) if isinstance(vs, list) and vs else 5
        if cv < need:
            f.append(f"CB-15 tells_check.checked_versions {cv} < {need} (check each version, then rerun on the pick)")
        if not isinstance(tc.get("lines"), list):
            f.append("CB-16 tells_check.lines must list each fixed line with the tell it had (empty list if none)")
        else:
            for ln in tc["lines"]:
                if not (isinstance(ln, dict) and _s(ln.get("tell")) and _s(ln.get("fix"))):
                    f.append("CB-16 each tells_check line needs {line, tell, fix} (say which tell each line had)")
                    break
        if tc.get("final_pass") is not True:
            f.append("CB-15 tells_check.final_pass must be true (rerun the 12-tell check on the final text)")
    text = it.get("text") or it.get("draft") or ""
    for m in LONG_QUOTE.finditer(text):
        if len(m.group(1).split()) >= 5 and not it.get("quote_sources") and not cb.get("quote_sources"):
            f.append("CB-06 quoted words in the text need quote_sources (never invent a quote)")
            break
    return f


def batch_fails(texts, kind="post"):
    """texts: list of (id, text). Same first 3 words across items = the 13-of-20 problem."""
    seen = {}
    for iid, t in texts:
        first = next((l for l in (t or "").split("\n") if l.strip()), "")
        k = _first3(first)
        if k and len(k.split()) == 3:
            seen.setdefault(k, []).append(iid)
    lim = 3 if kind == "reply" else 2
    out = []
    for k, ids in seen.items():
        if len(ids) >= lim:
            out.append(f"batch sameness: {len(ids)} items open with {k!r} ({', '.join(map(str, ids[:5]))}); rewrite so no two open alike")
    return out


# ---------------------------------------------------------------- selfcheck
def selfcheck():
    bad = {  # one failing example per tell, straight from Stanley's 12-tells image
        "01": "post fewer posts. it's not about posting more. it's not about posting better. it's about showing up",
        "01b": "it's not about posting more. it's about posting better.",
        "02": "the post is clear, concise, and compelling",
        "03": "i wrote the post today.\ni hit publish today.\ni waited all day.\nthen i read each reply.",
        "04": "here's the thing: your first line matters.",
        "05": "show your work. that's the game.",
        "06": "leverage ai to unlock your authentic voice.",
        "07": "i really just wanted to actually help.",
        "08": "week 2. 31 views. brutal.",
        "09": "want clients? need time? tired of guessing?",
        "10": "ai is fast \u2014 but generic \u2014 and readers notice.",
        "11": "i posted for 6 hours.\n\nand that's why consistency matters.",
        "12": "this will change everything.",
        "open": "Nobody remembers your best post.\nit took me 2 years.",
        "open2": "Most freelance designers post finished work and wait.",
    }
    for k, t in bad.items():
        assert text_tells(t, "post", "sc"), f"tell {k} not caught: {t!r}"
    good = {  # Stanley's own fixes and his picked post must pass
        "01": "post fewer, better posts.",
        "02": "clear.",
        "03": "I posted it and checked my phone for 6 hours.",
        "04": "your first line decides if anyone reads the second.",
        "05": "it got 48k views.",
        "06": "use AI to write like you.",
        "07": "I wanted to help.",
        "08": "week 2, my best post got 31 views.",
        "09": "if you want more clients...",
        "10": "AI is fast, but readers notice when it's generic.",
        "11": "i posted it and waited.\nthe first reply came after 4 hours.",
        "12": "this saved me 2 hours a week.",
        "pick": "month 3. posted 4 photos of a coffee shop side by side.\n\nthe cups, the menu board, the window sign, the instagram.\n\n"
                "caption: they changed the logo. that's it.\n\nit got 48k views and 3 inquiries.\n\n"
                "one was from the owner. he said \"ok you're right, what would it cost to finish it.\"",
    }
    for k, t in good.items():
        r = text_tells(t, "post", "sc")
        assert not r, f"false positive {k}: {t!r} -> {r}"
    assert not text_tells("this grok bot prompt cleans up who you follow.. the missing half is who unfollowed you", "post", "sc")
    # process rules
    full = {"point": "p", "audience": "a", "style_profile": "voice-doc.md 2026-11-25", "ali_last_10": "cut fluff",
            "story_bible": ["S1"], "examples": ["F01"], "stories_used": ["S1"],
            "versions": [{"angle": f"a{i}", "text": f"version {i} opens differently {i}"} for i in range(1, 6)],
            "unusual": [2, 4], "pick": {"index": 3, "why": "x"},
            "tells_check": {"checked_versions": 5, "lines": [], "final_pass": True}}
    assert not process_fails({"copy_bible": full, "text": "x"}, "post"), process_fails({"copy_bible": full, "text": "x"}, "post")
    assert process_fails({"text": "x"}, "post")
    import copy
    for mut in (lambda c: c.pop("point"), lambda c: c.__setitem__("versions", c["versions"][:4]),
                lambda c: c.__setitem__("unusual", [1]), lambda c: c.__setitem__("stories_used", ["a", "b", "c"]),
                lambda c: c["tells_check"].__setitem__("final_pass", False), lambda c: c.pop("story_bible"),
                lambda c: c["pick"].pop("why")):
        c = copy.deepcopy(full); mut(c)
        assert process_fails({"copy_bible": c, "text": "x"}, "post"), "mutation not caught"
    assert process_fails({"draft": "x"}, "reply") and not process_fails({"draft": "x", "versions_n": 5, "pick_why": "w"}, "reply")
    assert batch_fails([("a", "Most freelance designers post"), ("b", "Most freelance designers wait")], "post")
    assert not batch_fails([("a", "week 2 on x"), ("b", "month 3 posted")], "post")
    print("copybible selfcheck ok:", len(bad), "tell cases fail,", len(good), "good cases pass")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selfcheck"]:
        raise SystemExit(selfcheck())
    print(__doc__.strip(), file=sys.stderr); raise SystemExit(2)
