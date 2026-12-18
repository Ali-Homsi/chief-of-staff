#!/usr/bin/env python3
"""Vague benefit/result claims (Ali, Dec 7, 2026, COS-83).

Hard ban: a time, effort or growth benefit with no real sourced number.
A claim passes only when the same sentence has a number backed by a `facts` id
(numbers-bank.md F01+, algo:<key>, num:<value>|<url>) or a cited source URL.
Used by lint-posts.py, lint-ideas.py and lint-replies.py.

Usage: python3 vague-claims.py --selfcheck
"""
import re
import sys

# Explicit phrases Ali named, plus close cousins. "in minutes" is the bare form
# (not "in 5 minutes", which is a numbered claim and goes through the heuristic).
PHRASES = [
    r"saves?\s+hours",
    r"saved\s+hours",
    r"half\s+the\s+(morning|afternoon|evening|day|week|time|work|effort)",
    r"compounds?\s+way\s+faster",
    r"way\s+faster",
    r"much\s+faster",
    r"so\s+much\s+faster",
    r"far\s+faster",
    r"\bin\s+minutes\b",
    r"\d+x\s+your\b",
    r"\bdoubles?\s+(your|the|it)\b",
    r"\bdoubles\b(?!-)",
    r"\bmassively\b",
    r"\btons\s+of\b",
    r"a\s+fraction\s+of\s+the\s+(time|effort|work)",
    r"\bin\s+no\s+time\b",
    r"\bovernight\s+(growth|results?|success|gains?)\b",
]

# Comparative / time-saving claims. "faster" alone is too broad ("a faster laptop");
# "more" alone is too broad ("one more step"). These need a benefit frame.
HEURISTIC = [
    r"\b(saves?|saved|saving)\b(?:\s+\w+){0,8}\s+\b(hours?|minutes?|days?|weeks?|time|effort|work|scrolling)\b",
    r"\b(hours?|minutes?)\s+(of\s+)?(your\s+)?(time|work|effort|scrolling)\b",
    r"\b(way|much|so much|far)\s+(faster|quicker|easier)\b",
    r"\b(faster|quicker)\s+(growth|results?|gains?)\b",
    r"\bgrows?\s+(way\s+|much\s+)?faster\b",
    r"\bcompounds?\s+(?:\w+\s+){0,3}faster\b",
    r"\b(double[sd]?|triples?)\s+(your|the)\b",
    r"\bmore\s+(followers|views|reach|engagement|impressions|likes|replies|bookmarks|growth)\b",
    r"\bin\s+\d[\d,]*(?:\.\d+)?\s*(minutes?|hours?|seconds?|days?)\b",
    r"\ba\s+few\s+(minutes|hours|seconds)\b",
]

# Do not treat these as benefit claims.
ALLOW = re.compile(
    r"\b(double-?check|double click|double tap|office hours|after hours|"
    r"business hours|opening hours|happy hour|quarter hours?|"
    r"one more|once more|any more|no more than|more accounts|more steps?|"
    r"more of the|more on|read more|learn more|"
    r"(saved|most saved|high[- ]save)\s+(posts?|tweets?|replies|bookmarks|threads)|"
    r"(last|past|next|previous)\s+\d+\s+(days?|weeks?|hours?|months?|minutes?)|"
    r"(from|in|over|during)\s+the\s+last\s+\d+\s+(days?|weeks?|hours?))\b",
    re.I,
)

PHRASE_RE = [re.compile(p, re.I) for p in PHRASES]
HEUR_RE = [re.compile(p, re.I) for p in HEURISTIC]
SENT_SPLIT = re.compile(r"(?<=[.!?\n])\s+")
NUM = re.compile(r"(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?")


def _sentences(text):
    parts = SENT_SPLIT.split(text or "")
    return [p for p in parts if p.strip()]


def _norm(tok):
    return tok.replace("$", "").replace(",", "").replace(" ", "").lower().lstrip("+-")


def _numbers(text):
    return {_norm(m.group(0)) for m in NUM.finditer(text or "")}


VALUES = dict(enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()))
WORDS = {w: i for i, w in VALUES.items()}
WORDS.update(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10)))
WORDS.update(a=1, an=1)
UNIT = (r"seconds?|minutes?|hours?|days?|weeks?|months?|years?|times?|percent|"
        r"subscribers?|installs?|sales?|signups?|users?|customers?|clicks?|downloads?|views?|likes?|followers?|"
        r"impressions?|replies|bookmarks?|dollars?|attempts?|workdays?")
SPELLED = re.compile(
    r"\b(?:(?P<n>" + "|".join(WORDS) + r")(?:[- ](?P<ones>one|two|three|four|five|six|seven|eight|nine))?[- ]+)?"
    r"(?:(?P<scale>hundred|thousand|million)s?\b|(?:more\s+)?(?P<unit>" + UNIT + r")\b)", re.I)


def spelled_claims(text):
    for m in SPELLED.finditer(text.lower()):
        n, ones, scale, unit = m.groups()
        if n == 'a' and unit == 'second' and re.match(r'\s+(model|opinion|attempt|pass|draft|chance|look|time|reviewer)\b', text[m.end():], re.I):
            continue
        if n == 'a' and re.search(r'\d+\s+(hours|minutes|seconds|days)\s+$', text[:m.start()], re.I):
            continue
        if not n and not scale:
            continue
        if n in ('a', 'an') and unit and not re.fullmatch(r'second|minute|hour|day|week|month|year|workday', unit):
            continue
        value = (WORDS.get(n, 1) + WORDS.get(ones, 0)) * {
            'hundred': 100, 'thousand': 1000, 'million': 1000000, None: 1}[scale]
        yield m.group(), str(value)


