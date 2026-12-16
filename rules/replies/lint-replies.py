#!/usr/bin/env python3
"""Reply structure gate (COS-83 parity). Usage: lint-replies.py DRAFTS.json
Items: {"items":[{"tweet_id","author","draft","type","note","facts","cold":true}]}. Fails when: em/en dash or hashtag;
type missing or not one of the 6 (number, example, missing step, respectful disagree, question, one-liner), also read
from 'type:' in note; a batch of 3+ uses one type only; number/example type without numbers-bank facts ids; a cold reply
note without 'tone: read' or 'tone: no replies'; draft over 280 chars; private goals.
Stanley copywriting bible (Dec 8, 2026, writer/copybible.py): the 12 AI tells, stock openers, unfilled [placeholders],
versions_n >= 5 and pick_why on every draft, batch sameness (3+ drafts opening with the same 3 words).
"""
import json, re, sys
from pathlib import Path
import importlib.util as _ilu
RULES = Path(__file__).resolve().parent.parent
_vc = _ilu.spec_from_file_location('vague_claims', RULES / 'writer' / 'vague-claims.py')
_vcm = _ilu.module_from_spec(_vc); _vc.loader.exec_module(_vcm)
find_vague_claims = _vcm.find_vague_claims
_cb = _ilu.spec_from_file_location('copybible', RULES / 'writer' / 'copybible.py')
_cbm = _ilu.module_from_spec(_cb); _cb.loader.exec_module(_cbm)
TYPES = {"number", "example", "missing step", "respectful disagree", "question", "one-liner"}
DASH = re.compile("[\u2014\u2013]"); HASHTAG = re.compile(r"(?<![\w&])#[A-Za-z]\w*")
PRIVATE = re.compile(r"20k followers|\$3k\s*/?\s*(a )?mo|\$10k\s*/?\s*(a )?mo|100k mrr", re.I)
STIFF_OPEN = re.compile(r"step\s*\d+\s+there\s+is\b|\bthere\s+is\s+(putting|adding|keeping|making|leaving|setting)\b", re.I)


def main(a):
    if not a:
        print(__doc__); return 2
    d = json.loads(Path(a[0]).read_text()); items = d.get("items") if isinstance(d, dict) else d
    bad = 0; seen = []
    for it in items:
        f = []; t = it.get("draft") or it.get("text") or ""; note = it.get("note") or ""
        typ = (it.get("type") or (re.search(r"type:\s*([a-z -]+?)(?:[.;,|]|$)", note, re.I) or [None, ""])[1]).strip().lower()
        if DASH.search(t): f.append("em/en dash")
        if HASHTAG.search(t): f.append("hashtag")
        if PRIVATE.search(t): f.append("private goal")
        if typ not in TYPES: f.append(f"reply type missing or not one of the 6 ({typ!r})")
        if typ in {"number", "example"} and not it.get("facts"): f.append("number/example reply without numbers-bank facts ids")
        if it.get("cold") and not re.search(r"tone:\s*(read|no replies)", note, re.I): f.append("cold reply without 'tone: read' or 'tone: no replies' in note")
        if len(t) > 280: f.append(f"draft over 280 chars ({len(t)})")
        if STIFF_OPEN.search(t): f.append("stiff opener (Copy Humanizer): rewrite constructions like 'step 0 there is'")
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
        # Stanley copywriting bible (Ali, Dec 8, 2026): 12 AI tells, stock openers, 5 versions + pick
        f.extend(_cbm.text_tells(t, "reply", str(it.get("tweet_id") or it.get("id"))))
        f.extend(_cbm.process_fails(it, "reply"))
        seen.append(typ)
        if f:
            bad += 1; [print(f"FAIL {it.get('tweet_id') or it.get('id')}: {x}") for x in f]
        else:
            print(f"OK   {it.get('tweet_id') or it.get('id')}")
    for msg in _cbm.batch_fails([(str(i.get("tweet_id") or i.get("id")), i.get("draft") or i.get("text") or "") for i in items], "reply"):
        print(f"FAIL batch: {msg}"); bad += 1
    if len(items) >= 3 and len(set(seen)) == 1:
        print("FAIL batch: all replies use one type, mix the 6 types"); bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
