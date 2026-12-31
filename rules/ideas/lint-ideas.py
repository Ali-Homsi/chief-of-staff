#!/usr/bin/env python3
"""Post v3. Use lint-ideas.py INPUT --gate-a-only --gate-dir DIR for mechanical
checks. Omit --gate-a-only to recheck mechanics and verify external receipts.
Only a complete passing set produces a final marker. See POST-ROUTER.md.
"""
import importlib.util, json, math, os, re, stat, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; RULES = HERE.parent
sys.path.insert(0, str(RULES / "writer"))
import gate_hash as gh
import importlib.util as _ilu
_vc = _ilu.spec_from_file_location('vague_claims', RULES / 'writer' / 'vague-claims.py')
_vcm = _ilu.module_from_spec(_vc); _vc.loader.exec_module(_vcm)
find_vague_claims = _vcm.find_vague_claims
_ag = _ilu.spec_from_file_location('anti_gaming', RULES / 'writer' / 'anti-gaming.py')
_agm = _ilu.module_from_spec(_ag); _ag.loader.exec_module(_agm)
_cb = _ilu.spec_from_file_location('copybible', RULES / 'writer' / 'copybible.py')
_cbm = _ilu.module_from_spec(_cb); _cb.loader.exec_module(_cbm)
_lps = _ilu.spec_from_file_location('lint_posts', RULES / 'writer' / 'lint-posts.py')
_lp = _ilu.module_from_spec(_lps); _lps.loader.exec_module(_lp)
_ims = _ilu.spec_from_file_location('lint_images', RULES / 'images' / 'lint-images.py')
_im = _ilu.module_from_spec(_ims); _ims.loader.exec_module(_im)
DASH = re.compile("[\u2014\u2013]")
HASHTAG = re.compile(r"(?<![\w&])#[A-Za-z]\w*")
PRIVATE = re.compile(r"20k followers|20,000 followers|\$3k\s*/?\s*(a )?mo|\$3,000 a month|\$10k\s*/?\s*(a )?mo|100k mrr", re.I)
PURA_PRIVATE = re.compile(r"\bpura\b[^.\n]{0,60}\b(revenue|installs?|mrr|arr|downloads?|signups?)\b|\$?[\d.,]+\s*(?:k|m)?\s*(?:installs?|revenue|mrr|arr)\b[^.\n]{0,60}\bpura\b", re.I)
ROOT = Path(__file__).resolve().parent.parent.parent
GROK_BOT = re.compile(r"\bgrok\s+bot\b", re.I)
FORMATS = {"quote", "quote-post", "text", "thread", "video", "graphic", "article"}
HANDLE_ID = r"@[A-Za-z0-9_]{1,15}\s+[0-9]+\b"
WHY_OK = re.compile(r"^(?:(?:Repurpose of|Experiment from|Quote of|Repackage of|Wave from) " + HANDLE_ID + r"|No source post\b)", re.I | re.ASCII)
SOLICIT = [re.compile(p, re.I) for p in (
    r"\bbookmark this\b", r"\brepost to save\b", r"\bretweet if\b",
    r"\blike if you agree\b", r"\bdrop a comment\b", r"\bcomment\b.*?\bbelow\b",
    r"\bcomment below\b", r"\bfollow for more\b")]
SOLICIT_ALLOW = re.compile(r"\bsave the image\b|\btag your grok\b", re.I)
SMALL_NUMS = {str(i) for i in range(11)}
COOKED = re.compile(r"how cooked (is|are) your\b", re.I)
USED_FRAMES = re.compile(r"how cooked (is|are) your (career|attention span|dad|dad life|relationships?|job)\b", re.I)
BANNED_SUBJECT = re.compile(r"how cooked (is|are) your (car|phone|laptop|house|city|state|country|university|school|brand|"
                            r"passport|resume|cv|bank|company|startup|app|product|death|funeral|grave|will|lifespan)\b", re.I)
NUM = re.compile(r"(?<![\w.])\$?\d[\d,]*(?:\.\d+)?[kKmM%x]?(?!\w)")
HTTP_IN_BODY = re.compile(r"https?://", re.I)
FORWARD_PERSON = re.compile(r"\b(friend|teammate|cofounder|co-founder|someone who|a \w+ who|my \w+|builder|founder|engineer|creator|operator)\b", re.I)