SPEED = re.compile(
    r"\b(?:half\s+the\s+time|(?:twice|thrice|(?:\d+(?:\.\d+)?|"
    + "|".join(WORDS) + r")\s*(?:x|times))\s+(?:as fast|as quick|faster|quicker))\b", re.I)


def speed_value(span):
    word = span.lower().split()[0].rstrip('x')
    return str({'half': 2, 'twice': 2, 'thrice': 3, **WORDS}.get(word, word))


def find_vague_claims(text, backed=None):
    """Match explicit units before falling back to legacy unitless facts."""
    backed = {_norm(str(x)) for x in (backed or set())}
    hits = []
    for m in SPEED.finditer(text or ''):
        span = m.group()
        value = speed_value(span)
        support = {value + 'x', value + 'xspeed', _norm(span)}
        if span.lower().startswith('half'):
            support.update({'50%lesstime', '0.5xtime'})
        if not backed.intersection(support):
            hits.append((span, f"unbacked speed claim {span!r} needs facts/sources"))
        else:
            text = text.replace(span, 'verified speed')
    units = backed.copy()
    for span, value in spelled_claims(text or ""):
        unit = span.split()[-1].rstrip('s')
        if not units.intersection({value, value + unit, value + unit + 's', _norm(span)}):
            hits.append((span, f"unbacked spelled claim {span!r} needs facts/sources"))
        else:
            backed.add(value)
            text = re.sub(r"\b" + re.escape(span) + r"\b", value + " " + span.split()[-1], text, flags=re.I)
    seen = set()
    for sent in _sentences(text):
        if ALLOW.search(sent):
            # still scan, but skip spans that sit inside an allowed phrase
            pass
        for kind, regs in (("phrase", PHRASE_RE), ("heuristic", HEUR_RE)):
            for rg in regs:
                for m in rg.finditer(sent):
                    span = m.group(0)
                    window = sent[max(0, m.start() - 24): m.end() + 24]
                    if ALLOW.search(span) or ALLOW.search(window):
                        continue
                    # Numbered claim in this sentence is allowed only if every
                    # number in the sentence (or at least one next to the claim)
                    # is in the backed set.
                    nums = _numbers(sent)
                    if nums and nums <= backed:
                        continue
                    if nums and (_numbers(span) & backed):
                        continue
                    key = (span.lower(), sent.strip()[:80])
                    if key in seen:
                        continue
                    seen.add(key)
                    why = (
                        f"vague benefit {span!r} needs a sourced number in the same sentence "
                        f"(numbers-bank id, algo key, or cited URL)"
                    )
                    hits.append((span, why))
    return hits


def selfcheck():
    fail_cases = [
        "saves hours on x growth every week",
        "25 grok bot prompts that save hours on x growth every week (steal):",
        "saves half the morning scrolling for threads",
        "sticking with accounts that reply back compounds way faster",
        "step 0 there is putting those peer accounts in a small private list.. saves half the morning scrolling for threads, and sticking with accounts that reply back compounds way faster",
        "do this in minutes",
        "10x your reach",
        "this doubles your followers",
        "this doubles",
        "growth goes up massively",
        "you'll get tons of replies",
        "a fraction of the time",
        "one grok bot can pull a week of real questions in 5 minutes",
        "it grows way faster when you reply first",
    ]
    pass_cases = [
        ("put those peer accounts in a small private list, then open that list first", set()),
        ("i've had a short reply do 2.8k impressions and 11 likes", {"2.8k", "2.8", "11"}),
        ("posted every day for 60 days and went from 900 to 1,400 followers", {"60", "900", "1400", "1,400"}),
        ("group repeat questions into 5 plain topics", {"5"}),  # count, no benefit verb; no heuristic hit
        ("double-check the draft before you post", set()),
        ("office hours are 9 to 5", set()),
        ("add more accounts to the list", set()),
        ("one more step sits in front of the replies", set()),
        ("saves 2 hours a week on inbox triage", {"2"}),  # numbered + sourced
        ("read the draft out loud once, then post it yourself by hand", set()),
        ("have it scan their most saved posts from the last 7 days and read the replies underneath", set()),
    ]
    bad = []
    for t in fail_cases:
        if not find_vague_claims(t, set()):
            bad.append(f"should FAIL: {t!r}")
    for t, backed in pass_cases:
        hits = find_vague_claims(t, backed)
        if hits:
            bad.append(f"should PASS: {t!r} -> {hits}")
    # sourced "in 5 minutes" may pass; unsourced must fail
    assert find_vague_claims("done in 5 minutes", set())
    assert not find_vague_claims("done in 5 minutes", {"5"})
    if bad:
        print("selfcheck FAIL:")
        for b in bad:
            print(" ", b)
        return 1
    print("vague-claims selfcheck ok:", len(fail_cases), "fail cases,", len(pass_cases), "pass cases")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selfcheck"]:
        raise SystemExit(selfcheck())
    print(__doc__.strip(), file=sys.stderr)
    raise SystemExit(2)
