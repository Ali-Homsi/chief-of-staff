#!/usr/bin/env python3
"""Build the DeepSeek reply-rules pack from box sources. Prints sha256 of the body to stdout; writes the body to the path given as the last argument."""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def extract_section(text: str, heading: str) -> str:
    lines = text.splitlines(True)
    start = next((i for i, ln in enumerate(lines) if ln.startswith(heading)), None)
    if start is None:
        raise SystemExit(f"error: missing section {heading!r}")
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].startswith("## "):
            end = j
            break
    return "".join(lines[start:end]).rstrip() + "\n"


def public_numbers_bank(text: str) -> str:
    marker = "## Needs Ali OK before public use"
    idx = text.find(marker)
    if idx == -1:
        raise SystemExit("error: numbers-bank.md is missing the private section marker")
    return text[:idx].rstrip() + "\n"


def rewrite_box_paths(s: str) -> str:
    repl = [
        (
            "/workspace/x-growth/reply-bot/numbers-bank.md",
            "the Numbers bank in this pack",
        ),
        (
            "/workspace/x-growth/reply-bot/lint-drafts.py",
            "the lint checks listed in this pack",
        ),
        (
            "/workspace/x-growth/voice-doc.md",
            "the voice and banlist sections in this pack",
        ),
        (
            "/workspace/x-growth/ideas/answers-2026-12-01-q2-facts.md",
            "internal Q2 facts notes (public facts already listed here)",
        ),
        (
            "`/workspace/x-growth/ali-replies.json` and voice-doc.md",
            "the public reply snapshot",
        ),
        ("`/workspace/x-growth/ali-replies.json`", "the public reply snapshot"),
        (
            "python3 /workspace/x-growth/reply-bot/lint-drafts.py FILE.json",
            "the lint checks listed in this pack",
        ),
    ]
    for a, b in repl:
        s = s.replace(a, b)
    return s


def assert_lint_patterns(lint_src: str) -> None:
    needles = [
        r"\bi['’]d\s+\w+",
        r"\bif\s+i\s+were\s+you\b",
        "skim|skip|miss",
        "sneaky",
        "here['’]s\\s+the\\s+thing",
        "sick|saved|huge|congrats",
        "u2014",
    ]
    for needle in needles:
        if needle not in lint_src:
            raise SystemExit(
                f"error: lint-drafts.py no longer contains expected pattern {needle!r}; update build-reply-rules.py"
            )


