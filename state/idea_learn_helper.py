#!/usr/bin/env python3
"""Post-ideation v2 learning helper (Slice 3a: shared helpers, sync, log-visual-edit)."""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
import re
import stat
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXPORT_SCRIPT = Path("/home/xcreation/Repos/x-creation/scripts/grok_export.py")
ALI_HANDLE = "Ali_Homsi"
X_LIST_ID = "2126784361575899343"
LEARN_REL = Path("rules/ideas/learned-ideas.md")
WATCHLIST_REL = Path("rules/competitors/watchlist.md")
SHEET_REL = Path("rules/images/sheet-design-spec.md")
CURSOR_REL = Path("state/idea-learn-cursor.json")
LOCK_REL = Path("state/idea-learn.lock")

H_APPROVALS = "## From Dashboard Approvals & Edits"
H_REDRAFTS = "## From Dashboard Redrafts & Dismissals"
H_PROMO_TABLE = "## Promoted Reliable Sources (Add to Breakout Builders List)"
H_PROMO_BULLETS = "## Promoted from approved post ideas"
H_VISUAL_PREFIX = "## 4. Learned Visual Preferences"

CURSOR_VERSION = 1
DAMASCUS_TZ = ZoneInfo("Asia/Damascus")
HASH_FIELDS = (
    "status", "text", "edited_text", "posted_tweet_id", "dismiss_reason",
    "dismiss_note", "why", "grok_item", "idea_id", "note", "old_text",
    "old_edited_text",
)
VISUAL_RE = re.compile(
    r"\b(?:image|images|sheet|sheets|card|cards|pill|pills|font|fonts|"
    r"visual|visuals|diagram|diagrams|graphic|graphics|layout|layouts|"
    r"color|colors|palette|header|footer|mascot|mascots|watermarks?)\b",
    re.IGNORECASE,
)
DASH_RE = re.compile("[\u2014\u2013]")
SECRET_RE = re.compile(
    r"(?i)(https?://(?:discord(?:app)?\.com/api/webhooks|hooks\.slack\.com/services)/\S+"
    r"|https?://[^/\s:@]+:[^/\s@]+@\S+"
    r"|[?&](?:token|key|secret|sig|signature|auth|password|access_token|api_key)=[^&\s]+"
    r"|sk-[A-Za-z0-9_-]{8,}|bearer\s+\S+"
    r"|(?:token|secret|apikey|api_key|password)\s*[=:]\s*\S+)"
)
HANDLE_RE = re.compile(r"@([A-Za-z0-9_]{1,15})")
XURL_RE = re.compile(r"https?://(?:www\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status/(\d+)")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
ISO_Z_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TRUNC_KEYS = (
    "own_posts", "ideas", "idea_redrafts", "replies", "outliers",
    "clip_episodes", "clip_moments", "clip_posts", "grok_files", "grok_items",
)
PROV_PREFIX_RE = re.compile(
    r"(?i)^\s*(?:source|sources|inspired by|adapted from|credit|via|from|"
    r"repurpose of|experiment from|quote of|wave from|repackage of)"
    r"(?:\s*[:\-]\s*|\s+)(.+)"
)

def _url_ids_in_text(text: str) -> set[str]:
    """Extract tweet ids only from whole whitespace tokens that are exact X URLs."""
    out: set[str] = set()
    if not isinstance(text, str):
        return out
    for raw_tok in text.split():
        tok = raw_tok.lstrip("(<['\"").rstrip(".,;:!?)>]'\"")
        if not tok:
            continue
        match = XURL_RE.fullmatch(tok)
        if match:
            out.add(match.group(2))
    return out
SEED_RETIRED_IDS = frozenset({"2120144946393129037"})


class LearnError(Exception):
    """Content or runtime failure (exit 1)."""


class InputError(Exception):
    """Invalid CLI args or input (exit 2)."""


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso_z(moment: dt.datetime) -> str:
    return moment.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def damascus_date(moment: dt.datetime | None = None) -> str:
    moment = moment or utc_now()
    return moment.astimezone(DAMASCUS_TZ).strftime("%Y-%m-%d")


def damascus_stamp(moment: dt.datetime | str | None) -> str:
    if isinstance(moment, str):
        moment = _parse_utc(moment)
    if moment is None:
        return ""
    return moment.astimezone(DAMASCUS_TZ).strftime("%Y-%m-%d %H:%M Damascus")


def _reject_json_constant(value):
    raise ValueError("non-finite JSON constant: " + str(value))


def _parse_finite_float(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("non-finite JSON number: " + str(value))
    return number


def _valid_iso_z(value) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not ISO_Z_RE.fullmatch(value):
        return None
    try:
        dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None
    return value


def _valid_date(value) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    iso_val = _valid_iso_z(value)
    if iso_val is not None:
        return iso_val[:10]
    if not DATE_RE.fullmatch(value):
        return None
    try:
        dt.datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return None
    return value


def _safe_id(value) -> str:
    if isinstance(value, bool) or value is None:
        return ""
    text = str(value).strip()
    if ID_RE.fullmatch(text) and "[" not in text and "]" not in text:
        return text
    return ""


def dump_compact(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def short_hash(value) -> str:
    return hashlib.sha256(dump_compact(value).encode("utf-8")).hexdigest()


def normalize_row_id(row: dict) -> str:
    raw = row.get("id")
    if isinstance(raw, bool) or raw is None:
        rec = row.get("idea_id")
        raw = rec if not isinstance(rec, bool) else None
    if isinstance(raw, int):
        raw = str(raw)
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return ""


def valid_tweet_id(value) -> str | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        value = str(value)
    if isinstance(value, str):
        value = value.strip()
        if value.isdigit() and len(value) <= 25:
            return value
    return None


def clean_excerpt(value, limit: int = 120) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        value = dump_compact(value)
    text = str(value)
    sentinel = "REDACTEDSENTINEL"
    text = SECRET_RE.sub(sentinel, text)
    text = DASH_RE.sub("-", text)
    text = re.sub(r"(?i)\bi['\u2019]d\b", "I will", text)
    text = re.sub(r"(?i)\bi would\b", "I will", text)
    text = re.sub(r"(?i)\bif i were you\b", "another approach", text)
    text = re.sub(r"[\x00-\x1f\x7f-\x9f]+", " ", text)
    text = "".join(" " if unicodedata.category(ch).startswith("C") else ch for ch in text)
    text = re.sub(r"[`*_~<>\[\]|#]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = text.replace(sentinel, "[REDACTED]")
    text = text.replace('"', "'")
    if len(text) > limit:
        text = text[: limit - 3].rstrip() + "..."
    return text


def row_hash(row: dict) -> str:
    payload = {key: row.get(key) for key in HASH_FIELDS}
    return short_hash(payload)


def is_visual_note(text: str) -> bool:
    return bool(VISUAL_RE.search(str(text or "")))


def utc_since_days(days: int, now: dt.datetime | None = None) -> str:
    moment = now or utc_now()
    return (moment - dt.timedelta(days=days)).strftime("%Y-%m-%d")


def read_export(path: Path | None = None, *, since: str | None = None, runner=None) -> dict:
    if path is not None:
        try:
            raw = Path(path).read_bytes().decode("utf-8")
        except OSError as exc:
            raise InputError(f"cannot read export file: {exc}") from exc
        except UnicodeDecodeError as exc:
            raise InputError(f"export file is not valid UTF-8: {path}") from exc
    else:
        cmd = [sys.executable, str(EXPORT_SCRIPT), "export"]
        if since:
            cmd += ["--since", since]
        try:
            if runner is None:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=False)
                if proc.returncode != 0:
                    raise LearnError(f"grok_export failed with exit {proc.returncode}")
                raw = proc.stdout
            else:
                result = runner(cmd)
                raw = result if isinstance(result, str) else (result[0] if result else "")
        except (OSError, subprocess.SubprocessError) as exc:
            raise LearnError(f"grok_export could not be invoked: {exc}") from exc
    if not isinstance(raw, str) or not raw.strip():
        raise LearnError("export is empty or truncated")
    try:
        data = json.loads(raw, parse_constant=_reject_json_constant, parse_float=_parse_finite_float)
    except (ValueError, TypeError) as exc:
        raise LearnError("export is not valid JSON") from exc
    if not isinstance(data, dict):
        raise LearnError("export must be a JSON object")
    gen = _valid_iso_z(data.get("generated_at"))
    if gen is None:
        raise LearnError("export generated_at must be an aware UTC ISO Z timestamp")
    since = _valid_date(data.get("since"))
    if since is None:
        raise LearnError("export since must be YYYY-MM-DD")
    warnings = []
    if "truncated" not in data or not isinstance(data.get("truncated"), dict):
        raise LearnError("export truncated must be an object")
    truncated = {}
    for key, val in data["truncated"].items():
        if key not in TRUNC_KEYS:
            continue
        truncated[key] = bool(val)
        if val:
            warnings.append(f"export reports truncated {key}")
    normalized = {
        "generated_at": gen,
        "since": since,
        "truncated": truncated,
    }
    for key in ("ideas", "idea_redrafts", "own_posts"):
        rows = data.get(key)
        if not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
            raise LearnError(f"export {key} must be an array of objects")
        normalized[key] = rows
    rows = data.get("grok_items", [])
    if rows is None:
        rows = []
    if not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
        raise LearnError("export grok_items must be an array of objects")
    normalized["grok_items"] = rows
    for key in ("own_posts", "grok_items"):
        if len(normalized[key]) >= 1000:
            warnings.append(f"export {key} at 1000 row cap, older history may be missing")
    normalized["warnings"] = warnings
    return normalized


def _open_dir_chain(parent: Path, *, create: bool = False) -> int:
    path = Path(parent)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    path = Path(os.path.normpath(str(path)))
    parts = path.parts
    if not parts or parts[0] != os.sep:
        raise InputError(f"unsafe directory path: {path}")
    try:
        dfd = os.open(os.sep, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError as exc:
        raise InputError(f"cannot open root directory: {exc}") from exc
    try:
        for part in parts[1:]:
            if not part:
                continue
            try:
                next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=dfd)
            except FileNotFoundError:
                if not create:
                    raise
                try:
                    os.mkdir(part, 0o755, dir_fd=dfd)
                except FileExistsError:
                    pass
                next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=dfd)
            os.close(dfd)
            dfd = next_fd
        return dfd
    except Exception:
        with contextlib.suppress(OSError):
            os.close(dfd)
        raise


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(Path(path).read_bytes())


def _read_text_raw(path: Path, *, label: str) -> tuple[str, str]:
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        raise LearnError(f"cannot read {label}: {exc}") from exc
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LearnError(f"{label} is not valid UTF-8: {path}") from exc
    return text, _sha256_bytes(raw)


def _assert_unchanged(path: Path, expected_sha: str, *, label: str) -> None:
    try:
        current = _sha256_bytes(Path(path).read_bytes())
    except OSError as exc:
        raise LearnError(f"cannot re-read {label}: {exc}") from exc
    if current != expected_sha:
        raise LearnError(f"input changed before replace: {path}")


def atomic_write(path: Path, text: str, *, default_mode: int = 0o644, private: bool = False) -> None:
    path = Path(path)
    name = path.name
    if not name or name in (".", ".."):
        raise LearnError(f"invalid write target: {path}")
    try:
        dfd = _open_dir_chain(path.parent, create=True)
    except InputError as exc:
        raise LearnError(str(exc)) from exc
    except OSError as exc:
        raise LearnError(f"cannot open write directory for {path}: {exc}") from exc
    tmp_name = None
    fd = None
    try:
        try:
            st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
        except FileNotFoundError:
            st = None
        if st is not None:
            if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
                raise LearnError(f"refusing non-regular write target: {path}")
            mode = 0o600 if private else (st.st_mode & 0o777)
        else:
            mode = 0o600 if private else default_mode
        if private:
            mode = 0o600
        data = text.encode("utf-8")
        for _ in range(100):
            candidate = f".{name}.{os.urandom(8).hex()}.tmp"
            try:
                fd = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode, dir_fd=dfd)
                tmp_name = candidate
                break
            except FileExistsError:
                continue
        if fd is None:
            raise LearnError(f"cannot create temporary file for {path}")
        os.fchmod(fd, mode)
        handle = os.fdopen(fd, "wb")
        fd = None
        with handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, name, src_dir_fd=dfd, dst_dir_fd=dfd)
        tmp_name = None
        with contextlib.suppress(OSError):
            os.fsync(dfd)
    except LearnError:
        raise
    except OSError as exc:
        raise LearnError(f"cannot write {path}: {exc}") from exc
    finally:
        if fd is not None:
            with contextlib.suppress(OSError):
                os.close(fd)
        if tmp_name is not None:
            with contextlib.suppress(OSError):
                os.unlink(tmp_name, dir_fd=dfd)
        with contextlib.suppress(OSError):
            os.close(dfd)


