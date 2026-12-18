#!/usr/bin/env python3
"""Fact check for reply drafts (added Dec 6, 2026). Offline, reads two local files, never touches X.

Usage: fact-check-drafts.py DRAFTS.json [--candidates CANDS.json] [--bank numbers-bank.md]
DRAFTS.json: {"items": [{"tweet_id", "author", "draft", "type", "facts": ["F15", ...]}]}.
Fails (exit 1) when a draft
  - makes a first-person claim (i, i've, my, mine, me, we, our) without `facts` bullet ids from numbers-bank.md,
  - cites an id that does not exist, or a bullet marked STALE or INTERNAL,
  - cites a HISTORICAL bullet without saying "pre-launch",
  - contains a number (above 10, or with k/m) that is in neither the cited bullets nor the parent post,
  - uses a phrase the bank forbids (ct=, "barely moved", "8 accounts", "named mine", "free tier").
Run lint-drafts.py as well; this check does not replace it.
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIRST = re.compile(r"\b(i|i'm|i've|i'll|my|mine|me|we|we've|our)\b", re.I)
NUM = re.compile(r"\$?\d[\d,]*(?:\.\d+)?\s?[kKmM]?\b")
FORBIDDEN = [r"ct=", r"barely moved", r"\b8 accounts\b", r"\bnamed mine\b", r"\bfree tiers?\b", r"\bsearch ads? link\b"]


def load_bank(path):
    bank = {}
    for ln in Path(path).read_text().splitlines():
        m = re.match(r"- \[(F\d+)\] (.*)", ln)
        if m:
            bank[m.group(1)] = m.group(2)
    return bank


def norm(tok):
    t = tok.replace("$", "").replace(",", "").replace(" ", "").lower()
    return t


def numbers_in(text):
    out = set()
    text = re.sub(r"(?i)\b(\d+(?:\.\d+)?)\s+(million|thousand)\b",
                  lambda m: m[1] + ("M" if m[2].lower() == "million" else "k"), text or "")
    for m in NUM.finditer(text):
        t = norm(m.group(0))
        out.add(t)
    return out


def main(argv):
    if not argv:
        print(__doc__); return 2
    drafts_p = argv[0]
    cands_p = argv[argv.index("--candidates") + 1] if "--candidates" in argv else None
    bank_p = argv[argv.index("--bank") + 1] if "--bank" in argv else str(HERE / "numbers-bank.md")
    bank = load_bank(bank_p)
    data = json.loads(Path(drafts_p).read_text())
    items = data.get("items") if isinstance(data, dict) else data
    cands = {}
    if cands_p:
        cd = json.loads(Path(cands_p).read_text())
        for c in (cd.get("candidates") if isinstance(cd, dict) else cd) or []:
            cands[str(c.get("tweet_id"))] = c
    bad = 0
    for it in items:
        text = it.get("draft") or ""
        facts = it.get("facts") or []
        why = []
        parent = (cands.get(str(it.get("tweet_id"))) or {}).get("text", "")
        cited = ""
        for f in facts:
            row = bank.get(f)
            if row is None:
                why.append(f"unknown fact id {f}"); continue
            cited += " " + row
            if row.startswith("STALE") or row.startswith("INTERNAL"):
                why.append(f"{f} is marked {row.split()[0].rstrip(',')} and must not be quoted")
            if row.startswith("HISTORICAL") and "pre-launch" not in text.lower():
                why.append(f"{f} is historical, the draft must say pre-launch")
        if FIRST.search(text) and not facts:
            why.append("first-person claim with no facts ids")
        allowed = numbers_in(cited) | numbers_in(parent)
        for n in sorted(numbers_in(text)):
            small = re.fullmatch(r"\d{1,2}", n) and int(n) <= 10
            if small:
                continue
            if n not in allowed:
                why.append(f"number {n} is not in the cited facts or the parent post")
        for pat in FORBIDDEN:
            if re.search(pat, text, re.I) and not re.search(pat, parent, re.I):
                why.append(f"forbidden claim /{pat}/")
        if why:
            bad += 1
            print(f"FAIL {it.get('id') or it.get('tweet_id')} @{it.get('author')}: " + "; ".join(why))
    print(f"fact-check: {len(items) - bad} ok, {bad} failed, {len(items)} total")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
