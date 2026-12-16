#!/usr/bin/env python3
"""Reject reply-bot draft JSON that uses first-person hypothetical advice.

Ali treats "I'd <verb>", "I would", "if I were you", and "I'd probably" as a
clear AI-slop signal. Run this before pushing a batch to the dashboard:

  python3 lint-drafts.py FILE.json && ssh -i ~/.ssh/grokdrop_ed25519 -p 52222 \\
      -o BatchMode=yes xcreation@100.64.0.3 drop < FILE.json

The apostrophe in I'd is required so a bare word like "id" is not flagged.
Exit 1 if any item draft matches, 0 if all are clean, 2 on usage or I/O error.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# Intentionally NOT r"\bi'?d\b" (optional apostrophe), which would also match "id".
ID_ADVICE_RE = re.compile(
    r"(?i)\bi['’]d\s+\w+|\bi\s+would(?:n['’]t)?\s+\w+|\bif\s+i\s+were\s+you\b"
)


# Slop frames (Ali, Dec 1, 2026, after "the step people will skim past" got through).
SLOP_RES = [re.compile(r, re.I) for r in [
    r"\b(?:most\s+)?people\s+(?:will\s+|usually\s+|tend\s+to\s+)?(?:skim|skip|miss|ignore|overlook|sleep\s+on|underrate)",
    r"\bwhat\s+most\s+people\b",
    r"\bthe\s+(?:sneaky|interesting|impressive|underrated|real|hard|key|quiet)\s+(?:part|bit|step|one)\b",
    r"\bis\s+the\s+(?:part|step|bit)\s+(?:that|people|everyone|nobody)",
    r"\bhere['’]s\s+the\s+thing\b",
    r"\bis\s+the\s+(?:one|step|part|bit)\s+(?:that\s+)?(?:gets|people|everyone|most)\s+\w+",
    r"\bthe\s+\w+\s+tax\b",
    r"\bnot\s+\w+(?:\s+\w+)?,\s+it['’]s\b",
    r"^\s*(?:sick|saved|huge|congrats[^.!?]{0,20}|love\s+this|great\s+post|this)\s*!+",
    r"[\u2014\u2013]",
]]


def draft_texts(payload):
    """Yield (id, draft_text) for every item with a draft string."""
    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict):
        items = payload.get("items") or payload.get("drafts") or [payload]
    else:
        return
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            continue
        text = it.get("draft")
        if not isinstance(text, str):
            continue
        label = it.get("id") or it.get("tweet_id") or it.get("author") or f"item[{i}]"
        yield str(label), text


def findings(payload):
    out = []
    for label, text in draft_texts(payload):
        m = ID_ADVICE_RE.search(text)
        if not m:
            for r in SLOP_RES:
                m = r.search(text)
                if m:
                    break
        if m:
            out.append((label, " ".join(m.group(0).split()), text))
    return out


def main(argv=None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    if not args or args[0] in ("-h", "--help"):
        print(__doc__.strip(), file=sys.stderr)
        return 2 if not args else 0
    bad = 0
    try:
        for raw in args:
            path = Path(raw)
            payload = json.loads(path.read_text(encoding="utf-8"))
            hits = findings(payload)
            if not hits:
                print(f"OK  {path}")
                continue
            bad += len(hits)
            for label, match, _text in hits:
                print(f"FAIL {path}  {label}: {match!r}", file=sys.stderr)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if bad:
        print(f"{bad} draft(s) hit a banned frame (I'd advice or AI-slop pattern)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selfcheck"]:
        assert ID_ADVICE_RE.search("i'd keep each agent to one job")
        assert ID_ADVICE_RE.search("I would start with one of those")
        assert ID_ADVICE_RE.search("I wouldn't ship that as the only rule")
        assert ID_ADVICE_RE.search("if I were you, keep it simple")
        assert ID_ADVICE_RE.search("I'd probably add an action log")
        assert not ID_ADVICE_RE.search("the tweet id is in the url")
        assert not ID_ADVICE_RE.search("email is a great fit for that setup")
        sample = {"items": [
            {"id": "bad", "draft": "i'd keep each agent to one job"},
            {"id": "ok", "draft": "keep each agent to one job"},
        ]}
        hits = findings(sample)
        assert len(hits) == 1 and hits[0][0] == "bad"
        print("selfcheck ok")
        raise SystemExit(0)
    raise SystemExit(main())
