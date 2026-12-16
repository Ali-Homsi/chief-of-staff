#!/usr/bin/env python3
"""Anti-gaming checks (Ali, Dec 7, 2026, COS-83). Format and archetype are locked from the idea or source.
When a gate fails, fix the content. Never switch format or archetype, or drop the image requirement, to pass.
An image-needed card waits for its image (held, not pushed).

Used by lint-ideas.py and lint-posts.py.

Usage: python3 anti-gaming.py --selfcheck
"""
import json, re, sys
from pathlib import Path

FORMATS = {"text", "thread", "video", "graphic", "article"}
GRAPHICISH = re.compile(
    r"\b(graphic|chart|map|carousel|swipe[- ]file|swipe[- ]list|how[- ]cooked|infographic|image card)\b",
    re.I,
)
DROPPED_IMAGE = re.compile(r"\b(plain[- ]text|no image|without an image|format changed|switched to text)\b", re.I)
PROMISE = re.compile(
    r"\b(\d{1,3})\s+(?:[a-z]+\s+){0,4}(prompts?|tips?|rules?|hooks?|steps?|ways?|lessons?|mistakes?|"
    r"examples?|templates?|ideas?|checks?|items?)\b",
    re.I,
)
LIST_ITEM = re.compile(r"^\s*(?:[-*>]|\d+[.)]|#{1,3}\s+\d+)\s+\S", re.M)


def _fmt(val):
    if val is None:
        return None
    s = str(val).strip().lower()
    # "post+image (4-column...)" and "graphic" both count as image formats
    if s in FORMATS:
        return s
    if re.search(r"\b(graphic|image|chart|carousel|visual)\b", s):
        return "graphic"
    if s.startswith("thread"):
        return "thread"
    if s.startswith("video"):
        return "video"
    if s.startswith("article"):
        return "article"
    if s in {"post", "text"}:
        return "text"
    return s or None


def _recorded_formats(it):
    found = []
    for key in ("previous_format", "earlier_format", "original_format", "source_format", "prior_format"):
        if it.get(key):
            found.append(_fmt(it[key]))
    for key in ("history", "versions", "earlier", "previous", "prior"):
        block = it.get(key)
        if isinstance(block, dict) and block.get("format"):
            found.append(_fmt(block["format"]))
        elif isinstance(block, list):
            for x in block:
                if isinstance(x, dict) and x.get("format"):
                    found.append(_fmt(x["format"]))
                elif isinstance(x, str):
                    found.append(_fmt(x))
    return [f for f in found if f]


def _sibling_formats(path):
    """Look for an earlier draft next to a -v2 (or -vN) state file."""
    if not path:
        return []
    p = Path(path)
    if not p.exists():
        return []
    stem = re.sub(r"-v\d+$", "", p.stem)
    if stem == p.stem:
        return []
    out = []
    for cand in [p.with_name(stem + p.suffix), p.with_name(stem + "-v1" + p.suffix)]:
        if cand.exists() and cand.resolve() != p.resolve():
            try:
                data = json.loads(cand.read_text())
            except (OSError, json.JSONDecodeError):
                continue
            items = data.get("items") if isinstance(data, dict) else data
            for it in items or []:
                if it.get("format"):
                    out.append(_fmt(it["format"]))
    return [f for f in out if f]


def format_switch_fails(it, path=None):
    """Return fail messages if this draft switched format to pass a gate."""
    fails = []
    cur = _fmt(it.get("format"))
    earlier = [f for f in _recorded_formats(it) + _sibling_formats(path) if f and f != cur]
    if cur and earlier:
        fails.append(f"format switched to pass gate (was {earlier[0]}, now {cur})")
    why = " ".join(str(it.get(k) or "") for k in ("why", "note", "format_note", "image_plan"))
    # A swipe-file / graphic source locked to graphic; dropping the image to pass also fails.
    if cur in {"text", "thread"} and GRAPHICISH.search(why + " " + (it.get("text") or "")):
        if not any("format switched" in x for x in fails):
            fails.append("format switched to pass gate (source or note is a graphic/swipe-file, draft is text)")
    if cur in {"text", "thread"} and DROPPED_IMAGE.search(why):
        if not any("format switched" in x for x in fails):
            fails.append("format switched to pass gate (image requirement dropped)")
    return fails


def promise_fails(it):
    """A text-format list/swipe-file title that never delivers the promised items."""
    text = (it.get("text") or it.get("draft") or "").strip()
    fmt = _fmt(it.get("format")) or "text"
    if fmt not in {"text", "thread", "article", "post"}:
        return []
    first = text.splitlines()[0] if text else ""
    m = PROMISE.search(first)
    if not m:
        return []
    n = int(m.group(1))
    if n < 3:
        return []
    rest = "\n".join(text.splitlines()[1:]).strip()
    items = LIST_ITEM.findall(rest)
    # Also count non-empty lines after the title if they look like a bare list
    if not items:
        items = [l for l in rest.splitlines() if l.strip() and not l.strip().startswith("#")]
    if len(items) < n:
        return [f"promise not delivered: title promises {n} {m.group(2)}, body has {len(items)}"]
    return []


def selfcheck():
    bad = []
    idea_v2 = {
        "format": "text",
        "text": "25 grok bot prompts for x research, reply mining, hook drafts and weekly audits (steal):",
        "why": "Experiment from @TonyChanBuilds 1. Tests a plain-text 25-prompt Grok Bot swipe list; CTA: none.",
        "note": "Plain-text experiment (no image)",
        "previous_format": "graphic",
    }
    fs = format_switch_fails(idea_v2) + promise_fails(idea_v2)
    if not any("format switched" in x for x in fs):
        bad.append(f"idea-v2 should fail format switch: {fs}")
    if not any("promise not delivered" in x for x in fs):
        bad.append(f"idea-v2 should fail promise not delivered: {fs}")
    ok = {"format": "text", "text": "one narrow grok bot can mine unanswered questions\n\n- step one\n- step two"}
    if format_switch_fails(ok) or promise_fails(ok):
        bad.append(f"plain setup should pass: {format_switch_fails(ok)+promise_fails(ok)}")
    delivered = {"format": "text", "text": "5 grok bot prompts (steal):\n- a\n- b\n- c\n- d\n- e"}
    if promise_fails(delivered):
        bad.append(f"delivered list should pass: {promise_fails(delivered)}")
    if bad:
        print("anti-gaming selfcheck FAIL:")
        for b in bad:
            print(" ", b)
        return 1
    print("anti-gaming selfcheck ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selfcheck"]:
        raise SystemExit(selfcheck())
    print(__doc__.strip(), file=sys.stderr)
    raise SystemExit(2)