INTRO = """# Reply rules for DeepSeek (T3)

Draft replies as Ali Homsi (@Ali_Homsi). Read this file in full and follow every rule. This pack is the same rule set Copy Humanizer uses, plus the lint bans written in plain language.

You cannot open files on the shared box. Everything you need is in this pack. Never invent a number or a personal story. Never post, reply, quote, like, or DM; only write draft text.

## Drafting rules (hard)

- One idea per reply. Write the way Ali talks: casual, mostly lowercase openings, short, spoken, specific. Prefer ".." as a pause. Keep it to one short paragraph or a fragment.
- **No hype opener with "!"**. Do not start with "sick!", "saved!", "huge!", "congrats ...!", "love this!", "great post!", "this!", or any hype word plus exclamation. Warmth is fine later and short ("cheers!", "way to go") but do not open a cold reply with a hype bang.
- **No "people skim / skip / miss" frames** and no "the X part/step/bit" frames. Banned families include "the step people will skim past", "what most people miss", "the sneaky part", "the underrated part", "the real/hard/key/quiet part", "is the step that people...", "the part everyone ignores", "here's the thing". Write the concrete point directly.
- **No "not X, it's Y"** and no drama fragments like "Not luck. Process."
- **No em dashes** and no en dashes. Use "..", a comma, or a period.
- **HARD BAN** on "I'd <verb>", "i'd ...", "I would", "I wouldn't", "if I were you", "I'd probably", "I'd argue". Never frame a tip as what you would do. Write the observation or tip directly.
- **A question is optional.** At most about 1 in 3 drafts in a batch should end with a question. Prefer a useful point, a number, an example, a missing step, a short disagree, or a one-liner. If you ask, make it answerable and about something specific in the post, not "thoughts?" or "curious to hear your thoughts".
- Read any existing replies for tone so you do not clash, **but never echo them** and never recap the post back to the author.
- Every draft is exactly one of the 6 types below. Tag it. Mix types across a batch (no more than about 40% of one type) unless the posts clearly call for one.
- Number and example drafts may only use facts from the Numbers bank in this pack. If nothing there fits, pick another type. Never invent or round up a number. Do not quote current Pura / Superwall / RevenueCat / MRR or campaign-download figures; those are private until Ali posts them.
- No "great post", no "this [fire emoji]", no self-promo links, never argue to win.
- Do not bolt on a follow CTA or a generic closer.

## The 6 reply types

1. **number**: one real stat from Ali's experience, taken only from the Numbers bank below.
2. **example**: a real thing Ali did and what happened. Same source rule: only facts from the Numbers bank or the voice examples in this pack.
3. **missing step**: add the step the post left out ("step 0: ...").
4. **respectful disagree**: push back with a reason, stated directly. Never "I'd argue" or any "I'd <verb>" framing.
5. **question**: the question everyone reading is thinking, and it must be answerable, not rhetorical.
6. **one-liner**: short, sharp, quotable.

## Lint bans in plain language

A later lint script rejects a draft that hits any of these. Do not write them in the first place:

- "I'd" plus a verb, "I would" / "I wouldn't" plus a verb, or "if I were you".
- "people" (optionally "most people", "people will", "people usually", "people tend to") plus skim, skip, miss, ignore, overlook, sleep on, or underrate.
- The phrase "what most people".
- "the sneaky/interesting/impressive/underrated/real/hard/key/quiet part/bit/step/one".
- "is the part/step/bit that ..." or "is the part/step/bit people/everyone/nobody ...".
- "here's the thing".
- "not X, it's Y" (a short contrast comma-it's).
- A hype opener with exclamation: starting the draft with sick!, saved!, huge!, congrats...!, love this!, great post!, or this!
- Em dashes or en dashes.

## Output

Return JSON only, with one item per post:

```json
{
  "items": [
    {
      "id": "stable-id-if-given",
      "tweet_id": "the post id",
      "author": "handle",
      "draft": "the reply text",
      "type": "one of: number, example, missing step, respectful disagree, question, one-liner",
      "note": "type: <name> | short reason"
    }
  ]
}
```

The `type` field and `type: <name>` in `note` are required.
"""

GOOD_EXAMPLES = """## Good example replies (copy this quality, not the exact words unless the fact is from the Numbers bank)

These are real replies Ali posted. Short, specific, spoken. This is the bar.

1. GOOD (respectful disagree / question, 11 likes on a hot AI claim):
   huh .. GLM 5.3 Flash came out way way earlier than astra though .. how's that possible
   Why it works: skeptical and specific, no recap, no hype, the question is about a real contradiction in the post.

2. GOOD (one-liner, 6 likes):
   there goes my weekend lol
   Why it works: short funny reaction, no padding, no follow-up question.

3. GOOD (number, 3 likes):
   i had a viral post once with 255k impressions and only 50k counted towards OCR.. it's weird
   Why it works: one real number from his experience, casual close, no lecture.

4. GOOD (example / practical add-on):
   that's a good approach.. you can also add regression tests to avoid breaking existing functionality
   Why it works: agrees, then one concrete tip. No "I'd add tests".

5. GOOD (respectful disagree):
   that's easy to say, but in practice, the models tend to act like they know everything and have fake confidence
   Why it works: pushback with a reason, stated directly, no "I'd argue".
"""

