#!/usr/bin/env python3
"""Vague benefit/result claims (Ali, Dec 7, 2026, COS-83).

Hard ban: a time, effort or growth benefit with no real sourced number.
A typed claim needs compatible evidence from a `facts` id
(numbers-bank.md F01+, algo:<key>, num:<value>|<url>) or trusted reply evidence.
Used by lint-posts.py, lint-ideas.py and lint-replies.py.

Usage: python3 vague-claims.py --selfcheck
"""
from decimal import Decimal, localcontext
from typing import NamedTuple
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


class Claim(NamedTuple):
    start: int
    end: int
    span: str
    value: str
    kind: str
    unit: str

    @property
    def key(self):
        return self.value, self.kind, self.unit


WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
WORDS.update(zip(TENS, range(20, 100, 10)))
WORDS.update(a=1, an=1, twice=2, thrice=3, half=2)
SCALES = {"hundred": 100, "thousand": 1000, "million": 1000000, "k": 1000, "m": 1000000}
DURATIONS = {
    "second": "second seconds sec secs", "minute": "minute minutes min mins",
    "hour": "hour hours h hr hrs", "day": "day days", "week": "week weeks",
    "month": "month months", "year": "year years", "workday": "workday workdays",
}
RESULTS = {unit: unit + " " + unit + "s" for unit in (
    "subscriber install sale signup user customer click download view like follower impression bookmark "
    "attempt lead client repost quote comment").split()}
RESULTS.update(reply="reply replies", dollar="usd dollar dollars", revenue="revenue", mrr="mrr", arr="arr")
RATIO_ONLY = ["reach", "engagement", "growth"]
ALIASES = {alias: key for key, names in {**DURATIONS, **RESULTS, 'percent':'% percent', 'time':'time times'}.items()
           for alias in names.split()}
UNIT = "|".join(sorted(ALIASES, key=len, reverse=True))
QUALIFIER = r'(?:(?:more|new|paying|verified|total)\s+){0,2}'
RESULT = '|'.join([alias for alias, unit in ALIASES.items() if unit in RESULTS] + RATIO_ONLY)
SPELLED = (r'(?:(?:' + '|'.join(TENS) + r')(?:[- ](?:one|two|three|four|five|six|seven|eight|nine))?|'
           + '|'.join(w for w in WORDS if w not in ('half', 'twice', 'thrice')) + ')')
DIGITS = r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'
OPERAND = rf'(?:{DIGITS}|{SPELLED}(?=[- ]))'
FACTOR = rf'(?:twice|thrice|{OPERAND}(?:(?<=\d)\s*x|\s+times))'
SPEED = re.compile(rf'(?:(?P<half>half)\s+the\s+time|(?:(?P<special>twice|thrice)|'
                   rf'(?P<operand>{OPERAND})(?:(?<=\d)\s*x|\s+times))\s+(?:as\s+(?:fast|quick)|faster|quicker|(?:your\s+)?speed))', re.I | re.ASCII)
# Ordered alternatives consume a whole factor before a shorter count can match.
MATCH = re.compile(
    rf'(?<![\w.])(?:{SPEED.pattern}|'
    rf'(?P<factor>{FACTOR})(?:\s+(?:(?:as\s+many|your)\s+)?(?P<metric>{QUALIFIER}(?:{RESULT}))|'
    # Unknown outcomes are ratios with no usable unit. Only bare x retains speed shorthand.
    rf'(?<=x)(?:\s+|[-/])\w+|\s+(?:your|as\s+many|more))|'
    rf'(?P<plain_factor>{DIGITS})\s*x|'
    rf'(?:(?P<number>{OPERAND})[- ]*)?(?P<scale>hundreds?|thousands?|millions?)'
    rf'(?:[- ]+(?P<scaled_unit>{QUALIFIER}(?:{UNIT})))?|'
    rf'(?P<amount>{OPERAND})(?P<suffix>[km])?[- ]*(?P<unit>{QUALIFIER}(?:{UNIT}))'
    rf')(?!\w)', re.I | re.ASCII)
BARE = re.compile(rf'[-+\u2212]?\$?({DIGITS})([km]?)', re.I)


def number(word, scale=''):
    word = word.lower().replace(',', '')
    if word[0].isdigit():
        value = Decimal(word)
    else:
        value = Decimal(sum(WORDS[w] for w in re.split('[- ]', word)))
    with localcontext() as ctx:
        ctx.prec = max(28, len(word) + 7)
        raw = format(value * SCALES.get(scale.lower().rstrip('s'), 1), 'f')
    return raw.rstrip('0').rstrip('.') if '.' in raw else raw