def _check_no_symlinks(path: Path, *, label: str) -> Path:
    p = Path(path)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    p = Path(os.path.normpath(str(p)))
    cur = Path(p.anchor or os.sep)
    for part in p.parts[1:]:
        cur = cur / part
        if cur.is_symlink():
            raise InputError(f"refusing symlink path for {label}: {cur}")
    return p


def cli_path(value: str, *, label: str, base: Path | None = None) -> Path:
    raw = Path(value)
    if not raw.is_absolute():
        raw = (base or PROJECT_ROOT) / raw
    return _check_no_symlinks(raw, label=label)


def _state_path(root: Path, value: str, *, label: str) -> Path:
    root = Path(os.path.normpath(str(root)))
    state_dir = _check_no_symlinks(root / "state", label="state")
    raw = Path(value)
    if not raw.is_absolute():
        raw = state_dir / raw
    p = _check_no_symlinks(raw, label=label)
    try:
        p.relative_to(state_dir)
    except ValueError as exc:
        raise InputError(f"{label} must stay inside the state directory: {p}") from exc
    if p == state_dir:
        raise InputError(f"{label} must be a file inside the state directory: {p}")
    return p


def _paths_alias(a: Path, b: Path) -> bool:
    if a == b:
        return True
    try:
        if a.exists() and b.exists() and os.path.samefile(a, b):
            return True
    except OSError:
        pass
    try:
        return a.resolve() == b.resolve()
    except OSError:
        return False


def reject_aliases(outputs: list, inputs: list) -> None:
    for oname, opath in outputs:
        for iname, ipath in inputs:
            if _paths_alias(opath, ipath):
                raise InputError(f"{oname} must not alias {iname}: {opath}")
        for oname2, opath2 in outputs:
            if oname2 != oname and _paths_alias(opath, opath2):
                raise InputError(f"{oname} must not alias {oname2}: {opath}")


@contextlib.contextmanager
def file_lock(lock_path: Path):
    lock_path = Path(lock_path)
    name = lock_path.name
    if not name or name in (".", ".."):
        raise InputError(f"invalid lock path: {lock_path}")
    try:
        dfd = _open_dir_chain(lock_path.parent, create=True)
    except InputError:
        raise
    except OSError as exc:
        raise InputError(f"cannot open lock directory for {lock_path}: {exc}") from exc
    fd = None
    try:
        try:
            fd = os.open(name, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=dfd)
        except OSError as exc:
            raise InputError(f"cannot open lock file {lock_path}: {exc}") from exc
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
            raise InputError(f"unsafe lock file: {lock_path}")
        with contextlib.suppress(OSError):
            os.fchmod(fd, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        if fd is not None:
            with contextlib.suppress(OSError):
                fcntl.flock(fd, fcntl.LOCK_UN)
            with contextlib.suppress(OSError):
                os.close(fd)
        with contextlib.suppress(OSError):
            os.close(dfd)


def resolve_paths(root_arg: str | None, cursor_arg: str | None) -> dict:
    if root_arg:
        root = cli_path(root_arg, label="root")
    else:
        root = _check_no_symlinks(PROJECT_ROOT, label="root")
    if not root.is_dir():
        raise InputError(f"root is not a directory: {root}")
    state_dir = _check_no_symlinks(root / "state", label="state")
    if cursor_arg:
        cursor = _state_path(root, cursor_arg, label="cursor")
    else:
        cursor = _check_no_symlinks(root / CURSOR_REL, label="cursor")
    return {
        "root": root,
        "learn": _check_no_symlinks(root / LEARN_REL, label="learn"),
        "watchlist": _check_no_symlinks(root / WATCHLIST_REL, label="watchlist"),
        "sheet": _check_no_symlinks(root / SHEET_REL, label="sheet"),
        "cursor": cursor,
        "lock": state_dir / "idea-learn.lock",
    }


def load_cursor(path: Path) -> dict:
    path = Path(path)
    if not path.exists():
        return {"version": CURSOR_VERSION, "generated_at": "", "export_generated_at": "", "ideas": {}, "redrafts": {}}
    try:
        text = path.read_bytes().decode("utf-8")
        raw = json.loads(text, parse_constant=_reject_json_constant, parse_float=_parse_finite_float)
    except (OSError, ValueError, TypeError, UnicodeDecodeError) as exc:
        raise InputError(f"cursor is unreadable or corrupt: {path}") from exc
    if not isinstance(raw, dict) or type(raw.get("version")) is not int or raw.get("version") != CURSOR_VERSION:
        raise InputError("cursor has unsupported version")
    for key in ("ideas", "redrafts"):
        table = raw.get(key)
        if not isinstance(table, dict):
            raise InputError(f"cursor {key} must be a string map")
        for k, v in table.items():
            if not isinstance(k, str) or not k:
                raise InputError(f"cursor {key} keys must be non-empty strings")
            if not isinstance(v, str) or not HEX64_RE.fullmatch(v):
                raise InputError(f"cursor {key} hashes must be 64-char hex")
    gen = raw.get("generated_at", "")
    if not isinstance(gen, str) or (gen and _valid_iso_z(gen) is None):
        raise InputError("cursor generated_at must be a UTC ISO Z string")
    export_gen = raw.get("export_generated_at", "")
    if not isinstance(export_gen, str) or (export_gen and _valid_iso_z(export_gen) is None):
        raise InputError("cursor export_generated_at must be a UTC ISO Z string")
    return {
        "version": CURSOR_VERSION,
        "generated_at": gen,
        "export_generated_at": export_gen,
        "ideas": dict(raw.get("ideas", {})),
        "redrafts": dict(raw.get("redrafts", {})),
    }


if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from grok_bridge import parse_watchlist as _bridge_parse_watchlist


def parse_watchlist(markdown: str) -> set[str]:
    try:
        handles = _bridge_parse_watchlist(markdown)
    except ValueError:
        return set()
    return {handle.casefold() for handle in handles}


def _record_handle(bucket_handles, display, candidate_handle: str | None) -> bool:
    if not candidate_handle:
        return True
    candidate = candidate_handle.strip().lstrip("@")
    if not re.fullmatch(r"[A-Za-z0-9_]{1,15}", candidate):
        return False
    bucket_handles.setdefault(candidate.casefold(), candidate)
    if display is not None and display[0] is None:
        display[0] = candidate
    return True


def _handle_url(bucket_urls, bucket_handles, bucket_ids, url: str) -> bool:
    match = XURL_RE.search(url or "")
    if not match:
        return False
    _record_handle(bucket_handles, None, match.group(1))
    bucket_urls.add(f"https://x.com/{match.group(1)}/status/{match.group(2)}")
    bucket_ids.add(match.group(2))
    return True


def extract_provenance(idea: dict) -> tuple[str | None, str | None]:
    """Return (source_handle, source_id) only when every populated provenance field agrees."""
    handles: dict[str, str] = {}
    urls: set[str] = set()
    ids: set[str] = set()
    invalid = False

    def add_handle(raw):
        nonlocal invalid
        if not isinstance(raw, str):
            return
        candidate = raw.strip().lstrip("@")
        if not candidate:
            return
        if not re.fullmatch(r"[A-Za-z0-9_]{1,15}", candidate):
            invalid = True
            return
        handles.setdefault(candidate.casefold(), candidate)

    def add_id(raw):
        nonlocal invalid
        if isinstance(raw, bool) or raw is None:
            return
        if isinstance(raw, str) and not raw.strip():
            return
        candidate = valid_tweet_id(raw)
        if candidate:
            ids.add(candidate)
        else:
            invalid = True

    def add_url(raw):
        nonlocal invalid
        if not isinstance(raw, str) or not raw.strip():
            return
        match = XURL_RE.fullmatch(raw.strip())
        if not match:
            invalid = True
            return
        add_handle(match.group(1))
        urls.add(f"https://x.com/{match.group(1)}/status/{match.group(2)}")
        ids.add(match.group(2))

    def add_text(text):
        if not isinstance(text, str):
            return
        for line in text.splitlines() or [text]:
            anchor = PROV_PREFIX_RE.match(line.strip())
            if not anchor:
                continue
            segment = anchor.group(1)
            for raw_tok in segment.split():
                tok = raw_tok.lstrip("(<['\"").rstrip(".,;:!?)>]'\"")
                if not tok:
                    continue
                if re.search(r"https?://", tok, re.I):
                    add_url(tok)
            for h_match in HANDLE_RE.finditer(segment):
                add_handle(h_match.group(1))
            for id_match in re.finditer(r"(?i)\b(?:status|source[_ ]?id|id)[:\s#]+(\d{5,25})\b", segment):
                add_id(id_match.group(1))

    gi = idea.get("grok_item")
    if isinstance(gi, dict):
        for key in ("source_handle", "handle", "author", "screen_name"):
            add_handle(gi.get(key))
        for key in ("url", "source_url"):
            add_url(gi.get(key))
        for key in ("status_id", "source_id", "tweet_id"):
            add_id(gi.get(key))
    add_handle(idea.get("source_handle"))
    for key in ("source_url", "source_post_url"):
        add_url(idea.get(key))
    add_id(idea.get("source_id"))
    for key in ("why", "topic_source"):
        add_text(idea.get(key))
    if invalid or len(urls) > 1 or len(ids) > 1 or len(handles) > 1:
        return None, None
    if not handles or not ids:
        return None, None
    handle = next(iter(handles.values()))
    source_id = next(iter(ids))
    if handle.casefold() == ALI_HANDLE.casefold():
        return None, None
    posted_id = valid_tweet_id(idea.get("posted_tweet_id"))
    if posted_id and source_id == posted_id:
        return None, None
    return handle, source_id


def insert_bullets(text: str, heading: str, bullets: list[str], *, prefix: bool = False) -> str:
    nl = "\r\n" if "\r\n" in text else "\n"
    raw_lines = text.splitlines(keepends=True)
    start = -1
    for idx, line in enumerate(raw_lines):
        stripped = line.rstrip("\r\n")
        if (stripped.startswith(heading) if prefix else stripped == heading):
            start = idx
            break
    if start < 0:
        raise LearnError(f"missing heading: {heading}")
    end = len(raw_lines)
    for idx in range(start + 1, len(raw_lines)):
        if raw_lines[idx].startswith("## "):
            end = idx
            break
    last = start
    for idx in range(start + 1, end):
        if raw_lines[idx].strip():
            last = idx
    head_lines = list(raw_lines[: last + 1])
    if head_lines and not head_lines[-1].endswith(("\n", "\r")):
        head_lines[-1] = head_lines[-1] + nl
    clean = []
    for ln in bullets:
        body = ln.rstrip("\r\n")
        clean.append(body + nl)
    insert = [] if last > start else [nl]
    insert.extend(clean)
    if last + 1 >= end and end < len(raw_lines):
        insert.append(nl)
    return "".join(head_lines + insert + raw_lines[last + 1:])


def has_marker(text: str, marker: str) -> bool:
    return marker in text


def _row_sort_key(row: dict) -> tuple:
    created = row.get("created_at") or row.get("added_at") or ""
    rid = normalize_row_id(row)
    return (str(created), rid)


def _id_text(value) -> str:
    if isinstance(value, bool) or value is None:
        return ""
    value = str(value).strip()
    return value


def _event_marker(kind: str, row_id: str, prev, digest: str) -> str:
    mark = short_hash({"kind": kind, "id": row_id, "prev": prev, "digest": digest})[:16]
    return "evt:" + mark


def _quoted(value, limit: int = 110) -> str:
    return '"' + clean_excerpt(value, limit) + '"'


def diff_feedback(export: dict, cursor: dict, watchlist: str, *, now: dt.datetime) -> tuple[dict, dict]:
    date = damascus_date(now)
    events: list[dict] = []
    visuals: list[dict] = []
    promotions: list[dict] = []
    warnings: list[str] = list(export.get("warnings", []))
    watch_handles = parse_watchlist(watchlist)
    export_generated = _valid_iso_z(export.get("generated_at")) or ""
    new_cursor = {
        "version": CURSOR_VERSION,
        "generated_at": iso_z(now),
        "export_generated_at": export_generated,
        "ideas": dict(cursor.get("ideas", {})),
        "redrafts": dict(cursor.get("redrafts", {})),
    }
    promo_seen: set[str] = set()
    since = export.get("since")
    if since:
        warnings.append(f"export snapshot since {since}; changes older than the snapshot are not covered")

    def add(section: str, key: str, bullet: str) -> None:
        events.append({"key": key, "section": section, "bullet": bullet + " [" + key + "]"})

    for row in sorted(export.get("ideas", []), key=_row_sort_key):
        rid = _safe_id(normalize_row_id(row))
        if not rid:
            warnings.append("skipped idea row without a safe id")
            continue
        digest = row_hash(row)
        prev = cursor.get("ideas", {}).get(rid)
        new_cursor["ideas"][rid] = digest
        if prev == digest:
            continue
        status = str(row.get("status") or "").strip()
        posted_id = valid_tweet_id(row.get("posted_tweet_id"))
        parts = []
        if prev is None:
            parts.append("first seen")
        if status:
            parts.append("status " + _quoted(status, 40))
        original = clean_excerpt(row.get("text"), 90)
        edited = clean_excerpt(row.get("edited_text"), 90)
        if original and edited and original != edited:
            parts.append(f'text "{original}" -> "{edited}"')
        elif edited:
            parts.append(f'edited_text "{edited}"')
        elif original:
            parts.append(f'text "{original}"')
        why_text = clean_excerpt(row.get("why"), 90)
        if why_text:
            parts.append(f'why "{why_text}"')
        if posted_id:
            parts.append(f'posted https://x.com/{ALI_HANDLE}/status/{posted_id}')
        if not parts:
            parts.append("updated")
        key = _event_marker("idea-approval", rid, prev, digest)
        add("approvals", key, f"- {date} (idea {rid}): " + "; ".join(parts))
        reason = clean_excerpt(row.get("dismiss_reason"), 60)
        dismiss_note = clean_excerpt(row.get("dismiss_note"), 90)
        rejected = row.get("rejected_source_id")
        status_cf = status.casefold()
        is_dismissed = status_cf in ("dismissed", "rejected")
        if reason or dismiss_note or rejected or is_dismissed:
            dparts = []
            if reason:
                dparts.append("dismiss_reason " + _quoted(reason, 60))
            if dismiss_note:
                dparts.append("dismiss_note " + _quoted(dismiss_note, 90))
            if rejected and re.search(r"\bsource\b", reason + " " + dismiss_note, re.I):
                dparts.append("rejected_source_id " + _quoted(rejected, 40))
            if not dparts:
                dparts.append("status " + _quoted(status or "dismissed", 40))
            dkey = _event_marker("idea-dismiss", rid, prev, digest + "-dismiss")
            add("redrafts", dkey, f"- {date} (idea {rid}): Dismissed; " + "; ".join(dparts))
        if status.casefold() == "posted" and posted_id:
            handle, source_id = extract_provenance(row)
            if handle and source_id:
                url = f"https://x.com/{handle}/status/{source_id}"
                dedupe = handle.casefold()
                if handle.casefold() != ALI_HANDLE.casefold() and handle.casefold() not in watch_handles and dedupe not in promo_seen:
                    promo_seen.add(dedupe)
                    promotions.append({"handle": handle, "url": url, "idea_id": rid, "date": date})

    for row in sorted(export.get("idea_redrafts", []), key=_row_sort_key):
        rid = _safe_id(normalize_row_id(row))
        if not rid:
            warnings.append("skipped redraft row without a safe id")
            continue
        digest = row_hash(row)
        prev = cursor.get("redrafts", {}).get(rid)
        new_cursor["redrafts"][rid] = digest
        if prev == digest:
            continue
        idea_id = _safe_id(_id_text(row.get("idea_id")))
        raw_note = row.get("note")
        note = clean_excerpt(raw_note, 120)
        old_text = clean_excerpt(row.get("old_text"), 90)
        old_edited = clean_excerpt(row.get("old_edited_text"), 90)
        parts = []
        if prev is None:
            parts.append("first seen")
        if note:
            parts.append(f'note "{note}"')
        if old_text or old_edited:
            parts.append(f'old_text "{old_text}" -> "{old_edited}"')
        if not parts:
            parts.append("updated")
        key = _event_marker("redraft", rid, prev, digest)
        label = f", idea {idea_id}" if idea_id else ""
        add("redrafts", key, f"- {date} (redraft {rid}{label}): " + "; ".join(parts))
        if note and isinstance(raw_note, str) and is_visual_note(raw_note):
            vkey = _event_marker("visual", rid, prev, digest)
            visuals.append({"key": vkey, "bullet": f'- {date} (redraft {rid}): Visual preference note "{note}" [{vkey}]'})

    plan = {"events": events, "visuals": visuals, "promotions": promotions, "warnings": warnings}
    return plan, new_cursor


def _promo_row(promo: dict) -> str:
    return f"| {promo['date']} | @{promo['handle']} | {promo['url']} | {promo['idea_id']} | yes | pending |"


def _promo_bullet(promo: dict) -> str:
    return f"- @{promo['handle']} ({promo['date']} Damascus) approved idea {promo['idea_id']} {promo['url']}"


def _section_lines(text: str, heading: str) -> list[str]:
    lines = text.splitlines()
    out = []
    inside = False
    for line in lines:
        stripped = line.strip()
        if not inside:
            if stripped == heading or stripped.startswith(heading + " ") or stripped == heading:
                inside = True
            continue
        if stripped.startswith("## "):
            break
        out.append(line)
    return out


def _promo_key(promo: dict) -> tuple:
    return (promo["handle"].casefold(), promo["url"], promo["idea_id"])


def _table_has_promo(text: str, promo: dict) -> bool:
    target = _promo_key(promo)
    return any(_promo_key(item) == target for item in _parse_promo_table(text))


def _watchlist_has_promo(text: str, promo: dict) -> bool:
    bullet = _promo_bullet(promo)
    return any(line.strip() == bullet for line in text.splitlines())


def _valid_promo(promo) -> dict | None:
    if not isinstance(promo, dict):
        return None
    handle = str(promo.get("handle") or "").strip().lstrip("@")
    if not re.fullmatch(r"[A-Za-z0-9_]{1,15}", handle):
        return None
    url = str(promo.get("url") or "").strip()
    match = XURL_RE.fullmatch(url)
    if not match or match.group(1).casefold() != handle.casefold():
        return None
    idea_id = _safe_id(promo.get("idea_id"))
    date = _valid_date(promo.get("date"))
    if not idea_id or not date:
        return None
    return {"handle": handle, "url": url, "idea_id": idea_id, "date": date}


def _parse_promo_table(text: str) -> list[dict]:
    out = []
    allowed_status = {"yes", "no", "pending"}
    for line in _section_lines(text, H_PROMO_TABLE):
        stripped = line.strip()
        if not stripped.startswith("|") or not stripped.endswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) != 6:
            continue
        if not cells[1].startswith("@"):
            continue
        if cells[4].casefold() not in allowed_status or cells[5].casefold() not in allowed_status:
            continue
        promo = _valid_promo({"date": cells[0], "handle": cells[1], "url": cells[2], "idea_id": cells[3]})
        if not promo:
            continue
        if promo["handle"].casefold() == ALI_HANDLE.casefold():
            continue
        if promo["idea_id"].casefold() == "seed":
            continue
        if promo["url"] not in _promo_row(promo):
            continue
        out.append(promo)
    return out


