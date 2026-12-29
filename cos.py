#!/usr/bin/env python3
"""VPS Chief of Staff on Gemini 4 Neon (Antigravity, through x-creation's scripts/antigravity.py harness).

  python3 cos.py serve            tailnet-only web chat on 100.64.0.3:3095 (what ensure.sh keeps running)
  python3 cos.py ask "message"    one turn from the shell (same memory and history as the web chat)
  python3 cos.py chat             interactive shell chat
Reads ~/grokbot-mirror live and read-only. X reads only through cosctl.py x (burners via xread.py, one shared
budget). No X writes exist here.
"""
from enum import Enum, auto
import hashlib
import contextlib, fcntl, html, json, os, re, subprocess, sys, tempfile, time, uuid
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from state import postlab_v6

HOME = Path.home()
DIR = Path(__file__).resolve().parent
MIRROR = HOME / "grokbot-mirror"
REPO = HOME / "Repos/x-creation"
sys.path.insert(0, str(REPO / "scripts"))
import antigravity  # noqa: E402  read-only import of x-creation's Antigravity runner

MODEL = os.environ.get("COS_MODEL", "antigravity/gemini-4-neon")
HOST, PORT = "100.64.0.3", int(os.environ.get("COS_PORT", "3095"))
HIST, MEM, TASKS, DRAFTS, LOG = (DIR / "state/history.jsonl", DIR / "state/memory.md", DIR / "state/tasks.json",
                                 DIR / "state/drafts.json", DIR / "logs/turns.log")
CONTEXT_FILES = ["MAP.md", "OPERATOR.md", "README.md", "bots/roster.json", "bots/chief-of-staff/profile.json",
                 "routines-known/chief-of-staff.md", "x-growth/brand-brief.md", "x-growth/content-pillars.md",
                 "x-growth/voice-doc.md", "x-growth/post-queue.md", "x-growth/strategy-notes.md"]
PER_FILE, MAX_ROUNDS, MAX_X_READS, HIST_TURNS = 16000, 4, 3, 24
SECRETISH = re.compile(r"(api[_-]?key|secret|token|password|cookie|auth_token|ct0)\s*[:=]", re.I)
ACTION = re.compile(r"^\s*@@(\w+)\s*(.*)$")
DAMASCUS = timezone(timedelta(hours=3))

def now_s():
    return datetime.now(DAMASCUS).strftime("%a %b %-d %Y, %H:%M Damascus")

def jload(p, d):
    try:
        return json.loads(p.read_text())
    except Exception:
        return d

def jsave(p, v):
    # cos84 (Dec 7, 2026): unique temp name + atomic replace, so parallel threads never share a temp path
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(p.parent), prefix=p.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(json.dumps(v, indent=1, ensure_ascii=False))
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, p)
        _sync_dir(p.parent)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

# --- cos84: parallel Redraft threads share state/, so every read-modify-write goes through these locks ---------
RDIR = DIR / "state" / "redraft"          # claims/ locks/ results/ jobs/ (the dashboard Redraft pump writes claims)
DRAFTS_LOCK = DIR / "state" / ".drafts.lock"

@contextlib.contextmanager
def flock(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)

def add_draft(item):
    """Append one draft under the drafts lock and give it the next free D<n> id (never reused, never shared)."""
    with flock(DRAFTS_LOCK):
        ds = jload(DRAFTS, [])
        nums = [int(m.group(1)) for x in ds if (m := re.fullmatch(r"D(\d+)", str(x.get("id", ""))))]
        item = postlab_v6.prepare(item, ds)
        item["id"] = f"D{(max(nums) if nums else 0) + 1}"
        item.setdefault("saved", now_s()); item.setdefault("pushed", False)
        ds.append(item); jsave(DRAFTS, ds)
        return item["id"]

