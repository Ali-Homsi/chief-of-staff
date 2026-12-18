#!/usr/bin/env python3
"""Post gate (COS-83, Dec 7, 2026). Offline. Checks post drafts against WRITER-RULES.md before any card exists.

Usage: lint-posts.py DRAFTS.json [--gate-dir DIR] [--bank numbers-bank.md]
       lint-posts.py --selfcheck
DRAFTS.json: {"items": [{"id", "format", "hook", "text", "image_text", "image_path", "facts", "sources", "pointer"}]}
Receipt requests delegate to v3 lint-ideas.py. Use --gate-a-only for the mechanical stage.
Exit 0 clean, 1 any FAIL, 2 usage or bad JSON.
Checks: em/en dash; lint-drafts.py banned frames (I'd advice, slop); hashtags; private goals; hook tag from Ryan's 50
(skip #4 and #31) and a non-teaser first line; length (value-first) unless pointer with a 250+ word image payload; synthesis
(3+ distinct creator handles in sources); every number in text and image_text backed by `facts` (numbers-bank id,
algo:<key> from x-algo-weights.json, or a URL); algorithm weights must match x-algo-weights.json; no "one mute erases
N likes" style conversions or "Nx" weight multipliers; image-format drafts need an existing image_path.
Stanley copywriting bible (Dec 8, 2026, writer/copybible.py): the 12 AI tells, stock openers, copy_bible process block
(story bible, style profile, 5 versions, 2 unusual, pick, tells check, Ali's last 10%), batch first-words sameness.
"""
import importlib.util, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = HERE.parent
_vc = importlib.util.spec_from_file_location('vague_claims', HERE / 'vague-claims.py')
_vcm = importlib.util.module_from_spec(_vc); _vc.loader.exec_module(_vcm)
find_vague_claims = _vcm.find_vague_claims
_ag = importlib.util.spec_from_file_location('anti_gaming', HERE / 'anti-gaming.py')
_agm = importlib.util.module_from_spec(_ag); _ag.loader.exec_module(_agm)
_cb = importlib.util.spec_from_file_location('copybible', HERE / 'copybible.py')
_cbm = importlib.util.module_from_spec(_cb); _cb.loader.exec_module(_cbm)
DASH = re.compile("[\u2014\u2013]")
HASHTAG = re.compile(r"(?<![\w&])#[A-Za-z]\w*")
PRIVATE = [re.compile(p, re.I) for p in [r"\b20k followers\b", r"\b20,000 followers\b", r"\$3k\s*/?\s*(a )?mo", r"\$3,000 a month",
                                          r"\$10k\s*/?\s*(a )?mo", r"\$100k mrr", r"\b100k mrr\b"]]
NUM = re.compile(r"(?<![\w.])[-+\u2212]?\$?\d[\d,]*(?:\.\d+)?(?:[kKmM%x]|h\b)?(?!\w)(?!\.\d)")
CONVERSION = re.compile(r"\b(erases?|wipes? out|cancels?|equals?|worth)\b[^.\n]{0,30}\b\d[\d,.]*\s*(likes?|reposts?|replies)\b", re.I)
WEIGHT_X = re.compile(r"[-+\u2212]?\d+(?:\.\d+)?x\b", re.I)
ALGO_WORDS = re.compile(r"\b(copy link|mute|report|not interested|block|like|repost|reply|quote|dm share|follow|click|weight)", re.I)
IMAGE_FMT = re.compile(r"image|graphic|carousel|chart|card|visual", re.I)
HANDLE = re.compile(r"x\.com/([A-Za-z0-9_]+)/status", re.I)