def apply_feedback(plan: dict, cursor: dict, *, cursor_path: Path, rules_dir: Path, preloaded: dict | None = None) -> None:
    rules_dir = Path(rules_dir)
    learn_path = rules_dir / "ideas" / "learned-ideas.md"
    watch_path = rules_dir / "competitors" / "watchlist.md"
    sheet_path = rules_dir / "images" / "sheet-design-spec.md"
    if preloaded is None:
        learn_text, learn_sha = _read_text_raw(learn_path, label="learned ideas")
        watch_text, watch_sha = _read_text_raw(watch_path, label="watchlist")
        sheet_text, sheet_sha = _read_text_raw(sheet_path, label="sheet spec")
    else:
        learn_text, learn_sha = preloaded["learn"]
        watch_text, watch_sha = preloaded["watchlist"]
        sheet_text, sheet_sha = preloaded["sheet"]
    orig_hashes = {"learn": learn_sha, "watchlist": watch_sha, "sheet": sheet_sha}
    expected = plan.get("_hashes")
    if isinstance(expected, dict):
        for key in ("learn", "watchlist", "sheet"):
            if key in expected and orig_hashes[key] != expected[key]:
                raise LearnError(f"input changed before apply: {key}")
    approvals = [e for e in plan.get("events", []) if e.get("section") == "approvals"]
    redrafts = [e for e in plan.get("events", []) if e.get("section") == "redrafts"]
    if approvals and H_APPROVALS not in learn_text:
        raise LearnError("missing approvals heading")
    if redrafts and H_REDRAFTS not in learn_text:
        raise LearnError("missing redrafts heading")
    promotions = []
    promo_keys = set()
    for raw_promo in list(plan.get("promotions", [])) + _parse_promo_table(learn_text):
        promo = _valid_promo(raw_promo)
        if not promo:
            continue
        pkey = (promo["handle"].casefold(), promo["url"], promo["idea_id"])
        if pkey in promo_keys:
            continue
        promo_keys.add(pkey)
        promotions.append(promo)
    if promotions and H_PROMO_TABLE not in learn_text:
        raise LearnError("missing promotion table heading")
    visuals = plan.get("visuals", [])
    if visuals and not any(line.startswith(H_VISUAL_PREFIX) for line in sheet_text.splitlines()):
        raise LearnError("missing visual preferences heading")

    new_learn = learn_text
    for event in approvals + redrafts:
        marker = "[" + event["key"] + "]"
        if has_marker(new_learn, marker):
            continue
        heading = H_APPROVALS if event["section"] == "approvals" else H_REDRAFTS
        new_learn = insert_bullets(new_learn, heading, [event["bullet"]])
    for promo in promotions:
        if not _table_has_promo(new_learn, promo):
            new_learn = insert_bullets(new_learn, H_PROMO_TABLE, [_promo_row(promo)])

    new_watch = watch_text
    for promo in promotions:
        if _watchlist_has_promo(new_watch, promo):
            continue
        if H_PROMO_BULLETS not in new_watch:
            wnl = "\r\n" if "\r\n" in new_watch else "\n"
            new_watch = new_watch.rstrip("\r\n") + wnl + wnl + H_PROMO_BULLETS + wnl
        new_watch = insert_bullets(new_watch, H_PROMO_BULLETS, [_promo_bullet(promo)])
    handles = parse_watchlist(new_watch)
    for promo in promotions:
        if promo["handle"].casefold() not in handles:
            raise LearnError("promotion bullet did not reparse in watchlist")

    new_sheet = sheet_text
    for visual in visuals:
        marker = "[" + visual["key"] + "]"
        if has_marker(new_sheet, marker):
            continue
        new_sheet = insert_bullets(new_sheet, H_VISUAL_PREFIX, [visual["bullet"]], prefix=True)

    changed = []
    if new_learn != learn_text:
        changed.append((learn_path, new_learn, "learned ideas"))
    if new_watch != watch_text:
        changed.append((watch_path, new_watch, "watchlist"))
    if new_sheet != sheet_text:
        changed.append((sheet_path, new_sheet, "sheet spec"))
    if changed:
        _assert_unchanged(learn_path, orig_hashes["learn"], label="learned ideas")
        _assert_unchanged(watch_path, orig_hashes["watchlist"], label="watchlist")
        _assert_unchanged(sheet_path, orig_hashes["sheet"], label="sheet spec")
        for target, content, label in changed:
            atomic_write(target, content)
    cursor_text = json.dumps(cursor, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
    atomic_write(Path(cursor_path), cursor_text, default_mode=0o600, private=True)


def _file_hashes(paths: dict) -> dict:
    out = {}
    for key in ("learn", "watchlist", "sheet"):
        out[key] = _sha256_file(Path(paths[key]))
    return out


def _check_not_older_export(export: dict, cursor: dict) -> None:
    prev = _valid_iso_z(cursor.get("export_generated_at") or "")
    if not prev:
        return
    gen = _valid_iso_z(export.get("generated_at") or "")
    if gen is None:
        raise InputError("export generated_at is invalid")
    if gen < prev:
        raise InputError("export is older than persisted export_generated_at")


def sync_cmd(args) -> int:
    paths = resolve_paths(getattr(args, "root", None), getattr(args, "cursor", None))
    export_arg = getattr(args, "export_file", None)
    export_path = cli_path(export_arg, label="export-file") if export_arg else None
    apply = bool(getattr(args, "apply", False))
    now = getattr(args, "now", None) or utc_now()
    inputs = [("learn", paths["learn"]), ("watchlist", paths["watchlist"]), ("sheet", paths["sheet"])]
    if export_path:
        inputs.append(("export", export_path))
    reject_aliases([("cursor", paths["cursor"]), ("lock", paths["lock"])], inputs)
    runner = getattr(args, "runner", None)

    def run_sync():
        export = read_export(
            export_path,
            since=None if export_path else utc_since_days(30, now),
            runner=runner,
        )
        preloaded = {}
        for key, label in (("learn", "learned ideas"), ("watchlist", "watchlist"), ("sheet", "sheet spec")):
            if not Path(paths[key]).is_file():
                raise LearnError("missing rules file: " + str(paths[key]))
            preloaded[key] = _read_text_raw(Path(paths[key]), label=label)
        learn_text = preloaded["learn"][0]
        watch_text = preloaded["watchlist"][0]
        cursor = load_cursor(paths["cursor"])
        _check_not_older_export(export, cursor)
        plan, new_cursor = diff_feedback(export, cursor, watch_text, now=now)
        if any(e["section"] == "approvals" for e in plan["events"]) and H_APPROVALS not in learn_text:
            raise LearnError("missing approvals heading")
        if any(e["section"] == "redrafts" for e in plan["events"]) and H_REDRAFTS not in learn_text:
            raise LearnError("missing redrafts heading")
        plan["_hashes"] = {key: preloaded[key][1] for key in ("learn", "watchlist", "sheet")}
        if apply:
            apply_feedback(plan, new_cursor, cursor_path=paths["cursor"], rules_dir=paths["root"] / "rules", preloaded=preloaded)
        return plan

    if apply:
        with file_lock(paths["lock"]):
            plan = run_sync()
        status = "applied"
    else:
        plan = run_sync()
        status = "preview"
    summary = {
        "status": status,
        "dry_run": not apply,
        "generated_at": iso_z(now),
        "cursor_path": str(paths["cursor"]),
        "events": plan.get("events", []),
        "visuals": plan.get("visuals", []),
        "promotions": plan.get("promotions", []),
        "warnings": plan.get("warnings", []),
    }
    if summary["promotions"]:
        summary["manual_follow_up"] = f"Add promoted handles to X list {X_LIST_ID} manually"
    print("sync: " + status, file=sys.stderr)
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True, allow_nan=False))
    return 0