def update_draft(did, fields):
    """Replace fields of one unpushed draft under the drafts lock. (ok, message)."""
    with flock(DRAFTS_LOCK):
        ds = jload(DRAFTS, [])
        d = next((x for x in ds if str(x.get("id", "")).lower() == did.lower()), None)
        if d is None:
            return False, f"No draft {did}."
        if os.path.lexists(reservation(d)):
            return False, "Reconcile the reserved delivery before editing."
        if d.get("pushed"):
            return False, f"{d['id']} is already pushed; make a new draft instead."
        candidate = _unfinalized_copy(d)
        candidate.update({k: v for k, v in fields.items() if k not in ("id", "saved")})
        try:
            candidate = postlab_v6.prepare(candidate, ds, prior=d)
        except ValueError as exc:
            return False, str(exc)
        d.update({k: v for k, v in candidate.items() if k not in ("pushed", "accepted_ext_id")})
        jsave(DRAFTS, ds)
        return True, d["id"]

def _unfinalized_copy(d):
    candidate = dict(d)
    if candidate.get("pushed") is False:
        del candidate["pushed"]
    return candidate

def _validate_saved_route(d, rows):
    candidate = _unfinalized_copy(d)
    if postlab_v6.prepare(candidate, rows) != candidate:
        raise ValueError("Saved Post Lab v6 routing or source fields changed")

def _mark_pushed(did, media, ext_id, *, postlab_import=None):
    with flock(DRAFTS_LOCK):
        ds = jload(DRAFTS, [])
        for x in ds:
            if str(x.get("id", "")).lower() == did.lower():
                if postlab_import is not None:
                    if x.get("postlab_v6") is not True:
                        raise ValueError("Missing Post Lab v6 delivery marker")
                    x["postlab_import"] = postlab_import
                x["accepted_ext_id"] = ext_id
                x["pushed"] = True
                if media:
                    x["media"] = media
                jsave(DRAFTS, ds)
                return x if postlab_import is not None else None
        raise ValueError("Missing draft")

def idea_claim(idea_id):
    return jload(RDIR / "claims" / f"idea-{int(idea_id)}.json", None)

def claim_problem(idea_id, token):
    """None when this draft may replace the card, else the refusal line. Newest dashboard Redraft wins; a card
    is replaced once per claim. A draft with no claim file in play (manual push) is always allowed."""
    c = idea_claim(idea_id)
    if not c:
        return None
    state, owner = c.get("state"), c.get("token")
    if token:
        if token != owner:
            return (f"Refused: card #{idea_id} was claimed by a newer Redraft ({owner}); this draft ({token}) is "
                    "superseded. Stop, do not push, and report it.")
        if state != "open":
            return (f"Refused: card #{idea_id} is already {state} for {owner}. Do not push twice; report it.")
        return None
    return None

def _claim_close(idea_id, token, did, owner):
    path = RDIR / "claims" / f"idea-{int(idea_id)}.json"
    c = jload(path, None)
    if not c or c.get("state") != "open" or c.get("token") != owner:
        raise ValueError("Claim changed")
    c["state"] = "replaced" if token == c.get("token") else "replaced_manually"
    c["by_draft"] = did; c["closed_at"] = now_s()
    jsave(path, c)

def safe_mirror(rel):
    p = (MIRROR / rel.strip().lstrip("/")).resolve()
    base = MIRROR.resolve()
    if base not in p.parents and p != base:
        # x-creation/ in the mirror is relative symlinks into x-growth/; allow those resolved targets only
        if (base / "x-growth").resolve() not in p.parents:
            return None
    return p

def read_text(p, limit):
    try:
        t = p.read_text(errors="replace")
    except Exception as e:
        return f"(unreadable: {type(e).__name__})"
    if SECRETISH.search(t):
        t = SECRETISH.sub(lambda m: m.group(1) + "=[redacted]", t)
    return t[:limit] + ("\n...(truncated)" if len(t) > limit else "")

def build_system():
    parts = [(DIR / "SYSTEM.md").read_text(), f"\n## Now\n{now_s()}"]
    parts.append("\n## Durable memory (state/memory.md)\n" + (MEM.read_text() if MEM.exists() else "(empty)"))
    parts.append("\n## Open tasks\n" + json.dumps([t for t in jload(TASKS, []) if not t.get("done")], ensure_ascii=False))
    parts.append("\n## Saved drafts (not pushed unless marked)\n" + json.dumps(jload(DRAFTS, [])[-15:], ensure_ascii=False))
    for rel in CONTEXT_FILES:
        p = MIRROR / rel
        if p.exists():
            parts.append(f"\n## Mirror file: {rel}\n" + read_text(p, PER_FILE))
    return "\n".join(parts)