def _claim_spaces(text):
    # Keep the ASCII token grammar and a one-to-one mapping to the original offsets.
    return re.sub(r'[^\S\r\n]', ' ', text)


def speed_value(span):
    m = SPEED.fullmatch(_claim_spaces(span.strip()))
    if not m:
        raise ValueError('invalid speed factor')
    return number(m['operand'] or m['special'] or m['half'])


def claims(text):
    for m in MATCH.finditer(_claim_spaces(text)):
        unit = ''
        if m['operand'] or m['special'] or m['half'] or m['plain_factor']:
            value = number(m['plain_factor']) if m['plain_factor'] else speed_value(m.group())
            kind, unit = 'speed', 'speed'
        elif m['factor']:
            operand = re.sub(r'(?:(?<=\d)\s*x|\s+times)$', '', m['factor'], flags=re.I)
            value = number(operand)
            kind = 'ratio'
        else:
            operand = (m['amount'] or m['number'] or 'one').lower()
            value = number(operand, m['scale'] or m['suffix'] or '')
            kind = 'count'
        raw = m['metric'] or m['unit'] or m['scaled_unit']
        if raw:
            *qualifiers, last = raw.lower().split()
            canonical = last if last in RATIO_ONLY else ALIASES[last]
            unit = ' '.join([q for q in qualifiers if q not in ('more', 'total')] + [canonical])
            if canonical in DURATIONS:
                kind = 'duration'
            elif canonical == 'percent':
                kind = 'percent'
            if not m['factor'] and not m['scale'] and operand in ('a', 'an'):
                if kind != 'duration' or canonical != last:
                    continue
                if last == 'second' and re.match(r'\s+(model|opinion|attempt|pass|draft|chance|look|time|reviewer)\b',
                                                 text[m.end():], re.I):
                    continue
                if re.search(r'\d+\s+(hours|minutes|seconds|days)\s+$', text[:m.start()], re.I):
                    continue
            if re.search(r'\b(?:last|past|next|previous)\s+$', text[:m.start()], re.I) and (
                    kind == 'duration' and operand.isdigit() and Decimal(operand) <= 10):
                continue
        yield Claim(m.start(), m.end(), text[m.start():m.end()], value, kind, unit)


def evidence(raw):
    """Parse exactly one trusted value, never arbitrary descriptive text."""
    raw = str(raw).strip().removeprefix('num:').strip()
    if raw.lower() in ('50% less time', '0.5x time'):
        return '2', 'speed', 'speed'
    bare = BARE.fullmatch(raw)
    if bare:
        return number(*bare.groups()), 'bare', ''
    parsed = next(claims(raw), None)
    if parsed and parsed.span == raw and (parsed.kind != 'ratio' or parsed.unit):
        return parsed.key
    return None


def analyze(text, backed):
    """Return all typed spans and issues so bare-digit checks can skip those spans."""
    support = {evidence(x) for x in (backed or ())}
    bare = {k[0] for k in support if k and k[1] == 'bare'}
    hits, spans = [], list(claims(text))
    masked = list(text)
    for c in spans:
        if c.key not in support and not (c.kind in ('count', 'duration') and ' ' not in c.unit and c.value in bare):
            label = 'number without a source in facts/sources, ' if re.search(r'\d', c.span) else ''
            hits.append((c.span, f"{label}unbacked {c.kind} claim {c.span!r} needs facts/sources"))
        # Only the typed span is accounted for. Other claims still need evidence.
        masked[c.start:c.end] = '.' * (c.end - c.start)
    seen = set()
    for sent in SENT_SPLIT.split(''.join(masked)):
        for rg in PHRASE_RE + HEUR_RE:
            for m in rg.finditer(sent):
                span = m.group()
                window = sent[max(0, m.start() - 24): m.end() + 24]
                if ALLOW.search(span) or ALLOW.search(window):
                    continue
                nums = {number(*n.groups()) for n in BARE.finditer(sent)}
                if nums and nums <= bare:
                    continue
                key = (span.lower(), sent.strip()[:80])
                if key not in seen:
                    seen.add(key)
                    hits.append((span, f"vague benefit {span!r} needs a sourced number in the same sentence"))
    return spans, hits