def log_visual_edit_cmd(args) -> int:
    paths = resolve_paths(getattr(args, "root", None), None)
    spec_arg = getattr(args, "spec_file", None)
    spec_path = cli_path(spec_arg, label="spec-file") if spec_arg else paths["sheet"]
    reject_aliases(
        [("spec-file", spec_path)],
        [("learn", paths["learn"]), ("watchlist", paths["watchlist"]),
         ("cursor", paths["cursor"]), ("lock", paths["lock"])],
    )
    note = clean_excerpt(getattr(args, "note", ""), 300)
    if not note:
        raise InputError("note is empty")
    date = getattr(args, "date", None) or damascus_date()
    if _valid_date(date) is None:
        raise InputError("date must be YYYY-MM-DD")
    key = "evt:" + short_hash({"kind": "visual-edit", "date": date, "note": note})[:16]
    marker = "[" + key + "]"
    bullet = f'- {date} (visual edit): "{note}" [{key}]'

    def read_spec():
        return _read_text_raw(Path(spec_path), label="sheet spec")

    def apply_one():
        spec_text, orig_hash = read_spec()
        if not any(line.startswith(H_VISUAL_PREFIX) for line in spec_text.splitlines()):
            raise LearnError("missing visual preferences heading")
        if has_marker(spec_text, marker):
            return "unchanged"
        updated = insert_bullets(spec_text, H_VISUAL_PREFIX, [bullet], prefix=True)
        _assert_unchanged(Path(spec_path), orig_hash, label="sheet spec")
        atomic_write(spec_path, updated)
        return "applied"

    apply = bool(getattr(args, "apply", False))
    if apply:
        with file_lock(paths["lock"]):
            status = apply_one()
    else:
        spec_text, _ = read_spec()
        if not any(line.startswith(H_VISUAL_PREFIX) for line in spec_text.splitlines()):
            raise LearnError("missing visual preferences heading")
        status = "unchanged" if has_marker(spec_text, marker) else "preview"
    summary = {"status": status, "date": date, "key": key, "bullet": bullet, "path": str(spec_path)}
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True, allow_nan=False))
    return 0


W_START = "<!-- idea-learn:weekly:start -->"
W_END = "<!-- idea-learn:weekly:end -->"
SEEDS = {"pain": 0.35, "wave": 0.30, "gem": 0.20, "format": 0.15}
LANE_MAP = {
    "pain": "pain", "wave": "wave", "gem": "gem", "format": "format",
    "qt": "wave", "popping_qt": "wave", "popping_reactive": "wave",
    "popping": "wave",
}


def _trim(value) -> str:
    return value.strip() if isinstance(value, str) else ""


UTC_MIN = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
UTC_MAX = dt.datetime(2100, 1, 1, tzinfo=dt.timezone.utc)
UTC_MIN_TS = 1.0
UTC_MAX_TS = (UTC_MAX - dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)).total_seconds()