def load_lint():
    p = RULES / "reply-bot" / "lint-drafts.py"
    spec = importlib.util.spec_from_file_location("lint_drafts", p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def load_bank(path):
    bank = {}
    for ln in Path(path).read_text().splitlines():
        m = re.match(r"- \[(F\d+)\] (.*)", ln)
        if m:
            bank[m.group(1)] = m.group(2)
    return bank


def norm(tok):
    t = tok.replace("\u2212", "-").replace("$", "").replace(",", "").replace(" ", "").lower().lstrip("+-")
    return t.rstrip("x%")


def backed_numbers(facts, bank, algo):
    ok = set()
    for f in facts or []:
        f = str(f)
        if f in bank:
            ok |= {norm(m.group(0)) for m in NUM.finditer(bank[f])}
            ok |= {norm(m.group(0)).rstrip("km") for m in NUM.finditer(bank[f])}
        elif f.startswith("algo:"):
            key = f[5:]
            if key == "max_post_age":
                ok.add("48")
            elif key in algo["weights"]:
                v = algo["weights"][key]
                for s in {repr(v), str(v).rstrip("0").rstrip("."), str(round(v, 1)).rstrip("0").rstrip("."), str(abs(v)).rstrip("0").rstrip(".")}:
                    ok.add(s.lstrip("-"))
        elif f.startswith("num:"):
            # num:<value>|<url read this turn>  explicit external number with its source
            val, _, src = f[4:].partition("|")
            if re.fullmatch(r"https?://[^/\s]+(?:/\S*)?", src):
                ok.add(norm(val.removesuffix(" speed")))
    return ok


def claim_backing(facts, bank, algo):
    backed = set()
    for fact in facts or []:
        if not isinstance(fact, str):
            continue
        if fact in bank:
            for m in NUM.finditer(bank[fact]):
                unit = re.match(r"\s*(" + _vcm.UNIT + r")\b", bank[fact][m.end():], re.I)
                backed.add(m.group() + (unit[1] if unit else ""))
        elif fact.startswith("num:") and backed_numbers([fact], bank, algo):
            backed.add(fact[4:].partition("|")[0])
        else:
            backed.update(backed_numbers([fact], bank, algo))
    return backed


def check(it, bank, algo, lint, path=None):
    fails = []
    text = it.get("text") or it.get("draft") or ""
    img = it.get("image_text") or ""
    fmt = str(it.get("format") or "")
    both = text + "\n" + img
    if DASH.search(both):
        fails.append("em/en dash")
    for label, match, _ in lint.findings({"items": [{"id": "t", "draft": text}, {"id": "i", "draft": img}]}):
        fails.append(f"banned frame ({label}): {match!r}")
    if HASHTAG.search(text):
        fails.append("hashtag")
    for p in PRIVATE:
        if p.search(both):
            fails.append("private goal")
    hook = it.get("hook")
    try:
        hook = int(str(hook).lstrip("#"))
    except (TypeError, ValueError):
        hook = None
    if hook is None or not 1 <= hook <= 50:
        fails.append("no Ryan hook # tag (hooks/ryan-50-hooks.md)")
    elif hook in (4, 31):
        fails.append(f"hook #{hook} is banned")
    first = text.strip().splitlines()[0] if text.strip() else ""
    if re.search(r"\bhow\s+cooked\b", both, re.I):
        fails.append("banned how cooked frame")
    words = [w for w in re.findall(r"[A-Za-z']+", first) if w.lower() not in {"x", "k", "m"}]
    if (len(NUM.findall(first)) >= 3 and len(words) < 8) or (len(NUM.findall(first)) >= 2 and len(words) < 5):
        fails.append("hook is a bare stat list (no subject, stake or payoff)")
    if first.rstrip().endswith(":") and len(text.strip().splitlines()) <= 2:
        fails.append("teaser: colon hook with no body")
    pointer = bool(it.get("pointer"))
    if pointer:
        if len(re.findall(r"\w+", img)) < 250:
            fails.append("pointer post needs a 250+ word teaching payload in image_text")
        if len(text.strip().splitlines()) < 2:
            fails.append("pointer post needs hook + one takeaway line")
    elif len(text) < 400 and "thread" not in fmt.lower():
        fails.append(f"too thin for value-first long form ({len(text)} chars, min 400)")
    handles = {h.lower() for h in HANDLE.findall(" ".join(map(str, it.get("sources") or [])))}
    if len(handles - {"ali_homsi"}) < 3:
        fails.append(f"synthesis: {len(handles)} creator source(s), need 3+ distinct")
    ok = backed_numbers(it.get("facts"), bank, algo)
    for m in NUM.finditer(both):
        n = norm(m.group(0))
        tail = both[m.end():m.end() + 12].lower()
        head = both[max(0, m.start() - 6):m.start()].lower()
        claim = None if head.endswith(("last ", "past ", "every ")) else re.match(r"\s*(min|minute|hour|hr|day|week|month|sec|second|%|percent|times|x\b|k\b|followers|views|likes|replies|bookmarks|impressions)", tail)
        if n in {"0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"} and not m.group(0).lower().endswith("x") and not claim:
            continue  # small counts (list numbering, "3 bots"); small numbers with a time or result unit are claims and need a source
        if n.rstrip("km") not in ok and n not in ok:
            fails.append(f"number without a source in facts: {m.group(0).strip()!r}")
    if CONVERSION.search(both):
        fails.append(f"derived conversion the source does not state: {CONVERSION.search(both).group(0)!r}")
    if ALGO_WORDS.search(both):
        for m in WEIGHT_X.finditer(both):
            fails.append(f"weight written as a multiplier: {m.group(0)!r} (say 'weight N')")
    allowed = set(algo.get("allowed_number_tokens", []))
    if re.search(r"algorithm|weight|param\.rs", both, re.I):
        for m in NUM.finditer(both):
            n = norm(m.group(0))
            if "." in n and n not in allowed:
                fails.append(f"algorithm number not in x-algo-weights.json: {m.group(0)!r}")
    if IMAGE_FMT.search(fmt):
        ip = it.get("image_path")
        if not ip or not Path(str(ip)).expanduser().exists():
            fails.append("image format but image_path missing or file does not exist (image first)")
        if not img:
            fails.append("image format but image_text missing (every word and digit on the image)")
    for _span, why in find_vague_claims(both, claim_backing(it.get("facts"), bank, algo)):
        fails.append(why)
    fails += _agm.format_switch_fails(it, path)
    fails += _agm.promise_fails(it)
    fails += check_playbook(it)
    # Stanley copywriting bible (Ali, Dec 8, 2026): 12 AI tells, stock openers, story bible / 5 versions / tells-check process
    fails += _cbm.text_tells(text, "post", str(it.get("id")))
    fails += _cbm.process_fails(it, "post")
    return fails


# ---- COS-83 parity v2 (Dec 7, 2026, after Ali rejected D10-redraft): playbook gate ----
# rules/research/x-growth-playbook-2026-12-06.md sections 3 (archetypes), 4.4 (no post/image duplication), 5.3 (pre-flight)
PREFLIGHT_KEYS = ["archetype", "anti_template", "forward_test", "dwell", "packaging", "negative_signal", "voice"]
SKELETON = re.compile(r"(^|\n)\s*(the play:|> ?the workflow|> ?the rules|mine:|the catch:)", re.I)
CODE_FILE = re.compile(r"\b[\w-]+\.(rs|py|js|ts|tsx|json|ya?ml|toml|sh|md|go|java|scala)\b", re.I)
IDENT = re.compile(r"\b([a-z]+_[a-z_]+|[a-z]+[A-Z][A-Za-z]+|[A-Z][a-z]+[A-Z][A-Za-z]+)\b")
JARGON = re.compile(r"\b(param\.rs|home[- ]mixer|heavy ranker|phoenix|scorer|candidate pipeline|not dwelled|click[- ]then[- ]dwell|"
                    r"cont(inuous)? dwell|dwell time|dwell|vqv|photo expand|p\(\w+\)|bidirectional|negative feedback|"
                    r"weighted score|embedding|retrieval|tweepcred|simclusters|ocr split|pre-?flight|pre-publish gate|lint|forward test|anti-template)\b", re.I)
RAW_DEC = re.compile(r"(?<![\w$])-?\d+\.\d{2,}(?!\w)")          # 0.708, -55.72, 0.274 ...
PAREN_NUM = re.compile(r"\([^)]*\b(weight|x|score)\b[^)]*\d[^)]*\)|\([^)]*\d[^)]*\b(weight|score)\b[^)]*\)", re.I)
WEIGHT_WORD = re.compile(r"\bweights?\s+-?\d", re.I)
NUM_HEADER = re.compile(r"^\s*\d+[.)]\s+[^\n]{2,60}$")
BULLET = re.compile(r"^\s*([-*>]|\d+[.)])\s+")
CONCRETE = re.compile(r"\d|@\w+|\b(grok bot|grok|t3|deepseek|claude|codex|cursor|chatgpt|gemini|typefully|notion|tiktok|"
                      r"app store|vps|tailscale|dashboard)\b", re.I)
HTTP_IN_BODY = re.compile(r"https?://", re.I)
RECAP_TOPIC = re.compile(r"\b(algorithm|ranking weights?|x scores|what x (actually )?scores|for you feed|param\.rs|"
                         r"copy link weight|open[- ]sourced? (x )?algorithm)\b", re.I)


def ngrams(t, n=4):
    w = re.findall(r"[a-z0-9']+", t.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def check_playbook(it):
    f = []
    text = (it.get("text") or it.get("draft") or "").strip()
    img = it.get("image_text") or ""
    lines = [l for l in text.splitlines() if l.strip()]
    # 3) idea-level kill check before drafting
    kc = it.get("kill_check")
    if not isinstance(kc, dict) or not kc.get("reason"):
        f.append("kill_check missing: declare too_close_to_copy / roundup / recap (false) with a reason, before drafting")
    else:
        for k in ("too_close_to_copy", "roundup", "recap"):
            if kc.get(k) is not False:
                f.append(f"kill_check: {k} is not false, the idea should be killed, not drafted")
    if RECAP_TOPIC.search(text + " " + str(it.get("topic", ""))) and not (isinstance(kc, dict) and kc.get("ali_override")):
        f.append("idea killed: algorithm-weights recap topic (content-pillars check 4, too close to a copy); needs Ali's explicit override")
    # 1) archetype declared, valid, different from previous 2, anatomy matches
    try:
        a = int(str(it.get("archetype")).split()[0].lstrip("#"))
    except (TypeError, ValueError, IndexError):
        a = None
    prev = it.get("previous_archetypes")
    if a is None or not 1 <= a <= 10:
        f.append("archetype missing: name one of the 10 archetypes (playbook section 3)")
    if not isinstance(prev, list) or len(prev) < 2:
        f.append("previous_archetypes missing: list the archetypes of the previous 2 drafts")
    elif a is not None and a in [int(str(x).lstrip('#')) for x in prev[:2] if str(x).lstrip('#').isdigit()]:
        f.append(f"archetype {a} repeats one of the previous 2 drafts {prev[:2]}")
    if SKELETON.search(text):
        f.append("anti-template: 'the play / the workflow / the rules / mine: / the catch' skeleton")
    n = len(text)
    headers = [l for l in lines[1:] if NUM_HEADER.match(l) and not l.rstrip().endswith((".", "!", "?"))
               and len(l) < 70 and "(" in l]
    sub_headers = sum(1 for i, l in enumerate(lines[:-1]) if NUM_HEADER.match(l) and lines[i + 1] and not BULLET.match(lines[i + 1]))
    bullets = [l for l in lines if BULLET.match(l)]
    if a == 1 and not (60 <= n <= 150 and len(lines) <= 3):
        f.append(f"archetype 1 anatomy: 60-150 chars, 1-3 lines (got {n} chars, {len(lines)} lines)")
    if a == 1 and len(re.findall(r"\w+", img)) < 250:
        f.append("archetype 1 anatomy: the image must carry a 250-600 word payload (image_text)")
    if a == 2 and not (40 <= n <= 150):
        f.append(f"archetype 2 anatomy: 60-120 char headline plus chart (got {n} chars)")
    if a == 3:
        if not 5 <= len(bullets) <= 8:
            f.append(f"archetype 3 anatomy: 5-8 bare imperative lines (got {len(bullets)})")
        if sub_headers or headers:
            f.append("archetype 3 anatomy: no sub-headers (numbered headers with explanation lines under them)")
    if a == 4 and not 10 <= len(bullets) <= 28:
        f.append(f"archetype 4 anatomy: 10-28 one-line rules (got {len(bullets)})")
    if a in (4, 8) and sub_headers:
        f.append(f"archetype {a} anatomy: no section headers")
    if sub_headers and a not in (5, 10):
        f.append("numbered sub-headers inside a text post: only archetype 5 (flagship system) or 10 (pillar) may use sections")
    if a == 6 and not re.search(r"\d", lines[0] if lines else ""):
        f.append("archetype 6 anatomy: exact real number in line 1")
    if a == 7 and not it.get("quote_url"):
        f.append("archetype 7: quote_url of the quoted post missing")
    if a == 9 and not 45 <= n <= 190:
        f.append(f"archetype 9 anatomy: 45-190 chars (got {n})")
    # 4.4 no duplication between post text and image
    if img and text:
        tg, ig = ngrams(text), ngrams(img)
        if tg and len(tg & ig) / len(tg) > 0.12:
            f.append(f"4.4: post text and image repeat each other ({len(tg & ig)} shared 4-word runs)")
        if a not in (5, 6, 10):
            tn = {m.group(0) for m in NUM.finditer(text)} - {str(i) for i in range(11)}
            inn = {m.group(0) for m in NUM.finditer(img)}
            if len(tn & inn) >= 3:
                f.append(f"4.4: post and image list the same numbers {sorted(tn & inn)[:6]}")
    # 5.3 pre-flight, all 7 declared
    pf = it.get("preflight")
    if not isinstance(pf, dict):
        f.append("5.3 pre-flight missing: answer all 7 checks in 'preflight'")
    else:
        for k in PREFLIGHT_KEYS:
            if not str(pf.get(k, "")).strip():
                f.append(f"5.3 pre-flight '{k}' not answered")
        if not re.search(r"\b(friend|teammate|cofounder|co-founder|someone who|a \w+ who|my \w+)\b", str(pf.get("forward_test", "")), re.I):
            f.append("5.3 forward test must name the one specific person a reader would DM this to")
    if HTTP_IN_BODY.search(text):
        f.append("Stanley: no http(s) link in post body text (put URL in image or self-reply only)")
    hooks = it.get("hooks_tested") or []
    n_hooks = len(hooks) + len(it.get("rejected_hooks") or [])
    if n_hooks < 5:
        f.append("5.3 packaging: test 5-10 hooks before picking one (hooks_tested)")
    # Stanley §3: pillar/packaged pieces need 10 title/hook versions
    fmt = str(it.get("format") or "").lower()
    if (a == 10 or "article" in fmt) and n_hooks < 10:
        f.append("Stanley packaging: write 10 title/hook versions for pillar/article (hooks_tested)")
    # 2) plain spoken English, no unexplained jargon
    for i, l in enumerate(lines):
        tag = "line 1" if i == 0 else f"line {i + 1}"
        if CODE_FILE.search(l):
            f.append(f"jargon ({tag}): code filename {CODE_FILE.search(l).group(0)!r}")
        if IDENT.search(l):
            f.append(f"jargon ({tag}): code identifier {IDENT.search(l).group(0)!r}")
        if JARGON.search(l):
            f.append(f"jargon ({tag}): internal term {JARGON.search(l).group(0)!r} a non-technical follower won't know")
        if RAW_DEC.search(l):
            f.append(f"jargon ({tag}): raw weight number {RAW_DEC.search(l).group(0)!r} without a human explanation")
        if PAREN_NUM.search(l) or WEIGHT_WORD.search(l):
            f.append(f"jargon ({tag}): weight numbers in the copy; say what it means for the reader instead")
    if lines:
        l1 = lines[0]
        if len(re.findall(r"\w+", l1)) > 22:
            f.append("line 1 too long for a non-technical reader to get at scroll speed (max about 22 words)")
        l1c = re.sub(r"\b\d+[- ](step|check|part|point|rule|tip|way)s?\b", "", l1, flags=re.I)
        if not CONCRETE.search(l1c):
            f.append("hook is generic: line 1 needs a concrete payoff or proof (a real number, a named tool or @handle)")
    if not it.get("source_map"):
        f.append("source_map missing (private, with direct x.com links)")
    return f


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip(), file=sys.stderr); return 2
    if "--gate-dir" in argv or "--gate-a-only" in argv:
        import subprocess
        return subprocess.call([sys.executable, str(RULES / "ideas/lint-ideas.py"), *argv])
    bank_p = argv[argv.index("--bank") + 1] if "--bank" in argv else str(RULES / "reply-bot" / "numbers-bank.md")
    try:
        data = json.loads(Path(argv[0]).read_text())
        bank = load_bank(bank_p)
        algo = json.loads((HERE / "x-algo-weights.json").read_text())
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr); return 2
    lint = load_lint()
    items = data.get("items") if isinstance(data, dict) else data
    bad = 0
    for msg in _cbm.batch_fails([(str(i.get("id")), i.get("text") or i.get("draft") or "") for i in (items or [])], "post"):
        bad += 1; print(f"FAIL batch: {msg}")
    for it in items:
        fails = check(it, bank, algo, lint, Path(argv[0]))
        iid = str(it.get("id"))
        if fails:
            bad += 1
            for f in dict.fromkeys(fails):
                print(f"FAIL {iid}: {f}")
        else:
            print(f"OK   {iid}")
    if bad:
        print(f"{bad} draft(s) failed the post gate (rules/writer/WRITER-RULES.md)")
        return 1
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selfcheck"]:
        algo = json.loads((HERE / "x-algo-weights.json").read_text())
        lint = load_lint(); bank = load_bank(RULES / "reply-bot" / "numbers-bank.md")
        card11 = {"id": "D10", "format": "post+image", "text": "copy link 20x. like 0.7x. one mute -58.8x. one report -234x.\nevery weight x scores a post on, plus the 48h cliff:",
                  "image_text": "not interested -47.5x. one mute erases about 83 likes"}
        f = check(card11, bank, algo, lint)
        assert any("bare stat" in x for x in f), f
        assert any("multiplier" in x for x in f), f
        assert any("conversion" in x for x in f), f
        assert any("hook #" in x for x in f), f
        assert any("47.5" in x for x in f), f
        assert _vcm.selfcheck() == 0
        assert _cbm.selfcheck() == 0
        cold = "step 0 there is putting those peer accounts in a small private list.. saves half the morning scrolling for threads, and sticking with accounts that reply back compounds way faster"
        idea = "25 grok bot prompts that save hours on x growth every week (steal):"
        assert find_vague_claims(cold, set()), cold
        assert find_vague_claims(idea, set()), idea
        print("selfcheck ok:", len(f), "fails on card #11; vague-claims ok")
        raise SystemExit(0)
    raise SystemExit(main(sys.argv[1:]))
