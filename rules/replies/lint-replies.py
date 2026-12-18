#!/usr/bin/env python3
"""Gate A mechanics and optional independent receipt verification."""

import json, re, sys
from pathlib import Path
import importlib.util as _ilu

RULES = Path(__file__).resolve().parent.parent
_vc = _ilu.spec_from_file_location("vague_claims", RULES / "writer" / "vague-claims.py")
_vcm = _ilu.module_from_spec(_vc)
_vc.loader.exec_module(_vcm)
find_vague_claims = _vcm.find_vague_claims
_cb = _ilu.spec_from_file_location("copybible", RULES / "writer" / "copybible.py")
_cbm = _ilu.module_from_spec(_cb)
_cb.loader.exec_module(_cbm)
TYPES = {"number", "example", "missing step", "respectful disagree", "question", "one-liner"}
DASH = re.compile("[\u2014\u2013]")
HASHTAG = re.compile(r"(?<![\w&])#[A-Za-z]\w*")
PRIVATE = re.compile(r"20k followers|\$3k\s*/?\s*(a )?mo|\$10k\s*/?\s*(a )?mo|100k mrr", re.I)
STIFF_OPEN = re.compile(
    r"step\s*\d+\s+there\s+is\b|\bthere\s+is\s+(putting|adding|keeping|making|leaving|setting)\b", re.I
)


import argparse

sys.path.insert(0, str(RULES.parent / "state"))
from reply_gate_runner import bind, gh, filler_warning


def echo(a, b):
    def grams(s, n):
        w = re.findall(r"\w+", s.lower())
        return set(zip(*(w[i:] for i in range(n))))

    for n in (1, 2, 3):
        x, y = grams(a, n), grams(b, n)
        if x and len(x & y) / len(x | y) > 0.55:
            return True
    return False


def speculative_workflow(text, parent, intent):
    """Distinguish a grounded product question from invented QA steps."""

    def terms(s):
        return set(re.findall(r"[a-z]{4,}", s.lower())) - set(
            "when what which that this they them could would does with from there have your into".split()
        )

    source = terms(parent)
    fork = re.search(r"(?i)\b(does|did|can|will|would|is|are|could|should|do)\b(.{10,}?)\bor (?:does|did|can|will|would|is|are|could|should|do)\b(.+)\?", text)
    if fork:
        # A parent can say 'or' about a completely unrelated choice.
        choices = [terms(s) for s in re.split(r"(?i)\bor\b", parent)]
        if len(choices) < 2 or not any(
            terms(fork[2]) & a and terms(fork[3]) & b for a, b in zip(choices, choices[1:])
        ):
            return "speculative either-or question without parent alternatives"
    if intent == "builder-demo-or-launch" and len(text) > 80:
        if (
            re.search(
                r"(?i)\b(?:can|could|would|will|do) (?:you|we|i|it) .+\b(?:and|then) (?:ask|debug|check|inspect|verify|test|compare|trace|reproduce|isolate|diagnose|measure|identify)\b",
                text,
            )
            and not terms(text) & source
        ):
            return "multi-step QA scenario unsupported by demo"
        if (
            re.search(
                r"(?i)^(?:pause|disable|turn off|freeze|reset|restart|stop|remove|switch|toggle|clear|adjust|change|replace)\b.+\b(?:otherwise|or else|or you|before you|so you)\b",
                text,
            )
            and "?" not in parent
        ):
            return "unsolicited troubleshooting on a demo"