def _parse_utc(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        if not math.isfinite(value) or value < UTC_MIN_TS or value > UTC_MAX_TS:
            return None
        try:
            moment = dt.datetime.fromtimestamp(value, tz=dt.timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
        if moment < UTC_MIN or moment > UTC_MAX:
            return None
        return moment
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        moment = dt.datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except (ValueError, OverflowError):
        return None
    if moment.tzinfo is None or moment.utcoffset() is None:
        return None
    try:
        moment = moment.astimezone(dt.timezone.utc)
    except (OverflowError, ValueError):
        return None
    if moment < UTC_MIN or moment > UTC_MAX:
        return None
    return moment


def _counter(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, float) and math.isfinite(value) and value >= 0 and value.is_integer():
        return int(value)
    return None


def _median(values):
    vals = sorted(v for v in values if v is not None)
    if not vals:
        return None
    mid = len(vals) // 2
    if len(vals) % 2:
        return float(vals[mid])
    return (vals[mid - 1] + vals[mid]) / 2.0


def _fmt_num(value) -> str:
    if value is None:
        return "unknown"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
        return str(int(value))
    return f"{value:.4f}".rstrip("0").rstrip(".")


def _norm_lane(value):
    if not isinstance(value, str):
        return None
    return LANE_MAP.get(value.strip().casefold())


def _ext_tid(draft: dict):
    for key in ("posted_tweet_id", "tweet_id", "posted_id"):
        tid = valid_tweet_id(draft.get(key))
        if tid:
            return tid
    return None


def _draft_tokens(draft: dict) -> set[str]:
    out = set()
    for key in ("external_id", "grok_item"):
        val = draft.get(key)
        if isinstance(val, str) and val.strip():
            out.add(val.strip())
    return out


def _idea_tokens(idea: dict) -> set[str]:
    out = set()
    for key in ("grok_item", "external_id"):
        val = idea.get(key)
        if isinstance(val, str) and val.strip():
            out.add(val.strip())
    return out


def _build_join(export: dict, drafts: list) -> tuple:
    ideas = [r for r in export.get("ideas", []) if isinstance(r, dict)]
    drafts = [r for r in (drafts or []) if isinstance(r, dict)]
    pushed = [d for d in drafts if d.get("pushed") is True]
    idea_by_tid, idea_by_tok = {}, {}
    for idea in ideas:
        tid = valid_tweet_id(idea.get("posted_tweet_id"))
        if tid:
            idea_by_tid.setdefault(tid, []).append(idea)
        for tok in _idea_tokens(idea):
            idea_by_tok.setdefault(tok, []).append(idea)
    draft_by_tid, draft_by_tok = {}, {}
    for draft in pushed:
        tid = _ext_tid(draft)
        if tid:
            draft_by_tid.setdefault(tid, []).append(draft)
        for tok in _draft_tokens(draft):
            draft_by_tok.setdefault(tok, []).append(draft)
    meta = {}
    warnings = []
    ambiguous = 0
    conflicts = 0
    extra_by_tid = {}
    for tok, dlist_tok in draft_by_tok.items():
        iset_tok = idea_by_tok.get(tok, [])
        if not iset_tok:
            continue
        if len(iset_tok) > 1 or len(dlist_tok) > 1:
            ambiguous += 1
            warnings.append("ambiguous external-id join; skipped")
            continue
        idea = iset_tok[0]
        draft = dlist_tok[0]
        tid = valid_tweet_id(idea.get("posted_tweet_id")) or _ext_tid(draft)
        dtid = _ext_tid(draft)
        if not tid:
            continue
        if dtid and dtid != tid:
            conflicts += 1
            warnings.append(f"conflicting join for external id; skipped")
            continue
        extra_by_tid.setdefault(tid, []).append((idea, draft))

    def content_match(draft, idea):
        otext = _trim(idea.get("text"))
        dtext = _trim(draft.get("text"))
        if not otext or not dtext or otext != dtext:
            return False
        iwhy = _trim(idea.get("why"))
        dw = _trim(draft.get("why"))
        if not iwhy or not dw or iwhy != dw:
            return False
        ifmt = _trim(idea.get("format"))
        dfmt = _trim(draft.get("format"))
        return bool(ifmt) and bool(dfmt) and ifmt == dfmt

    used_ids = set()

    def raw_candidates(idea):
        iid = normalize_row_id(idea)
        out = []
        for draft in pushed:
            if _ext_tid(draft) or _draft_tokens(draft) or id(draft) in used_ids:
                continue
            rep = _id_text(draft.get("replaces_idea_id"))
            if rep and rep != iid:
                continue
            if content_match(draft, idea):
                out.append(draft)
        return out

    def preferred(cands, idea):
        iid = normalize_row_id(idea)
        explicit = [d for d in cands if _id_text(d.get("replaces_idea_id")) == iid]
        if explicit:
            return explicit
        return [d for d in cands if not _id_text(d.get("replaces_idea_id"))]

    entries = []
    deferred = []
    all_tids = sorted(set(idea_by_tid) | set(draft_by_tid) | set(extra_by_tid))
    for tid in all_tids:
        iset = list(idea_by_tid.get(tid, []))
        dlist = list(draft_by_tid.get(tid, []))
        for idea, draft in extra_by_tid.get(tid, []):
            if not any(x is idea for x in iset):
                iset.append(idea)
            if not any(x is draft for x in dlist):
                dlist.append(draft)
        if len(iset) > 1 or len(dlist) > 1:
            conflicts += 1
            warnings.append(f"conflicting join for tweet {tid}; skipped")
            continue
        idea = iset[0] if iset else None
        if dlist:
            draft = dlist[0]
            used_ids.add(id(draft))
            entries.append((tid, idea, draft))
        elif idea:
            deferred.append((tid, idea))
    deferred_cands = {}
    for tid, idea in deferred:
        deferred_cands[tid] = raw_candidates(idea)
    reverse = {}
    for tid, cands in deferred_cands.items():
        for draft in cands:
            reverse.setdefault(id(draft), []).append(tid)
    ambiguous_draft_ids = {did for did, tids in reverse.items() if len(set(tids)) > 1}
    for tid, idea in deferred:
        cands = deferred_cands.get(tid, [])
        affected = any(id(draft) in ambiguous_draft_ids for draft in cands)
        available = [draft for draft in cands if id(draft) not in ambiguous_draft_ids]
        selected = preferred(available, idea)
        if affected or len(selected) > 1:
            ambiguous += 1
            warnings.append(f"ambiguous redraft join for tweet {tid}; skipped")
            continue
        draft = selected[0] if selected else None
        if draft is not None:
            used_ids.add(id(draft))
        entries.append((tid, idea, draft))
    for tid, idea, draft in entries:
        if not idea and not draft:
            continue
        data = {}
        for key in ("wave_caught", "source_age_h", "lane", "format", "original_format", "status"):
            src = draft if (draft and key in draft) else (idea or {})
            if key in src:
                data[key] = src.get(key)
        data["lane"] = _norm_lane(data.get("lane"))
        wc = data.get("wave_caught")
        data["wave_caught"] = wc if isinstance(wc, bool) else None
        sa = data.get("source_age_h")
        if isinstance(sa, bool) or not isinstance(sa, (int, float)) or not math.isfinite(sa) or sa < 0:
            data["source_age_h"] = None
        else:
            data["source_age_h"] = float(sa)
        formats = set()
        for src in (idea, draft):
            if not isinstance(src, dict):
                continue
            for key in ("format", "original_format"):
                if isinstance(src.get(key), str):
                    formats.add(src[key].strip().casefold())
        data["formats"] = formats
        data["status"] = str(data.get("status") or "").casefold()
        meta[tid] = data
    return meta, warnings, ambiguous, conflicts


def _valid_weights(weights):
    if not isinstance(weights, dict):
        return None
    keys = ("pain", "wave", "gem", "format")
    vals = []
    for key in keys:
        val = weights.get(key)
        if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val) or val < 0:
            return None
        vals.append(float(val))
    total = sum(vals)
    if total <= 0:
        return None
    return {key: vals[idx] / total for idx, key in enumerate(keys)}


def _recommend_habit(out: dict) -> str:
    if out.get("wave_lift") is not None and out["wave_lift"] > 1.05 and out.get("wave_n", 0) >= 1:
        lift = _fmt_num(out["wave_lift"])
        return f"Keep catching early waves: matched caught-wave posts showed {lift}x the recent median views (n={out['wave_n']})."
    if out.get("breakout_rate") is not None and out["breakout_rate"] > 0:
        pct = _fmt_num(out["breakout_rate"] * 100)
        return f"Keep shipping short originals: {pct}% of recent originals reached 3x median views."
    if out.get("median_bookmarks_per_1k") is not None and out["median_bookmarks_per_1k"] > 0:
        rate = _fmt_num(out["median_bookmarks_per_1k"])
        return f"Recent measured save rate is {rate} bookmarks per 1k views."
    return "Gather missing measurements: record views, bookmarks and replies for recent original posts before changing the weekly mix."


def _build_metrics(export: dict, drafts: list, *, now: dt.datetime, days: int, repackage_min_days: int, previous_weights=None, history_days=None) -> dict:
    if not isinstance(export, dict):
        raise InputError("export must be an object")
    if isinstance(days, bool) or not isinstance(days, int) or days <= 0:
        raise InputError("days must be a positive integer")
    if isinstance(repackage_min_days, bool) or not isinstance(repackage_min_days, int) or repackage_min_days <= 0:
        raise InputError("repackage-min-days must be a positive integer")
    eff_days = min(days, 365)
    eff_min = min(repackage_min_days, 365)
    if history_days is None:
        hist_days = max(eff_days, min(365, max(90, eff_min + 30)))
    else:
        if isinstance(history_days, bool) or not isinstance(history_days, int) or history_days <= 0:
            raise InputError("history-days must be a positive integer")
        hist_days = min(365, history_days)
    warnings = []
    seen = set()

    def warn(msg: str) -> None:
        if msg not in seen:
            seen.add(msg)
            warnings.append(msg)

    for w in export.get("warnings", []) or []:
        if isinstance(w, str) and w:
            warn(w)
    raw_trunc = export.get("truncated") if isinstance(export.get("truncated"), dict) else {}
    trunc = {k: bool(v) for k, v in raw_trunc.items() if k in TRUNC_KEYS}
    truncated_any = any(trunc.values())
    own_truncated = bool(trunc.get("own_posts"))
    for key, val in trunc.items():
        if val:
            warn(f"export reports truncated {key}")
    own_raw = export.get("own_posts") or []
    if not isinstance(own_raw, list):
        raise LearnError("export own_posts must be an array")
    if len(own_raw) >= 1000:
        warn("export own_posts at 1000 row cap, older history may be missing")
    if truncated_any:
        warn("export coverage is truncated; history may be incomplete")
    meta, join_warnings, ambiguous, conflicts = _build_join(export, drafts)
    for w in join_warnings:
        warn(w)
    by_tid = {}
    future = nonorig = invalid = 0
    for idx, item in enumerate(own_raw):
        if not isinstance(item, dict):
            invalid += 1
            continue
        tid = valid_tweet_id(item.get("tweet_id")) or valid_tweet_id(item.get("id"))
        if not tid:
            invalid += 1
            continue
        created = _parse_utc(item.get("created_at"))
        taken = _parse_utc(item.get("taken_at")) or created
        if created is None:
            invalid += 1
            continue
        if taken is None:
            taken = created
        if created > now or taken > now:
            future += 1
            continue
        is_reply = item.get("is_reply")
        explicit_original = is_reply is False or is_reply == 0
        prev = by_tid.get(tid)
        if prev is None or (taken, idx) >= (prev["taken"], prev["idx"]):
            by_tid[tid] = {
                "taken": taken, "idx": idx, "item": item, "created": created,
                "original": explicit_original,
            }
    rows = []
    for tid in sorted(by_tid):
        info = by_tid[tid]
        if not info["original"]:
            nonorig += 1
            continue
        item = info["item"]
        created = info["created"]
        views = _counter(item.get("views"))
        bookmarks = _counter(item.get("bookmarks"))
        replies_c = _counter(item.get("replies"))
        age = max(0.0, (now - created).total_seconds() / 86400.0)
        bpk = (1000.0 * bookmarks / views) if (views is not None and views > 0 and bookmarks is not None) else None
        rpk = (1000.0 * replies_c / views) if (views is not None and views > 0 and replies_c is not None) else None
        rows.append({
            "tweet_id": tid, "created": created, "age": age, "views": views,
            "bookmarks_per_1k": bpk, "replies_per_1k": rpk,
            "text": str(item.get("text") or "").strip(),
        })
    if invalid:
        warn(f"skipped {invalid} invalid own_posts rows")
    if future:
        warn(f"rejected {future} future-dated own_posts rows")
    if nonorig:
        warn(f"excluded {nonorig} replies or rows without explicit non-reply")
    cutoff = now - dt.timedelta(days=eff_days)
    history_cutoff = now - dt.timedelta(days=hist_days)
    oldest = min((r["created"] for r in rows), default=None)
    if oldest is None:
        warn("no valid own_posts rows available")
    else:
        if oldest > cutoff:
            warn("oldest available own post is newer than the requested recent window; history is incomplete")
        if oldest > history_cutoff:
            warn("oldest available own post is newer than the requested history horizon; history is incomplete")
    declared_since = _valid_date(export.get("since"))
    horizon_ok = False
    if declared_since is not None:
        try:
            since_moment = dt.datetime.strptime(declared_since, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
            horizon_ok = since_moment <= history_cutoff
        except (ValueError, OverflowError):
            horizon_ok = False
    if not horizon_ok:
        warn("export declared horizon does not cover the requested history window")
    complete_data = (
        not truncated_any and not own_truncated and len(own_raw) < 1000
        and oldest is not None and oldest <= history_cutoff and horizon_ok
    )
    recent = [r for r in rows if r["created"] >= cutoff]
    older = [r for r in rows if r["created"] < cutoff]
    known_views = [r["views"] for r in recent if r["views"] is not None]
    median_views = _median(known_views)
    baseline = median_views if median_views is not None and median_views > 0 else None
    median_book = _median([r["bookmarks_per_1k"] for r in recent if r["bookmarks_per_1k"] is not None])
    median_repl = _median([r["replies_per_1k"] for r in recent if r["replies_per_1k"] is not None])
    if baseline is not None and known_views:
        breakout_count = sum(1 for v in known_views if v >= 3 * baseline)
        breakout_rate = breakout_count / len(known_views)
    else:
        breakout_rate = None
    wave_views = [
        r["views"] for r in recent
        if meta.get(r["tweet_id"], {}).get("wave_caught") is True and r["views"] is not None
    ]
    wave_n = len(wave_views)
    if wave_views and baseline is not None:
        wave_lift = _median(wave_views) / baseline
    else:
        wave_lift = None
    posts = []
    for r in rows:
        m = meta.get(r["tweet_id"])
        if baseline is None or r["views"] is None:
            breakout = None
        else:
            breakout = r["views"] >= 3 * baseline
        posts.append({
            "tweet_id": r["tweet_id"],
            "url": f"https://x.com/{ALI_HANDLE}/status/{r['tweet_id']}",
            "age_days": r["age"],
            "views": r["views"],
            "bookmarks_per_1k": r["bookmarks_per_1k"],
            "replies_per_1k": r["replies_per_1k"],
            "breakout": breakout,
            "wave_caught": m["wave_caught"] if m else None,
            "source_age_h": m["source_age_h"] if m else None,
        })
    unmatched = sum(1 for r in rows if r["tweet_id"] not in meta)
    if ambiguous or conflicts:
        warn(f"skipped {ambiguous} ambiguous and {conflicts} conflicting joins")
    banned = set(SEED_RETIRED_IDS)
    bad_status = ("rejected", "retired", "killed", "dismissed")
    all_sources = [x for x in list(export.get("ideas", [])) + list(drafts or []) if isinstance(x, dict)]
    for idea in export.get("ideas", []):
        if isinstance(idea, dict) and str(idea.get("status") or "").casefold() in bad_status:
            tid = valid_tweet_id(idea.get("posted_tweet_id"))
            if tid:
                banned.add(tid)
    for draft in drafts or []:
        if isinstance(draft, dict) and str(draft.get("status") or "").casefold() in bad_status:
            tid = _ext_tid(draft)
            if tid:
                banned.add(tid)
    marker_re = re.compile(r"(?i)rejected_source_id\s*[:=]\s*['\"]?(\d{6,25})")
    for src in all_sources:
        for key in ("rejected_source_id", "rejected_source_ids"):
            val = src.get(key)
            vals = val if isinstance(val, list) else [val]
            for item in vals:
                tid = valid_tweet_id(item)
                if tid:
                    banned.add(tid)
        for key in ("dismiss_reason", "dismiss_note", "why", "topic_source", "source_url"):
            val = src.get(key)
            if isinstance(val, str):
                banned.update(marker_re.findall(val))
    already = set()
    repkg_re = re.compile(r"(?i)\brepackage\s+of\s+@[A-Za-z0-9_]{1,15}\s+(\d{1,25})\b")
    handle_id_re = re.compile(r"@[A-Za-z0-9_]{1,15}\s+(\d{5,25})\b")
    repackage_marker_re = re.compile(r"(?i)\b(?:repackage\s+of|repackaged\s+from|repackage\s+source)\b")

    def is_repackage_card(node):
        if not isinstance(node, dict):
            return False
        if node.get("repackage_of") or node.get("repackage_source") or node.get("repackage"):
            return True
        kind = str(node.get("kind") or node.get("type") or "").casefold()
        if "repackage" in kind:
            return True
        for key in ("why", "topic_source"):
            val = node.get(key)
            if isinstance(val, str) and repackage_marker_re.search(val):
                return True
        return False

    def explicit_ids_from_mapping(node, repackage_card=False):
        out = set()
        if not isinstance(node, dict):
            return out
        if is_repackage_card(node):
            repackage_card = True
        if repackage_card:
            for key in ("source_url", "source_post_url"):
                val = node.get(key)
                if isinstance(val, str):
                    out |= _url_ids_in_text(val)
            for key in ("source_id", "source_tweet_id"):
                tid = valid_tweet_id(node.get(key))
                if tid:
                    out.add(tid)
            child = node.get("grok_item")
            if isinstance(child, dict):
                out |= explicit_ids_from_mapping(child, True)
        for key in ("repackage_of", "repackage_source"):
            child = node.get(key)
            if isinstance(child, dict):
                out |= explicit_ids_from_mapping(child, True)
            elif isinstance(child, str) and child.strip():
                out |= _url_ids_in_text(child)
                tid = valid_tweet_id(child)
                if tid:
                    out.add(tid)
        rep = node.get("repackage")
        if isinstance(rep, dict):
            out |= explicit_ids_from_mapping(rep, True)
        elif isinstance(rep, str) and rep.strip():
            out |= _url_ids_in_text(rep)
            tid = valid_tweet_id(rep)
            if tid:
                out.add(tid)
        return out

    def explicit_ids_from_text(text, force=False):
        out = set()
        if not isinstance(text, str) or not text.strip():
            return out
        for line in text.splitlines():
            anchor = PROV_PREFIX_RE.match(line.strip())
            if not anchor:
                continue
            segment = anchor.group(1)
            if not force and not repackage_marker_re.search(segment):
                continue
            out |= _url_ids_in_text(segment)
            out.update(repkg_re.findall(segment))
            out.update(handle_id_re.findall(segment))
            for match in re.finditer(r"(?i)\b(?:source[_ ]?id|source[_ ]?tweet[_ ]?id)\s*[:#]?\s*(\d{5,25})\b", segment):
                out.add(match.group(1))
        return out

    for src in all_sources:
        already |= explicit_ids_from_mapping(src)
        force_text = is_repackage_card(src)
        for key in ("why", "topic_source"):
            already |= explicit_ids_from_text(src.get(key), force=force_text)
    pillar = []
    for r in recent:
        m = meta.get(r["tweet_id"], {})
        formats = m.get("formats", set())
        if "article" in formats or "thread" in formats:
            continue
        if len(r["text"]) > 280:
            continue
        rate = r["bookmarks_per_1k"]
        if rate is None or median_book is None or not (rate > median_book):
            continue
        pillar.append((-rate, -(r["views"] if r["views"] is not None else -1), r["tweet_id"]))
    pillar.sort()
    pillar_ids = [item[2] for item in pillar[:3]]
    view_base = baseline
    repack = []
    for r in older:
        tid = r["tweet_id"]
        if tid in banned or tid in already:
            continue
        if r["age"] < eff_min:
            continue
        save_hit = median_book is not None and r["bookmarks_per_1k"] is not None and r["bookmarks_per_1k"] > median_book
        view_hit = view_base is not None and r["views"] is not None and r["views"] >= 3 * view_base
        if not (save_hit or view_hit):
            continue
        rate = r["bookmarks_per_1k"]
        repack.append((-(rate if rate is not None else -1), -(r["views"] if r["views"] is not None else -1), tid))
    repack.sort()
    repackage_ids = [item[2] for item in repack]
    lanes = {}
    for r in recent:
        m = meta.get(r["tweet_id"])
        if m and m.get("lane") and r["bookmarks_per_1k"] is not None:
            lanes.setdefault(m["lane"], []).append(r["bookmarks_per_1k"])
    computed = False
    if complete_data and median_book is not None and median_book > 0 and all(len(lanes.get(k, [])) >= 3 for k in SEEDS):
        raw_w = {}
        for lane, seed in SEEDS.items():
            lane_med = _median(lanes[lane])
            factor = min(1.2, max(0.8, (lane_med or 0.0) / median_book))
            raw_w[lane] = seed * factor
        total = sum(raw_w.values())
        weights = {k: raw_w[k] / total for k in SEEDS}
        computed = True
    else:
        weights = _valid_weights(previous_weights)
        if weights is None:
            weights = dict(SEEDS)
    if not computed and previous_weights is None:
        weights = dict(SEEDS)
    if not computed:
        warn("weekly weights retained previous valid values or seeds due to incomplete or sparse data")
    out = {
        "version": 1,
        "generated_at": iso_z(now),
        "days": eff_days,
        "coverage": {"since": str(export.get("since") or ""), "truncated": truncated_any, "warnings": warnings},
        "n": len(recent),
        "median_views": median_views,
        "median_bookmarks_per_1k": median_book,
        "median_replies_per_1k": median_repl,
        "breakout_rate": breakout_rate,
        "wave_n": wave_n,
        "wave_lift": wave_lift,
        "unmatched": unmatched,
        "posts": posts,
        "pillar_ids": pillar_ids,
        "repackage_ids": repackage_ids,
        "weights": weights,
        "habit": "",
    }
    out["habit"] = _recommend_habit(out)
    return out


def weekly_metrics(export: dict, drafts: list, *, now: dt.datetime, days: int, repackage_min_days: int) -> dict:
    return _build_metrics(export, drafts, now=now, days=days, repackage_min_days=repackage_min_days)


def _parse_applied_weights(markdown: str):
    lines = markdown.splitlines()
    starts = [idx for idx, line in enumerate(lines) if line.strip() == W_START]
    ends = [idx for idx, line in enumerate(lines) if line.strip() == W_END]
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        return None
    segment = "\n".join(lines[starts[0] + 1:ends[0]])
    vals = {}
    for key in ("pain", "wave", "gem", "format"):
        match = re.search(rf"{key}=([0-9]+(?:\.[0-9]+)?)", segment)
        if not match:
            return None
        vals[key] = float(match.group(1))
    return _valid_weights(vals)


def _render_weekly_block(metrics: dict, *, newline: str = "\n") -> str:
    cov = metrics.get("coverage", {})
    w = _valid_weights(metrics.get("weights")) or dict(SEEDS)
    urls = {
        p.get("tweet_id"): p.get("url")
        for p in metrics.get("posts", [])
        if isinstance(p, dict)
    }

    def cand(ids):
        if not isinstance(ids, list) or not ids:
            return "none"
        parts = []
        for raw_tid in ids:
            tid = valid_tweet_id(raw_tid)
            if not tid:
                continue
            url = urls.get(tid)
            if not isinstance(url, str) or not XURL_RE.fullmatch(url):
                url = f"https://x.com/{ALI_HANDLE}/status/{tid}"
            parts.append(f"@Ali_Homsi {tid} {url}")
        return "; ".join(parts) or "none"

    status = "applied" if metrics.get("applied") else "preview"
    raw_warns = cov.get("warnings", []) if isinstance(cov, dict) else []
    warn_parts = [clean_excerpt(str(x), 240) for x in raw_warns if x]
    warns = "; ".join(p for p in warn_parts if p) or "none"
    since = _valid_date(cov.get("since")) or "unknown"
    generated = damascus_stamp(metrics.get("generated_at")) or "unknown"
    habit = clean_excerpt(metrics.get("habit", "Gather missing measurements."), 300)
    lines = [
        W_START,
        f"Generated block ({status}). Seeded prose above is kept as historical context.",
        f"- Generated at: {generated}",
        f"- Coverage: since {since}, {metrics.get('days', 0)} days, truncated {'yes' if cov.get('truncated') else 'no'}",
        f"- Warnings: {warns}",
        f"- Sample: {metrics.get('n', 0)} recent originals; median views {_fmt_num(metrics.get('median_views'))}, bookmarks per 1k {_fmt_num(metrics.get('median_bookmarks_per_1k'))}, replies per 1k {_fmt_num(metrics.get('median_replies_per_1k'))}",
        f"- Breakout rate (3x median): {_fmt_num(metrics.get('breakout_rate'))}",
        f"- Caught-wave lift: {_fmt_num(metrics.get('wave_lift'))}x (n={metrics.get('wave_n', 0)}); unmatched joins {metrics.get('unmatched', 0)}",
        f"- Pillar candidates (up to 3 short recent originals): {cand(metrics.get('pillar_ids', []))}",
        f"- Repackage candidates (fresh hook, source URL): {cand(metrics.get('repackage_ids', []))}",
        f"- Weights: pain={float(w.get('pain', 0.35)):.4f} wave={float(w.get('wave', 0.30)):.4f} gem={float(w.get('gem', 0.20)):.4f} format={float(w.get('format', 0.15)):.4f}",
        f"- Habit: {habit}",
        W_END,
    ]
    return newline.join(lines) + newline


def update_weekly(markdown: str, metrics: dict) -> str:
    nl = "\r\n" if "\r\n" in markdown else "\n"
    lines = markdown.splitlines(keepends=True)
    hidx = None
    for idx, line in enumerate(lines):
        if line.rstrip("\r\n").startswith("## Weekly Performance Weights"):
            hidx = idx
            break
    if hidx is None:
        raise LearnError("missing Weekly Performance Weights heading")
    end = len(lines)
    for idx in range(hidx + 1, len(lines)):
        if lines[idx].startswith("## "):
            end = idx
            break
    all_starts = [idx for idx, line in enumerate(lines) if line.strip() == W_START]
    all_ends = [idx for idx, line in enumerate(lines) if line.strip() == W_END]
    block = _render_weekly_block(metrics, newline=nl).splitlines(keepends=True)
    if not all_starts and not all_ends:
        last = hidx
        for idx in range(hidx + 1, end):
            if lines[idx].strip():
                last = idx
        head = list(lines[:last + 1])
        if head and not head[-1].endswith(("\n", "\r")):
            head[-1] = head[-1] + nl
        tail = list(lines[last + 1:])
        return "".join(head + [nl] + block + tail)
    if len(all_starts) != 1 or len(all_ends) != 1:
        raise LearnError("corrupt weekly generated block markers")
    sidx = all_starts[0]
    eidx = all_ends[0]
    if eidx < sidx or sidx < hidx or eidx >= end:
        raise LearnError("corrupt weekly generated block markers")
    return "".join(lines[:sidx] + block + lines[eidx + 1:])


def weekly_cmd(args) -> int:
    paths = resolve_paths(getattr(args, "root", None), None)
    now = getattr(args, "now", None) or utc_now()
    days = getattr(args, "days", 30)
    min_days = getattr(args, "repackage_min_days", 60)
    if isinstance(days, bool) or not isinstance(days, int) or days <= 0:
        raise InputError("days must be a positive integer")
    if isinstance(min_days, bool) or not isinstance(min_days, int) or min_days <= 0:
        raise InputError("repackage-min-days must be a positive integer")
    apply = bool(getattr(args, "apply", False))
    root = paths["root"]
    drafts_path = _check_no_symlinks(root / "state" / "drafts.json", label="drafts")
    export_arg = getattr(args, "export_file", None)
    export_path = cli_path(export_arg, label="export-file") if export_arg else None
    out_arg = getattr(args, "out", None)
    if out_arg:
        out_path = _state_path(root, out_arg, label="out")
    else:
        out_path = _check_no_symlinks(root / "state" / "idea-metrics.json", label="out")
    inputs = [
        ("learn", paths["learn"]), ("watchlist", paths["watchlist"]), ("sheet", paths["sheet"]),
        ("cursor", paths["cursor"]), ("drafts", drafts_path),
    ]
    if export_path:
        inputs.append(("export", export_path))
    reject_aliases([("out", out_path), ("lock", paths["lock"])], inputs)
    if apply:
        reject_aliases(
            [("learn", paths["learn"])],
            [x for x in inputs if x[0] != "learn"] + [("out", out_path), ("lock", paths["lock"])],
        )
    runner = getattr(args, "runner", None)
    since_days = min(365, max(days, 90, min_days + 30))

    def run_weekly():
        drafts = []
        drafts_sha = None
        if drafts_path.is_file():
            try:
                drafts_raw = drafts_path.read_bytes()
                drafts_sha = _sha256_bytes(drafts_raw)
                drafts_text = drafts_raw.decode("utf-8")
                loaded = json.loads(drafts_text, parse_constant=_reject_json_constant, parse_float=_parse_finite_float)
            except (OSError, ValueError, TypeError, UnicodeDecodeError) as exc:
                raise LearnError("drafts.json is unreadable or corrupt") from exc
            if not isinstance(loaded, list):
                raise LearnError("drafts.json must be a list")
            drafts = loaded
        export_sha = None
        if export_path:
            try:
                export_sha = _sha256_file(export_path)
            except OSError as exc:
                raise LearnError(f"cannot read export file: {exc}") from exc
            export = read_export(export_path, since=None, runner=runner)
        else:
            since = (now - dt.timedelta(days=since_days)).strftime("%Y-%m-%d")
            export = read_export(None, since=since, runner=runner)
        learn_path = paths["learn"]
        if apply:
            cursor = load_cursor(paths["cursor"])
            _check_not_older_export(export, cursor)
        if learn_path.is_file():
            learn_text, orig_learn_hash = _read_text_raw(learn_path, label="learned ideas")
        else:
            if apply:
                raise LearnError("missing learned ideas file: " + str(learn_path))
            learn_text = ""
            orig_learn_hash = None
        prev = _parse_applied_weights(learn_text)
        metrics = _build_metrics(
            export, drafts, now=now, days=days, repackage_min_days=min_days,
            previous_weights=(prev if apply else None) or prev,
            history_days=(None if export_path else since_days),
        )
        metrics["applied"] = apply
        if not apply:
            metrics["weights"] = prev or dict(SEEDS)
        metrics_text = json.dumps(metrics, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n"
        updated = update_weekly(learn_text, metrics) if apply else learn_text
        if apply:
            if drafts_sha is not None:
                _assert_unchanged(drafts_path, drafts_sha, label="drafts")
            if export_sha is not None:
                _assert_unchanged(export_path, export_sha, label="export")
            if orig_learn_hash is not None:
                _assert_unchanged(learn_path, orig_learn_hash, label="learned ideas")
            if updated != learn_text:
                if orig_learn_hash is None:
                    raise LearnError("missing learned ideas file: " + str(learn_path))
                atomic_write(learn_path, updated)
        atomic_write(out_path, metrics_text, default_mode=0o600, private=True)
        return metrics

    if apply:
        with file_lock(paths["lock"]):
            metrics = run_weekly()
    else:
        metrics = run_weekly()
    status = "applied" if apply else "preview"
    print("weekly: " + status, file=sys.stderr)
    summary = {"status": status, "dry_run": not apply, "out": str(out_path), "applied": apply, "metrics": metrics}
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True, allow_nan=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="idea_learn_helper.py", allow_abbrev=False)
    parser.add_argument("--selfcheck", action="store_true")
    sub = parser.add_subparsers(dest="command")
    sp = sub.add_parser("sync", allow_abbrev=False)
    sp.add_argument("--export-file", dest="export_file")
    sp.add_argument("--apply", action="store_true")
    sp.add_argument("--cursor")
    sp.add_argument("--root")
    sp.set_defaults(func=sync_cmd)
    wp = sub.add_parser("weekly", allow_abbrev=False)
    wp.add_argument("--export-file", dest="export_file")
    wp.add_argument("--days", type=int, default=30)
    wp.add_argument("--repackage-min-days", dest="repackage_min_days", type=int, default=60)
    wp.add_argument("--out")
    wp.add_argument("--apply", action="store_true")
    wp.add_argument("--root")
    wp.set_defaults(func=weekly_cmd)
    lp = sub.add_parser("log-visual-edit", allow_abbrev=False)
    lp.add_argument("note", nargs="?")
    lp.add_argument("--note", dest="note_opt")
    lp.add_argument("--spec-file", dest="spec_file")
    lp.add_argument("--date")
    lp.add_argument("--apply", action="store_true")
    lp.add_argument("--root")
    lp.set_defaults(func=log_visual_edit_cmd)
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code or 0)
    if getattr(args, "selfcheck", False):
        try:
            return selfcheck()
        except Exception as exc:
            print("selfcheck failed: " + str(exc), file=sys.stderr)
            return 1
    func = getattr(args, "func", None)
    if func is None:
        parser.print_usage(sys.stderr)
        return 2
    if hasattr(args, "note_opt") and args.note_opt and not getattr(args, "note", None):
        args.note = args.note_opt
    try:
        return func(args)
    except InputError as exc:
        print(json.dumps({"error": str(exc), "kind": "input"}, allow_nan=False), file=sys.stderr)
        return 2
    except LearnError as exc:
        print(json.dumps({"error": str(exc), "kind": "failed"}, allow_nan=False), file=sys.stderr)
        return 1
    except (OSError, UnicodeError, ValueError, OverflowError, TypeError) as exc:
        print(json.dumps({"error": str(exc) or exc.__class__.__name__, "kind": "failed"}, allow_nan=False), file=sys.stderr)
        return 1


def selfcheck() -> int:
    import io
    now = dt.datetime(2026, 12, 19, 9, 0, 0, tzinfo=dt.timezone.utc)
    bad_dash = chr(0x2014) + chr(0x2013)
    def iso(days_ago: float = 0.0) -> str:
        return iso_z(now - dt.timedelta(days=days_ago))
    def write(path: Path, text: str) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    def make_root(base: Path) -> dict:
        root = Path(base)
        learn = ("# Learned preferences\n\n## From Dashboard Approvals & Edits\n\n(stub)\n\n"
                 "## From Dashboard Redrafts & Dismissals\n\n(stub)\n\n"
                 "## Promoted Reliable Sources (Add to Breakout Builders List)\n\n"
                 "| Date (Damascus) | Handle | Source Post URL | Approved Idea ID | Watchlist Updated | Added to X List |\n"
                 "|---|---|---|---|---|---|\n"
                 "| 2026-12-15 | @poteto | https://x.com/Ali_Homsi/status/2132798942110753258 | seed | pending | pending |\n\n"
                 "## Weekly Performance Weights (Saturday Morning Reviews)\n\n"
                 "Seeded baseline prose stays here as historical context.\n\n"
                 "- **Current baseline:** Pending first Saturday morning review.\n")
        watch = "# Watchlist\n\n- @Denche2005 - benchmark\n"
        sheet = "# Sheet Design Spec\n\n## 4. Learned Visual Preferences\n- Keep margins tight.\n"
        write(root / LEARN_REL, learn)
        write(root / WATCHLIST_REL, watch)
        write(root / SHEET_REL, sheet)
        (root / "state").mkdir(parents=True, exist_ok=True)
        return {"root": root, "learn": learn, "watch": watch, "sheet": sheet}
    def capture(fn):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = fn()
        return rc, out.getvalue()
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        fx = make_root(base / "syncroot")
        root = fx["root"]
        watch_text = fx["watch"]
        export1 = {
            "generated_at": iso(), "since": (now - dt.timedelta(days=30)).strftime("%Y-%m-%d"),
            "truncated": {}, "own_posts": [], "grok_items": [],
            "ideas": [
                {"id": "I-AbC", "created_at": iso(0.04), "status": "posted",
                 "posted_tweet_id": "2133000000000000001",
                 "text": "First idea with " + chr(0x2014) + " dash and **bold** #tag and I'd ship",
                 "edited_text": "Edited copy",
                 "why": "Source: https://x.com/CreatorX/status/2133999999999999999",
                 "grok_item": "D1"},
                {"id": "22", "created_at": "2026-12-19T07:00:00Z", "status": "pushed",
                 "text": "Second idea", "edited_text": "v1", "why": "No clear provenance",
                 "grok_item": "ext-77"},
            ],
            "idea_redrafts": [
                {"id": "R-1", "created_at": "2026-12-19T08:30:00Z", "idea_id": "I-AbC",
                 "note": "Change font and card layout", "old_text": "Old copy", "old_edited_text": "New copy"},
            ],
        }
        export1_path = base / "export1.json"
        write(export1_path, json.dumps(export1))
        sync_args = argparse.Namespace(root=str(root), export_file=str(export1_path), apply=False, cursor=None, now=now)
        before = {k: (root / rel).read_text(encoding="utf-8") for k, rel in (("learn", LEARN_REL), ("watch", WATCHLIST_REL), ("sheet", SHEET_REL))}
        rc, out1 = capture(lambda: sync_cmd(sync_args))
        assert rc == 0
        summary = json.loads(out1)
        assert summary["dry_run"] is True and summary["status"] == "preview"
        assert (root / CURSOR_REL).exists() is False
        for key, rel in (("learn", LEARN_REL), ("watch", WATCHLIST_REL), ("sheet", SHEET_REL)):
            assert (root / rel).read_text(encoding="utf-8") == before[key]
        assert any(e["key"].startswith("evt:") for e in summary["events"])
        assert summary["promotions"] and summary["promotions"][0]["handle"] == "CreatorX"
        assert summary["promotions"][0]["idea_id"] == "I-AbC"
        assert summary["visuals"] and "font" in summary["visuals"][0]["bullet"]
        sync_argszia = argparse.Namespace(root=str(root), export_file=str(export1_path), apply=True, cursor=str(root / CURSOR_REL), now=now)
        rc, out2 = capture(lambda: sync_cmd(sync_argszia))
        assert rc == 0
        learn_text = (root / LEARN_REL).read_text(encoding="utf-8")
        assert H_APPROVALS in learn_text and H_REDRAFTS in learn_text and H_PROMO_TABLE in learn_text
        assert bad_dash not in learn_text and "I'd" not in learn_text and "**bold**" not in learn_text
        assert len(_parse_promo_table(learn_text)) == 1
        assert "| yes | pending |" in learn_text
        assert "approved idea I-AbC" in (root / WATCHLIST_REL).read_text(encoding="utf-8")
        assert "Change font and card layout" in (root / SHEET_REL).read_text(encoding="utf-8")
        cursor1 = json.loads((root / CURSOR_REL).read_text(encoding="utf-8"))
        assert "I-AbC" in cursor1["ideas"] and "i-abc" not in cursor1["ideas"]
        assert "R-1" in cursor1["redrafts"] and "D1" not in cursor1["ideas"]
        assert cursor1["ideas"]["22"] == row_hash(export1["ideas"][1])
        export2 = json.loads(json.dumps(export1))
        export2["ideas"] = [export2["ideas"][0]]
        export2["ideas"][0]["edited_text"] = "Edited copy v2"
        export2["ideas"].append({"id": "C-1", "created_at": "2026-12-19T08:05:00Z", "status": "dismissed",
                                 "dismiss_reason": "Reject source", "dismiss_note": "off-topic",
                                 "text": "Third idea", "why": "No clear provenance"})
        export2_path = base / "export2.json"
        write(export2_path, json.dumps(export2))
        sync_preview2 = argparse.Namespace(root=str(root), export_file=str(export2_path), apply=False, cursor=None, now=now)
        rc, out_preview2 = capture(lambda: sync_cmd(sync_preview2))
        pre2 = json.loads(out_preview2)
        assert rc == 0 and any(e["key"] and "Edited copy v2" not in e["bullet"] for e in pre2["events"])
        assert any("Edited copy v2" in e["bullet"] for e in pre2["events"]) or any("edited_text" in e["bullet"] for e in pre2["events"])
        assert not any("Deleted" in e["bullet"] or "deleted" in e["bullet"] for e in pre2["events"])
        sync_apply2 = argparse.Namespace(root=str(root), export_file=str(export2_path), apply=True, cursor=None, now=now)
        rc, _ = capture(lambda: sync_cmd(sync_apply2))
        assert rc == 0
        cursor2 = json.loads((root / CURSOR_REL).read_text(encoding="utf-8"))
        assert "22" in cursor2["ideas"] and cursor2["ideas"]["22"] == cursor1["ideas"]["22"]
        assert cursor2["ideas"]["I-AbC"] != cursor1["ideas"]["I-AbC"]
        rc, out_repeat = capture(lambda: sync_cmd(sync_apply2))
        rep = json.loads(out_repeat)
        assert rc == 0 and rep["events"] == [] and rep["visuals"] == [] and rep["promotions"] == []
        bad_file = base / "bad.json"
        write(bad_file, "{not json")
        try:
            read_export(bad_file)
            raise AssertionError("malformed export accepted")
        except LearnError:
            pass
        trunc_file = base / "trunc.json"
        write(trunc_file, json.dumps({"generated_at": iso(), "since": "2026-11-19", "truncated": {"own_posts": True},
                                      "ideas": [], "idea_redrafts": [], "own_posts": []}))
        trunc_data = read_export(trunc_file)
        assert any("truncated own_posts" in w for w in trunc_data["warnings"])
        bad_cursor = base / "bad-cursor.json"
        write(bad_cursor, json.dumps({"version": 99, "ideas": {}, "redrafts": {}}))
        try:
            load_cursor(bad_cursor)
            raise AssertionError("corrupt cursor accepted")
        except InputError:
            pass
        fx2 = make_root(base / "replayroot")
        plan, new_cursor = diff_feedback(export1, {"version": 1, "generated_at": "", "ideas": {}, "redrafts": {}}, watch_text, now=now)
        plan.pop("_hashes", None)
        apply_feedback(plan, new_cursor, cursor_path=fx2["root"] / CURSOR_REL, rules_dir=fx2["root"] / "rules")
        learn_partial = (fx2["root"] / LEARN_REL).read_text(encoding="utf-8")
        write(fx2["root"] / WATCHLIST_REL, fx2["watch"])
        write(fx2["root"] / SHEET_REL, fx2["sheet"])
        (fx2["root"] / CURSOR_REL).unlink()
        apply_feedback(plan, new_cursor, cursor_path=fx2["root"] / CURSOR_REL, rules_dir=fx2["root"] / "rules")
        learn_after = (fx2["root"] / LEARN_REL).read_text(encoding="utf-8")
        assert learn_after == learn_partial
        assert len(_parse_promo_table(learn_after)) == 1
        w_after = (fx2["root"] / WATCHLIST_REL).read_text(encoding="utf-8")
        assert "approved idea I-AbC" in w_after and w_after.count(H_PROMO_BULLETS) == 1
        assert H_APPROVALS in learn_after and H_REDRAFTS in learn_after
        for heading in (H_APPROVALS, H_REDRAFTS, H_PROMO_TABLE, "## Weekly Performance Weights"):
            assert heading in learn_after
        assert json.loads((fx2["root"] / CURSOR_REL).read_text(encoding="utf-8")) == new_cursor
        stale_plan, stale_cursor = diff_feedback(export1, {"version": 1, "generated_at": "", "ideas": {}, "redrafts": {}}, watch_text, now=now)
        stale_plan["_hashes"] = {"learn": hashlib.sha256(learn_after.encode("utf-8")).hexdigest()}
        write(fx2["root"] / LEARN_REL, learn_after + "\nchanged\n")
        try:
            apply_feedback(stale_plan, stale_cursor, cursor_path=fx2["root"] / CURSOR_REL, rules_dir=fx2["root"] / "rules")
            raise AssertionError("stale snapshot accepted")
        except LearnError:
            pass
        assert oct((fx2["root"] / CURSOR_REL).stat().st_mode & 0o777) == "0o600"
        assert oct((root / CURSOR_REL).stat().st_mode & 0o777) == "0o600"

        def exp(own, ideas=None, drafts=None, trunc=None, warnings=None):
            return {
                "generated_at": iso(), "since": (now - dt.timedelta(days=30)).strftime("%Y-%m-%d"),
                "truncated": trunc or {}, "own_posts": own, "ideas": ideas or [],
                "idea_redrafts": [], "grok_items": [], "warnings": warnings or [],
            }

        def post(tid, days, views, bm=None, replies=None, text="Short original", reply=False, taken=None):
            return {"tweet_id": str(tid), "created_at": iso(days), "taken_at": taken or iso(max(0.0, days - 0.1)),
                    "views": views, "bookmarks": bm, "replies": replies, "is_reply": reply, "text": text}

        null_m = _build_metrics(exp([]), [], now=now, days=30, repackage_min_days=60)
        assert null_m["median_views"] is None and null_m["breakout_rate"] is None and null_m["wave_lift"] is None
        assert "Gather" in null_m["habit"]

        zero_m = _build_metrics(exp([post(101, 1, 0, 0, 0), post(102, 2, 0, 0, 0)]), [], now=now, days=30, repackage_min_days=60)
        assert zero_m["median_views"] == 0 and zero_m["breakout_rate"] is None and zero_m["wave_lift"] is None
        assert all(p["breakout"] is None for p in zero_m["posts"])

        replies_m = _build_metrics(exp([post(103, 1, 1000, 20, 10)]), [], now=now, days=30, repackage_min_days=60)
        assert replies_m["median_replies_per_1k"] == 10.0 and replies_m["median_bookmarks_per_1k"] == 20.0

        dup_old = post(104, 1, 100, 5, 1, taken=iso(0.9))
        dup_new = post(104, 1, 500, 50, 5, taken=iso(0.2))
        dup_m = _build_metrics(exp([dup_old, dup_new]), [], now=now, days=30, repackage_min_days=60)
        assert dup_m["n"] == 1 and dup_m["posts"][0]["views"] == 500

        eq_m = _build_metrics(exp([post(105, 1, 100), post(106, 2, 100), post(107, 3, 100), post(108, 4, 300)]),
                              [], now=now, days=30, repackage_min_days=60)
        assert eq_m["breakout_rate"] == 0.25 and [p["breakout"] for p in eq_m["posts"] if p["views"] == 300] == [True]

        amb_ideas = [{"id": "I1", "posted_tweet_id": "2133000000000000101", "text": "Same text", "why": "Same why", "format": "tweet", "status": "posted"}]
        amb_drafts = [
            {"id": "D1", "pushed": True, "text": "Same text", "why": "Same why", "format": "tweet"},
            {"id": "D2", "pushed": True, "text": "Same text", "why": "Same why", "format": "tweet"},
        ]
        amb_export = exp([post(2133000000000000101, 1, 100, 5, 1)], ideas=amb_ideas)
        amb_m = _build_metrics(amb_export, amb_drafts, now=now, days=30, repackage_min_days=60)
        assert any("ambiguous" in w for w in amb_m["coverage"]["warnings"])
        assert _ext_tid({"external_id": "2133000000000000102"}) is None

        ed_ideas = [{"id": "I2", "posted_tweet_id": "2133000000000000103", "text": "orig", "edited_text": "edited copy",
                     "why": "", "format": "tweet", "status": "posted"}]
        ed_drafts = [{"id": "D3", "pushed": True, "replaces_idea_id": "I2", "text": "edited copy", "why": "", "format": "tweet",
                      "wave_caught": True}]
        ed_export = exp([post(2133000000000000103, 1, 1000, 10, 2)], ideas=ed_ideas)
        ed_m = _build_metrics(ed_export, ed_drafts, now=now, days=30, repackage_min_days=60)
        assert ed_m["wave_n"] == 0 and ed_m["posts"][0]["wave_caught"] is None

        nowave_ideas = [{"id": "I3", "posted_tweet_id": "2133000000000000104", "text": "none", "why": "", "format": "tweet", "status": "posted"}]
        nowave_drafts = [{"id": "D4", "pushed": True, "posted_tweet_id": "2133000000000000104", "wave_caught": True}]
        nowave_export = exp([post(2133000000000000104, 1, None, None, None)], ideas=nowave_ideas)
        nowave_m = _build_metrics(nowave_export, nowave_drafts, now=now, days=30, repackage_min_days=60)
        assert nowave_m["wave_lift"] is None and nowave_m["median_views"] is None

        repack_rows = [post(109, 60, 1000, 100, 10)] + [post(110, 1, 10, 0, 0), post(111, 2, 20, 1, 0)]
        repack_m = _build_metrics(exp(repack_rows), [], now=now, days=30, repackage_min_days=60)
        assert "109" in repack_m["repackage_ids"]
        retired_rows = [post(2120144946393129037, 60, 5000, 500, 50), post(110, 1, 10, 0, 0), post(111, 2, 20, 1, 0)]
        retired_m = _build_metrics(exp(retired_rows), [], now=now, days=30, repackage_min_days=60)
        assert "2120144946393129037" not in retired_m["repackage_ids"]
        rej_rows = retired_rows + [post(109, 60, 1000, 100, 10)]
        rej_export = exp(rej_rows, ideas=[{"id": "I9", "status": "rejected", "rejected_source_id": "109"}])
        assert "109" not in _build_metrics(rej_export, [], now=now, days=30, repackage_min_days=60)["repackage_ids"]

        sparse_m = _build_metrics(exp([post(112, 1, 100, 5, 1)]), [], now=now, days=30, repackage_min_days=60)
        assert abs(sum(sparse_m["weights"].values()) - 1.0) < 1e-9
        assert any("weights retained" in w for w in sparse_m["coverage"]["warnings"])

        full_rows, full_drafts = [], []
        lanes = ("pain", "wave", "gem", "format")
        lane_base = {"pain": 30, "wave": 20, "gem": 10, "format": 5}
        tid_seq = 200
        for lane in lanes:
            for j in range(3):
                tid_seq += 1
                full_rows.append(post(tid_seq, 1 + j, 1000, lane_base[lane], 2))
                full_drafts.append({"id": "F" + str(tid_seq), "pushed": True, "posted_tweet_id": str(tid_seq), "lane": lane})
        full_rows.append(post(299, 95, 50, 1, 0))
        full_export = exp(full_rows)
        full_export["since"] = (now - dt.timedelta(days=180)).strftime("%Y-%m-%d")
        full_m = _build_metrics(full_export, full_drafts, now=now, days=30, repackage_min_days=60)
        assert "299" not in [p["tweet_id"] for p in full_m["posts"] if p["age_days"] < 30]
        assert full_m["weights"] != SEEDS
        assert full_m["weights"]["pain"] > SEEDS["pain"] and full_m["weights"]["wave"] > SEEDS["wave"]
        assert full_m["weights"]["gem"] < SEEDS["gem"] and full_m["weights"]["format"] < SEEDS["format"]
        assert not any("weights retained" in w for w in full_m["coverage"]["warnings"])
        assert all(0 < v < 1 for v in full_m["weights"].values())
        assert abs(sum(full_m["weights"].values()) - 1.0) < 1e-9

        weekly_root = make_root(base / "weeklyroot")["root"]
        weekly_metrics_obj = dict(ed_m)
        weekly_metrics_obj["applied"] = True
        learn0 = (weekly_root / LEARN_REL).read_text(encoding="utf-8")
        once = update_weekly(learn0, weekly_metrics_obj)
        twice = update_weekly(once, weekly_metrics_obj)
        assert once.count(W_START) == 1 and once.count(W_END) == 1 and twice == once
        assert "Damascus" in once
        try:
            update_weekly(once + "\n" + W_END + "\n", weekly_metrics_obj)
            raise AssertionError("duplicate markers accepted")
        except LearnError:
            pass

        secret_text = clean_excerpt("https://discord.com/api/webhooks/123/abcDEF?token=zzz https://x.com/a/status/1?token=abc")
        assert "abcDEF" not in secret_text and "token=abc" not in secret_text and "zzz" not in secret_text
        assert "[REDACTED]" in secret_text

        def fail_runner(cmd):
            raise AssertionError("subprocess spawned for export-file")

        wroot = make_root(base / "weeklyfile")["root"]
        w_export_path = base / "weekly-export.json"
        write(w_export_path, json.dumps(exp([post(301, 1, 1000, 10, 2)])))
        w_out_path = wroot / "state" / "metrics.json"
        w_args = argparse.Namespace(root=str(wroot), export_file=str(w_export_path), days=30, repackage_min_days=60,
                                    out=str(w_out_path), apply=False, now=now, runner=fail_runner)
        rc, w_out = capture(lambda: weekly_cmd(w_args))
        assert rc == 0 and json.loads(w_out)["metrics"]["n"] == 1
        assert oct(w_out_path.stat().st_mode & 0o777) == "0o600"
        bad_out_args = argparse.Namespace(root=str(wroot), export_file=str(w_export_path), days=30, repackage_min_days=60,
                                          out=str(base / "escape-metrics.json"), apply=False, now=now, runner=fail_runner)
        try:
            weekly_cmd(bad_out_args)
            raise AssertionError("out outside state accepted")
        except InputError:
            pass
        try:
            resolve_paths(str(wroot), str(base / "escape-cursor.json"))
            raise AssertionError("cursor outside state accepted")
        except InputError:
            pass
        s_args = argparse.Namespace(root=str(wroot), export_file=str(base / "export-min.json"), apply=False,
                                    cursor=None, now=now, runner=fail_runner)
        write(base / "export-min.json", json.dumps(exp([post(302, 1, 1000, 10, 2)])))
        rc, _ = capture(lambda: sync_cmd(s_args))
        assert rc == 0
        assert extract_provenance({"why": "Source: https://x.com/CreatorX/status/2133999999999999999junk"}) == (None, None)
        assert extract_provenance({"why": "Source: https://x.com/CreatorX/status/2133999999999999999/extra"}) == (None, None)
        assert extract_provenance({"why": "Source: (https://x.com/CreatorX/status/2133999999999999999)."}) == ("CreatorX", "2133999999999999999")
        padded_why = "Source: https://x.com/CreatorX/status/" + "1" * 210 + "junk"
        assert len(padded_why) > 240 and padded_why.index("junk") > 240
        assert extract_provenance({"why": padded_why}) == (None, None)
        assert extract_provenance({"why": "Source: junkhttps://x.com/CreatorX/status/2133999999999999999"}) == (None, None)
        assert extract_provenance({"why": "Sourcehttps://x.com/CreatorX/status/2133999999999999999"}) == (None, None)
        repack_rows_bad = [post(109, 60, 1000, 100, 10), post(110, 1, 10, 0, 0), post(111, 2, 20, 1, 0)]
        bad_url_export = exp(repack_rows_bad, ideas=[{"id": "I10", "status": "posted",
            "why": "Source: repackage of https://x.com/Ali_Homsi/status/109junk"}])
        bad_url_m = _build_metrics(bad_url_export, [], now=now, days=30, repackage_min_days=60)
        assert "109" in bad_url_m["repackage_ids"]
        tol_url_export = exp(repack_rows_bad, ideas=[{"id": "I10", "status": "posted",
            "why": "Source: repackage of (https://x.com/Ali_Homsi/status/109)."}])
        tol_url_m = _build_metrics(tol_url_export, [], now=now, days=30, repackage_min_days=60)
        assert "109" not in tol_url_m["repackage_ids"]
        assert _valid_date("2026-11-16T10:12:54Z") == "2026-11-16"
        assert _valid_date("2026-11-16T10:12:54Zjunk") is None
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