def run_action(name, arg, budget):
    arg = arg.strip()
    if name == "mirror_ls":
        p = safe_mirror(arg or ".")
        if not p or not p.is_dir():
            return "no such dir in the mirror"
        return "\n".join(sorted((c.name + ("/" if c.is_dir() else "")) for c in p.iterdir())[:200])
    if name == "mirror_read":
        p = safe_mirror(arg)
        if not p or not p.is_file():
            return "no such file in the mirror"
        return read_text(p, 30000)
    if name in ("x_search", "x_profile", "x_posts", "x_tweet", "burner_status"):
        kind = {"x_search": "search", "x_profile": "profile", "x_posts": "posts", "x_tweet": "tweet",
                "burner_status": "status"}[name]
        # Route every X read through cosctl.py, the single read path: it enforces the rolling 12-per-10-minute
        # cap, the 15s gap, and the reserve precheck. Calling xread.py directly here would have bypassed all
        # three and quietly reset the budget for anyone using this older shell entry.
        if kind != "status":
            if budget["x"] >= MAX_X_READS:
                return "refused: 3 X reads per turn already used"
            budget["x"] += 1
        try:
            # 600 clears the real worst case: precheck (up to 60s) + gap sleep (up to 120s) + xread.py (300s).
            out = subprocess.run([sys.executable, str(DIR / "cosctl.py"), "x", kind, arg], capture_output=True,
                                 text=True, timeout=600, cwd=str(DIR))
            return (out.stdout.strip() or "(no output)")[:12000]
        except subprocess.TimeoutExpired:
            return ("burner read timed out after 600s. The read slot is already spent and xread.py may still "
                    "be finishing in the background; check `cosctl.py x status` before trying again.")
    if name == "remember":
        with MEM.open("a") as f:
            f.write(f"- {datetime.now(DAMASCUS):%Y-%m-%d}: {arg}\n")
        return "saved to memory"
    if name == "task":
        ts = jload(TASKS, []); tid = f"T{len(ts) + 1}"
        ts.append({"id": tid, "text": arg, "added": now_s(), "done": False}); jsave(TASKS, ts)
        return f"task {tid} added"
    if name == "done":
        ts = jload(TASKS, [])
        for t in ts:
            if t["id"].lower() == arg.lower():
                t["done"] = True
        jsave(TASKS, ts); return f"{arg} marked done"
    if name == "draft":
        fmt, _, text = arg.partition("|")
        did = add_draft({"format": fmt.strip()[:30], "text": text.strip()[:2000]})
        return f"draft {did} saved (Ali can /push {did})"
    return f"unknown action {name}"

class Delivery(Enum):
    ACCEPTED = auto()
    COMPLETE = auto()
    REJECTED = auto()
    QUEUED = auto()
    PENDING = auto()
    CONFLICT = auto()
    OWNER_CHANGED = auto()
    SUPERSEDED = auto()
    REFUSED = auto()


def reservation(d):
    target = d.get("replaces_idea_id")
    if target is not None and (type(target) is not int or target < 1):
        raise ValueError("Invalid replacement")
    name = f"idea-{target}" if target else f"draft-{d['id']}"
    return RDIR / "deliveries" / (name + ".json")