def find_vague_claims(text, backed=None):
    return analyze(text or '', backed)[1]


CLAIM_CASES = [
    ('six times faster', '6x speed', ('5x speed', '6 users')),
    ('saves 5 minutes', '5 minutes', ('5 followers', '5 hours', '50 minutes')),
    ('in five minutes', '5 mins', ('5 followers', '5 hours', '50 minutes')),
    ('five new subscribers', '5 new subscribers', ('5 followers', '5 subscribers', '5')),
    ('5 new subscribers', '5 new subscribers', ('5 followers', '5 subscribers', '5')),
    ('twenty paying users', '20 paying users', ('20 installs', '20 users', '20')),
    ('20 paying users', '20 paying users', ('20 installs', '20 users', '20')),
    ('twice as many installs', '2x installs', ('2 installs', '2x speed', '2x users', '2')),
    ('10x your reach', '10x reach', ('10x speed', '10x', '10', '10 reach', '10x views')),
    ('10x\u00a0your\u202freach', '10x reach', ('10x speed', '10x', '10x engagement')),
    ('10x\u2009your\tspeed', '10x speed', ('10x reach', '10')),
    ('10x as\u202f many installs', '10x installs', ('10x speed', '10 installs')),
    ('10x as\t fast', '10x speed', ('10x reach',)),
    ('10x growth', '10x growth', ('10x speed', '10x engagement')),
    ('10x engagement', '10x engagement', ('10x speed', '10x reach')),
    ('10x more views', '10x views', ('10x speed', '10 views')),
    ('10x your speed', '10x', ('10x reach', '10')),
    ('10x', '10x speed', ('10x reach', '10')),
    ('twice as fast', '2x speed', ('2 customers', '2')),
    ('ten times faster', '10x', ('10 users',)),
    ('3x faster', '3x speed', ('3 users',)),
    ('half the time', '2x speed', ('2 installs',)),
    ('two more customers', '2 customers', ('2 users',)),
    ('thrice as quick', '3x speed', ('3x users',)),
    ('twenty-one sales', '21 sales', ('21 users',)),
    ('2.5x quicker', '2.50x speed', ('2.5x installs',)),
    ('five percent', '5%', ('5 users',)),
    ('2.8k impressions', '2,800 impressions', ('2.8k views',)),
    ('six hundred installs', '600 installs', ('600 users',)),
]


UNKNOWN_RESULTS = ('10x\u00a0your\u202fpipeline',
                   '10x your pipeline', '10x conversions', '10x more deals', 'ten times your impact')


def selfcheck():
    assert speed_value("six times faster") == "6"
    for gap in ('\t', '\u00a0', '\u2009', '\u202f', '\u3000', '  ', '\n'):
        phrase = f'10x{gap}your{gap}reach'
        assert list(claims('See ' + phrase + '.')) == [Claim(4, 4 + len(phrase), phrase, '10', 'ratio', 'reach')]
        assert not find_vague_claims(phrase, {'10x reach'})
        assert find_vague_claims(phrase, {'10x speed'})
        assert evidence(f'10x{gap}reach') == ('10', 'ratio', 'reach')
    for prose in ('Try one growth experiment.', 'Choose one engagement tactic.', 'Use one reach estimate.'):
        assert not find_vague_claims(prose), prose
    assert find_vague_claims('one subscriber')
    assert not find_vague_claims('one subscriber', {'1'})
    for phrase in UNKNOWN_RESULTS:
        assert not evidence(phrase), phrase
        assert find_vague_claims(phrase, {'10x speed', '10x', '10', phrase}), phrase
    for phrase, good, wrong in CLAIM_CASES:
        assert find_vague_claims(phrase), phrase
        assert not find_vague_claims(phrase, {good}), (phrase, good)
        for value in wrong:
            assert find_vague_claims(phrase, {value}), (phrase, value)
    for phrase in ('saves 5 minutes', 'in five minutes'):
        for value in ('num:5 minutes', '5', '5 minutes'):
            assert not find_vague_claims(phrase, {value})
        assert find_vague_claims(phrase, {'https://example.org/5'})
    mixed = 'saves 5 minutes and adds five new subscribers'
    assert find_vague_claims(mixed, {'5 minutes'})
    assert not find_vague_claims(mixed, {'5 minutes', '5 new subscribers'})
    for phrase in ('one thing', 'first line', 'a second model', 'a user', 'one more step', 'office hours'):
        assert not find_vague_claims(phrase), phrase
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