def lint_mod():
    p = RULES / "reply-bot" / "lint-drafts.py"
    s = importlib.util.spec_from_file_location("ld", p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def _norm_space(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().casefold()


def _valid_http_url(v):
    if not isinstance(v, str) or not v.strip() or not re.match(r"^https?://\S+$", v.strip(), re.I):
        return False
    from urllib.parse import urlsplit
    try:
        p = urlsplit(v.strip())
    except ValueError:
        return False
    return p.scheme.lower() in ("http", "https") and bool(p.netloc)


def _is_str_list(v):
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _finite_nonneg(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    if isinstance(v, float) and not math.isfinite(v):
        return False
    return v >= 0


def _forward_test_raw(it):
    ft = it.get("forward_test")
    if isinstance(ft, str) and ft.strip():
        return ft
    pf = it.get("preflight")
    if isinstance(pf, dict):
        v = pf.get("forward_test")
        if isinstance(v, str) and v.strip():
            return v
    return ""


_O_DIR_FLAGS = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


def _gate_raw_guard(gate_dir):
    raw = os.fspath(gate_dir)
    if raw.startswith("//"):
        raise ValueError("unsafe gate path: leading double slash")
    if ".." in Path(raw).parts:
        raise ValueError("unsafe gate path component '..'")
    return raw


def _gate_safety_check(gate_dir):
    g = os.path.abspath(_gate_raw_guard(gate_dir))
    parts = [p for p in g.split(os.sep) if p]
    cur = os.sep
    for idx, part in enumerate(parts):
        cur = os.path.join(cur, part)
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            return g
        except OSError as e:
            raise ValueError(f"cannot inspect gate path component {part}: {e}")
        if stat.S_ISLNK(st.st_mode):
            raise ValueError(f"gate directory must not contain a symlink: {part}")
        if not stat.S_ISDIR(st.st_mode) and idx < len(parts) - 1:
            raise ValueError(f"gate path component is not a directory: {part}")
    return g


def _gate_dirfd(gate_dir):
    g = os.path.abspath(_gate_raw_guard(gate_dir))
    parts = [p for p in g.split(os.sep) if p]
    cur = os.open(os.sep, _O_DIR_FLAGS)
    try:
        for part in parts:
            if part in (".", ".."):
                raise ValueError(f"unsafe gate path component {part!r}")
            try:
                st = os.lstat(part, dir_fd=cur)
            except FileNotFoundError:
                st = None
            if st is not None and stat.S_ISLNK(st.st_mode):
                raise ValueError(f"gate directory must not contain a symlink: {part}")
            if st is None:
                os.mkdir(part, 0o700, dir_fd=cur)
            elif not stat.S_ISDIR(st.st_mode):
                raise ValueError(f"gate path component is not a directory: {part}")
            nxt = os.open(part, _O_DIR_FLAGS | _O_NOFOLLOW, dir_fd=cur)
            os.close(cur)
            cur = nxt
        return cur
    except Exception:
        try:
            os.close(cur)
        except OSError:
            pass
        raise


def _gate_overlaps_input(inp, gate, raw_inp=None, raw_gate=None):
    if inp == gate or gate in inp.parents or inp in gate.parents:
        return True
    try:
        a = os.fspath(raw_inp if raw_inp is not None else inp)
        b = os.fspath(raw_gate if raw_gate is not None else gate)
        if os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b):
            return True
    except OSError:
        pass
    return False


def _lp_private_search(combined):
    pats = getattr(_lp, "PRIVATE", None)
    if isinstance(pats, re.Pattern):
        return bool(pats.search(combined))
    if isinstance(pats, (list, tuple, set)):
        return any(isinstance(p, re.Pattern) and p.search(combined) for p in pats)
    return False


def _resolve_image(it, path=None):
    mp = it.get("image_path")
    if not (isinstance(mp, str) and mp.strip()):
        mp = it.get("media")
    if not isinstance(mp, str) or not mp.strip():
        return False, ""
    raw = mp.strip()
    if "\x00" in raw or any(part == ".." for part in Path(raw).parts):
        return False, raw
    base = Path(path).resolve().parent if path is not None else ROOT
    p = Path(raw).expanduser()
    if p.is_absolute():
        cand = p.resolve(strict=False)
    else:
        try:
            base_r = base.resolve()
            cand = (base_r / raw).resolve(strict=False)
            cand.relative_to(base_r)
        except (OSError, ValueError):
            return False, str(base / raw)
    try:
        if not cand.is_file():
            return False, str(cand)
        with open(cand, "rb") as fh:
            fh.read(1)
        return True, str(cand)
    except OSError:
        return False, str(cand)


def _bank_algo():
    bank = _lp.load_bank(RULES / "reply-bot" / "numbers-bank.md")
    algo = json.loads((RULES / "writer" / "x-algo-weights.json").read_text())
    return bank, algo


def _backed_ok(it):
    bank, algo = _bank_algo()
    facts = it.get("facts") if _is_str_list(it.get("facts")) else []
    srcs = it.get("sources") if isinstance(it.get("sources"), list) else []
    extra = [s.strip() for s in srcs if isinstance(s, str) and re.match(r"^(?:F[0-9]+|algo:|num:)", s.strip())]
    backing = _lp.claim_backing(facts + extra, bank, algo)
    return _lp.backed_numbers(facts + extra, bank, algo), algo, backing


def schema_fails(it):
    if not isinstance(it, dict):
        return ["card must be an object"]
    f = []
    iid = it.get("id")
    if not isinstance(iid, str) or not iid.strip():
        f.append("id must be a nonblank string")
    for k in ("text", "draft"):
        if k in it and not isinstance(it.get(k), str):
            f.append(f"{k} must be a string")
    if isinstance(it.get("text"), str) and isinstance(it.get("draft"), str) and it["text"] != it["draft"]:
        f.append("text and draft aliases diverge")
    if "idea_version" in it:
        iv = it.get("idea_version")
        if isinstance(iv, bool) or not isinstance(iv, int) or iv != 2:
            f.append("idea_version must be the integer 2")
    if "archetype" in it:
        a = it.get("archetype")
        if isinstance(a, bool) or not isinstance(a, int) or a < 0:
            f.append("archetype must be a non-negative integer")
    if "replaces_idea_id" in it:
        r = it.get("replaces_idea_id")
        if isinstance(r, bool) or not isinstance(r, int) or r < 1:
            f.append("replaces_idea_id must be a positive integer")
    if "redraft_token" in it:
        rt = it.get("redraft_token")
        if not isinstance(rt, str) or not rt.strip():
            f.append("redraft_token must be a nonblank string")
    if "preflight" in it and not isinstance(it.get("preflight"), dict):
        f.append("preflight must be an object")
    fmt = it.get("format")
    if not isinstance(fmt, str) or fmt not in FORMATS:
        f.append(f"format must be one of {sorted(FORMATS)} (got {fmt!r})")
    for k in ("facts", "sources"):
        if k in it and not _is_str_list(it.get(k)):
            f.append(f"{k} must be a list of strings")
    for k in ("image_path", "media"):
        if k in it and not isinstance(it.get(k), str):
            f.append(f"{k} must be a string")
    if isinstance(it.get("image_path"), str) and isinstance(it.get("media"), str) and it["image_path"].strip() and it["media"].strip() and it["image_path"].strip() != it["media"].strip():
        f.append("image_path and media aliases diverge")
    f.extend(gh.quote_validation(it)[1])
    return f


def process_fails(it):
    f = []
    flat_keys = ("point", "audience", "angles_tested", "hooks_tested")
    if gh.quote(it):
        flat_keys = flat_keys[:-1]
    has_cb = "copy_bible" in it
    cb = it.get("copy_bible")
    if has_cb and not isinstance(cb, dict):
        f.append("copy_bible must be an object (malformed legacy process evidence)")
    if any(k in it for k in flat_keys):
        for k in flat_keys:
            if k not in it or it.get(k) is None or it.get(k) == "" or it.get(k) == []:
                f.append(f"v2 flat evidence incomplete: {k} missing (need point, audience, angles_tested, hooks_tested)")
        pt = it.get("point")
        if "point" in it and (not isinstance(pt, str) or not pt.strip()):
            f.append("point must be a nonblank string")
        aud = it.get("audience")
        if "audience" in it and (not isinstance(aud, str) or not aud.strip()):
            f.append("audience must be a nonblank string")
        ang = it.get("angles_tested")
        if "angles_tested" in it:
            if not isinstance(ang, list):
                f.append("angles_tested must be a list of 3 to 5 distinct nonblank angles")
            else:
                bad_items = [x for x in ang if not isinstance(x, str) or not x.strip()]
                normed = [_norm_space(x) for x in ang if isinstance(x, str) and x.strip()]
                if bad_items or len(normed) != len(ang) or len(set(normed)) != len(normed):
                    f.append("angles_tested must contain distinct nonblank strings")
                elif not 3 <= len(normed) <= 5:
                    f.append("angles_tested must list 3 to 5 distinct angles")
        hk = it.get("hooks_tested")
        if "hooks_tested" in it:
            if not isinstance(hk, list):
                f.append("hooks_tested must be a list of 5 to 10 distinct nonblank hooks")
            else:
                bad_items = [x for x in hk if not isinstance(x, str) or not x.strip()]
                normed = [_norm_space(x) for x in hk if isinstance(x, str) and x.strip()]
                distinct = set(normed)
                if bad_items or len(normed) != len(hk) or len(distinct) != len(normed):
                    f.append("hooks_tested must contain distinct nonblank strings")
                else:
                    try:
                        arch = int(str(it.get("archetype")).split()[0].lstrip("#"))
                    except (TypeError, ValueError, IndexError):
                        arch = None
                    fmt = (it.get("format") or "").strip().lower() if isinstance(it.get("format"), str) else ""
                    if fmt == "article" or arch == 10:
                        if len(distinct) != 10:
                            f.append("hooks_tested must list exactly 10 distinct hooks for article or pillar archetype 10")
                    elif not 5 <= len(distinct) <= 10:
                        f.append("hooks_tested must list 5 to 10 distinct hooks")
        if has_cb and isinstance(cb, dict):
            f.extend(_cbm.process_fails(it, "idea"))
    elif has_cb and isinstance(cb, dict):
        f.extend(_cbm.process_fails(it, "idea"))
    elif not has_cb:
        f.append("v2 process evidence missing: supply point, audience, angles_tested, hooks_tested or a copy_bible object")
    return f


VISUAL_FMT = re.compile(r"image|graphic|carousel|chart|visual|how-cooked", re.I)


def _visual_needed(it):
    if VISUAL_FMT.search(str(it.get("format") or "")):
        return True
    for k in ("image_path", "media", "image_text", "alt", "graphic", "how_cooked", "how-cooked", "chart", "map"):
        if it.get(k):
            return True
    for k, v in it.items():
        if str(k).endswith("_note") and v and re.search(r"chart|map", str(v), re.I):
            return True
    txt = str(it.get("text") or it.get("draft") or "")
    return bool(COOKED.search(txt) or GROK_BOT.search(txt))


def _quote_sourced(it):
    qs = it.get("quote_sources")
    if isinstance(qs, str) and qs.strip():
        return True
    if isinstance(qs, list) and any(isinstance(x, str) and x.strip() for x in qs):
        return True
    if _valid_http_url(it.get("quote_url")):
        return True
    srcs = it.get("sources") if isinstance(it.get("sources"), list) else []
    return any(isinstance(s, str) and _valid_http_url(s.strip()) for s in srcs)


def content_fails(it, ld, path=None):
    f = []
    text = it.get("text") if isinstance(it.get("text"), str) else ""
    why = it.get("why") if isinstance(it.get("why"), str) else ""
    cta = it.get("cta") if isinstance(it.get("cta"), str) else ""
    img = it.get("image_text") if isinstance(it.get("image_text"), str) else ""
    alt = it.get("alt") if isinstance(it.get("alt"), str) else ""
    raw_fmt = it.get("format")
    fmt = raw_fmt if isinstance(raw_fmt, str) and raw_fmt in FORMATS else ""
    if not text.strip():
        f.append("text missing or blank")
    elif len(text) > 2000:
        f.append("text over 2000 chars")
    if not isinstance(it.get("format"), str) or fmt not in FORMATS:
        f.append(f"format must be one of {sorted(FORMATS)} (got {it.get('format')!r})")
    if not isinstance(it.get("why"), str) or len(why) > 300:
        f.append("why missing or over 300 chars")
    if not WHY_OK.search(why.strip()):
        f.append("why must start with 'Repurpose of @handle <id>', 'Experiment from @handle <id>', 'Quote of @handle <id>', 'Repackage of @handle <id>', 'Wave from @handle <id>' or 'No source post'")
    if not isinstance(it.get("topic_source"), str) or not it["topic_source"].strip():
        f.append("topic_source missing (name a local bundle, wave, pain thread or URL)")
    if not isinstance(it.get("cta"), str) or not cta.strip():
        f.append("cta missing (write 'none' if no CTA)")
    lane = it.get("lane")
    if lane is not None and (not isinstance(lane, str) or lane not in {"pain", "wave", "gem", "format", "qt"}):
        f.append(f"lane must be one of pain|wave|gem|format|qt (got {lane!r})")
    if text and HTTP_IN_BODY.search(text):
        f.append("no http(s) link in post body text (put URL in image, why, sources or self-reply)")
    for fname, val in (("text", text), ("why", why), ("cta", cta), ("image_text", img), ("alt", alt)):
        scan = val
        if fname == "text" and fmt == "thread":
            scan = "\n".join("" if ln.rstrip("\r") == "---" else ln for ln in val.splitlines())
        if DASH.search(scan):
            f.append(f"em/en dash in {fname}")
        if "--" in scan:
            f.append(f"double hyphen in {fname}")
    if it.get("postlab_intent") != "typography" and re.search(
            r"\b(?:em|en)[ -]?dash(?:es)?\b", text + "\n" + img, re.I):
        f.append("private CoS punctuation rule leaked into public copy (em/en dash mention)")
    for fname, val in (("text", text), ("image_text", img), ("alt", alt), ("cta", cta)):
        if not val:
            continue
        for label, match, _ in ld.findings({"items": [{"id": fname, "draft": val}]}):
            f.append(f"banned frame ({label}) in {fname}: {match!r}")
    combined = "\n".join([text, why, cta, img, alt])
    if HASHTAG.search(combined):
        f.append(f"hashtag {HASHTAG.search(combined).group()}")
    private = bool(PRIVATE.search(combined)) or _lp_private_search(combined)
    if private:
        f.append("private goal")
    if PURA_PRIVATE.search(combined):
        f.append("private goal (Pura metrics are private)")
    for fname, val in (("text", text), ("cta", cta)):
        nv = _norm_space(val)
        for pat in SOLICIT:
            m = pat.search(nv)
            if m:
                f.append(f"engagement solicitation in {fname}: {m.group(0)!r} (use a natural closer or 'none')")
    if SOLICIT_ALLOW.search(_norm_space(combined)) and not _resolve_image(it, path)[0]:
        f.append("save the image / tag your Grok cue needs a real attached sheet")
    wc = it.get("wave_caught")
    if "wave_caught" in it and not isinstance(wc, bool):
        f.append("wave_caught must be true or false")
    if why.strip().lower().startswith("wave from"):
        if wc is not True:
            f.append("Wave from requires wave_caught: true")
        age = it.get("source_age_h")
        if not _finite_nonneg(age):
            f.append("Wave from requires a finite source_age_h")
    elif "source_age_h" in it:
        age = it.get("source_age_h")
        if not _finite_nonneg(age):
            f.append("source_age_h must be a finite non-negative number")
    hook_raw = it.get("hook")
    direct = hook_raw == "direct"
    if (direct and it.get("postlab_v6") is True and not gh.quote(it)
            and not str(it.get("quote_url") or "").strip()):
        f.append("Post Lab v6 original post requires a numbered Ryan hook # 1..50 (not direct)")
    hook = None
    if hook_raw is not None and not direct:
        if isinstance(hook_raw, bool):
            hook = None
        elif isinstance(hook_raw, int):
            hook = hook_raw
        elif isinstance(hook_raw, str):
            hm = re.fullmatch(r"#?([0-9]+)", hook_raw.strip())
            hook = int(hm.group(1)) if hm else None
        if hook is None:
            f.append("hook must be a Ryan hook # 1..50 (no #4 or #31)")
        elif str(hook_raw).strip().removeprefix("#") != str(hook):
            f.append("hook must be a canonical Ryan number")
        if hook is not None:
            if not 1 <= hook <= 50:
                f.append("hook must be a Ryan hook # 1..50")
            elif hook in (4, 31):
                f.append(f"hook #{hook} is banned")
    if hook_raw is None and not gh.quote(it):
        f.append("original post idea needs a Ryan hook # 1..50 or direct")
    first = text.strip().splitlines()[0] if text.strip() else ""
    def normal(line):
        return " ".join(line.translate(str.maketrans("‘’“”", "''\"\"")).split())
    candidates = it.get("hooks_tested")
    if not gh.quote(it):
        if _is_str_list(candidates) and len({normal(x).casefold() for x in candidates}) != len(candidates):
            f.append("hooks_tested must contain distinct normalized hooks")
        if direct:
            lines = text.splitlines()
            first_line = lines[0] if lines else ""
            if not first_line.strip() or not _is_str_list(candidates) or first_line not in candidates:
                f.append("OPENER_UNTESTED: line 1 missing from hooks_tested")
        elif not _is_str_list(candidates) or normal(first) not in map(normal, candidates):
            f.append("OPENER_UNTESTED: line 1 missing from hooks_tested")
    if re.search(r"\b(?:how\s+cooked|i['’]d)\b", text + "\n" + img, re.I):
        f.append("banned frame: how cooked or I'd")
    if (first.endswith(":") and len(text.strip().splitlines()) == 1) or (
            len(_lp.NUM.findall(first)) >= 2 and len(re.findall(r"[a-zA-Z]{2,}", first)) < 5):
        f.append("bare stat list or colon teaser")
    if fmt == "thread":
        parts = re.split(r"(?m)^---\r?$", text)
        if len(parts) < 2 or not all(p.strip() for p in parts):
            f.append("thread requires distinct posts separated by a standalone separator")
    f.extend(_lp.number_fails(text, *_backed_ok(it), image_text=img))
    if re.search(r'["\u201c][^"\u201d]{1,400}["\u201d]', text + "\n" + img) and not _quote_sourced(it):
        f.append("quoted words in the text need sources (never invent a quote)")
    return f


def check_legacy_saved(it, ld, path=None):
    f = []
    f.extend(schema_fails(it))
    text = it.get("text") or ""
    fmt = (it.get("format") or "").strip().lower()
    why = it.get("why") or ""
    if DASH.search(text + why):
        f.append("em/en dash")
    for label, match, _ in ld.findings({"items": [{"id": "t", "draft": text}]}):
        f.append(f"banned frame ({label}): {match!r}")
    if HASHTAG.search(text):
        f.append("hashtag")
    if PRIVATE.search(text + why):
        f.append("private goal")
    if fmt not in FORMATS:
        f.append(f"format must be one of {sorted(FORMATS)} (got {fmt!r})")
    if len(why) > 300:
        f.append("why over 300 chars")
    if not WHY_OK.search(why.strip()):
        f.append("why must start with 'Repurpose of @handle <id>', 'Experiment from @handle <id>' or 'No source post'")
    if not it.get("topic_source"):
        f.append("topic_source missing (ideation-playbook principle 1)")
    if not it.get("cta"):
        f.append("cta missing (write 'none' if no CTA)")
    if _visual_needed(it):
        if not _resolve_image(it, path)[0]:
            f.append("image-first: graphic/chart/how-cooked card without an existing image")
    if COOKED.search(text):
        if len([l for l in text.strip().splitlines() if l.strip()]) != 1:
            f.append("how-cooked card text must be only the single 'how cooked is your ...' line")
        if USED_FRAMES.search(text):
            f.append("how-cooked frame already used (career, attention span, dad, relationships)")
        if BANNED_SUBJECT.search(text):
            f.append("how-cooked object or mortality subject is banned")
    f.extend(_lp.number_fails(text, *_backed_ok(it), image_text=str(it.get("image_text") or "")))
    is_repurpose = why.lower().startswith(("repurpose of", "quote of"))
    if not is_repurpose and not COOKED.search(text) and fmt in {"text", "graphic", "article"} and it.get("hook") is None:
        f.append("original post idea needs a Ryan hook # (hooks/ryan-50-hooks.md) and must pass writer/lint-posts.py")

    f.extend(_agm.format_switch_fails(it, path))
    f.extend(_agm.promise_fails(it))
    # Stanley reach (Ali, Dec 8, 2026)
    ft = _forward_test_raw(it).strip()
    if not ft:
        f.append("Stanley Forward Test missing: set forward_test to the one friend-kind a reader would DM this to")
    elif not FORWARD_PERSON.search(ft):
        f.append("Stanley Forward Test must name a kind of person (friend / builder / teammate / ...)")
    if HTTP_IN_BODY.search(text):
        f.append("Stanley: no http(s) link in post body text (put URL in image or self-reply only)")
    # Stanley copywriting bible (Ali, Dec 8, 2026)
    f.extend(_cbm.text_tells(text, "idea", str(it.get("id"))))
    f.extend(_cbm.process_fails(it, "idea"))
    f.extend(_cbm.batch_fails([(str(it.get("id") or ""), str(it.get("text") or ""))], kind="idea"))
    return f


def visual_fails(it, path=None):
    f = []
    text = it.get("text") if isinstance(it.get("text"), str) else ""
    if not _visual_needed(it):
        return []
    if not isinstance(it.get("image_path"), str) or not it["image_path"].strip():
        f.append("v2 visual card requires image_path")
    if not (isinstance(it.get("image_text"), str) and it["image_text"].strip()):
        f.append("v2 visual card requires image_text")
    if not (isinstance(it.get("alt"), str) and it["alt"].strip()):
        f.append("v2 visual card requires alt")
    if not (isinstance(it.get("source_line"), str) and it["source_line"].strip()):
        f.append("v2 visual card requires source_line")
    okf, resolved = _resolve_image(it, path)
    if not okf:
        f.append("v2 visual card image_path must be a real readable local file (relative paths resolve beside the JSON)")
    else:
        fit = dict(it)
        fit["image_path"] = resolved
        f.extend(_im.check(fit))
    img = it.get("image_text") if isinstance(it.get("image_text"), str) else ""
    firsts = [x.splitlines()[0] for x in (text, img) if x.strip() and x.splitlines()]
    pm = _agm.PROMISE.search("\n".join(firsts))
    if pm and int(pm.group(1)) >= 3:
        n = int(pm.group(1))
        num_items = re.findall(r"(?m)^\s*\d+[.)]\s+\S", img)
        if len(num_items) < n:
            f.append(f"graphic promises {n} {pm.group(2)}, image_text has {len(num_items)} numbered entries")
    if img.strip() and text:
        tg = _lp.ngrams(text)
        ig = _lp.ngrams(img)
        if tg and len(tg & ig) / len(tg) > 0.12:
            f.append(f"4.4: post text and image repeat each other ({len(tg & ig)} shared 4-word runs)")
        try:
            arch = int(str(it.get("archetype")).split()[0].lstrip("#"))
        except (TypeError, ValueError, IndexError):
            arch = None
        if arch not in (5, 6, 10):
            tn = {m.group(0) for m in _lp.NUM.finditer(text)} - SMALL_NUMS
            inn = {m.group(0) for m in _lp.NUM.finditer(img)}
            if len(tn & inn) >= 3:
                f.append(f"4.4: post and image list the same numbers {sorted(tn & inn)[:6]}")
    return f


def check(it, ld, path=None):
    f = []
    f.extend(schema_fails(it))
    judge = it.get("blind_judge")
    if judge is not None and (not isinstance(judge, dict) or not gh.quoted(it, judge.get("weakest_line"))):
        f.append("STALE_JUDGE: blind_judge.weakest_line is not verbatim")
    if not isinstance(it.get("image_text", ""), str):
        f.append("image_text must be a string")
    f.extend(process_fails(it))
    f.extend(content_fails(it, ld, path))
    f.extend(visual_fails(it, path))
    ft_raw = _forward_test_raw(it)
    ft = ft_raw.strip() if isinstance(ft_raw, str) else ""
    if not ft:
        f.append("Stanley Forward Test missing: set forward_test to the one friend-kind a reader would DM this to")
    elif not FORWARD_PERSON.search(ft):
        f.append("Stanley Forward Test must name a kind of person (friend / builder / teammate / ...)")
    f.extend(_agm.format_switch_fails(it, path))
    f.extend(_agm.promise_fails(it))
    f.extend(_cbm.text_tells(it.get("text") if isinstance(it.get("text"), str) else "", "idea", str(it.get("id"))))
    return list(dict.fromkeys(f))


def write_receipts(items, gate_dir, *, mechanical=False):
    dfd = _gate_dirfd(gate_dir)
    written = []
    tmp = None
    try:
        for it in (items or []):
            if not isinstance(it, dict):
                raise ValueError("receipt item must be an object")
            iid = it.get("id")
            if not isinstance(iid, str) or not re.fullmatch(r"D[1-9][0-9]*", iid, re.ASCII):
                raise ValueError(f"unsafe receipt id {iid!r}")
            name = f"{iid}.gate_a.json" if mechanical else f"{iid}.ok"
            try:
                st = os.lstat(name, dir_fd=dfd)
            except FileNotFoundError:
                st = None
            if st is not None and stat.S_ISLNK(st.st_mode):
                raise ValueError(f"receipt path must not be a symlink: {name}")
            tmp = name + f".{os.getpid()}.{os.urandom(4).hex()}.tmp"
            data = ((json.dumps(gh.receipt(it)) if mechanical else gh.draft_hash(it)) + "\n").encode()
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW, 0o600, dir_fd=dfd)
            try:
                os.write(fd, data)
                os.fsync(fd)
            finally:
                os.close(fd)
            os.replace(tmp, name, src_dir_fd=dfd, dst_dir_fd=dfd)
            tmp = None
            written.append(name)
            try:
                os.fsync(dfd)
            except OSError:
                pass
    except Exception:
        if tmp is not None:
            try:
                os.unlink(tmp, dir_fd=dfd)
            except OSError:
                pass
        for name in written:
            try:
                os.unlink(name, dir_fd=dfd)
            except OSError:
                pass
        raise
    finally:
        try:
            os.close(dfd)
        except OSError:
            pass


def selfcheck():
    import contextlib, copy, io, struct, tempfile
    ld = lint_mod()
    checks = []

    def add(name, ok):
        checks.append((name, bool(ok)))

    from unittest.mock import patch
    with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, COS_GATE_KEY_PATH=str(Path(td) / "test.key")):
        td = Path(td)

        def mut(base, key=None, val=None, **kw):
            c = copy.deepcopy(base)
            if key is not None:
                c[key] = val
            c.update(kw)
            return c

        def drop(base, *keys):
            c = copy.deepcopy(base)
            for k in keys:
                c.pop(k, None)
            return c

        def has(ms, sub):
            return any(sub in m for m in ms)

        def bad(it, sub, path=None):
            return has(check(it, ld, path), sub)

        def clean(it, path=None):
            if it.get("text") != base_text:
                it = mut(it, hooks_tested=[it["text"].splitlines()[0]] + v2["hooks_tested"][1:])
                it.pop("blind_judge", None)
            return check(it, ld, path) == []

        def legacy_bad(it, sub):
            return has(check_legacy_saved(it, ld), sub)

        def writepng(p, w=600, h=600):
            p.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + struct.pack(">II", w, h) + b"\x08\x02\x00\x00\x00")

        def wjson(p, obj):
            p.write_text(json.dumps(obj), encoding="utf-8")

        def run_main(args):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                return main([str(a) for a in args] + ["--gate-a-only"] + ([] if "--gate-dir" in args else ["--gate-dir", str(td / "auto")]))

        sheet = td / "sheet.png"
        writepng(sheet)
        legacy_cb = {
            "point": "finish one small task first",
            "audience": "solo builders",
            "style_profile": "rules/writer/voice-doc.md 2026-12-08",
            "ali_last_10": "cut filler and polish rhythm",
            "story_bible": ["S1"],
            "examples": ["E1"],
            "stories_used": [],
            "versions": [
                {"angle": "first angle", "text": "Alpha ships a small note."},
                {"angle": "second angle", "text": "Beta writes a small note."},
                {"angle": "third angle", "text": "Gamma reads a small note."},
                {"angle": "fourth angle", "text": "Delta keeps a small target."},
                {"angle": "fifth angle", "text": "Epsilon closes a small loop."},
            ],
            "unusual": [1, 2],
            "pick": {"index": 1, "why": "it sounds like Ali"},
            "tells_check": {"checked_versions": 5, "lines": [], "final_pass": True},
        }
        base_text = "Write one small note before lunch and finish it."
        base_why = "No source post, a short desk note about finishing one small task."
        legacy = {
            "id": "L1", "format": "text", "text": base_text, "why": base_why,
            "topic_source": "local desk note", "cta": "none", "hook": 5,
            "forward_test": "a friend who builds quietly",
            "copy_bible": copy.deepcopy(legacy_cb),
        }
        v2 = {
            "id": "D1", "idea_version": 2, "format": "text", "text": base_text,
            "why": base_why, "topic_source": "local desk note", "cta": "none", "hook": 5,
            "forward_test": "a friend who builds quietly",
            "point": "finish one small task first", "audience": "solo builders",
            "angles_tested": ["time boxing", "task size", "notifications"],
            "hooks_tested": [base_text, "morning dash", "task list", "inbox later", "one finish"],
            "blind_judge": {"score": 17, "weakest_line": base_text, "rounds": 1},
        }
        v2v = mut(
            v2, "id", "D2", format="graphic", image_path=str(sheet),
            image_text="Finish one small task before noon",
            alt="Desk note card with one small task",
            source_line="local desk sheet",
        )

        add("normalize whitespace", _norm_space(" A  B ") == "a b")
        add("why repackage prefix", bool(WHY_OK.search("Repackage of @Ali_Homsi 123")))
        add("why wave prefix", bool(WHY_OK.search("Wave from @Ali_Homsi 42")))
        add("solicitation pattern", any(p.search("bookmark this") for p in SOLICIT))

        # Legacy saved cards and the pre-v2 boundary
        add("legacy saved clean passes", check_legacy_saved(legacy, ld) == [])
        add("legacy saved malformed copy_bible fails", has(check_legacy_saved(mut(legacy, copy_bible="nope"), ld), "copy_bible"))
        cb_nover = copy.deepcopy(legacy_cb)
        cb_nover.pop("versions")
        add("legacy saved missing versions fails", legacy_bad(mut(legacy, copy_bible=cb_nover), "CB-10"))
        add("legacy saved dash fails", legacy_bad(mut(legacy, text="Write one small note \u2014 today."), "em/en dash"))
        add("legacy saved absent Forward Test fails", legacy_bad(drop(legacy, "forward_test"), "Forward Test missing"))
        add("legacy saved bad why fails", legacy_bad(mut(legacy, why="A random desk note"), "why must start"))
        add("legacy saved stock opener fails", legacy_bad(mut(legacy, text="Nobody remembers your best post."), "stock opener"))
        add("legacy card needs tested opener", has(check(legacy, ld), "OPENER_UNTESTED"))
        repurpose = mut(v2, why="Repurpose of @Ali_Homsi 12")
        repurpose.pop("hook", None)
        add("repurpose needs hook", bad(repurpose, "Ryan hook"))
        quote_url = "https://x.com/Ali_Homsi/status/12345"
        quote = drop(mut(v2, why="Quote of @Ali_Homsi 12345", quote_url=quote_url,
                         sources=[quote_url]), "hook", "hooks_tested")
        add("partial quote id fails", bad(mut(quote, why="Quote of @Ali_Homsi 12"), "status ID"))
        add("second partial id fails", bad(mut(quote, why="Quote of @Ali_Homsi 15",
            quote_url=quote_url.replace("12345", "15345")), "status ID"))
        add("quote without hook stays exempt", clean(quote))
        add("quote card without quote_url fails", bad(mut(quote, quote_url=None), "requires quote_url"))
        add("quote card with invalid quote_url fails", bad(mut(quote, quote_url="not-a-url"), "quote_url must be a valid"))

        # Valid v2 text and visual cards
        add("valid v2 text card passes", clean(v2))
        add("valid v2 visual card passes", clean(v2v))
        add("relative image_path resolves beside JSON", clean(mut(v2v, image_path="sheet.png"), td / "card.json"))
        add("legacy process cannot replace hooks",
            not clean(drop(mut(v2, copy_bible=copy.deepcopy(legacy_cb)), "point", "audience", "angles_tested", "hooks_tested")))
        add("v2 may include valid legacy evidence alongside flat fields", clean(mut(v2, copy_bible=copy.deepcopy(legacy_cb))))
        add("legacy process requires opener",
            has(check(drop(mut(v2, copy_bible=copy.deepcopy(legacy_cb)), "blind_judge", "point", "audience", "angles_tested", "hooks_tested"), ld),
                "OPENER_UNTESTED"))

        # Why prefixes and 300/301 boundary
        for pref in ("Repurpose of @Ali_Homsi 12", "Experiment from @Ali_Homsi 108",
                     "Quote of @Ali_Homsi 15345", "Repackage of @Ali_Homsi 12"):
            extra = {"quote_url": "https://x.com/Ali_Homsi/status/15345", "sources": ["https://x.com/Ali_Homsi/status/15345"]} if pref.startswith("Quote of") else {}
            add(f"why prefix accepts {pref.split()[0]}", clean(mut(v2, why=pref, **extra)))
        wave_ok = mut(v2, why="Wave from @Ali_Homsi 12", wave_caught=True, source_age_h=6)
        add("why prefix accepts Wave from with wave fields", clean(wave_ok))
        add("Wave from requires wave_caught true", bad(mut(v2, why="Wave from @Ali_Homsi 12"), "requires wave_caught: true"))
        add("Wave from requires finite source_age_h", bad(mut(v2, why="Wave from @Ali_Homsi 12", wave_caught=True), "requires a finite source_age_h"))
        add("Wave from rejects nan source_age_h", bad(mut(wave_ok, source_age_h=float("nan")), "requires a finite source_age_h"))
        add("source_age_h on other cards must be finite", bad(mut(v2, source_age_h=-1), "source_age_h must be"))
        add("why accepts no source post", clean(mut(v2, why="No source post")))
        add("why at 300 chars passes", clean(mut(v2, why="No source post " + "a" * (300 - len("No source post ")))))
        add("why at 301 chars fails", bad(mut(v2, why="No source post " + "a" * (301 - len("No source post "))), "over 300 chars"))
        add("blank why fails", bad(mut(v2, why="   "), "why must start"))

        # Text length boundary and blank fields
        add("text 1 char passes", clean(mut(v2, text="a")))
        add("text 2000 chars passes", clean(mut(v2, text=("finish small tasks " * 200)[:2000])))
        add("text 2001 chars fails", bad(mut(v2, text="finish small tasks " * 300), "over 2000 chars"))
        add("blank text fails", bad(mut(v2, text="   "), "text missing"))
        add("blank point fails", bad(mut(v2, point=""), "point must be a nonblank string"))
        add("blank audience fails", bad(mut(v2, audience=" "), "audience must be a nonblank string"))
        add("blank topic_source fails", bad(mut(v2, topic_source="  "), "topic_source missing"))
        add("blank cta fails", bad(mut(v2, cta="  "), "cta missing"))
        add("blank angle item fails", bad(mut(v2, angles_tested=["time boxing", "  ", "task size"]), "angles_tested must contain distinct"))
        add("blank forward_test fails", bad(mut(v2, forward_test=""), "Forward Test missing"))
        add("partial flat evidence fails incomplete",
            has(check(drop(v2, "point", "audience", "hooks_tested"), ld), "v2 flat evidence incomplete"))
        add("flat evidence absent without copy_bible fails missing",
            has(check(drop(v2, "point", "audience", "angles_tested", "hooks_tested"), ld), "v2 process evidence missing"))
        add("malformed copy_bible object fails", bad(mut(v2, copy_bible="nope"), "copy_bible must be an object"))

        # Hard bans
        add("em dash in text fails", bad(mut(v2, text="Write one small note \u2014 today."), "em/en dash in text"))
        add("en dash in text fails", bad(mut(v2, text="Write one small note \u2013 today."), "em/en dash in text"))
        add("em dash in why fails", bad(mut(v2, why=base_why + " \u2014 note"), "em/en dash in why"))
        add("double hyphen in why fails", bad(mut(v2, why=base_why + " with \x2d\x2d note"), "double hyphen in why"))
        add("double hyphen in text fails", bad(mut(v2, text="Write one small note \x2d\x2d today."), "double hyphen in text"))
        thread = mut(v2, format="thread", text="First line here.\n---\nSecond line habits.")
        add("thread standalone three-hyphen separator is allowed", clean(thread))
        add("thread malformed separator fails double hyphen", bad(mut(thread, text="First line here.\n----\nSecond line habits."), "double hyphen"))
        add("three hyphens outside thread format fails", bad(mut(v2, text="First line here.\n---\nSecond line habits."), "double hyphen"))
        add("banned I'd frame fails", bad(mut(v2, text="I'd keep each agent to one job."), "banned frame"))
        add("banned if I were you frame fails", bad(mut(v2, text="If I were you I would keep one small note."), "banned frame"))
        add("banned slop frame fails", bad(mut(v2, text="Here's the thing about small tasks."), "banned frame"))
        add("hashtag fails", bad(mut(v2, text="Finish small tasks #build today."), "#build"))
        add("private follower goal fails", bad(mut(v2, text="Reach 20k followers with one small note."), "private goal"))
        add("Pura metric is private", bad(mut(v2, text="Pura revenue grew after launch."), "private goal (Pura metrics are private)"))
        add("vague claim fails", bad(mut(v2, text="Finish small tasks and save hours every week."), "vague benefit"))
        add("stock opener fails", bad(mut(v2, text="Nobody remembers your best post."), "stock opener"))
        add("AI tell word fails", bad(mut(v2, text="We leverage a small desk note today."), "tell T06"))
        add("link in body fails", bad(mut(v2, text="Read https://example.com today."), "no http(s) link in post body text"))

        # Engagement solicitation
        for phrase in ("Bookmark this post.", "RETWEET if you agree.", "Comment 3 tips below.",
                       "comment below", "Follow for more.", "Like if you agree.",
                       "Drop a comment.", "Repost to save."):
            add(f"solicitation rejected: {phrase}",
                bad(mut(v2, text=base_text + " " + phrase), "engagement solicitation in text"))
        add("solicitation in cta case/line normalized fails",
            bad(mut(v2, cta="COMMENT\nBELOW"), "engagement solicitation in cta"))
        add("save the image cue without a sheet fails", bad(mut(v2, cta="Save the image"), "needs a real attached sheet"))
        add("tag your Grok cue without a sheet fails", bad(mut(v2, cta="Tag your Grok @Bot"), "needs a real attached sheet"))
        add("save the image cue passes on a real attached sheet", clean(mut(v2v, cta="Save the image")))
        add("tag your Grok cue passes on a real attached sheet", clean(mut(v2v, cta="Tag your Grok @Bot")))
        add("allowed cue does not exempt the rest of the text",
            bad(mut(v2v, cta="Save the image. Bookmark this."), "engagement solicitation in cta"))

        # Hooks, angles and counts
        for h in (0, 51, 31, "abc", "", True):
            add(f"invalid hook {h!r} fails", bad(mut(v2, hook=h), "hook"))
        add("hook 31 is banned", bad(mut(v2, hook=31), "hook #31 is banned"))
        for h in (1, 50, "#5", "12"):
            add(f"valid hook {h!r} passes", clean(mut(v2, hook=h)))
        add("original idea needs a Ryan hook", bad(drop(v2, "hook"), "original post idea needs a Ryan hook"))
        direct = mut(v2, hook="direct")
        add("direct opening passes with fixture ranges", clean(direct))
        v6_direct = mut(direct, postlab_v6=True)
        add("v6 original direct opening fails",
            bad(v6_direct, "Post Lab v6 original post requires a numbered Ryan hook # 1..50 (not direct)"))
        add("v6 original numbered hook passes", clean(mut(v6_direct, hook=8)))
        add("direct template is literal direct", gh.template(direct) == "direct")
        add("direct hook changes draft hash", gh.draft_hash(direct) != gh.draft_hash(v2))
        add("direct still needs 3 angles",
            bad(mut(direct, angles_tested=["time boxing", "task size"]), "angles_tested must list 3 to 5"))
        add("direct still needs 5 hooks",
            bad(mut(direct, hooks_tested=[base_text, "morning dash", "task list", "inbox later"]), "hooks_tested must list 5 to 10"))
        for h in ("Direct", " direct ", "#direct"):
            add(f"invalid direct variant {h!r} fails", bad(mut(v2, hook=h), "hook must be a Ryan hook #"))
        add("direct spacing mismatch fails exact opener",
            bad(mut(direct, text="Write one small note  before lunch and finish it.\nSecond line."), "OPENER_UNTESTED"))
        add("direct blank leading line fails opener",
            bad(mut(direct, text="\n" + base_text), "OPENER_UNTESTED"))
        add("direct empty text fails opener guard", bad(mut(direct, text=""), "OPENER_UNTESTED"))
        add("direct malformed hooks list fails opener guard", bad(mut(direct, hooks_tested="nope"), "OPENER_UNTESTED"))
        add("quote with direct and tested openings passes mechanics",
            clean(mut(quote, hook="direct", hooks_tested=v2["hooks_tested"])))
        add("v6 quote with direct and tested openings passes mechanics",
            clean(mut(quote, hook="direct", hooks_tested=v2["hooks_tested"], postlab_v6=True)))
        add("quote with direct alone fails", bad(mut(quote, hook="direct"), "OPENER_UNTESTED"))

        copy_failure = "private CoS punctuation rule leaked into public copy (em/en dash mention)"
        punctuation_text = mut(v2, text=base_text + "\nremove em dashes")
        punctuation_image = mut(v2v, image_text=v2v["image_text"] + "\nEN-DASH")
        add("punctuation rule mention in post text fails", bad(punctuation_text, copy_failure))
        add("punctuation rule mention in image text fails", bad(punctuation_image, copy_failure))
        add("typography intent allows punctuation rule mention in post text",
            not bad(mut(punctuation_text, postlab_intent="typography"), copy_failure))
        add("typography intent allows punctuation rule mention in image text",
            not bad(mut(punctuation_image, postlab_intent="typography"), copy_failure))
        add("quote without hooks keeps null template", gh.template(quote) is None)
        add("2 angles fails", bad(mut(v2, angles_tested=["angle a", "angle b"]), "angles_tested must"))
        add("5 angles passes", clean(mut(v2, angles_tested=["angle a", "angle b", "angle c", "angle d", "angle e"])))
        add("6 angles fails", bad(mut(v2, angles_tested=["angle a", "angle b", "angle c", "angle d", "angle e", "angle f"]), "angles_tested must"))
        add("normalized angle duplicate fails",
            bad(mut(v2, angles_tested=["Time Boxing", "  time   boxing ", "task size"]), "angles_tested must contain distinct"))
        add("4 hooks fails", bad(mut(v2, hooks_tested=["h1", "h2", "h3", "h4"]), "hooks_tested must"))
        add("10 hooks passes", clean(mut(v2, hooks_tested=[base_text] + [f"hook {i}" for i in range(9)])))
        add("11 hooks fails", bad(mut(v2, hooks_tested=[f"hook {i}" for i in range(11)]), "hooks_tested must"))
        add("normalized hook duplicate fails",
            bad(mut(v2, hooks_tested=["open loop note", "Open   Loop Note", "task list", "inbox later", "one finish"]), "hooks_tested must contain distinct"))
        nine_hooks = [f"hook {i}" for i in range(9)]
        ten_hooks = [base_text] + [f"hook {i}" for i in range(9)]
        add("article 9 hooks fails", bad(mut(v2, format="article", hooks_tested=nine_hooks), "exactly 10 distinct hooks"))
        add("article 10 hooks passes", clean(mut(v2, format="article", hooks_tested=ten_hooks)))
        add("pillar archetype 10 with 9 hooks fails", bad(mut(v2, archetype=10, hooks_tested=nine_hooks), "exactly 10 distinct hooks"))
        add("pillar archetype 10 with 10 hooks passes", clean(mut(v2, archetype=10, hooks_tested=ten_hooks)))

        # Historical scores have no authority. All external evidence must match.
        add("no self score needed", clean(drop(v2, "blind_judge")))
        for score in (0, 17, 20):
            add("stale judge quote rejected regardless of score",
                bad(mut(v2, blind_judge={"score": score, "weakest_line": "stale"}), "STALE_JUDGE"))
        for stage, keys in gh.CHECKS.items():
            r = gh.receipt(v2, stage, reviewer_model=gh.MODEL, failed_checks=[], weakest_line=base_text,
                           checks={k: {"status": "PASS", "evidence": base_text} for k in keys})
            gh.validate(v2, stage, r)
            for key in keys:
                for field, value in (("status", "FAIL"), ("evidence", "unrelated")):
                    broken = copy.deepcopy(r)
                    broken["checks"][key][field] = value
                    try:
                        gh.validate(v2, stage, broken)
                    except ValueError:
                        add(f"reject {key} bad {field}", True)
                    else:
                        add(f"reject {key} bad {field}", False)

        # A line break can continue a claim. An image label cannot.
        bank, algo = _bank_algo()
        for body, label, expected in (
                ("Playback 10x", "Reach chart", "10x speed"),
                ("Playback 10x", "Study results", "10x speed"),
                ("10x\nyour reach", "Study results", "10x reach"),
                ("Try one growth experiment.", "10x\u00a0your\u202freach", "10x reach")):
            for field in ("facts", "sources"):
                for value in ("10x speed", "10x reach"):
                    card = mut(v2v, text=base_text + "\n" + body, image_text=label)
                    card[field] = [f"num:{value}|https://example.org/study"]
                    name = f"claim boundary {body!r} {label!r} {field} {value}"
                    issues = check(card, ld)
                    add(name, issues == [] if value == expected else has(issues, "unbacked"))
                    for path, errors in (("legacy", check_legacy_saved(card, ld)),
                                         ("post", _lp.check(card, bank, algo, ld))):
                        add(f"{name} {path}", has(errors, "unbacked") == (value != expected))

        # Visual metadata, file and ngram overlap
        add("visual missing image_path fails", bad(drop(v2v, "image_path"), "requires image_path"))
        add("visual missing image_text fails", bad(drop(v2v, "image_text"), "requires image_text"))
        add("visual missing alt fails", bad(drop(v2v, "alt"), "requires alt"))
        add("visual missing source_line fails", bad(drop(v2v, "source_line"), "requires source_line"))
        add("visual missing file fails", bad(mut(v2v, image_path=str(td / "missing.png")), "real readable local file"))
        broken = td / "broken.png"
        broken.write_bytes(b"not a png")
        add("visual invalid PNG fails dimensions", bad(mut(v2v, image_path=str(broken)), "could not read image dimensions"))
        smallimg = td / "small.png"
        writepng(smallimg, 599, 599)
        add("visual too-small PNG fails", bad(mut(v2v, image_path=str(smallimg)), "too small"))
        add("visual ngram overlap >12% fails",
            bad(mut(v2v, image_text="Write one small note before lunch and finish it again"), "repeat each other"))

        # Numeric safeguards
        add("unsourced number >10 fails", bad(mut(v2, text="Write one small note and get 12 replies."), "number without a source"))
        add("unsourced small time unit fails", bad(mut(v2, text="Write one small note in 5 minutes and finish."), "number without a source"))
        add("num: evidence in sources backs the number",
            clean(mut(v2, text="Write one small note and get 12 replies.", sources=["num:12|https://example.com/post"])))
        add("numbers bank F id backs matching numbers",
            clean(mut(v2, text="A viral post had 255k impressions.", sources=["F01"])))
        add("algo max_post_age backs 48",
            clean(mut(v2, text="Wait 48 hours before trying again.", sources=["algo:max_post_age"])))
        add("bare URL never backs unrelated number",
            bad(mut(v2, text="Write one small note and get 14 replies.", sources=["https://example.com/post"]), "number without a source"))
        add("bare bank id never backs unrelated number",
            bad(mut(v2, text="Write one small note and get 14 replies.", sources=["F01"]), "number without a source"))
        add("image only unsourced digits fail numeric check",
            has(check(mut(v2v, image_text="14 replies on a card"), ld), "number without a source"))
        add("URL digits in image text are excluded from claim tokenization",
            not has(check(mut(v2v, image_text="Sheet at https://example.com/item/2026 today"), ld), "number without a source"))
        add("caption digits outside URLs remain checked",
            has(check(mut(v2v, image_text="Sheet at https://example.com/item has 14 replies"), ld), "number without a source"))
        add("quoted words without sources fail",
            has(check(mut(v2, text="A builder said \"finish one small desk note today before lunch\" last week."), ld), "quoted words"))
        add("quoted words with a source pass quote check",
            not has(check(mut(v2, text="A builder said \"finish one small desk note today before lunch\" last week.", sources=["https://example.com/post"]), ld), "quoted words"))
        add("structural numbering is not a numeric claim",
            clean(mut(v2, text="Steps for a quiet desk:\n1. pick one task\n2. finish it")))

        # Format lock and promise
        add("format downgrade fails", bad(mut(v2, original_format="graphic"), "format switched"))
        add("dropped image note fails", bad(mut(v2, why=base_why + " plain text"), "format switched"))
        add("promised list not delivered fails",
            bad(mut(v2, text="5 desk prompts (steal):\nfirst only\nsecond only"), "promise not delivered"))
        add("promised list delivered passes",
            clean(mut(v2, text="5 desk prompts (steal):\n- alpha\n- beta\n- gamma\n- delta\n- epsilon")))

        # Cooked cards
        add("cooked multiline fails", bad(mut(v2, text="how cooked is your build?\nSecond line."), "banned frame"))
        add("cooked used frame fails", bad(mut(v2, text="how cooked is your career path?"), "banned frame"))
        add("cooked object subject fails", bad(mut(v2, text="how cooked is your phone?"), "banned frame"))
        add("cooked mortality subject fails", bad(mut(v2, text="how cooked is your death?"), "banned frame"))

        # Batch CLI and receipts
        valid_path = td / "valid.json"
        wjson(valid_path, {"items": [v2]})
        add("CLI valid batch exits 0", run_main([valid_path]) == 0)
        dup_path = td / "dup.json"
        wjson(dup_path, {"items": [v2, mut(v2)]})
        add("duplicate ID batch rejected", run_main([dup_path]) == 1)
        badobj_path = td / "badobj.json"
        wjson(badobj_path, {"items": [123]})
        add("malformed card object rejected", run_main([badobj_path]) == 1)
        empty_path = td / "empty.json"
        wjson(empty_path, {"items": []})
        add("empty batch rejected", run_main([empty_path]) == 2)
        badjson_path = td / "bad.json"
        badjson_path.write_text("{not json", encoding="utf-8")
        add("bad JSON rejected", run_main([badjson_path]) == 2)
        add("missing file rejected", run_main([td / "nope.json"]) == 2)
        badid_gate = td / "badid_gate"
        badid_path = td / "badid.json"
        wjson(badid_path, {"items": [mut(v2, id="BAD")]})
        add("gate requires canonical D numbers", run_main([badid_path, "--gate-dir", badid_gate]) == 1 and not badid_gate.exists())

        gate = td / "gate"
        add("receipt writing via --gate-dir exits 0", run_main([valid_path, "--gate-dir", gate]) == 0)
        receipt = gate / "D1.gate_a.json"
        add("A only, no final receipt", json.loads(receipt.read_text())["draft_hash"] == gh.draft_hash(v2) and not (gate / "D1.ok").exists())

        ugate = td / "ugate"
        utext = "Caf\u00e9 \u4e2d\u6587"
        write_receipts([{"id": "D1", "text": utext}], ugate)
        exp_u = (gh.draft_hash({"text": utext}) + "\n").encode("utf-8")
        add("receipt exact Unicode sha256 and newline", (ugate / "D1.ok").read_bytes() == exp_u)

        stale_gate = td / "stale_gate"
        stale_gate.mkdir()
        stale = stale_gate / "D1.ok"
        stale.write_text("stale receipt", encoding="utf-8")
        stale_path = td / "stale.json"
        wjson(stale_path, {"items": [mut(v2, blind_judge={"score": 16.99, "weakest_line": "x", "rounds": 1})]})
        add("stale receipt is invalidated before checks", run_main([stale_path, "--gate-dir", stale_gate]) == 1 and not stale.exists())

        keep_gate = td / "keep_gate"
        keep_gate.mkdir()
        untouched = keep_gate / "BAD.ok"
        untouched.write_text("keep", encoding="utf-8")
        keep_path = td / "keep.json"
        wjson(keep_path, {"items": [mut(v2, id="BAD")]})
        add("gate validates IDs before clearing receipts", run_main([keep_path, "--gate-dir", keep_gate]) == 1 and untouched.exists())

        fail_gate = td / "fail_gate"
        fail_gate.mkdir()
        for name in ("D1.ok", "D2.ok"):
            (fail_gate / name).write_text("old", encoding="utf-8")
        d2_bad = mut(v2, "id", "D2", text="Plan one small note before lunch and finish it.",
                     blind_judge={"score": 16.99, "weakest_line": "x", "rounds": 1})
        fail_path = td / "fail_batch.json"
        wjson(fail_path, {"items": [v2, d2_bad]})
        add("failed batch clears stale markers with no partial success",
            run_main([fail_path, "--gate-dir", fail_gate]) == 1 and list(fail_gate.glob("*.ok")) == [])

        trav_gate = td / "trav_gate"
        trav_path = td / "trav.json"
        wjson(trav_path, {"items": [mut(v2, id="../evil")]})
        add("gate traversal ID rejected without writing outside",
            run_main([trav_path, "--gate-dir", trav_gate]) == 1 and not (td / "evil.ok").exists())
        dotdot_gate = td / "dotdot_gate"
        ddpath = td / "sub" / ".." / "dotdot_gate"
        add("gate-dir with .. rejected", run_main([valid_path, "--gate-dir", ddpath]) == 2 and not dotdot_gate.exists())
        raised = False
        try:
            write_receipts([{"id": "../evil", "text": "x"}], td / "wgate")
        except ValueError:
            raised = True
        add("write_receipts rejects unsafe ids", raised and not (td / "evil.ok").exists())

        egate = td / "egate"
        egate.mkdir()
        (egate / "D2.ok").mkdir()
        raised = False
        try:
            write_receipts([{"id": "D1", "text": "one"}, {"id": "D2", "text": "two"}], egate)
        except Exception:
            raised = True
        add("receipt write error cleans new markers",
            raised and not (egate / "D1.ok").exists() and not any(p.name.endswith(".tmp") for p in egate.iterdir()))

        add("clean video fixture passes", clean(mut(v2, format="video")))
        add("generic Forward Test fails", bad(mut(v2, forward_test="a person on the internet"), "must name a kind of person"))
        add("Grok Bot subject triggers visual card requirement",
            has(check(mut(v2, text="Grok Bot writes one small note before lunch."), ld), "v2 visual card requires image_path"))
        add("raw facts number string does not back claim",
            bad(mut(v2, text="Write one small note and get 14 replies.", facts=["14"]), "number without a source"))
        add("non-list facts rejected", bad(mut(v2, facts="14"), "facts must be a list of strings"))
        add("short quoted words without sources fail",
            bad(mut(v2, text="They said \"keep going\" today."), "quoted words"))
        add("quoted words in image_text without sources fail",
            bad(mut(v2v, image_text="Sheet says \"ship small\" today"), "quoted words"))
        add("graphic promised numbered items require numbered image_text",
            has(check(mut(v2v, text="5 desk prompts for the card", image_text="Desk prompts for quiet days"), ld), "graphic promises 5"))
        add("benign repost wording is allowed",
            not has(check(mut(v2, text=base_text + " Repost your own note."), ld), "engagement solicitation"))
        add("benign like if wording is allowed",
            not has(check(mut(v2, text=base_text + " Like if you want."), ld), "engagement solicitation"))
        batch_path = td / "batch_same.json"
        b2 = mut(v2, "id", "D2", text="Write one small task before lunch and finish it.")
        wjson(batch_path, {"items": [v2, b2]})
        add("batch identical first three words fails", run_main([batch_path]) == 1)
        add("batch sameness helper detects duplicate openers",
            has(_cbm.batch_fails([("D1", base_text), ("D2", b2["text"])], kind="idea"), "batch sameness"))
        nan_path = td / "nan.json"
        nan_path.write_text('{"items": [{"id": "D1", "text": NaN}]}', encoding="utf-8")
        add("NaN JSON rejected with exit 2", run_main([nan_path]) == 2)
        kw_gate = td / "kw_gate"
        write_receipts(items=[{"id": "D1", "text": base_text}], gate_dir=kw_gate)
        add("write_receipts keyword signature works", (kw_gate / "D1.ok").exists())

        # Round 2 surgical fixes
        sib = td / "tmp"
        sib_in = sib / "input" / "gate-in.json"
        sib_in.parent.mkdir(parents=True)
        wjson(sib_in, {"items": [v2]})
        sib_gate = sib / "receipts"
        add("sibling tmp/input file and tmp/receipts gate dir allowed",
            run_main([sib_in, "--gate-dir", sib_gate]) == 0 and (sib_gate / "D1.gate_a.json").exists())
        add("same-dir gate overlap rejected", run_main([sib_in, "--gate-dir", sib_in.parent]) == 2)
        anc = td / "anc"
        anc.mkdir()
        anc_in = anc / "gate-in.json"
        wjson(anc_in, {"items": [v2]})
        add("ancestor gate dir overlap rejected", run_main([anc_in, "--gate-dir", anc]) == 2)
        ov = td / "ov"
        ov.mkdir()
        ov_in = ov / "D1.ok"
        wjson(ov_in, {"items": [v2]})
        add("double-slash gate path rejected and D1.ok kept", run_main([ov_in, "--gate-dir", "/" + str(ov)]) == 2 and ov_in.exists())
        real_g = td / "real_g"
        real_g.mkdir()
        link_g = td / "link_g"
        try:
            os.symlink(str(real_g), str(link_g))
        except OSError:
            link_g = None
        if link_g is not None:
            add("symlinked gate ancestor rejected",
                run_main([valid_path, "--gate-dir", link_g / "sub"]) == 2 and not (real_g / "sub").exists())
        pmode_gate = td / "pmode_gate"
        pmode_gate.mkdir()
        os.chmod(pmode_gate, 0o755)
        run_main([valid_path, "--gate-dir", pmode_gate])
        add("pre-existing gate dir mode is not chmodded", (pmode_gate.stat().st_mode & 0o777) == 0o755)
        add("new receipt dir created with mode 0o700", (sib_gate.stat().st_mode & 0o777) == 0o700)
        add("replaces_idea_id string D9 rejected", has(schema_fails(mut(v2, replaces_idea_id="D9")), "replaces_idea_id must be a positive integer"))
        add("replaces_idea_id positive integer accepted", schema_fails(mut(v2, replaces_idea_id=9)) == [] and schema_fails(mut(v2, replaces_idea_id=True)) != [])
        add("redraft_token blank rejected", has(schema_fails(mut(v2, redraft_token="   ")), "redraft_token must be a nonblank string"))
        add("redraft_token nonblank accepted", schema_fails(mut(v2, redraft_token="redraft-D1-20261208")) == [])
        add("non-string lane is a clean diagnostic", bad(mut(v2, lane=["pain"]), "lane must be one of"))
        add("string preflight is a clean diagnostic", bad(mut(v2, preflight="nope"), "preflight must be an object"))
        add("Unicode handle digits rejected in why", bad(mut(v2, why="Repurpose of @Ali_Homsi \u0661\u0662"), "why must start"))
        add("expanded small unit sales claim fails", bad(mut(v2, text="Finish one small note before lunch and log 5 sales."), "number without a source"))
        add("expanded small unit signups claim fails", bad(mut(v2, text="Finish one small note before lunch and get 3 signups."), "number without a source"))
        add("expanded small unit clicks claim fails", bad(mut(v2, text="Finish one small note before lunch and get 8 clicks."), "number without a source"))
        add("expanded small unit backed claim passes",
            not has(check(mut(v2, text="Finish one small note before lunch and get 8 clicks.", sources=["num:8|https://example.com/post"]), ld), "number without a source"))
        add("whitespace padded save the image cue still needs sheet", bad(mut(v2, cta="Save   the image"), "needs a real attached sheet"))
        add("newline split tag your Grok cue still needs sheet", bad(mut(v2, cta="Tag your\nGrok @Bot"), "needs a real attached sheet"))
        expo_path = td / "expo.json"
        expo_path.write_text('{"items": [{"id": "D1", "blind_judge": {"score": 1e999, "weakest_line": "x", "rounds": 1}}]}', encoding="utf-8")
        add("overflow exponent JSON rejected with exit 2", run_main([expo_path]) == 2)
        huge_path = td / "huge.json"
        huge_path.write_text('{"items": [{"id": "D1", "blind_judge": {"score": ' + "9" * 400 + ', "weakest_line": "x", "rounds": 1}}]}', encoding="utf-8")
        add("oversized integer score rejected without OverflowError", run_main([huge_path]) == 1)

        # PART5

    failed = [name for name, ok in checks if not ok]
    for name in failed:
        print(f"FAIL selfcheck: {name}")
    if failed:
        return 1
    print(f"selfcheck ok ({len(checks)} checks)")
    return 0


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip(), file=sys.stderr); return 2
    if argv == ["--selfcheck"]:
        return selfcheck()
    mechanical = "--gate-a-only" in argv
    argv = [x for x in argv if x != "--gate-a-only"]
    file_path = None
    gate = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--gate-dir":
            if i + 1 >= len(argv):
                print(f"error: {a} needs a directory", file=sys.stderr); return 2
            gv = argv[i + 1]; i += 2
            if not gv.strip() or gv.startswith("--"):
                print("error: --gate-dir needs a nonblank directory", file=sys.stderr); return 2
            gate = Path(gv)
        elif a.startswith("--gate-dir="):
            gv = a.split("=", 1)[1]
            if not gv.strip():
                print("error: --gate-dir needs a nonblank directory", file=sys.stderr); return 2
            gate = Path(gv); i += 1
        elif a.startswith("-"):
            print(f"error: unknown option {a}", file=sys.stderr); return 2
        elif file_path is None:
            file_path = a; i += 1
        else:
            print("error: only one IDEAS.json path is accepted", file=sys.stderr); return 2
    if file_path is None:
        print("error: IDEAS.json path required", file=sys.stderr); return 2
    def _bad_const(x):
        raise ValueError(f"invalid JSON constant {x!r}")
    def _finite_float(s):
        v = float(s)
        if not math.isfinite(v):
            raise ValueError(f"non-finite JSON number {s!r}")
        return v
    try:
        raw_in = Path(file_path).read_bytes().decode("utf-8")
        d = json.loads(raw_in, parse_constant=_bad_const, parse_float=_finite_float)
    except (OSError, UnicodeDecodeError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr); return 2
    _items = d.get("items") if isinstance(d, dict) else d
    if not isinstance(_items, list) or not _items:
        print("error: input must be {items:[Card]} or a non-empty [Card] list", file=sys.stderr); return 2
    if any(not isinstance(it, dict) for it in _items):
        print("FAIL batch: every card must be an object"); return 1
    if any(not isinstance(it.get("id"), str) for it in _items):
        print("FAIL batch: every card needs a string id"); return 1
    id_list = [it.get("id") for it in _items]
    if any(not x.strip() for x in id_list):
        print("FAIL batch: every card needs a nonblank id"); return 1
    dups = sorted({x for x in id_list if id_list.count(x) > 1})
    if dups:
        print(f"FAIL batch: duplicate card ids: {dups[:5]}"); return 1
    if gate is None:
        gate = RULES.parent / "state/gate"
    if gate is not None:
        try:
            _gate_raw_guard(gate)
            gate_abs = _gate_safety_check(gate)
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr); return 2
        try:
            inp_r = Path(file_path).resolve(strict=False)
            g_r = Path(gate_abs)
        except OSError as e:
            print(f"error: cannot resolve gate path: {e}", file=sys.stderr); return 2
        if _gate_overlaps_input(inp_r, g_r, file_path, gate_abs):
            print("error: --gate-dir must not overlap the input file", file=sys.stderr); return 2
        bad_ids = [x for x in id_list if not re.fullmatch(r"D[1-9][0-9]*", x, re.ASCII)]
        if bad_ids:
            print(f"FAIL batch: receipt gate requires canonical D numbers, got {bad_ids[:5]}"); return 1
        try:
            gate_dfd = _gate_dirfd(gate_abs)
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr); return 2
        except OSError as e:
            print(f"error: cannot create receipt directory {gate_abs}: {e}", file=sys.stderr); return 1
        try:
            for iid in id_list:
                if mechanical:
                    for stage in "abc":
                        try:
                            os.unlink(f"{iid}.gate_{stage}.json", dir_fd=gate_dfd)
                        except FileNotFoundError:
                            pass
                name = f"{iid}.ok"
                try:
                    st = os.lstat(name, dir_fd=gate_dfd)
                except FileNotFoundError:
                    continue
                except OSError as e:
                    print(f"error: cannot clear old receipt {iid}: {e}", file=sys.stderr); return 1
                if stat.S_ISLNK(st.st_mode):
                    print(f"error: old receipt must not be a symlink: {iid}", file=sys.stderr); return 2
                try:
                    os.unlink(name, dir_fd=gate_dfd)
                except FileNotFoundError:
                    pass
                except OSError as e:
                    print(f"error: cannot clear old receipt {iid}: {e}", file=sys.stderr); return 1
        finally:
            try:
                os.close(gate_dfd)
            except OSError:
                pass
    ld = lint_mod(); bad = 0
    for msg in _cbm.batch_fails([(it.get("id"), it.get("text") if isinstance(it.get("text"), str) else "") for it in _items], "idea"):
        bad += 1; print(f"FAIL batch: {msg}")
    for it in _items:
        fs = check(it, ld, Path(file_path))
        if fs:
            bad += 1
            for x in dict.fromkeys(fs): print(f"FAIL {it.get('id')}: {x}")
        else:
            print(f"OK   {it.get('id')}")
    if bad:
        print(f"{bad} idea(s) failed the idea gate (rules/ideas/lint-ideas.py)"); return 1
    if gate is not None:
        try:
            if not mechanical:
                for item in _items:
                    gh.verify(item, gate_abs)
            write_receipts(_items, gate_dir=gate_abs, mechanical=mechanical)
        except Exception as e:
            print(f"error: receipt write failed: {e}", file=sys.stderr); return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