def main(a):
    if a == ["--selfcheck"]:
        assert filler_warning("actually great .. actually useful")
        assert not filler_warning("really actually")
        assert echo("same here", "same here")
        print("lint PASS")
        return 0
    p = argparse.ArgumentParser()
    p.add_argument("drafts")
    p.add_argument("candidates", nargs="?")
    p.add_argument("--tone-file")
    p.add_argument("--gate-a-only", action="store_true")
    p.add_argument("--gate-dir")
    args = p.parse_args(a)
    tones = json.loads(Path(args.tone_file).read_text()) if args.tone_file else {}
    doc = json.loads(Path(args.candidates).read_text()) if args.candidates else []
    by_id = {str(c["tweet_id"]): c for c in (doc.get("candidates") if isinstance(doc, dict) else doc)}

    if not a:
        print(__doc__)
        return 2
    d = json.loads(Path(args.drafts).read_text())
    items = d.get("items") if isinstance(d, dict) else d
    if not items:
        return 1
    if sum(len(i.get("draft", "")) <= 80 for i in items) * 4 < len(items):
        print("WARN fewer than 25% short")
    bad = 0
    seen = []
    for it in items:
        f = []
        t = it.get("draft") or it.get("text") or ""
        note = it.get("note") or ""
        typ = (
            (
                it.get("type")
                or (re.search(r"type:\s*([a-z -]+?)(?:[.;,|]|$)", note, re.I) or [None, ""])[1]
            )
            .strip()
            .lower()
        )
        if DASH.search(t):
            f.append("em/en dash")
        if HASHTAG.search(t):
            f.append("hashtag")
        if PRIVATE.search(t):
            f.append("private goal")
        if typ not in TYPES:
            f.append(f"reply type missing or not one of the 6 ({typ!r})")
        if typ in {"number", "example"} and not it.get("facts"):
            f.append("number/example reply without numbers-bank facts ids")
        if it.get("cold") and not re.search(r"tone:\s*(read|no replies)", note, re.I):
            f.append("cold reply without 'tone: read' or 'tone: no replies' in note")
        if len(t) > 280:
            f.append(f"draft over 280 chars ({len(t)})")
        if STIFF_OPEN.search(t):
            f.append("stiff opener (Copy Humanizer): rewrite constructions like 'step 0 there is'")
        backed = set()
        bank = {}
        bp = RULES / "reply-bot" / "numbers-bank.md"
        if bp.exists():
            for ln in bp.read_text().splitlines():
                m = re.match(r"- \[(F\d+)\] (.*)", ln)
                if m:
                    bank[m.group(1)] = m.group(2)
        for fid in it.get("facts") or []:
            if fid in bank:
                for m in re.finditer(r"\d[\d,]*(?:\.\d+)?\s?[kKmM]?", bank[fid]):
                    backed.add(m.group(0).replace(",", "").replace(" ", "").lower())
        for _span, why in find_vague_claims(t, backed):
            f.append(why)
        # Stanley copywriting bible (Ali, Dec 8, 2026): 12 AI tells and stock openers
        tells = _cbm.text_tells(t, "reply", str(it.get("tweet_id") or it.get("id")))
        if filler_warning(t):
            print("WARN", filler_warning(t))
            tells = [msg for msg in tells if "tell T07 " not in msg]
        f.extend(tells)
        if not t.strip() or "--" in t:
            f.append("empty draft or double hyphen")
        if (it.get("cold") is True or args.candidates) and it.get("kind") not in ("own", "own_reply"):
            if type(it.get("thoughts_explored")) is not int or it["thoughts_explored"] < 3:
                f.append("explore three thoughts")
            if not isinstance(it.get("pick_why"), str) or not it["pick_why"].strip():
                f.append("missing pick_why")
        else:
            f.extend(_cbm.process_fails(it, "reply"))
        if re.search(
            r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|twelve|twenty|thirty|sixty|a few|several|half a|an?) (?:seconds?|minutes?|hours?|days?|weeks?|months?|years?|tries|attempts?)\b",
            t,
            re.I,
        ) and not any(t.lower() in bank.get(fid, "").lower() for fid in it.get("facts", [])):
            f.append("unbacked spelled time or effort")
        if re.search(
            r"(?:how (?:does|will|would|can)|does|can|will|would|could) .{0,55}(?:push back|handle|catch|deal with|behave|perform|react|manage|cope|respond|tackle|solve).{0,55}(?:edge cases?|architecture|errors?|bugs?|in practice|complex tasks?|real.world|hard (?:tasks?|problems?)|failures?|exceptions?|at scale)",
            t,
            re.I,
        ) and not re.search(r"\w+\.\w+|[\/\x60]|\b(?:diff|commit|trace|fixture|PR #\d+)\b", t):
            f.append("generic model behavior question")
        if it.get("cold") or args.candidates:
            try:
                tid = it["tweet_id"]
                c = by_id[tid]
                bound = bind(it, c, tones)
                if (
                    not re.search(r"tone:\s*(read|no replies)\b", note, re.I)
                    or "tone: not read" in note.lower()
                ):
                    f.append("missing tone note")
                if int(c["replies"]) and "no replies" in note.lower():
                    f.append("false empty thread")
                issue = speculative_workflow(t, c["text"], bound["intent"])
                if issue:
                    f.append(issue)
                if len(t) > 160 and bound["intent"] not in ("pain-or-question", "opinion-or-debate"):
                    f.append("over 160 for intent")
                if set(it["facts"]) - bound["context_pack"]["facts"].keys():
                    f.append("unavailable fact")
                for r in tones.get(tid, {}).get("replies", []):
                    if echo(t, r["text"]):
                        f.append("thread echo")
                gh.reply_hash(bound)
                if not args.gate_a_only:
                    gh.verify(Path(args.gate_dir), bound)
            except Exception as exc:
                f.append("v3 " + str(exc))
        seen.append(typ)
        if f:
            bad += 1
            [print(f"FAIL {it.get('tweet_id') or it.get('id')}: {x}") for x in f]
        else:
            print(f"OK   {it.get('tweet_id') or it.get('id')}")
    for msg in _cbm.batch_fails(
        [(str(i.get("tweet_id") or i.get("id")), i.get("draft") or i.get("text") or "") for i in items],
        "reply",
    ):
        print(f"FAIL batch: {msg}")
        bad += 1
    if len(items) >= 3 and len(set(seen)) == 1:
        print("FAIL batch: all replies use one type, mix the 6 types")
        bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