BAD_EXAMPLES = """## BAD drafts (Dec 1, 2026). Do not write like this.

These got through when DeepSeek drafted from a short brief without this pack. Each one is labeled with the rule it broke.

1. BAD (@TonyChanBuilds, 39 to 3,308 followers, "66 replies a day" thread):
   66 replies a day is the step people will skim past, but that's where 39 followers turns into the first few hundred. how long were you spending per reply on average?
   Why it's bad: "the step people will skim past" is the banned "what most people miss" family. The useful point is buried in flattery, then a question is bolted on.

2. BAD (@pcshipp, iOS updates never end):
   the sneaky part is the maintenance tax.. every feature you ship gets retested on every ios release forever. do you ever cut features just to keep updates lighter?
   Why it's bad: "the sneaky part" is a banned frame. Then a forced question.

3. BAD (@Denche2005, Grok Bots money setup, invoice chaser first):
   sick! invoice chaser first is a smart call, unpaid invoices just sit there otherwise.. does the brief checker flag the what not to say stuff before you draft or after?
   Why it's bad: hype opener with "sick!". The rest is fine-ish, but the bang opener is banned.

4. BAD (@TonyChanBuilds, OCR application, 39 to 3,235):
   congrats Tony!! that climb since Oct 28 is fast.. which posts made your 10, the build ones or the growth updates?
   Why it's bad: hype opener with "congrats Tony!!". A short reaction can be warm, but not a bang-heavy congrats opener.

5. BAD (@kaijucode, Gemini 4 Neon /swarm repos):
   saved! a short spec file plus a test command it has to pass keeps the /swarm agents from going in circles.. the plan step is the one that gets skipped
   Why it's bad: hype opener with "saved!", plus a "the step that gets skipped" frame, same family as "people skip this step".
"""

PRIVATE_NOTE = """## Private metrics (names only, never quote a value)

Do not invent or quote current figures for: Pura / Superwall install totals, Superwall conversions, Superwall proceeds / revenue, current MRR or revenue after the Nov 14, 2026 App Store launch, RevenueCat subscriber totals, or App Store campaign-tagged first-time download counts. Ali has not posted current values for these.
"""


def build(pref_path: Path, voice_path: Path, bank_path: Path, lint_path: Path) -> str:
    pref = rewrite_box_paths(read(pref_path).rstrip() + "\n")
    voice = read(voice_path)
    typical = rewrite_box_paths(extract_section(voice, "## Typical reply moves"))
    winning = rewrite_box_paths(extract_section(voice, "## Replies with the most engagement"))
    rules_for_drafts = rewrite_box_paths(extract_section(voice, "## Rules for drafts"))
    banlist = rewrite_box_paths(extract_section(voice, "## AI Slop Banlist"))
    bank = rewrite_box_paths(public_numbers_bank(read(bank_path)))
    if "## Needs Ali OK before public use" in bank:
        raise SystemExit("error: private numbers-bank section leaked into the pack")
    assert_lint_patterns(read(lint_path))

    parts = [
        INTRO,
        "\n## Learned preferences (full)\n\n",
        pref,
        "\n",
        typical,
        "\n",
        winning,
        "\n",
        rules_for_drafts,
        "\n",
        banlist,
        "\n",
        GOOD_EXAMPLES,
        "\n",
        BAD_EXAMPLES,
        "\n",
        bank.rstrip() + "\n",
        "\n",
        PRIVATE_NOTE,
    ]
    body = "".join(parts)
    leaked = sorted(set(re.findall(r"/workspace/[^\s)`'\"]+", body)))
    if leaked:
        raise SystemExit("error: box paths leaked into the pack: " + ", ".join(leaked))
    for secret in ("COMMANDCODE_API_KEY", "GEMINI_API_KEY", "DTK_API_KEY"):
        if secret in body:
            raise SystemExit(f"error: secret name leaked into the pack")
    return body


def main(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    if len(args) != 5:
        print(
            "usage: build-reply-rules.py PREF.md VOICE.md BANK.md LINT.py BODY_OUT",
            file=sys.stderr,
        )
        return 2
    pref, voice, bank, lint, out = map(Path, args)
    body = build(pref, voice, bank, lint)
    out.write_text(body, encoding="utf-8")
    sys.stdout.write(hashlib.sha256(body.encode("utf-8")).hexdigest() + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