def _sync_dir(path):
    fd = os.open(path, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _checksum(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()


def _reserve(path, record, *, uploading=None):
    path.parent.mkdir(mode=0o700, exist_ok=True)
    if path.parent.is_symlink() or path.parent.stat().st_mode & 0o077 or (uploading is None and os.path.lexists(path)):
        raise ValueError("Unsafe delivery reservation")
    if uploading is not None and _checksum(_read_reservation(path)) != _checksum(uploading):
        raise ValueError("Upload reservation changed")
    _sync_dir(path.parent.parent)
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w") as out:
            json.dump(dict(record, checksum=_checksum(record)), out)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, path)
        _sync_dir(path.parent)
    finally:
        Path(temp).unlink(missing_ok=True)


def _unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate key")
    return dict(pairs)


def _release(path, outcome):
    path.unlink()
    _sync_dir(path.parent)
    return outcome


def _read_reservation(path):
    if (path.parent.is_symlink() or path.parent.stat().st_mode & 0o077 or path.is_symlink()
            or not path.is_file() or path.stat().st_mode & 0o777 != 0o600):
        raise ValueError("Unsafe reservation")
    record = json.loads(path.read_bytes(), object_pairs_hook=_unique)
    if not isinstance(record, dict) or record.pop("checksum", None) != _checksum(record):
        raise ValueError("Changed reservation")
    return record


def _release_unsent(path, *records):
    if not os.path.lexists(path):
        return Delivery.REFUSED
    try:
        checksum = _checksum(_read_reservation(path))
        if any(record is not None and checksum == _checksum(record) for record in records):
            return _release(path, Delivery.REFUSED)
    except (OSError, ValueError, TypeError):
        pass
    return Delivery.CONFLICT


def _saved_identity(d):
    # Local finalization may set these fields without changing the saved revision.
    final_fields = {"pushed", "accepted_ext_id", "media"}
    if d.get("postlab_v6") is True:
        final_fields.add("postlab_import")
    return _checksum({k: v for k, v in d.items() if k not in final_fields})


def _attempt(d, path):
    from rules.writer.gate_hash import draft_hash
    a = _read_reservation(path)
    if (set(a) != {"draft_id","saved_hash","reviewed","target","owner","token","ext_id","batch_id","file_sha","media"}
            or a["saved_hash"] != _saved_identity(d) or a["draft_id"] != d["id"] or a["reviewed"] != draft_hash(d)
            or a["target"] != d.get("replaces_idea_id") or a["token"] != d.get("redraft_token")
            or not re.fullmatch(r"vpscos-" + d["id"] + r"-[a-f0-9]{8}", a["ext_id"])
            or not re.fullmatch(r"vpscos-[0-9]+", a["batch_id"])
            or (a["file_sha"] is not None and not re.fullmatch(r"[a-f0-9]{64}", a["file_sha"]))
            or (a["media"] is not None and not re.fullmatch(r"[a-f0-9]{32}\.(png|jpe?g|webp)", a["media"]))
            or (d.get("pushed") and d.get("accepted_ext_id") != a["ext_id"])):
        raise ValueError("Changed reservation")
    return a


def _lookup(a, *, accepted=None):
    env = {k:v for k,v in os.environ.items() if k not in ("X_DB","X_GROK_INBOX")}
    proc = subprocess.run([sys.executable, "-I", str(REPO/"scripts/grok_import.py"),
                           "cos-status", a["ext_id"], a["file_sha"]],
                          capture_output=True, timeout=10, cwd=str(REPO), env=env)
    if proc.returncode or proc.stderr:
        return Delivery.PENDING
    r = json.loads(proc.stdout, object_pairs_hook=_unique)
    if (not isinstance(r, dict) or set(r) != {"version","area","bot","batch_id","ext_id","file_sha",
                                             "status","reason","row_ref"}
            or type(r["version"]) is not int or r["version"] != 1
            or r["file_sha"] != a["file_sha"] or r["ext_id"] != a["ext_id"]):
        return Delivery.PENDING
    identity = (r["area"], r["bot"], r["batch_id"])
    if r["status"] == "pending":
        return Delivery.PENDING
    if (r["status"] == "rejected" and r["reason"] == "file_rejected"
            and identity == (None,None,None) and r["row_ref"] is None):
        return Delivery.REJECTED
    if identity != ("ideas","vps-cos",a["batch_id"]):
        return Delivery.CONFLICT
    if r["status"] == "rejected" and r["row_ref"] is None:
        return {"active_queue": Delivery.QUEUED, "rejected": Delivery.REJECTED,
                "file_rejected": Delivery.REJECTED}.get(r["reason"], Delivery.PENDING)
    if r["status"] == "duplicate":
        return Delivery.CONFLICT
    if r["status"] != "accepted" or r["reason"] != "accepted":
        return Delivery.PENDING
    row = r["row_ref"]
    if not isinstance(row,str) or not re.fullmatch("[1-9][0-9]*", row) or (
            a["target"] and row != str(a["target"])):
        return Delivery.CONFLICT
    if accepted is not None:
        accepted["idea_id"] = int(row)
    return Delivery.ACCEPTED


def _reconcile(d, refused=False):
    path = reservation(d)
    try:
        a = _attempt(d, path)
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return Delivery.CONFLICT
    if a["file_sha"] is None:
        # The upload may have succeeded but its random basename cannot be recovered automatically.
        return Delivery.PENDING
    is_v6 = d.get("postlab_v6") is True
    accepted = {}
    try:
        result = _lookup(a, accepted=accepted) if is_v6 else _lookup(a)
    except (ValueError, OSError, TypeError, subprocess.TimeoutExpired):
        result = Delivery.PENDING
    if result is not Delivery.ACCEPTED:
        if d.get("pushed"):
            return Delivery.CONFLICT
        if result in (Delivery.QUEUED, Delivery.REJECTED):
            return _release(path, result)
        if refused and result is Delivery.PENDING:
            return _release(path, Delivery.REJECTED)
        return result
    confirmation = None
    if is_v6:
        confirmation = dict(idea_id=accepted["idea_id"], batch_id=a["batch_id"],
                            file_sha=a["file_sha"], parent_ext_id=d.get("postlab_parent_ext_id"))
        if d.get("pushed") or "postlab_import" in d:
            if d.get("pushed") is not True or _checksum(d.get("postlab_import")) != _checksum(confirmation):
                return Delivery.CONFLICT
    target = a["target"]
    claim = idea_claim(target) if target else None
    closed = claim and claim.get("state") in ("replaced","replaced_manually") and claim.get("by_draft") == d["id"]
    if a["owner"]:
        if not claim or claim.get("token") != a["owner"] or (claim.get("state") != "open" and not closed):
            return Delivery.OWNER_CHANGED
    elif claim and claim.get("state") == "open":
        return Delivery.OWNER_CHANGED
    if not d.get("pushed"):
        if is_v6:
            d = _mark_pushed(d["id"], a["media"], a["ext_id"], postlab_import=confirmation)
        else:
            _mark_pushed(d["id"], a["media"], a["ext_id"])
    if a["owner"] and not closed:
        _claim_close(target, a["token"], d["id"], a["owner"])
        if (idea_claim(target) or {}).get("by_draft") != d["id"]:
            return Delivery.OWNER_CHANGED
    result = _release(path, Delivery.ACCEPTED)
    if is_v6:
        from state.postlab_v6_links import write_manifest

        try:
            write_manifest(DIR, d, accepted["idea_id"])
        except (OSError, ValueError):
            print(f"Post Lab links unavailable for {d['id']}. Run python3 cosctl.py v6-links to repair.",
                  file=sys.stderr)
    return result


def _verify_send_revision(d, record, *, image_bytes=None):
    from rules.writer.gate_hash import draft_hash, verify

    rows = jload(DRAFTS, [])
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("Invalid saved drafts")
    matches = [row for row in rows if str(row.get("id", "")).lower() == d["id"].lower()]
    if len(matches) != 1 or _checksum(matches[0]) != _checksum(d):
        raise ValueError("Draft changed before delivery")
    current = matches[0]
    _validate_saved_route(current, rows)
    if (draft_hash(current) != record["reviewed"]
            or image_bytes is not None and draft_hash(current, image_bytes=image_bytes) != record["reviewed"]):
        raise ValueError("Reviewed revision changed before delivery")
    verify(current, DIR / "state/gate", marker=True)
    target = record["target"]
    claim = (idea_claim(target) or {}) if target else {}
    owner = claim.get("token") if claim.get("state") == "open" else None
    if owner != record["owner"] or (claim.get("state") == "open" and not owner):
        raise ValueError("Claim changed before delivery")


_UNSPECIFIED_TARGET = object()


def _push_draft_locked(did, reconcile_only=False, *, locked_target=_UNSPECIFIED_TARGET):
    """Only Ali's own /push command reaches here. Sends one idea to the dashboard queue through x-creation's own
    drop path (grok_drop.py --forced -> grok_import.py). Nothing is posted to X."""
    ds = jload(DRAFTS, [])
    d = next((x for x in ds if x["id"].lower() == did.lower()), None)
    if not d or (locked_target is not _UNSPECIFIED_TARGET and d.get("replaces_idea_id") != locked_target):
        return Delivery.REFUSED
    if os.path.lexists(reservation(d)):
        return _reconcile(d)
    if d.get("pushed"):
        return Delivery.COMPLETE
    if reconcile_only or not re.fullmatch(r"D[1-9][0-9]{0,5}", did):
        return Delivery.REFUSED
    from rules.writer.gate_hash import draft_hash, verify, status_url
    try:
        reviewed = draft_hash(d)
        verify(d, DIR / "state/gate", marker=True)
        _validate_saved_route(d, ds)
        postlab_v6.check(d, now=datetime.now(timezone.utc))
    except (OSError, ValueError, TypeError, KeyError):
        return Delivery.REFUSED

    # cos84: a dashboard Redraft claim (state/redraft/claims/idea-<n>.json) lets only the newest Redraft replace a card
    if d.get("replaces_idea_id") is not None:
        why = claim_problem(int(d["replaces_idea_id"]), d.get("redraft_token"))
        if why:
            return Delivery.SUPERSEDED

    if d.get("quote_url") is not None and not status_url(d["quote_url"]):
        return Delivery.REFUSED
    target = d.get("replaces_idea_id")
    claim = (idea_claim(target) or {}) if target else {}
    owner = claim.get("token") if claim.get("state") == "open" else None
    if (claim.get("state") == "open" and not owner) or (d.get("redraft_token") and owner != d["redraft_token"]):
        return Delivery.SUPERSEDED
    record = dict(draft_id=did, saved_hash=_saved_identity(d), reviewed=reviewed, target=target,
                  owner=owner, token=d.get("redraft_token"), ext_id=f"vpscos-{did}-{uuid.uuid4().hex[:8]}",
                  batch_id=f"vpscos-{int(time.time())}", file_sha=None, media=None)
    item = {
        "id": record["ext_id"],
        "draft_id": d["id"],
        "text": d["text"],
        "format": (d.get("dashboard_format") or d["format"] or "post")[:30],
        "why": (d.get("why") or "VPS Chief of Staff draft, pushed by Ali")[:300],
    }
    if status_url(d.get("quote_url")):
        item["quote_url"] = d["quote_url"].strip()
    if d.get("pillar"):
        item["pillar"] = str(d["pillar"])[:40]
    path = reservation(d)
    uploading = None
    image_bytes = None
    # COS-83 images (Dec 7, 2026): image-needed drafts must pass rules/images/lint-images.py before push.
    import re as _re
    _fmt = str(d.get("format") or "")
    _needed = bool(_re.search(r"image|graphic|carousel|chart|visual|how-cooked", _fmt, _re.I) or d.get("image_path") or d.get("media"))
    media_names = []
    if _needed:
        tmp = DIR / "state" / "gate" / f"{d['id']}.image.json"
        tmp.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps({"items": [d]}))
        r = subprocess.run([sys.executable, str(DIR / "rules" / "images" / "lint-images.py"), str(tmp)],
                           capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            return Delivery.REFUSED
        ip = d.get("image_path")
        if ip and Path(str(ip)).expanduser().is_file():
            image_bytes = Path(str(ip)).expanduser().read_bytes()
            uploading = record.copy()
            em = dict(os.environ, SSH_ORIGINAL_COMMAND="media")
            with flock(DRAFTS_LOCK):
                try:
                    _verify_send_revision(d, record, image_bytes=image_bytes)
                    postlab_v6.check(d, now=datetime.now(timezone.utc))
                except (OSError, ValueError, TypeError, KeyError):
                    return Delivery.REFUSED
                try:
                    _reserve(path, uploading)
                except (OSError, ValueError, TypeError):
                    return _release_unsent(path, uploading)
            mr = subprocess.run([sys.executable, str(REPO / "scripts/grok_drop.py"), "--forced"],
                                input=image_bytes,
                                capture_output=True, timeout=120, env=em, cwd=str(REPO))
            if mr.returncode == 2 and not mr.stdout and mr.stderr.startswith(b"grok_drop: refused"):
                return _release_unsent(path, uploading)
            if mr.returncode != 0:
                return Delivery.PENDING
            mname = mr.stdout.decode("utf-8", "replace").strip()
            if not _re.fullmatch(r"[0-9a-f]{32}\.(?:png|jpe?g|webp)", mname):
                return Delivery.PENDING
            media_names.append(mname)
        elif d.get("media") and _re.fullmatch(r"[0-9a-f]{32}\.(?:png|jpe?g|webp)", str(d["media"])):
            media_names.append(str(d["media"]))
        if not media_names:
            return Delivery.REFUSED
    if media_names:
        item["images"] = media_names
    if d.get("replaces_idea_id") is not None:
        item["quote_url"] = item.get("quote_url") or None
        item["images"] = media_names
        item["replaces_idea_id"] = int(d["replaces_idea_id"])
    env = {"schema": "grok.ideas.v1", "bot": "vps-cos", "batch_id": record["batch_id"], "items": [item]}
    e = dict(os.environ, SSH_ORIGINAL_COMMAND="drop")
    with contextlib.ExitStack() as stack:
        try:
            raw = json.dumps(env, ensure_ascii=False).encode("utf-8")
            stack.enter_context(flock(RDIR / "locks" / "push-global.lock"))
            record.update(file_sha=hashlib.sha256(raw).hexdigest(), media=media_names[0] if media_names else None)
            with flock(DRAFTS_LOCK):
                _reserve(path, record, uploading=uploading)
            _verify_send_revision(d, record, image_bytes=image_bytes)
            if _checksum(_read_reservation(path)) != _checksum(record):
                raise ValueError("Delivery reservation changed before send")
            postlab_v6.check(d, now=datetime.now(timezone.utc))
        except (OSError, ValueError, TypeError, KeyError):
            return _release_unsent(path, record, uploading)
        refused = False
        try:
            out = subprocess.run([sys.executable, str(REPO / "scripts/grok_drop.py"), "--forced"],
                                 input=raw, capture_output=True, timeout=120, env=e, cwd=str(REPO))
            refused = out.returncode == 2 and not out.stdout and out.stderr.startswith(b"grok_drop: refused")
        except (OSError, subprocess.TimeoutExpired):
            pass
    return _reconcile(d, refused)

def push_draft(did, approved_by_ali=False):
    """Use the same approval, receipt and mechanical checks as the CLI."""
    from cosctl import push_cmd
    return push_cmd(did, approved_by_ali=approved_by_ali)[1]


def _deliver_draft(did, *, reconcile_only=False):
    """cos84: one push at a time per draft and per card (file locks), so parallel Redraft threads never double-replace."""
    ds = jload(DRAFTS, [])
    d = next((x for x in ds if str(x.get("id", "")).lower() == str(did).lower()), None)
    if not d:
        return Delivery.REFUSED
    with contextlib.ExitStack() as stack:
        stack.enter_context(flock(RDIR / "locks" / f"draft-{d['id']}.lock"))
        target = d.get("replaces_idea_id")
        if target is not None:
            stack.enter_context(flock(RDIR / "locks" / f"idea-{int(target)}.lock"))
        return _push_draft_locked(d["id"], locked_target=target, reconcile_only=reconcile_only)

def history(n=HIST_TURNS):
    if not HIST.exists():
        return []
    lines = HIST.read_text().splitlines()[-n * 2:]
    return [json.loads(l) for l in lines if l.strip()]

def turn(user_msg):
    user_msg = user_msg.strip()
    with open(DIR / "state/.turn.lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        if "/push" in user_msg.lower():
            # Only Ali's complete command conveys consent. Model output never enters this branch.
            command = re.fullmatch(r"/push[ \t]+(D[1-9][0-9]*)", user_msg, re.I | re.ASCII)
            reply = (push_draft(command[1].upper(), approved_by_ali=True) if command
                     else "Use /push D3 alone to approve one saved draft.")
            _append(user_msg, reply); return reply
        convo = "\n\n".join(f"{'Ali' if h['role'] == 'user' else 'You'}: {h['text']}" for h in history())
        prompt = (f"Conversation so far:\n{convo}\n\n" if convo else "") + f"Ali: {user_msg}\n\nYou:"
        system, budget, tools_log, reply = build_system(), {"x": 0}, [], ""
        t0 = time.time()
        for rnd in range(MAX_ROUNDS):
            text, served, tok = antigravity.call_text(MODEL, system, prompt, timeout=300)
            acts = [ACTION.match(l) for l in text.splitlines()]
            acts = [a for a in acts if a]
            if not acts or rnd == MAX_ROUNDS - 1:
                reply = "\n".join(l for l in text.splitlines() if not ACTION.match(l)).strip()
                break
            results = []
            for a in acts[:8]:
                r = run_action(a.group(1), a.group(2), budget)
                tools_log.append(f"@@{a.group(1)} {a.group(2)[:80]}")
                results.append(f"### @@{a.group(1)} {a.group(2)}\n{r}")
            prompt += f"\n{text}\n\nAction results:\n" + "\n\n".join(results) + "\n\nNow answer Ali (no action lines unless you need more data).\n\nYou:"
        _append(user_msg, reply)
        with LOG.open("a") as f:
            f.write(json.dumps({"at": now_s(), "secs": round(time.time() - t0, 1), "model": MODEL,
                                "actions": tools_log, "x_reads": budget["x"]}) + "\n")
        return reply

def _append(u, r):
    with HIST.open("a") as f:
        f.write(json.dumps({"role": "user", "text": u, "at": now_s()}, ensure_ascii=False) + "\n")
        f.write(json.dumps({"role": "cos", "text": r, "at": now_s()}, ensure_ascii=False) + "\n")

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Chief of Staff (VPS, Neon)</title><style>body{font:15px system-ui;max-width:820px;margin:auto;padding:12px;background:#111;color:#eee}
.m{white-space:pre-wrap;padding:10px;border-radius:8px;margin:8px 0}.u{background:#24324a}.c{background:#222}
textarea{width:100%;height:90px;background:#1b1b1b;color:#eee;font:15px system-ui}button{padding:8px 16px}small{color:#888}</style>
<h3>Chief of Staff <small>VPS · Gemini 4 Neon · drafts only, no X writes</small></h3><div id=log>%LOG%</div>
<form id=f><textarea name=m placeholder="Talk to me. /push D3 sends a saved draft to the dashboard."></textarea><button>Send</button> <small id=s></small></form>
<script>const f=document.getElementById('f');f.onsubmit=async e=>{e.preventDefault();const m=f.m.value.trim();if(!m)return;
document.getElementById('s').textContent='thinking (can take a minute)...';f.querySelector('button').disabled=true;
const r=await fetch('/api/chat',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({message:m})});
location.reload();};window.scrollTo(0,document.body.scrollHeight);</script>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def _send(self, code, body, ctype):
        b = body.encode(); self.send_response(code); self.send_header("content-type", ctype)
        self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/health":
            return self._send(200, json.dumps({"ok": True, "model": MODEL}), "application/json")
        log = "".join(f"<div class='m {'u' if h['role']=='user' else 'c'}'><small>{html.escape(h.get('at',''))}</small>\n"
                      f"{html.escape(h['text'])}</div>" for h in history(40))
        self._send(200, PAGE.replace("%LOG%", log), "text/html; charset=utf-8")
    def do_POST(self):
        if self.path != "/api/chat":
            return self._send(404, "{}", "application/json")
        n = min(int(self.headers.get("content-length", "0")), 20000)
        try:
            msg = json.loads(self.rfile.read(n) or b"{}").get("message", "")
            reply = turn(msg) if msg.strip() else ""
            self._send(200, json.dumps({"reply": reply}), "application/json")
        except Exception as e:
            self._send(500, json.dumps({"error": f"{type(e).__name__}: {str(e)[:200]}"}), "application/json")

def main():
    for d in ("state", "logs"):
        (DIR / d).mkdir(exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "chat"
    if cmd == "serve":
        ThreadingHTTPServer((HOST, PORT), H).serve_forever()
    elif cmd == "ask":
        print(turn(" ".join(sys.argv[2:])))
    elif cmd == "chat":
        while True:
            try:
                m = input("\nAli> ")
            except EOFError:
                break
            if m.strip():
                print("\nCoS> " + turn(m))
    else:
        print(__doc__)

if __name__ == "__main__":
    main()
