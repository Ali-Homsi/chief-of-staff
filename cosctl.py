#!/usr/bin/env python3
"""Tools for the Chief of Staff running as a T3 Code thread. Shares state/ with cos.py.
  cosctl.py remember "<fact>"          append to state/memory.md
  cosctl.py task "<text>" | done T3    task list
  cosctl.py draft "<format>" "<text>"  save a draft (id D#), NOT pushed
  cosctl.py delivery-status D3        reconcile without submitting
  cosctl.py v6-card <idea-id>          read the confirmed Post Lab route
  cosctl.py v6-links                   rebuild private Post Lab source link manifests
  cosctl.py push D3 --approved-by-ali   ONLY when Ali types /push D3: sends that draft to the dashboard Ideas queue
  cosctl.py add-draft <file.json>      (parallel Redraft threads) save one full draft item under a lock; prints its unique D# id
  cosctl.py update-draft D3 <file.json>  change fields of an unpushed draft under the same lock
  cosctl.py gate D3                    run lint-ideas, lint-drafts, conditional lint-images and any legacy supplement, then B and C
  cosctl.py redraft-result <tag> replaced|held|killed|failed "<one line>"   a Redraft thread's final status for the dashboard
  cosctl.py x search|profile|posts|tweet <arg> [--source monid|burners|auto]   X read: Monid primary, burners fallback
  cosctl.py x status                   burner health plus the Monid half, no X read
  cosctl.py grok-fetch '<json>'|--user H --limit 3|--post-ids a,b|--query Q|--conversation-id ID|--replies-to ID [--dry-run] [--wait]   ask the Grok side to read X for you (async)
  cosctl.py grok-ask <teammate> "<message>" [--waiting] [--wait]   message a Grok bot teammate (async)
  cosctl.py grok-inbox [--wait <id> --timeout 300] [--show <id>]   results land in inbox/grok/<id>.json (rules/strategy/grok-bridge.md)
  cosctl.py grok-cold-bundle [--target 30] [--max-age-h 12] [--max-api-reads 50] [--max-thread-candidates 75] [--replies-per-thread 6] [--lanes FILE] [--extra-exclude FILE] [--followup FILE] [--dry-run] [--wait] [--timeout 300]   one cold_hunt_bundle request (async; Option B)
  cosctl.py grok-idea-bundle [--days 7] [--max-results 50] [--dry-run] [--wait] [--timeout 300]   one staged raw ideation fetch bundle (async)
  cosctl.py grok-request <id>          print the staged request state/grok-requests/<id>.json, read-only
  cosctl.py show                       memory, open tasks, drafts
  cosctl.py show --brief               memory, open tasks, and draft IDs with saved/pushed status
  cosctl.py show --draft D3            print one full draft as JSON
  cosctl.py --selfcheck                offline startup, rate-limiter, staging and bundle checks (no X read)
No X write exists here. Nothing posts, replies, likes or DMs."""
import contextlib, json, math, os, re, shutil, stat, subprocess, sys, tempfile, threading, time
from datetime import datetime, timezone
from pathlib import Path
_saved_argv = sys.argv[:]
sys.argv = sys.argv[:1]
from state import post_gate_runner as post_gate
from state import postlab_v6, postlab_v6_links
from rules.writer import gate_hash as gh
MANUAL_REVIEW_MODE = True
import cos  # same dir; reuses run_action / push_draft (cos.py has no side effects on import)
sys.argv = _saved_argv
DIR = cos.DIR
PROJECT_ROOT = Path(__file__).resolve().parent
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
RL = DIR / "state/xreads.json"
# Monid lane (the primary X read path). Its limiter file is owned here; monidread.py only reads it for `status`.
MONID_RL = DIR / "state/monid-reads.json"
# One outer timeout for a whole monidread.py process. The whole stack has to fit under
# cold_hunt_helper.HELPER_READ_TIMEOUT_S (720s), or the helper kills the read with a burner slot already recorded.
# Worst case, hop by hop:
#   Monid balance probe 60 (monidread's own `monid balance --json` timeout)
#   + this outer monidread.py timeout 150
#   + burner precheck 60 (the one `xread.py status` call before a fallback read)
#   + the pacing sleep inside acquire_xread_slot 120 (COS_XREAD_MIN_GAP_S, clamp 0..120)
#   + the xread.py read 300
#   = 690 < 720.
# The pacing sleep is easy to forget: it happens AFTER the precheck and BEFORE xread.py, inside the same helper
# read. The M2 note reuses the precheck's status payload instead of paying a second 60s probe, so there is no
# hidden sixth hop. xread.py's own 300s is unchanged. Re-check this sum whenever a hop is added.
MONID_READ_TIMEOUT_S = 150

# --- X read source layer: Monid primary, burners fallback (brief docs/briefs/2026-12-08-monid-primary-x-read.md) ----
SOURCES = ("monid", "burners", "auto")
# `money` is monidread's wallet-side class (nothing was billable). It is named here so it is never reported as our
# bug; it is deliberately NOT in FALLBACK_CLASSES, because money is not transport. Under `auto` it is answered by one
# burner read (an empty wallet cannot be charged), and `run_x` routes it to M12 for an explicit monid source instead
# of the generic terminal refusal (M6), which would name the wrong reason.
MONID_ERROR_CLASSES = ("not_installed", "auth", "transport", "run_failed", "timeout", "empty_payload",
                       "bad_output", "bad_rows", "route_error", "money")
# Fallback eligible: nothing was charged and one burner read is worth trying. Everything else is terminal, because a
# fallback would either double-spend money (timeout) or hide our own bug (empty_payload, bad_output, bad_rows, route).
FALLBACK_CLASSES = ("not_installed", "auth", "transport", "run_failed")

# Every refusal and note string, character for character (brief section 6). cold_hunt_helper.read_error() and
# main()'s exit-2 mapping both key off the `refused:` prefix, and monidread's selfcheck m11 compares this file's text
# against its own reference copy, so a reword here fails the check instead of silently changing what Ali reads.
MSG_M1 = ('refused: unknown X read source "{v}" (use monid, burners or auto). No read was spent.')
MSG_M2 = ('note: monid {kind} failed ({reason}); answered by burners (source=burners-fallback). '
          'Burner budget: {n}/{max} in 10 min, {spent}/{cap} today.')
# Same note when the status probe has no spent_today/cap: printing 0/0 would state a budget as a fact. The other
# fields stay exactly as in M2, and M2 itself stays character for character (monidread's m11 checks it).
MSG_M2B = ('note: monid {kind} failed ({reason}); answered by burners (source=burners-fallback). '
           'Burner budget: {n}/{max} in 10 min, today unknown (the burner status probe did not answer).')
MSG_M3 = ('refused: {max_hour} Monid reads already used in the last 60 minutes (next slot in {retry}s). '
          'No burner read was spent; answer from what you have.')
MSG_M3B = ('refused: {max_day} Monid reads already used in the last 24 hours. '
           'No burner read was spent; answer from what you have.')
MSG_M4 = ('refused: Monid {kind} failed ({reason}). Source is monid, so the burner fallback was not tried; '
          'pass --source burners to spend burner budget instead.')
MSG_M5 = ('refused: monidread.py timed out after {n}s (the run may still be billed; check `monid balance` before '
          'retrying). No burner read was spent.')
MSG_M6 = 'refused: Monid {kind} failed ({reason}). A burner read would not fix this, so none was spent.'
MSG_M7 = ('refused: Monid balance is ${bal:.2f}, below the ${floor:.2f} spend floor (COS_MONID_MIN_BALANCE). '
          'No read was charged. Top up Monid, or set COS_XREAD_SOURCE=burners on purpose.')
# The `auto` half of the floor (brief B5): an empty wallet cannot be charged, so the read is answered by one burner
# read instead of a refusal. M7 above stays the exact text an explicit monid read prints.
MSG_M7B = ('note: Monid balance is ${bal:.2f}, below the ${floor:.2f} floor (COS_MONID_MIN_BALANCE), so this read '
           'used one burner read instead of spending Monid. Top up Monid to use the paid lane again.')
MSG_M8 = ('refused: Monid balance could not be read (monid balance --json failed), so the ${floor:.2f} floor '
          'cannot be checked. Nothing was charged; retry, or set COS_XREAD_SOURCE=burners.')
MSG_M9 = 'refused: Monid {kind} failed ({reason}) and burners then refused ({burner}). Nothing further was spent.'
MSG_M11 = 'refused: the monid CLI is not on PATH. Install it, or set COS_XREAD_SOURCE=burners.'
MSG_M12 = ('refused: Monid has no balance for this read ({reason}). Nothing was charged; top up Monid, or set '
           'COS_XREAD_SOURCE=burners on purpose.')

# --- Paced burner rate limit -------------------------------------------------
# Replaces the old rigid 3-reads-per-10-minutes wall with a paced burst: up to
# 12 reads per rolling 10 minutes, with a 15s minimum gap auto-slept between
# consecutive reads. `x status` is exempt (it is not an X read). The 100/day
# shared burner cap and xread.py's 30-action reserve are unchanged.
WINDOW_S = 600
DEFAULT_MAX_10M = 12
MIN_MAX_10M, MAX_MAX_10M = 1, 20
DEFAULT_MIN_GAP_S = 15
MIN_GAP_LO, MIN_GAP_HI = 0, 120


def _parse_env_int(name: str, default: int, lo: int, hi: int, env: dict | None = None) -> int:
    """Read an int env var safely: blank/missing/non-numeric returns default, then clamp to [lo, hi]."""
    raw = (os.environ if env is None else env).get(name)
    if raw is None:
        return default
    try:
        val = int(raw.strip())
    except (ValueError, TypeError, AttributeError):
        return default
    return max(lo, min(hi, val))


def xread_limits(env: dict | None = None) -> tuple:
    """(max reads per rolling 10 min, min gap seconds). Read per call, never frozen at import."""
    return (
        _parse_env_int("COS_XREAD_MAX_10M", DEFAULT_MAX_10M, MIN_MAX_10M, MAX_MAX_10M, env),
        _parse_env_int("COS_XREAD_MIN_GAP_S", DEFAULT_MIN_GAP_S, MIN_GAP_LO, MIN_GAP_HI, env),
    )


def _load_hist(rl_path: Path, now: float, window_s: int = WINDOW_S) -> list:
    """Recent read timestamps inside the window, ascending. Corrupt or non-list JSON resets to [].

    The float conversion happens inside a try first: a huge int such as 10**400 raises OverflowError
    in math.isfinite and would make every `x ...` call traceback. Future stamps are handled in two
    branches: 60s..window_s is treated as a clock-step artifact and CLAMPED to now, so it still counts
    against the cap (dropping it would silently reset the cap after an NTP correction); anything further
    ahead is corruption and is dropped, so a clock that jumped forward then back cannot leave phantom
    slots with an absurd retry time. A backward step larger than window_s still resets the cap: that is a
    known, accepted trade, not an oversight.
    """
    raw = cos.jload(rl_path, [])
    if not isinstance(raw, list):
        return []
    kept = []
    for t in raw:
        if not isinstance(t, (int, float)) or isinstance(t, bool):
            continue
        try:
            tf = float(t)
        except (OverflowError, ValueError, TypeError):
            continue
        if not math.isfinite(tf):
            continue
        if tf > now + 60.0:
            # Split the two cases. A modest future stamp (inside one window) is a clock-step artifact such as
            # an NTP correction or a VM restore, so clamp it to now rather than dropping it: dropping would
            # empty the window and quietly reset the cap. A wildly future stamp is corruption, so drop it, and
            # a clock that steps back can never leave phantom slots.
            if tf <= now + window_s:
                kept.append(now)
            continue
        if now - tf < window_s:
            kept.append(tf)
    return sorted(kept)


def _save_hist(rl_path: Path, hist: list) -> None:
    """Atomic write (unique per-pid part file + fsync + replace), same idiom as xread.py's save_full."""
    rl_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = rl_path.with_name(f".{rl_path.name}.part-{os.getpid()}")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(hist, f, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, rl_path)


def acquire_xread_slot(
    rl_path: Path = RL,
    *,
    max_10m: int | None = None,
    min_gap_s: int | None = None,
    window_s: int = WINDOW_S,
    now_fn=time.time,
    sleep_fn=time.sleep,
) -> tuple:
    """Take one burner read slot. Returns (True, None) or (False, "refused: ...").

    Checks the rolling cap before sleeping (never sleeps when the window is full), auto-sleeps the
    minimum gap between consecutive reads, then re-checks the cap and records the slot atomically.
    """
    eff_max, eff_gap = xread_limits()
    if max_10m is not None:
        eff_max = int(max_10m)
    if min_gap_s is not None:
        eff_gap = int(min_gap_s)

    # The whole read-modify-write runs under one cross-process lock, so two callers started together
    # cannot both skip the gap or overrun the cap (os.replace is atomic for the file, not for the
    # load/sleep/reload/append cycle). The lock is held through the gap sleep on purpose: concurrent
    # callers queue behind it. It covers only the slot grant and is released before xread.py runs.
    # The lock path is derived from rl_path, so the selfcheck's temp dir gets its own lock and the
    # live state/ lock is never touched.
    with cos.flock(rl_path.with_name(f".{rl_path.name}.lock")):
        now = float(now_fn())
        hist = _load_hist(rl_path, now, window_s)

        if len(hist) >= eff_max:
            oldest = min(hist) if hist else now
            retry_s = max(1, math.ceil(window_s - (now - oldest)))
            return (False, f"refused: {eff_max} X reads already used in the last 10 minutes "
                           f"(next slot in {retry_s}s). Answer from what you have.")

        if hist and eff_gap > 0:
            # ignore far-future timestamps so a clock jump cannot trigger an unbounded sleep
            recent = [t for t in hist if t <= now + 5.0]
            if recent:
                elapsed = now - max(recent)
                wait = eff_gap - elapsed
                if 0 <= elapsed and wait > 1e-6:
                    sleep_fn(wait)

        now = float(now_fn())
        hist = _load_hist(rl_path, now, window_s)
        if len(hist) >= eff_max:
            oldest = min(hist) if hist else now
            retry_s = max(1, math.ceil(window_s - (now - oldest)))
            return (False, f"refused: {eff_max} X reads already used in the last 10 minutes "
                           f"(next slot in {retry_s}s). Answer from what you have.")

        hist.append(now)
        _save_hist(rl_path, hist)
    return (True, None)


def burner_precheck(*, runner=None, timeout: int = 60, seen: dict | None = None) -> str | None:
    """Refuse a read that is already doomed (reserve gone, burners down) BEFORE it costs a local slot.

    cosctl grants the read slot before xread.py runs, so a reserve refusal or a dead burner would otherwise
    burn one of the 12 and leave the caller with nothing. `x status` costs no X read. Fails open: if the
    status probe itself cannot answer, the read proceeds and xread.py's own guard still applies.

    `seen`, when a dict is passed, receives the status payload this probe did answer with (and stays empty when the
    probe could not answer). That lets the M2 note reuse one probe instead of spending a second 60s call, which is
    what keeps the whole timeout stack under the helper's 720s (see MONID_READ_TIMEOUT_S).
    """
    if runner is not None:
        return None
    try:
        out = subprocess.run([sys.executable, str(DIR / "xread.py"), "status"],
                             capture_output=True, text=True, timeout=timeout, cwd=str(DIR))
        data = json.loads((out.stdout or "").strip() or "{}")
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    if not isinstance(data, dict):
        return None
    if seen is not None:
        seen.clear()
        seen.update(data)
    try:
        spent = int(data.get("spent_today") or 0)
        cap = int(data.get("cap") or 0)
    except (TypeError, ValueError):
        return None
    reserve = _parse_env_int("COS_BURNER_RESERVE", 30, 0, 10000)
    spare = (cap - spent - reserve) if cap > 0 else None
    if spare is not None and spare <= 0:
        return (f"refused: {spent} of {cap} burner actions are spent today and {reserve} are held back for the "
                f"dashboard (COS_BURNER_RESERVE). No X read was spent on this attempt.")
    if str(data.get("state") or "ok") != "ok":
        return (f"refused: burners are not ok ({data.get('state')}). Fix or wait; no fallback and no read spent.")
    return None


def parse_env_float(name: str, default: float, lo: float, hi: float, env: dict | None = None) -> float:
    """Read a float env var safely: blank/missing/non-numeric/nan/inf returns default, then clamp to [lo, hi]."""
    raw = (os.environ if env is None else env).get(name)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        val = float(str(raw).strip())
    except (TypeError, ValueError):
        return default
    if not math.isfinite(val):
        return default
    return max(lo, min(hi, val))


def monid_limits(env: dict | None = None) -> tuple:
    """(max reads per rolling hour, max reads per rolling 24h). Read per call, never frozen at import.

    There is no minimum gap: Monid has no browser to serialise, so the burner 15s gap must not leak here.
    """
    return (
        _parse_env_int("COS_MONID_MAX_HOUR", 60, 1, 600, env),
        _parse_env_int("COS_MONID_MAX_DAY", 240, 1, 5000, env),
    )


def _load_monid_hist(rl_path: Path, now: float, window_s: int = 86400) -> list:
    """Recent Monid read timestamps inside the 24h window, ascending. Corrupt JSON resets to [].

    Same recovery rules as `_load_hist`, and for the same reasons: a huge int must not raise OverflowError, a
    modest future stamp (an NTP step) is clamped to now instead of dropped so it still counts, and a wildly future
    stamp is corruption and is dropped so a backward clock cannot leave phantom slots. No gap, so no sleep logic.
    """
    raw = cos.jload(rl_path, [])
    if not isinstance(raw, list):
        return []
    kept = []
    for t in raw:
        if not isinstance(t, (int, float)) or isinstance(t, bool):
            continue
        try:
            tf = float(t)
        except (OverflowError, ValueError, TypeError):
            continue
        if not math.isfinite(tf):
            continue
        if tf > now + 60.0:
            if tf <= now + window_s:
                kept.append(now)
            continue
        if now - tf < window_s:
            kept.append(tf)
    return sorted(kept)


def acquire_monid_slot(
    rl_path: Path = MONID_RL,
    *,
    max_hour: int | None = None,
    max_day: int | None = None,
    now_fn=time.time,
) -> tuple:
    """Take one Monid read slot. Returns (True, None) or (False, "refused: ...").

    The slot is recorded BEFORE the monid subprocess runs, exactly like the burner lane: a killed run may still be
    billed server-side, so a crash has to cost the slot or the cap could be walked past. A refused call records
    nothing and never sleeps. The whole read-modify-write runs under one cross-process lock.
    """
    eff_hour, eff_day = monid_limits()
    if max_hour is not None:
        eff_hour = int(max_hour)
    if max_day is not None:
        eff_day = int(max_day)
    with cos.flock(rl_path.with_name(f".{rl_path.name}.lock")):
        now = float(now_fn())
        hist = _load_monid_hist(rl_path, now)
        hour = [t for t in hist if now - t < 3600]
        if len(hour) >= eff_hour:
            retry_s = max(1, math.ceil(3600 - (now - min(hour))))
            return (False, MSG_M3.format(max_hour=eff_hour, retry=retry_s))
        if len(hist) >= eff_day:
            return (False, MSG_M3B.format(max_day=eff_day))
        hist.append(now)
        _save_hist(rl_path, hist)
    return (True, None)


def resolve_source(flag: str | None, env: dict | None = None) -> tuple:
    """(source, refusal). `--source` beats COS_XREAD_SOURCE beats the `auto` default. M1 on an unknown value.

    Case-insensitive, surrounding blanks stripped, and the check happens before anything costs money or a slot.
    """
    raw = flag if flag is not None else (os.environ if env is None else env).get("COS_XREAD_SOURCE")
    text = str(raw if raw is not None else "").strip().lower()
    if not text:
        return ("auto", None)
    if text in SOURCES:
        return (text, None)
    return ("auto", MSG_M1.format(v=text))


def monid_cli_missing() -> bool:
    """True when the `monid` executable is not on PATH.

    Checked before the paid slot is taken: a run that cannot start bills nothing, so it must not cost one of the
    60/240 reads. The class stays `not_installed`, so `--source monid` still answers M11 and `auto` still spends
    exactly one burner read. Fails open: an odd PATH lookup must never turn a real read into a false refusal.
    """
    try:
        return shutil.which("monid") is None
    except Exception:                                     # noqa: BLE001 - a PATH lookup must never break a read
        return False


def monid_precheck(*, status_runner=None, env: dict | None = None, seen: dict) -> str | None:
    """Refuse a paid read when the wallet is under the floor or the floor cannot be read. Free: `monid balance`.

    Fails closed: a paid read with an unchecked floor can overdraw the wallet, so a balance we cannot read is a
    refusal (M8), never a green light. Runs once per paid read, before the slot is taken.

    `seen` is mandatory and records which refusal this was (`{"class": "floor" | "unreadable", "bal": ..,
    "floor": ..}`) and stays empty on a pass, exactly like `burner_precheck`'s out-param. `run_x` needs that: under
    `auto` an empty wallet (M7) is answered by one burner read, while a floor it could not check (M8) is terminal.
    The returned text is unchanged either way, so every caller that only reads the string is unaffected. Keyword
    only and required on purpose: a new caller that forgets it gets a TypeError instead of silently turning a
    below-floor `auto` read into an M7 refusal.
    """
    import monidread
    floor = monidread.min_balance(env)

    def _refuse(cls: str, bal=None) -> str:
        seen.clear()
        seen.update({"class": cls, "bal": bal, "floor": floor})
        return MSG_M8.format(floor=floor) if cls == "unreadable" else MSG_M7.format(bal=bal, floor=floor)

    try:
        raw = status_runner() if status_runner is not None else monidread.status_payload(env=env)
    except Exception as e:                                # noqa: BLE001 - a probe crash must not spend money
        raw = f"{type(e).__name__}: {e}"
    bal = raw.get("balance_usd") if isinstance(raw, dict) else raw
    if isinstance(bal, bool) or not isinstance(bal, (int, float)):
        return _refuse("unreadable")
    try:
        val = float(bal)
    except (TypeError, ValueError):
        return _refuse("unreadable")
    if not math.isfinite(val):
        return _refuse("unreadable")
    if val < floor:
        return _refuse("floor", val)
    return None


def monid_call(kind: str, arg: str, *, runner=None) -> str:
    """Run one monidread.py read and return its payload text. Never raises, never returns nothing.

    An empty stdout, a dead process or a bad path is turned into the same `{"error", "error_class"}` payload
    monidread prints itself, so the classification below has exactly one input shape to reason about.
    """
    def _fake(msg: str, cls: str) -> str:
        return json.dumps({"error": msg[:300], "error_class": cls}, ensure_ascii=True)

    # The seam exists so an offline selfcheck (and only that) can never spawn a real paid read.
    if runner is not None:
        return str(runner(kind, arg))

    try:
        out = subprocess.run([sys.executable, str(DIR / "monidread.py"), str(kind), str(arg)],
                             capture_output=True, text=True, timeout=MONID_READ_TIMEOUT_S, cwd=str(DIR))
    except subprocess.TimeoutExpired:
        # rc 124 semantics: the run may still finish server-side and be billed. Never a fallback (M5).
        return _fake(f"monidread.py timed out after {MONID_READ_TIMEOUT_S}s", "timeout")
    except OSError as e:
        return _fake(f"monidread.py could not start: {type(e).__name__}: {e}", "transport")
    text = (out.stdout or "").strip()[:12000]
    if text:
        return text
    rc = getattr(out, "returncode", 1)
    err = " ".join(str(getattr(out, "stderr", "") or "").split())[:200]
    return _fake(f"monidread.py exited {rc} with no output" + (f": {err}" if err else ""),
                 "timeout" if rc == 124 else "transport")


def _looks_like_truncated_wrapper(raw: str) -> bool:
    """True when a non-JSON text begins a Monid read wrapper that was cut mid-object.

    monidread.py cuts its stdout wrapper at 12000 chars and `monid_call` cuts again, so a 20-row search can arrive
    mid-JSON with its FULL rows already written to state/last-xread.json. That is a paid success, not our bug. The
    check is deliberately narrow: it must never swallow a truncated error payload, which is still a refusal.
    """
    if not raw.startswith('{"'):
        return False
    if raw.startswith('{"error"') or raw.startswith('{"error_') or '"error_class"' in raw:
        return False
    return all(key in raw for key in ('"source"', '"result":'))


def _truncated_wrapper_is_list(raw: str) -> bool:
    """True only when the truncated wrapper's own `result` value is a list (the search/posts handoff shape).

    Reading the shape from the text that IS present is what separates a paid multi-row read (its full rows are in
    state/last-xread.json, so a cut wrapper is a success) from a cut `tweet`/`profile` object read (the single row
    exists nowhere else, so a cut wrapper is a lost read and must be refused rather than returned as broken JSON).
    The FIRST `"result"` key is the wrapper's own, so a row's text that happens to contain the same bytes later can
    never flip the answer.
    """
    idx = raw.find('"result"')
    if idx < 0:
        return False
    tail = raw[idx + len('"result"'):].lstrip()
    if not tail.startswith(":"):
        return False
    return tail[1:].lstrip().startswith("[")


def _billed_true(value) -> bool:
    """True unless `value` is clearly false: the fail-closed reading of a payload's `billed` key.

    Anything that is not obviously not-billed counts as billed, because a wrong False spends a second paid read. So
    `True`, `1`, `"true"` (any case, surrounding blanks), `2.5` and any dict or list all count, while only `False`,
    `None`, `0`, `"false"` and `""` clear it. Callers pass a MISSING key as `None`, so an older payload that never
    had the key stays unbilled and falls back exactly as before.
    """
    if isinstance(value, (dict, list, tuple, set)):
        # A shape we do not understand is a receipt we cannot rule out: fail closed, whatever it holds.
        return True
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() not in ("", "false")
    if isinstance(value, (int, float)):
        return value != 0
    return True


def _monid_payload(text: str) -> tuple:
    """(payload, class, reason) from a monidread.py payload. class is None only for a real success payload."""
    raw = (text or "").strip()
    if not raw:
        return (None, "transport", "monidread.py printed nothing")
    try:
        obj = json.loads(raw)
    except ValueError:
        if _looks_like_truncated_wrapper(raw):
            if _truncated_wrapper_is_list(raw):
                # Success with no class, so `run_x` returns the text untouched and cold_hunt_helper reads the FULL
                # rows from the handoff file. The placeholder object exists only to satisfy the `payload is not None
                # and not cls` success test; no row is invented here.
                return ({"truncated": True}, None, None)
            # A cut `tweet`/`profile` object: the single row was never written anywhere else, so returning the cut
            # text as success would hand the caller broken JSON with exit 0 and no error at all. It is a refusal.
            return (None, "bad_output",
                    "monidread.py output was cut off mid-payload: the single row was not recoverable")
        return (None, "bad_output", "monidread.py printed non-JSON output")
    if not isinstance(obj, dict):
        return (None, "bad_output", "monidread.py printed a payload that is not an object")
    msg = " ".join(str(obj.get("error") or "").split())[:300]
    cls = str(obj.get("error_class") or "").strip().lower()
    cls = cls if cls in MONID_ERROR_CLASSES else None
    if msg:
        return (None, cls or "bad_output", msg)
    if cls:
        return (None, cls, "monid read failed")
    return (obj, None, None)


def _burner_status_probe(runner=None, timeout: int = 60) -> dict | None:
    """The burner status dict for `x status`, or None when it cannot be read. The M2 note reuses the precheck's
    own probe instead of calling this, so a fallback never pays a second 60s hop."""
    if runner is not None:
        return None
    try:
        out = subprocess.run([sys.executable, str(DIR / "xread.py"), "status"],
                             capture_output=True, text=True, timeout=timeout, cwd=str(DIR))
        data = json.loads((out.stdout or "").strip() or "{}")
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return data if isinstance(data, dict) else None


def _burner_read(kind: str, arg: str, *, runner=None) -> str:
    """Today's xread.py call, unchanged, so `--source burners` behaves byte for byte as it always has."""
    if runner is not None:
        return str(runner(kind, arg))
    try:
        out = subprocess.run([sys.executable, str(DIR / "xread.py"), kind, arg],
                             capture_output=True, text=True, timeout=300, cwd=str(DIR))
    except subprocess.TimeoutExpired:
        # The slot is already recorded, so say that plainly instead of dumping a traceback: the caller
        # must not retry blindly on top of a spent read.
        return ("refused: xread.py timed out after 300s (the read slot is already spent; "
                "check `x status` before trying again).")
    text = out.stdout.strip()[:12000]
    if out.returncode != 0:
        return f"refused: xread.py exited {out.returncode}: {(text or out.stderr.strip())[:300]}"
    if text.startswith("{"):
        # xread.py reports its own failures as {"error": ...} with exit 0, so the payload is the only signal.
        try:
            payload = json.loads(text)
        except ValueError:
            payload = None
        if isinstance(payload, dict) and payload.get("error"):
            return f"refused: {str(payload['error'])[:300]}"
    return text or "(no output)"


def _tag_source(text: str, value: str) -> str:
    """Best-effort `"source": <value>` on a burner payload. Text that is not a JSON object is returned as is.

    A payload that already carries `source`, or one that is really an error object, is left alone: overwriting
    either would misreport which lane answered.
    """
    raw = (text or "").strip()
    if not raw.startswith("{"):
        return text
    try:
        obj = json.loads(raw)
    except ValueError:
        return text
    if not isinstance(obj, dict) or obj.get("error"):
        return text
    obj["source"] = value
    try:
        return json.dumps(obj, ensure_ascii=True)[:12000]
    except (TypeError, ValueError):
        return text


def status_merged(*, runner=None, monid_runner=None, monid_fn=None, balance_fn=None, env=None,
                 source=None) -> str:
    """`x status`: the burner status unchanged at the top level, plus `source_mode` and the Monid half.

    Free: no X read, no spend, and it never fails. If the burner probe dies, the Monid half still prints; if the
    Monid half dies, the burner half still prints. A missing half reports `state: unknown`, never an exception.
    `source` is the `--source` flag, which wins over the env var exactly as it does on a real read (`None` means the
    flag was absent).
    """
    base = _burner_status_probe(runner)
    out = dict(base) if isinstance(base, dict) else {}
    mode, refusal = resolve_source(source, env)
    out["source_mode"] = "auto" if refusal else mode
    keys = ("state", "balance_usd", "min_balance_usd", "reads_hour", "max_hour", "reads_day", "max_day",
            "reads_today", "spend_today_usd", "free_tier", "default_routes", "error")
    mon = {k: None for k in keys}
    mon["state"], mon["reads_today"], mon["spend_today_usd"], mon["free_tier"] = "unknown", 0, 0.0, False
    try:
        if monid_fn is not None:
            got = monid_fn()
        else:
            import monidread
            got = monidread.status_payload(env=env, balance_fn=balance_fn or (lambda: monidread.balance_usd(env)))
        if isinstance(got, dict):
            mon.update({k: v for k, v in got.items() if k in keys})
        else:
            mon["error"] = "monid status returned no object"
    except Exception as e:                                # noqa: BLE001 - status must never fail a caller
        mon["state"] = "unknown"
        mon["error"] = " ".join(f"{type(e).__name__}: {e}".split())[:200]
    out["monid"] = mon
    try:
        return json.dumps(out, default=str, ensure_ascii=True)
    except (TypeError, ValueError):
        return json.dumps({"state": "unknown", "source_mode": out["source_mode"],
                           "monid": {"state": "unknown", "error": "status not serialisable"}},
                          ensure_ascii=True)


def _monid_arg_refusal(kind: str, arg: str) -> str | None:
    """The reason monidread.py would reject this argument for free, or None when it looks readable.

    Only `tweet` has a shape monidread.py validates before it ever calls the API (a numeric id or a status URL).
    Rejecting the same arguments here keeps a paid slot (60/240) for an argument that could never have been billed,
    and the reason text is the one monidread prints itself, so the refusal text is unchanged. Anything this cannot
    read with certainty returns None and is left to the real run.
    """
    if kind != "tweet":
        return None
    raw = str(arg or "").strip()
    if raw.isdigit() or "/status/" in raw:
        return None
    return "tweet read needs the numeric id or a status URL"


def run_x(rest: list, *, rl_path: Path = RL, runner=None, monid_runner=None,
          source: str | None = None, now_fn=time.time, sleep_fn=time.sleep) -> str:
    """Dispatch `x <kind> <arg> [--source monid|burners|auto]`. Monid primary, burners fallback, status exempt.

    `runner` is the burner executor seam (runner(kind, arg) -> payload text) and keeps its exact old meaning;
    `monid_runner` is the Monid seam. `source=None` means "the flag, else COS_XREAD_SOURCE, else auto".
    """
    kind = rest[0] if rest else ""
    if kind not in ("search", "profile", "posts", "tweet", "status"):
        return "usage: x search|profile|posts|tweet <arg> | x status"
    # The per-call override is stripped out of the argument list before it is joined, wherever it sits after the
    # kind (spec 2.1): `x search q --source burners` searches for `q` exactly, and so does
    # `x search --source burners q`.
    args = [str(x) for x in rest[1:]]
    flag = None
    # Only a value that names a real source is ever stripped. A legitimate query is never eaten by the flag parser:
    # `x search "getting --source right"` sends the whole string, and `--source sft` stays in the query text instead
    # of being silently split off. M1 still refuses an unknown value that arrived from the env var or the `source=`
    # parameter, where no query text can hide behind it. Left to right, so the first real flag wins and the rest of
    # the tokens keep their original order.
    # A bare `--source` with no value after it, or one whose value is not in SOURCES, is a dangling flag: the token
    # itself is dropped rather than searched for (`x search --source` must never pay for the word `--source`), and
    # any token after it stays as query text. `--` ends the flags: everything after it is query text and the bare
    # After the option terminator, a literal `--source monid` is search text and the lane still comes from
    # the env or the `source=` parameter.
    kept = []
    i = 0
    while i < len(args):
        cur = args[i]
        if cur == "--":
            kept.extend(args[i + 1:])
            break
        if cur == "--source":
            nxt = args[i + 1].strip().lower() if i + 1 < len(args) else ""
            if nxt in SOURCES:
                if flag is None:
                    flag = args[i + 1]
                i += 2
                continue
            # Dangling: drop the token itself and keep walking, so `--source q` keeps `q` in the query text.
            i += 1
            continue
        elif cur.startswith("--source=") and cur.split("=", 1)[1].strip().lower() in SOURCES:
            if flag is None:
                flag = cur.split("=", 1)[1]
            i += 1
            continue
        kept.append(cur)
        i += 1
    arg = " ".join(kept)
    if kind == "status":
        # Case (c) holds: the stub output is returned untouched, byte for byte.
        if runner is not None:
            return str(runner(kind, arg))
        # `x status --source monid` reports that mode: the flag beats the env var here exactly as on a read.
        return status_merged(monid_runner=monid_runner, source=flag)
    mode, refusal = resolve_source(source if source is not None else flag)
    if refusal:
        return refusal
    if mode == "burners":
        doomed = burner_precheck(runner=runner)
        if doomed:
            return doomed
        ok, err = acquire_xread_slot(rl_path, now_fn=now_fn, sleep_fn=sleep_fn)
        if not ok:
            return err
        text = _burner_read(kind, arg, runner=runner)
        # Every burner read is labelled, however its mode was chosen (explicit flag, env var or default): spec 2.3.1
        # says each read carries `source`. `_tag_source` never overwrites an existing key and leaves a refusal or
        # non-JSON text alone, so nothing else about this path changes.
        return _tag_source(text, "burners")

    # Monid lane first, always: the floor, then the slot, then the paid read.
    text = ""
    # `billed` is False unless a failure payload says otherwise, and `_billed_true` reads it fail-CLOSED: a missing
    # key (the burner lane, an older monidread, a non-JSON text) never counts as billed, but any shape that is not
    # clearly false (`"true"`, 1, a dict, a list) does, so an unrecognised payload can never spend a second read.
    billed = False
    # Set only when the floor itself refused under `auto`: (bal, floor) for the M7B note. It is the one refusal that
    # becomes a fallback, because an empty wallet cannot be charged and the question still deserves an answer.
    floor_hit = None
    if monid_cli_missing():
        # Nothing can be billed when the CLI is not installed, so this attempt costs no paid slot at all. The
        # `not_installed` class then takes the normal routing below: one burner read under auto, M11 under monid.
        payload, cls, msg = (None, "not_installed", "the monid CLI is not on PATH")
    else:
        # The floor check stays free (`monid balance --json`) and ahead of every slot: when it refuses, no Monid read
        # happens, so no Monid slot (60/240) is taken. `seen` only says WHICH refusal it was; the text is unchanged.
        pre_seen = {}
        pre = monid_precheck(seen=pre_seen)
        if pre:
            if mode == "monid" or pre_seen.get("class") != "floor":
                # `--source monid` still says plainly that there is no balance, and a floor we could not read (M8)
                # stays terminal everywhere: an unchecked floor could overdraw the wallet.
                return pre
            # auto + a balance below the floor: one burner read instead of a refusal (brief B5). The wallet class
            # carries the same routing as `money` below, with the balance floor as the reason.
            floor_hit = {"bal": float(pre_seen.get("bal") or 0.0),
                         "floor": float(pre_seen.get("floor") or 0.0)}
            payload, cls, msg = (None, "money",
                                 f"Monid balance is ${floor_hit['bal']:.2f}, below the "
                                 f"${floor_hit['floor']:.2f} floor (COS_MONID_MIN_BALANCE)")
        else:
            max_hour, max_day = monid_limits()
            # Bound here, next to the branch that consumes it, because `json.loads(text)` below runs on BOTH paths
            # while `text` is assigned only on the paid one: the free-refusal path must read as empty instead of
            # raising UnboundLocalError (an empty string does not parse, so `_obj` stays None and `billed` False).
            # The function-level default above is not a substitute: a path that skips it must still not raise.
            text = ""
            arg_bad = _monid_arg_refusal(kind, arg)
            if arg_bad is None:
                ok, err = acquire_monid_slot(MONID_RL, max_hour=max_hour, max_day=max_day, now_fn=now_fn)
                if not ok:
                    return err
                text = monid_call(kind, arg, runner=monid_runner)
            if arg_bad is not None:
                # E4: monidread.py rejects this argument for free before it charges anything, so the slot must not be
                # taken either. The class and the text are exactly what a real run would have produced.
                payload, cls, msg = (None, "bad_output", arg_bad)
            else:
                payload, cls, msg = _monid_payload(text)
            # Read from the parsed payload rather than widening `_monid_payload`'s three-value contract: only a
            # failure object carries the key, and a payload that does not parse cannot claim to be billed.
            try:
                _obj = json.loads(text)
            except (TypeError, ValueError):
                _obj = None
            if isinstance(_obj, dict):
                billed = _billed_true(_obj.get("billed"))
    if payload is not None and not cls:
        # Includes 0 rows on purpose: an empty result is data, not a failure, and monidread already emitted M10.
        return text
    if cls == "timeout":
        return MSG_M5.format(n=MONID_READ_TIMEOUT_S)
    if mode == "monid":
        # An explicit monid source never spends burner budget. The wallet class keeps its own text (M12) rather than
        # M4, because "no balance" is the whole answer there; a missing CLI keeps M11.
        if cls == "money":
            return MSG_M12.format(reason=msg)
        if cls == "not_installed":
            return MSG_M11
        return MSG_M4.format(kind=kind, reason=msg)
    # auto: the wallet class means exactly what the floor means (an empty wallet cannot be charged), so it falls back
    # to one burner read like a transport failure. M12 is never printed under auto.
    # `billed: true` means a run receipt existed, so monid may already have charged this read. Even for a class that
    # would otherwise fall back, a second paid attempt is never made: M6 plus the reason, extended here so the M6
    # template itself stays character for character (monidread's m11 compares against it). A missing key means False
    # (the burner lane and any older output). A wallet failure that somehow carries a receipt is protected too.
    if billed and (cls in FALLBACK_CLASSES or cls == "money"):
        return MSG_M6.format(kind=kind, reason=f"{msg}; the monid run was already billed")
    if cls not in FALLBACK_CLASSES and cls != "money":
        # A terminal class: a burner read would either double-spend or hide our own bug, so none is spent.
        return MSG_M6.format(kind=kind, reason=msg)

    # auto + a fallback-eligible class: spend exactly one burner read, never more.
    probe = {}
    doomed = burner_precheck(runner=runner, seen=probe)
    if doomed:
        return MSG_M9.format(kind=kind, reason=msg, burner=doomed)
    ok, berr = acquire_xread_slot(rl_path, now_fn=now_fn, sleep_fn=sleep_fn)
    if not ok:
        return MSG_M9.format(kind=kind, reason=msg, burner=berr)
    fallback = _burner_read(kind, arg, runner=runner)
    if fallback.startswith("refused:"):
        return MSG_M9.format(kind=kind, reason=msg, burner=fallback)
    eff_max = xread_limits()[0]
    hist = _load_hist(rl_path, float(now_fn()))
    # The precheck above already paid for the status probe, so its payload is reused here: a second probe would add
    # another 60s to the stack. When it carries no spent/cap (a stub runner, or a probe that could not answer) the
    # note says the today figure is unknown instead of printing a false 0/0.
    try:
        spent, cap = int(probe.get("spent_today")), int(probe.get("cap"))
    except (TypeError, ValueError):
        spent = cap = None
    try:
        if floor_hit is not None:
            # The floor is the reason here, not a Monid failure: M7B says plainly that a burner read was used
            # because nothing could be charged on Monid.
            print(MSG_M7B.format(bal=floor_hit["bal"], floor=floor_hit["floor"]), file=sys.stderr)
        elif spent is None or cap is None:
            print(MSG_M2B.format(kind=kind, reason=msg, n=len(hist), max=eff_max), file=sys.stderr)
        else:
            print(MSG_M2.format(kind=kind, reason=msg, n=len(hist), max=eff_max, spent=spent, cap=cap),
                  file=sys.stderr)
    except OSError:
        pass
    return _tag_source(fallback, "burners-fallback")


def selfcheck() -> int:
    """Pure offline check of the paced rate limiter. No xread.py, no real sleep, no live state."""

    def _ck(cond, msg):
        if not cond:
            raise AssertionError(msg)

    # Source isolation for cases (a)-(n): they prove the burner limiter, so a COS_XREAD_SOURCE=monid in the
    # environment must never route one of them into a real monid subprocess. Forced to burners here and restored
    # in the `finally:` below; the (o)-(u) cases pass `source=` explicitly and never depend on this value.
    # The Monid caps are pinned for the same reason: the (o)/(v)/(w) cases drive run_x itself, and an ambient
    # COS_MONID_MAX_HOUR must not turn one of their stubbed reads into an M3 refusal.
    saved_source = os.environ.get("COS_XREAD_SOURCE")
    saved_monid_env = {k: os.environ.get(k) for k in ("COS_MONID_MAX_HOUR", "COS_MONID_MAX_DAY")}
    try:
        os.environ["COS_XREAD_SOURCE"] = "burners"
        os.environ["COS_MONID_MAX_HOUR"] = "60"
        os.environ["COS_MONID_MAX_DAY"] = "240"
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            rl_path = tmp / "xreads.json"
            fake = {"t": 1000.0}
            sleeps = []

            def now_fn():
                return fake["t"]

            def sleep_fn(s):
                sleeps.append(float(s))
                fake["t"] += float(s)

            def acquire(**kw):
                return acquire_xread_slot(rl_path, now_fn=now_fn, sleep_fn=sleep_fn, **kw)

            # (a) 12 reads pass, spacing auto-slept
            for i in range(12):
                ok, err = acquire(max_10m=12, min_gap_s=15)
                _ck(ok and err is None, f"(a) read #{i + 1} was refused: {err!r}")
            _ck(len(sleeps) == 11, f"(a) expected 11 sleeps, got {len(sleeps)}")
            _ck(all(abs(s - 15.0) < 1e-6 for s in sleeps), f"(a) sleeps were not 15.0s: {sleeps}")
            want_a = [1000.0 + 15.0 * i for i in range(12)]
            got_a = [float(t) for t in cos.jload(rl_path, [])]
            _ck(got_a == want_a, f"(a) stored timestamps {got_a} != {want_a}")

            # (b) 13th read inside the window is refused, no sleep, history untouched
            n_sleep = len(sleeps)
            ok, err = acquire(max_10m=12, min_gap_s=15)
            _ck(ok is False and isinstance(err, str), f"(b) 13th read not refused: {ok!r} {err!r}")
            _ck(err.lower().startswith("refused:"), f"(b) message must start with 'refused:': {err!r}")
            _ck("12" in err, f"(b) message must name the cap 12: {err!r}")
            _ck("435s" in err, f"(b) message must say 435s until the next slot: {err!r}")
            _ck(len(sleeps) == n_sleep, "(b) a refused call must not sleep")
            _ck(len(cos.jload(rl_path, [])) == 12, "(b) a refused call must not record a slot")

            # (c) `x status` bypasses the rate limit entirely
            calls = []

            def stub(kind, arg):
                calls.append((kind, arg))
                return '{"ok": true, "kind": "status"}'

            before = cos.jload(rl_path, [])
            n_sleep = len(sleeps)
            out = run_x(["status"], rl_path=rl_path, runner=stub, now_fn=now_fn, sleep_fn=sleep_fn)
            _ck(calls == [("status", "")], f"(c) stub calls were {calls}")
            _ck(out == '{"ok": true, "kind": "status"}', f"(c) status payload lost: {out!r}")
            _ck(not out.lower().startswith("refused:"), "(c) status must never be refused")
            _ck(len(sleeps) == n_sleep, "(c) status must not sleep")
            _ck(cos.jload(rl_path, []) == before, "(c) status must not touch the rate-limit file")

            # (d) env parsing and clamping
            cases = [
                ({}, (12, 15)),
                ({"COS_XREAD_MAX_10M": "abc", "COS_XREAD_MIN_GAP_S": ""}, (12, 15)),
                ({"COS_XREAD_MAX_10M": "3.5", "COS_XREAD_MIN_GAP_S": "nan"}, (12, 15)),
                ({"COS_XREAD_MAX_10M": "0", "COS_XREAD_MIN_GAP_S": "-5"}, (1, 0)),
                ({"COS_XREAD_MAX_10M": "99", "COS_XREAD_MIN_GAP_S": "999"}, (20, 120)),
                ({"COS_XREAD_MAX_10M": "8", "COS_XREAD_MIN_GAP_S": "10"}, (8, 10)),
            ]
            for env, want in cases:
                got = xread_limits(env)
                _ck(tuple(got) == want, f"(d) xread_limits({env}) -> {got}, want {want}")

            # (e) rolling window expiry frees a slot after 600s
            fake["t"] = 1601.0
            n_sleep = len(sleeps)
            ok, err = acquire(max_10m=12, min_gap_s=15)
            _ck(ok and err is None, f"(e) expected a slot after window expiry, got {err!r}")
            _ck(len(sleeps) == n_sleep, "(e) 1601s is already past the 15s gap, no sleep expected")
            got_e = [float(t) for t in cos.jload(rl_path, [])]
            _ck(len(got_e) == 12, f"(e) expected 12 timestamps, got {len(got_e)}")
            _ck(all(abs(t - 1000.0) > 1e-6 for t in got_e), f"(e) oldest timestamp not pruned: {got_e}")
            _ck(abs(max(got_e) - 1601.0) < 1e-6, f"(e) new timestamp 1601.0 missing: {got_e}")

            # (f) corrupt xreads.json recovers cleanly
            corrupt = tmp / "corrupt-xreads.json"
            corrupt.write_text("{bad json", encoding="utf-8")
            fake["t"] = 5000.0
            ok, err = acquire_xread_slot(corrupt, max_10m=12, min_gap_s=15,
                                         now_fn=now_fn, sleep_fn=sleep_fn)
            _ck(ok and err is None, f"(f) corrupt json did not recover: {err!r}")

            # (g) an unrepresentably large int in the history must not raise OverflowError
            big = tmp / "overflow-xreads.json"
            big.write_text("[" + "1" + "0" * 400 + "]", encoding="utf-8")
            fake["t"] = 5000.0
            ok, err = acquire_xread_slot(big, max_10m=12, min_gap_s=15,
                                         now_fn=now_fn, sleep_fn=sleep_fn)
            _ck(ok and err is None, f"(g) huge-int history did not recover: {err!r}")

            # (h) timestamps far in the future are dropped, never treated as full slots
            future = tmp / "future-xreads.json"
            future.write_text(json.dumps([1e18] * 12), encoding="utf-8")
            fake["t"] = 5000.0
            ok, err = acquire_xread_slot(future, max_10m=12, min_gap_s=15,
                                         now_fn=now_fn, sleep_fn=sleep_fn)
            _ck(ok and err is None, f"(h) future-only history did not recover: {err!r}")
            kept_h = [float(t) for t in cos.jload(future, [])]
            _ck(all(t <= 5000.0 + 60.0 for t in kept_h), f"(h) a future timestamp survived: {kept_h}")
            _ck(kept_h == [5000.0], f"(h) expected only the new 5000.0 slot, got {kept_h}")

            # (i) the cross-process lock file exists beside the history file and is released
            lock_path = big.with_name(f".{big.name}.lock")
            _ck(lock_path.exists(), f"(i) lock file missing: {lock_path}")
            fake["t"] = 5100.0
            ok, err = acquire_xread_slot(big, max_10m=12, min_gap_s=15,
                                         now_fn=now_fn, sleep_fn=sleep_fn)
            _ck(ok and err is None, f"(i) lock not released after a completed acquire: {err!r}")

            # (j) the cross-process cap and gap, proven with real processes against one temp rl_path.
            # A single-process test cannot observe this: it would pass even if the lock wrapped only the
            # load and save and released before the gap sleep.
            import multiprocessing as _mp

            def _proc(rl_str, gap_s, q):
                ok_p, err_p = acquire_xread_slot(Path(rl_str), max_10m=12, min_gap_s=gap_s)
                q.put((ok_p, err_p))

            ctx = _mp.get_context("fork")
            shared = tmp / "proc-xreads.json"
            q = ctx.Queue()
            procs = [ctx.Process(target=_proc, args=(str(shared), 2, q)) for _ in range(6)]
            for p in procs:
                p.start()
            for p in procs:
                p.join(60)
            _ck(all(p.exitcode == 0 for p in procs), f"(j) a child died: {[p.exitcode for p in procs]}")
            got_j = [q.get(timeout=5) for _ in procs]
            _ck(all(ok_p and err_p is None for ok_p, err_p in got_j), f"(j) a child was refused: {got_j}")
            stamps = sorted(float(t) for t in cos.jload(shared, []))
            _ck(len(stamps) == 6, f"(j) expected 6 recorded slots, got {len(stamps)}")
            gaps = [stamps[i + 1] - stamps[i] for i in range(len(stamps) - 1)]
            _ck(all(g >= 1.9 for g in gaps), f"(j) concurrent callers skipped the 2s gap: {gaps}")

            # (k) a full shared history refuses the overflow across processes, never over-grants
            over = ctx.Queue()
            full = tmp / "full-xreads.json"
            cos.jload(full, [])
            Path(full).write_text(json.dumps([time.time() - 1.0] * 12), encoding="utf-8")
            ps2 = [ctx.Process(target=_proc, args=(str(full), 0, over)) for _ in range(3)]
            for p in ps2:
                p.start()
            for p in ps2:
                p.join(60)
            got_k = [over.get(timeout=5) for _ in ps2]
            _ck(all(ok_p is False for ok_p, _ in got_k), f"(k) a full history granted a slot: {got_k}")
            _ck(all(str(e).startswith("refused:") for _, e in got_k), f"(k) bad refusal text: {got_k}")

            # (n) a modest future stamp (clock step) is clamped to now, not dropped, so a backward clock
            # correction cannot silently empty the window and reset the cap; a wildly future one is dropped.
            drifts = tmp / "drift-xreads.json"
            Path(drifts).write_text(json.dumps([5000.0 + 120.0, 5000.0 + 130.0]), encoding="utf-8")
            fake["t"] = 5000.0
            ok_d, err_d = acquire_xread_slot(drifts, max_10m=12, min_gap_s=0,
                                             now_fn=now_fn, sleep_fn=sleep_fn)
            _ck(ok_d and err_d is None, f"(n) a modest future stamp refused the read: {err_d!r}")
            kept_d = [float(t) for t in cos.jload(drifts, [])]
            _ck(kept_d == [5000.0, 5000.0, 5000.0], f"(n) future stamps were not clamped to now: {kept_d}")
            far = tmp / "far-xreads.json"
            Path(far).write_text(json.dumps([1e18, 1e18]), encoding="utf-8")
            ok_f, err_f = acquire_xread_slot(far, max_10m=12, min_gap_s=0,
                                             now_fn=now_fn, sleep_fn=sleep_fn)
            _ck(ok_f and err_f is None, f"(n) a wildly future stamp refused the read: {err_f!r}")
            _ck([float(t) for t in cos.jload(far, [])] == [5000.0], f"(n) a wild future stamp survived")

            # (l) a doomed read is refused BEFORE it costs a slot (reserve held back for the dashboard,
            # or burners down). Proven with a stubbed status probe: zero X reads.
            import io as _io

            class _FakeOut:
                returncode = 0

                def __init__(self, payload):
                    self.stdout = json.dumps(payload)

            real_run = subprocess.run

            def _probe(payload):
                def _run(cmd, **kw):
                    _ck(str(cmd[-1]) == "status" and "xread.py" in str(cmd), f"(l) probe ran {cmd}")
                    return _FakeOut(payload)
                return _run

            try:
                subprocess.run = _probe({"state": "ok", "spent_today": 39, "cap": 100})
                _ck(burner_precheck() is None, "(l) a healthy budget was refused")
                for payload, why in [
                    ({"state": "ok", "spent_today": 70, "cap": 100}, "reserve reached"),
                    ({"state": "ok", "spent_today": 100, "cap": 100}, "cap spent"),
                    ({"state": "down", "spent_today": 10, "cap": 100}, "burners down"),
                ]:
                    subprocess.run = _probe(payload)
                    msg = burner_precheck()
                    _ck(msg is not None and msg.startswith("refused:"), f"(l) {why} not refused: {msg!r}")
                subprocess.run = lambda *a, **k: (_ for _ in ()).throw(OSError("no python"))
                _ck(burner_precheck() is None, "(l) a broken probe must fail open, not refuse")
                # a malformed or blank reserve env var must never crash the precheck
                real_env = os.environ.get("COS_BURNER_RESERVE")
                try:
                    for bad_env in ("", "abc", "3.5", "-5"):
                        os.environ["COS_BURNER_RESERVE"] = bad_env
                        subprocess.run = _probe({"state": "ok", "spent_today": 39, "cap": 100})
                        _ck(burner_precheck() is None, f"(l) COS_BURNER_RESERVE={bad_env!r} broke the precheck")
                    # the boundary: 100 - 70 - 30 == 0 must refuse, 69 must pass
                    os.environ["COS_BURNER_RESERVE"] = "30"
                    subprocess.run = _probe({"state": "ok", "spent_today": 69, "cap": 100})
                    _ck(burner_precheck() is None, "(l) 69 spent with 30 reserve must still allow a read")
                    subprocess.run = _probe({"state": "ok", "spent_today": 70, "cap": 100})
                    _ck((burner_precheck() or "").startswith("refused:"), "(l) 70 spent with 30 reserve must refuse")
                finally:
                    if real_env is None:
                        os.environ.pop("COS_BURNER_RESERVE", None)
                    else:
                        os.environ["COS_BURNER_RESERVE"] = real_env
                # an xread.py error payload arrives with exit 0, so run_x must read the payload, not the code
                class _Out:
                    def __init__(self, body, rc=0):
                        self.stdout, self.stderr, self.returncode = body, "", rc

                subprocess.run = lambda *a, **k: _Out('{"error": "only 20 burner page actions left"}')
                err_payload = run_x(["search", "q"], rl_path=tmp / "payload-xreads.json")
                _ck(err_payload.startswith("refused:") and "only 20" in err_payload,
                    f"(l) an error payload must become a refusal: {err_payload!r}")
                subprocess.run = lambda *a, **k: _Out("[{\"id\": \"1\"}]", rc=1)
                rc_payload = run_x(["search", "q"], rl_path=tmp / "payload2-xreads.json")
                _ck(rc_payload.startswith("refused:"), f"(l) a non-zero xread.py must refuse: {rc_payload!r}")
                # a genuine success must NOT be misread as a refusal (an inverted payload check would pass
                # the two cases above while breaking every real read)
                good = '{"left_before": 61, "result": [{"id": "1"}]}'
                subprocess.run = lambda *a, **k: _Out(good)
                ok_payload = run_x(["search", "q"], rl_path=tmp / "payload3-xreads.json")
                # Every read now carries `source`, so this compares the read's own fields instead of the raw bytes:
                # the point is that a success is never misread as a refusal or mangled (and it also pins the tag).
                ok_obj = json.loads(ok_payload)
                _ck(not ok_payload.startswith("refused:")
                    and (ok_obj.get("left_before"), ok_obj.get("result")) == (61, [{"id": "1"}])
                    and ok_obj.get("source") == "burners",
                    f"(l) a successful read was mangled: {ok_payload!r}")
                subprocess.run = real_run
            finally:
                subprocess.run = real_run

            # (m) main() maps every failure shape to a non-zero exit, and success to zero
            real_run_x = run_x
            try:
                for payload, want in [("refused: 12 X reads already used in the last 10 minutes", 2),
                                      ("(no output)", 2),
                                      ("usage: x search|profile|posts|tweet <arg> | x status", 2),
                                      ('{"left_before": 61, "result": []}', None)]:
                    globals()["run_x"] = lambda rest, p=payload: p
                    buf_m = __import__("io").StringIO()
                    with __import__("contextlib").redirect_stdout(buf_m):
                        rc_m = main(["x", "search", "q"])
                    _ck(rc_m == want, f"(m) {payload[:40]!r} -> rc {rc_m}, want {want}")
            finally:
                globals()["run_x"] = real_run_x

            # (o) source resolution: the flag beats the env var beats the `auto` default, an unknown value is M1, and
            # the per-call `--source` is stripped out of the argument before it is joined
            _ck(resolve_source(None, {}) == ("auto", None), f"(o) default -> {resolve_source(None, {})!r}")
            _ck(resolve_source("burners", {}) == ("burners", None), "(o) an explicit burners must pass")
            _ck(resolve_source(" MONID ", {}) == ("monid", None), "(o) the flag must be stripped and lowercased")
            ref_o = (resolve_source("sft", {}) or (None, ""))[1]
            _ck(ref_o.startswith("refused:") and "sft" in ref_o and "monid, burners or auto" in ref_o,
                f"(o) an unknown source must refuse with M1: {ref_o!r}")
            _ck(resolve_source(None, {"COS_XREAD_SOURCE": "burners"}) == ("burners", None),
                "(o) the env var must be honoured when the flag is absent")
            _ck(resolve_source("monid", {"COS_XREAD_SOURCE": "burners"}) == ("monid", None),
                "(o) the flag must beat the env var")
            o_calls = []

            def _burner_o(kind, arg):
                o_calls.append((kind, arg))
                return '{"result": [{"id": "1"}]}'

            def _monid_o(kind, arg):
                _ck(False, f"(o) the monid lane must not run under --source burners: {kind} {arg}")

            out_o = run_x(["search", "q", "--source", "burners"], rl_path=tmp / "o-xreads.json",
                          runner=_burner_o, monid_runner=_monid_o, now_fn=now_fn, sleep_fn=sleep_fn)
            _ck(o_calls == [("search", "q")], f"(o) the burner stub received {o_calls}, want [('search', 'q')]")
            _ck(not out_o.lower().startswith("refused:"), f"(o) a stubbed burner read was refused: {out_o!r}")
            # (o) a query that merely contains the word `--source` must reach the read unchanged: only a value that
            # names a real source is ever stripped, and `--source=<v>` follows the same rule.
            real_pre_o, real_missing_o, real_rl_o = (globals()["monid_precheck"],
                                                     globals()["monid_cli_missing"],
                                                     globals()["MONID_RL"])
            o_query = []
            ok_oq = json.dumps({"left_before": None, "source": "monid", "rows": 1,
                                "result": [{"tweet_id": "1"}]}, ensure_ascii=True)

            def _monid_oq(kind, arg):
                o_query.append((kind, arg))
                return ok_oq

            try:
                globals()["monid_precheck"] = lambda **kw: None
                globals()["monid_cli_missing"] = lambda: False
                globals()["MONID_RL"] = tmp / "o-monid-reads.json"
                out_oq = run_x(["search", "getting --source right"], rl_path=tmp / "o2-xreads.json",
                               runner=_burner_o, monid_runner=_monid_oq, source="monid",
                               now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(o_query == [("search", "getting --source right")],
                    f"(o) a query containing --source was eaten by the flag parser: {o_query}")
                _ck(out_oq == ok_oq, f"(o) the monid payload was mangled: {out_oq!r}")
                o_query.clear()
                out_oq2 = run_x(["search", "getting", "--source=bogus"], rl_path=tmp / "o3-xreads.json",
                                runner=_burner_o, monid_runner=_monid_oq, source="monid",
                                now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(o_query == [("search", "getting --source=bogus")],
                    f"(o) an unknown --source=<v> must stay in the query text: {o_query}")
                _ck(out_oq2 == ok_oq, f"(o) the second monid payload was mangled: {out_oq2!r}")
                # (o) a DANGLING --source must never become the query: a bare `--source` at the end, or one whose
                # following token is not a source, is dropped from the query text and the lane comes from
                # `source=`/the env exactly as before. The hijack case above still sends the whole string, because
                # there the token has a following token; here it is last, or followed by a non-source.
                o_query.clear()
                out_oq3 = run_x(["search", "q", "--source"], rl_path=tmp / "o4-xreads.json",
                                runner=_burner_o, monid_runner=_monid_oq, source="monid",
                                now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(o_query == [("search", "q")],
                    f"(o) a trailing bare --source must be dropped, not searched for: {o_query}")
                _ck(out_oq3 == ok_oq, f"(o) the dangling-flag payload was mangled: {out_oq3!r}")
                o_query.clear()
                out_oq4 = run_x(["search", "--source", "q"], rl_path=tmp / "o5-xreads.json",
                                runner=_burner_o, monid_runner=_monid_oq, source="monid",
                                now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(o_query == [("search", "q")],
                    f"(o) a --source followed by a non-source must drop the flag and keep the rest: {o_query}")
                _ck(out_oq4 == ok_oq, f"(o) the dangling-flag payload was mangled: {out_oq4!r}")
                # (o) a bare `--` ends the flags: everything after it is query text and the `--` itself is dropped, so
                # `-- --source monid` searches for `--source monid` instead of switching lane on the user's text
                o_query.clear()
                out_oq5 = run_x(["search", "--", "--source", "monid"], rl_path=tmp / "o6-xreads.json",
                                runner=_burner_o, monid_runner=_monid_oq, source="monid",
                                now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(o_query == [("search", "--source monid")],
                    f"(o) everything after the flag terminator must be query text: {o_query}")
                _ck(out_oq5 == ok_oq, f"(o) the after-`--` payload was mangled: {out_oq5!r}")
            finally:
                globals()["monid_precheck"], globals()["monid_cli_missing"] = real_pre_o, real_missing_o
                globals()["MONID_RL"] = real_rl_o

            # (p) the Monid limiter: 60 slots an hour with no gap, the 61st refused and recorded nowhere, the day
            # cap, 25h pruning, and the same corrupt/wild-future recovery as cases (f) and (h)
            mrl = tmp / "monid-reads.json"
            fake["t"] = 20000.0
            for i in range(60):
                ok_p, err_p = acquire_monid_slot(mrl, max_hour=60, max_day=240, now_fn=now_fn)
                _ck(ok_p and err_p is None, f"(p) monid read #{i + 1} was refused: {err_p!r}")
                fake["t"] += 1.0
            _ck(len(cos.jload(mrl, [])) == 60, f"(p) expected 60 stamps, got {len(cos.jload(mrl, []))}")
            t_before_p = fake["t"]
            ok_p, err_p = acquire_monid_slot(mrl, max_hour=60, max_day=240, now_fn=now_fn)
            _ck(ok_p is False and isinstance(err_p, str), f"(p) the 61st monid read was not refused: {err_p!r}")
            _ck(err_p.startswith("refused:") and "60" in err_p and "last 60 minutes" in err_p
                and "next slot in" in err_p, f"(p) the hourly refusal text -> {err_p!r}")
            _ck(len(cos.jload(mrl, [])) == 60, "(p) a refused monid call must not record a slot")
            _ck(fake["t"] == t_before_p, "(p) a refused monid call must not move the clock (it must never sleep)")
            mday = tmp / "monid-day.json"
            for i in range(3):
                ok_p, err_p = acquire_monid_slot(mday, max_hour=600, max_day=3, now_fn=now_fn)
                _ck(ok_p and err_p is None, f"(p) day-cap read #{i + 1} was refused: {err_p!r}")
                fake["t"] += 1.0
            ok_p, err_p = acquire_monid_slot(mday, max_hour=600, max_day=3, now_fn=now_fn)
            _ck(ok_p is False and err_p.startswith("refused:") and "3" in err_p and "last 24 hours" in err_p,
                f"(p) the day cap refusal -> {err_p!r}")
            mold = tmp / "monid-old.json"
            mold.write_text(json.dumps([fake["t"] - 90000.0]), encoding="utf-8")
            ok_p, err_p = acquire_monid_slot(mold, max_hour=60, max_day=1, now_fn=now_fn)
            _ck(ok_p and err_p is None, f"(p) a 25h-old stamp must be pruned, not counted: {err_p!r}")
            _ck([float(t) for t in cos.jload(mold, [])] == [fake["t"]],
                f"(p) the 25h stamp survived: {cos.jload(mold, [])}")
            mcorrupt = tmp / "monid-corrupt.json"
            mcorrupt.write_text("{bad json", encoding="utf-8")
            ok_p, err_p = acquire_monid_slot(mcorrupt, max_hour=60, max_day=240, now_fn=now_fn)
            _ck(ok_p and err_p is None, f"(p) corrupt monid json did not recover: {err_p!r}")
            mfuture = tmp / "monid-future.json"
            mfuture.write_text(json.dumps([1e18] * 60), encoding="utf-8")
            ok_p, err_p = acquire_monid_slot(mfuture, max_hour=60, max_day=240, now_fn=now_fn)
            _ck(ok_p and err_p is None, f"(p) a wild future stamp counted as a full hour: {err_p!r}")
            _ck([float(t) for t in cos.jload(mfuture, [])] == [fake["t"]],
                f"(p) a 1e18 stamp survived: {cos.jload(mfuture, [])}")
            mlock = mrl.with_name(f".{mrl.name}.lock")
            _ck(mlock.exists(), f"(p) the monid lock file is missing: {mlock}")

            # (q) the $0.10 floor: None at and above it, M7 below it with both amounts at 2dp, M8 when unreadable
            import monidread as _mr
            # `seen` is mandatory, so a caller cannot silently drop the routing information; the dict is filled by
            # the call and is the only thing checked here besides the returned text.
            _seen_q = {}
            try:
                monid_precheck(status_runner=lambda: {"balance_usd": 0.10}, env={})
            except TypeError:
                pass
            else:
                _ck(False, "(q) monid_precheck must require its `seen` out-param")

            _ck(monid_precheck(status_runner=lambda: {"balance_usd": 0.10}, env={}, seen=_seen_q) is None,
                "(q) a balance exactly at the floor must pass")
            _ck(monid_precheck(status_runner=lambda: {"balance_usd": 0.11}, env={}, seen=_seen_q) is None,
                "(q) a balance above the floor must pass")
            _seen_q.clear()
            low_q = monid_precheck(status_runner=lambda: {"balance_usd": 0.09}, env={}, seen=_seen_q) or ""
            _ck(low_q.startswith("refused:") and "$0.09" in low_q and "$0.10" in low_q,
                f"(q) M7 must show the balance and the floor at 2 decimals: {low_q!r}")
            _ck(_seen_q.get("class") == "floor" and _seen_q.get("bal") == 0.09,
                f"(q) a below-floor refusal must be reported as floor: {_seen_q!r}")
            for bad_q in (None, "abc", float("nan"), True):
                _seen_q.clear()
                m8_q = monid_precheck(status_runner=lambda b=bad_q: {"balance_usd": b}, env={},
                                      seen=_seen_q) or ""
                _ck(m8_q.startswith("refused:") and "$0.10" in m8_q,
                    f"(q) an unreadable balance ({bad_q!r}) must be M8, not a green light: {m8_q!r}")
                _ck(_seen_q.get("class") == "unreadable",
                    f"(q) an unreadable balance must be reported as unreadable: {_seen_q!r}")
            _ck(monid_precheck(status_runner=lambda: 1 / 0, env={}, seen=_seen_q) is not None,
                "(q) a crashing status probe must fail closed, never pass")
            # The no-runner path must go through monidread.status_payload, so only the returned strings are checked.
            # Its limiter file is pointed at the temp dir; status_payload only ever READS (the usage log's path is
            # bound at import time, so that one file is read and never written).
            real_bal_q, real_min_q = _mr.balance_usd, _mr.min_balance
            real_monid_reads_q = _mr.MONID_READS
            try:
                _mr.MONID_READS = tmp / "q-monid-reads.json"
                _mr.balance_usd = lambda env=None: 0.02
                _mr.min_balance = lambda env=None: 0.5
                real_q = monid_precheck(env={}, seen=_seen_q) or ""
                _ck(real_q.startswith("refused:") and "$0.02" in real_q and "$0.50" in real_q,
                    f"(q) the real status path must refuse under the floor: {real_q!r}")
            finally:
                _mr.balance_usd, _mr.min_balance = real_bal_q, real_min_q
                _mr.MONID_READS = real_monid_reads_q

            # (r) to (t) pin every Monid env var and the limiter file, so an ambient COS_MONID_* value cannot move
            # the routing and the live state/ files are never touched.
            saved_env_rt = {k: os.environ.get(k) for k in
                            ("COS_MONID_MAX_HOUR", "COS_MONID_MAX_DAY", "COS_MONID_MIN_BALANCE",
                             "COS_XREAD_MAX_10M", "COS_XREAD_MIN_GAP_S")}
            real_monid_call = globals()["monid_call"]
            real_monid_missing = globals()["monid_cli_missing"]
            real_monid_rl = globals()["MONID_RL"]
            real_bal_rt, real_min_rt = _mr.balance_usd, _mr.min_balance
            real_monid_reads_rt = _mr.MONID_READS
            try:
                os.environ["COS_MONID_MAX_HOUR"] = "60"
                os.environ["COS_MONID_MAX_DAY"] = "240"
                os.environ["COS_MONID_MIN_BALANCE"] = "0.10"
                # The fallback's burner slot must not be refused by an ambient cap or gap.
                os.environ["COS_XREAD_MAX_10M"] = "12"
                os.environ["COS_XREAD_MIN_GAP_S"] = "15"
                globals()["MONID_RL"] = tmp / "monid-routing.json"
                # The real PATH is never consulted here: a host without the monid CLI must not turn a stub case
                # into a fallback (F7's own check is case (w), which turns this the other way round).
                globals()["monid_cli_missing"] = lambda: False
                _mr.MONID_READS = tmp / "rt-monid-reads.json"
                _mr.balance_usd = lambda env=None: 5.0
                _mr.min_balance = lambda env=None: 0.10
                # monid_call ignores its own runner seam today, so this case supplies it here and asserts that run_x
                # really hands `monid_runner` down. Nothing is spawned either way: if run_x ever stopped passing the
                # seam, the diagnostic payload below fails case (r1) loudly instead of reaching a real process.
                def _monid_seam(kind, arg, *, runner=None):
                    if runner is None:
                        return json.dumps({"error": "selfcheck: monid_call got no runner from run_x",
                                           "error_class": "bad_output"}, ensure_ascii=True)
                    return str(runner(kind, arg))

                globals()["monid_call"] = _monid_seam

                # (r) the routing matrix: five stubs, zero real processes, and the burner lane proven by its file
                def _monid_ok(kind, arg):
                    return json.dumps({"left_before": None, "source": "monid", "rows": 1,
                                       "result": [{"tweet_id": "1"}]}, ensure_ascii=True)

                def _monid_err(cls):
                    def _r(kind, arg):
                        return json.dumps({"error": f"{cls} failure for {kind}", "error_class": cls},
                                          ensure_ascii=True)
                    return _r

                burner_calls = []

                def _burner_stub(payload):
                    def _r(kind, arg):
                        burner_calls.append((kind, arg))
                        return payload
                    return _r

                # (r1) a monid success is returned as-is and spends no burner slot: the history bytes do not move
                r1_rl = tmp / "r1-xreads.json"
                r1_rl.write_text("[1000.0]", encoding="utf-8")
                r1_before = r1_rl.read_bytes()
                out_r1 = run_x(["search", "q"], rl_path=r1_rl, runner=_burner_stub('{"result": [{"id": "1"}]}'),
                               monid_runner=_monid_ok, source="auto", now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(out_r1.startswith("{") and '"source": "monid"' in out_r1,
                    f"(r1) a monid success payload was mangled: {out_r1!r}")
                _ck(out_r1 == _monid_ok("search", "q"), "(r1) the monid payload must be returned as-is")
                _ck(burner_calls == [], f"(r1) the burner lane ran on a monid success: {burner_calls}")
                _ck(r1_rl.read_bytes() == r1_before, "(r1) the burner history changed on a monid success")

                # (r2) a transport failure under auto: exactly one burner read, labelled burners-fallback
                r2_rl = tmp / "r2-xreads.json"
                burner_calls = []
                with __import__("contextlib").redirect_stderr(__import__("io").StringIO()):
                    out_r2 = run_x(["search", "q"], rl_path=r2_rl,
                                   runner=_burner_stub('{"result": [{"id": "1"}]}'),
                                   monid_runner=_monid_err("transport"), source="auto",
                                   now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(len(burner_calls) == 1, f"(r2) expected exactly one burner read, got {burner_calls}")
                _ck('"source": "burners-fallback"' in out_r2,
                    f"(r2) the fallback payload must be labelled: {out_r2!r}")
                _ck(len(cos.jload(r2_rl, [])) == 1,
                    f"(r2) expected exactly one burner stamp, got {cos.jload(r2_rl, [])}")

                # (r3) a 0-row search is data, not a failure: no burner slot, payload returned
                r3_rl = tmp / "r3-xreads.json"
                burner_calls = []
                out_r3 = run_x(["search", "q"], rl_path=r3_rl, runner=_burner_stub('{"result": [{"id": "1"}]}'),
                               monid_runner=lambda kind, arg: json.dumps({"result": [], "rows": 0}, ensure_ascii=True),
                               source="auto", now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(burner_calls == [] and not r3_rl.exists(),
                    f"(r3) an empty monid answer must not spend a burner slot: {burner_calls}")
                _ck(json.loads(out_r3) == {"result": [], "rows": 0},
                    f"(r3) the empty payload was mangled: {out_r3!r}")

                # (r4) a timeout never falls back (the run may still be billed): zero burner slots, M5
                r4_rl = tmp / "r4-xreads.json"
                burner_calls = []
                out_r4 = run_x(["search", "q"], rl_path=r4_rl, runner=_burner_stub('{"result": [{"id": "1"}]}'),
                               monid_runner=_monid_err("timeout"), source="auto",
                               now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(out_r4.startswith("refused:") and "timed out" in out_r4, f"(r4) M5 expected, got {out_r4!r}")
                _ck(burner_calls == [] and not r4_rl.exists(),
                    f"(r4) a monid timeout spent a burner slot: {burner_calls}")

                # (r5) an explicit monid source never falls back: zero burner slots, M4 names the source
                r5_rl = tmp / "r5-xreads.json"
                burner_calls = []
                out_r5 = run_x(["search", "q"], rl_path=r5_rl, runner=_burner_stub('{"result": [{"id": "1"}]}'),
                               monid_runner=_monid_err("transport"), source="monid",
                               now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(out_r5.startswith("refused:") and "Source is monid" in out_r5,
                    f"(r5) M4 expected, got {out_r5!r}")
                _ck(burner_calls == [] and not r5_rl.exists(),
                    f"(r5) --source monid spent a burner slot: {burner_calls}")

                # (r6) both lanes fail: M9 carries both reasons and exactly one burner slot is spent
                r6_rl = tmp / "r6-xreads.json"
                burner_calls = []
                out_r6 = run_x(["search", "q"], rl_path=r6_rl,
                               runner=_burner_stub("refused: xread.py exited 1: burner probe down"),
                               monid_runner=_monid_err("transport"), source="auto",
                               now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(out_r6.startswith("refused:") and "transport failure for search" in out_r6
                    and "burner probe down" in out_r6,
                    f"(r6) M9 must carry both reasons: {out_r6!r}")
                _ck(len(burner_calls) == 1 and len(cos.jload(r6_rl, [])) == 1,
                    f"(r6) the fallback attempt -> {burner_calls}, stamps {cos.jload(r6_rl, [])}")

                # (s) main() maps M1, M3, M7 and M6 to exit 2, and a Monid success to exit 0. main() returns None
                # on success and only ever returns a non-zero int on failure, so the success side asserts exactly
                # that: no non-zero int. The `finally:` below calls the real thing.
                real_run_x_s = globals()["run_x"]
                try:
                    for payload_s, want_s in [
                            (MSG_M1.format(v="sft"), 2),
                            (MSG_M3.format(max_hour=60, retry=120), 2),
                            (MSG_M7.format(bal=0.01, floor=0.10), 2),
                            (MSG_M6.format(kind="search", reason="bad_rows"), 2)]:
                        globals()["run_x"] = lambda rest, p=payload_s: p
                        with __import__("contextlib").redirect_stdout(__import__("io").StringIO()):
                            rc_s = main(["x", "search", "q"])
                        _ck(rc_s == want_s, f"(s) {payload_s[:40]!r} -> rc {rc_s}, want {want_s}")
                    globals()["run_x"] = lambda rest, p=(MSG_M3.format(max_hour=60, retry=120)): p
                    with __import__("contextlib").redirect_stdout(__import__("io").StringIO()):
                        rc_bad_s = main(["x", "search", "q"])
                    _ck(rc_bad_s == 2, f"(s) a refusal must still exit 2, got {rc_bad_s!r}")
                    globals()["run_x"] = lambda rest, p=(
                        '{"source": "monid", "left_before": null, "rows": 1, "result": [{"tweet_id": "1"}]}'): p
                    with __import__("contextlib").redirect_stdout(__import__("io").StringIO()):
                        rc_ok_s = main(["x", "search", "q"])
                    _ck(not (isinstance(rc_ok_s, int) and rc_ok_s != 0),
                        f"(s) a Monid success payload must exit 0, got rc {rc_ok_s!r}")
                finally:
                    globals()["run_x"] = real_run_x_s

                # (t) `x status` merges both lanes: the burner keys stay at the top level, `source_mode` and the
                # monid half appear, and neither limiter file is written (the monid half carries all twelve
                # documented keys, not nine: the brief's "nine" predates the state/free_tier/default_routes set)
                t_xr = tmp / "t-xreads.json"
                t_xr.write_text("[1000.0]", encoding="utf-8")
                t_mr = tmp / "t-monid-reads.json"
                t_mr.write_text("[1000.0]", encoding="utf-8")
                real_monid_reads_t = _mr.MONID_READS
                real_run_t = subprocess.run

                def _run_t(cmd, **kw):
                    _ck("xread.py" in str(cmd) and str(cmd[-1]) == "status", f"(t) unexpected process {cmd}")
                    return _FakeOut({"state": "ok", "spent_today": 12, "cap": 100, "left": 7})

                monid_keys_t = ("state", "balance_usd", "min_balance_usd", "reads_hour", "max_hour",
                                "reads_day", "max_day", "reads_today", "spend_today_usd", "free_tier",
                                "default_routes", "error")
                try:
                    subprocess.run = _run_t
                    _mr.MONID_READS = t_mr
                    nine_t = {"state": "ok", "balance_usd": 0.93, "min_balance_usd": 0.10,
                              "reads_hour": 3, "max_hour": 60, "reads_day": 12, "max_day": 240,
                              "reads_today": 12, "spend_today_usd": 0.0047, "free_tier": False,
                              "default_routes": {"search": "giraffe"}, "error": None}
                    out_t = json.loads(status_merged(monid_fn=lambda: dict(nine_t),
                                                     env={"COS_XREAD_SOURCE": "auto"}))
                    _ck(isinstance(out_t, dict), "(t) `x status` must parse as JSON")
                    _ck((out_t.get("state"), out_t.get("spent_today"), out_t.get("cap")) == ("ok", 12, 100),
                        f"(t) the burner keys must stay at the top level: {out_t!r}")
                    _ck(out_t.get("source_mode") == "auto", f"(t) source_mode -> {out_t.get('source_mode')!r}")
                    _ck(sorted(out_t.get("monid") or {}) == sorted(monid_keys_t),
                        f"(t) the monid keys drifted: {sorted(out_t.get('monid') or {})}")
                    _ck((out_t["monid"]["state"], out_t["monid"]["balance_usd"]) == ("ok", 0.93),
                        f"(t) the monid half lost data: {out_t['monid']!r}")
                    # the real status_payload reads the limiter file and writes nothing
                    out_t2 = json.loads(status_merged(env={"COS_XREAD_SOURCE": "burners"}))
                    _ck(out_t2["source_mode"] == "burners" and out_t2["monid"]["state"] == "ok",
                        f"(t) the real monid status -> {out_t2.get('monid')!r}")
                    _ck(out_t2["monid"]["reads_hour"] == 0 and out_t2["monid"]["reads_day"] == 0,
                        f"(t) a 1970 stamp must not count as a recent read: {out_t2['monid']!r}")
                    _ck(t_xr.read_bytes() == b"[1000.0]", "(t) `x status` wrote to the burner history file")
                    _ck(t_mr.read_bytes() == b"[1000.0]", "(t) `x status` wrote to the monid history file")

                    def _boom_t():
                        raise RuntimeError("monid status exploded")

                    out_t3 = json.loads(status_merged(monid_fn=_boom_t, env={"COS_XREAD_SOURCE": "burners"}))
                    _ck(out_t3.get("monid", {}).get("state") == "unknown",
                        f"(t) a failed monid status must be state unknown: {out_t3.get('monid')!r}")
                    _ck(bool(out_t3["monid"].get("error")) and isinstance(out_t3["monid"]["error"], str),
                        "(t) a failed monid status must carry an error line")
                    _ck(out_t3.get("state") == "ok" and out_t3.get("source_mode") == "burners",
                        f"(t) a failed monid status must not cost the burner half: {out_t3!r}")
                    # F6: the flag wins over the env var here too, like every other read
                    out_t4 = json.loads(status_merged(monid_fn=lambda: dict(nine_t),
                                                      env={"COS_XREAD_SOURCE": "burners"}, source="monid"))
                    _ck(out_t4.get("source_mode") == "monid",
                        f"(t) `x status --source monid` must report the flag: {out_t4.get('source_mode')!r}")
                finally:
                    subprocess.run = real_run_t
                    _mr.MONID_READS = real_monid_reads_t
            finally:
                globals()["monid_call"] = real_monid_call
                globals()["monid_cli_missing"] = real_monid_missing
                globals()["MONID_RL"] = real_monid_rl
                _mr.balance_usd, _mr.min_balance = real_bal_rt, real_min_rt
                _mr.MONID_READS = real_monid_reads_rt
                for _k_rt, _v_rt in saved_env_rt.items():
                    if _v_rt is None:
                        os.environ.pop(_k_rt, None)
                    else:
                        os.environ[_k_rt] = _v_rt

            # (u) the Monid lane's own checks run here, so `cosctl.py --selfcheck` covers the row mapping too
            _ck(callable(getattr(_mr, "selfcheck", None)), "(u) monidread must expose selfcheck()")
            _ck(_mr.selfcheck() == 0, "(u) monidread.selfcheck() did not return 0")

            # (v) a truncated-but-paid Monid wrapper is a SUCCESS, never our bug. monidread.py cuts its stdout wrapper
            # at 12000 chars and monid_call cuts again, so a 20-row search can arrive mid-JSON while its FULL rows
            # already sit in state/last-xread.json; refusing that as bad_output/M6 throws a paid read away. A
            # truncated error payload is still a refusal, and a text that is not the wrapper stays bad_output.
            wrap_v = ('{"left_before": null, "source": "monid", "rows": 20, "result": [{"tweet_id": "1", '
                      '"author": "ali", "text": "a long row, cut mid-string')
            payload_v, cls_v, msg_v = _monid_payload(wrap_v)
            _ck(payload_v is not None and cls_v is None,
                f"(v) a truncated wrapper must be a success with no class, got {(cls_v, msg_v)!r}")
            err_v = ('{"error": "the \\"source\\" and \\"result\\": keys were mangled", '
                     '"error_class": "bad_output"')
            payload_ve, cls_ve, _msg_ve = _monid_payload(err_v)
            _ck(payload_ve is None and cls_ve == "bad_output",
                f"(v) a truncated error payload must still refuse: {(cls_ve, payload_ve)!r}")
            junk_v, cls_vj, _ = _monid_payload('{"left_before": null, "rows": 2')
            _ck(cls_vj == "bad_output", f"(v) a non-wrapper truncation must stay bad_output: {(cls_vj, junk_v)!r}")
            # (v) the SAME wrapper shape with a dict `result` (a single `tweet`/`profile` row) is a lost read, not a
            # success: the one row exists nowhere else, so returning the cut text would hand the caller broken JSON
            # with exit 0 and no rows and no error. The shape is read from the text that IS present.
            wrap_vd = ('{"left_before": null, "source": "monid", "rows": 1, "result": {"tweet_id": "1", '
                       '"author": "ali", "text": "a single row, cut mid-string')
            payload_vd, cls_vd, msg_vd = _monid_payload(wrap_vd)
            _ck(payload_vd is None and cls_vd == "bad_output",
                f"(v) a truncated dict-result wrapper must refuse: {(cls_vd, payload_vd)!r}")
            _ck("cut off mid-payload" in (msg_vd or ""),
                f"(v) the truncated dict refusal must say it was cut off: {msg_vd!r}")
            real_pre_v, real_missing_v, real_rl_v = (globals()["monid_precheck"],
                                                     globals()["monid_cli_missing"],
                                                     globals()["MONID_RL"])
            try:
                globals()["monid_precheck"] = lambda **kw: None
                globals()["monid_cli_missing"] = lambda: False
                globals()["MONID_RL"] = tmp / "v-monid-reads.json"
                out_v = run_x(["search", "q"], rl_path=tmp / "v-xreads.json",
                              monid_runner=lambda kind, arg: wrap_v, source="monid",
                              now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(out_v == wrap_v,
                    f"(v) a truncated paid payload must be returned untouched (the full rows are in the file): {out_v[:80]!r}")
                # (v) the same cut wrapper on a `tweet` read (dict result) is a refusal with a reason, never success
                out_vd = run_x(["tweet", "1234567890"], rl_path=tmp / "v-dict-xreads.json",
                               monid_runner=lambda kind, arg: wrap_vd, source="monid",
                               now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(out_vd.startswith("refused:") and "tweet" in out_vd,
                    f"(v) a truncated tweet read must refuse, not look like success: {out_vd[:120]!r}")
                _ck(out_vd != wrap_vd, "(v) a truncated tweet read must never return the cut payload")
            finally:
                globals()["monid_precheck"] = real_pre_v
                globals()["monid_cli_missing"] = real_missing_v
                globals()["MONID_RL"] = real_rl_v

            # (w) an absent monid CLI costs no paid slot: the class stays not_installed, so auto spends exactly one
            # burner read and --source monid answers M11, and neither attempt burns one of the 60/240 Monid reads.
            real_pre_w, real_missing_w, real_rl_w = (globals()["monid_precheck"],
                                                     globals()["monid_cli_missing"],
                                                     globals()["MONID_RL"])
            try:
                globals()["monid_cli_missing"] = lambda: True
                globals()["monid_precheck"] = lambda **kw: None
                globals()["MONID_RL"] = tmp / "w-monid-reads.json"

                def _paid_w(kind, arg):
                    _ck(False, f"(w) a missing CLI must not attempt a paid read: {kind} {arg}")

                def _burner_w(kind, arg):
                    return '{"left_before": 61, "result": [{"id": "1"}]}'

                with __import__("contextlib").redirect_stderr(__import__("io").StringIO()):
                    out_w = run_x(["search", "q"], rl_path=tmp / "w-xreads.json", runner=_burner_w,
                                  monid_runner=_paid_w, source="auto", now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(not (tmp / "w-monid-reads.json").exists(),
                    "(w) a missing CLI recorded a paid slot: " + str(cos.jload(tmp / "w-monid-reads.json", [])))
                _ck('"source": "burners-fallback"' in out_w, f"(w) auto must fall back once: {out_w!r}")
                out_w2 = run_x(["search", "q"], rl_path=tmp / "w2-xreads.json", runner=_burner_w,
                               monid_runner=_paid_w, source="monid", now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(out_w2 == MSG_M11, f"(w) --source monid must refuse with M11: {out_w2!r}")
            finally:
                globals()["monid_precheck"] = real_pre_w
                globals()["monid_cli_missing"] = real_missing_w
                globals()["MONID_RL"] = real_rl_w

            # (x) the `billed` flag, the money class, plus `--source` anywhere after the kind.
            # A run receipt means monid may already have charged this read, so a class that would otherwise fall
            # back must not spend a burner read; the money class falls back under `auto` and refuses with M12 under
            # an explicit monid source; a transport failure still falls back exactly as before; and the flag is
            # stripped wherever it sits.
            real_pre_x, real_missing_x, real_rl_x = (globals()["monid_precheck"],
                                                     globals()["monid_cli_missing"],
                                                     globals()["MONID_RL"])
            try:
                globals()["monid_precheck"] = lambda **kw: None
                globals()["monid_cli_missing"] = lambda: False
                globals()["MONID_RL"] = tmp / "x-monid-reads.json"
                x_calls = []

                def _burner_x(kind, arg):
                    x_calls.append((kind, arg))
                    return '{"left_before": null, "result": [{"id": "1"}]}'

                def _monid_x(payload):
                    def _r(kind, arg):
                        x_calls.append(("monid", arg))
                        return payload
                    return _r

                # (x1) billed:true on a fallback-eligible class: M6, zero burner slots, no burner call
                x1_rl = tmp / "x1-xreads.json"
                x_calls = []
                out_x1 = run_x(["search", "q"], rl_path=x1_rl,
                               runner=_burner_x, monid_runner=_monid_x(
                                   json.dumps({"error": "x", "error_class": "run_failed", "billed": True},
                                              ensure_ascii=True)),
                               source="auto", now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(out_x1.startswith("refused:") and "already billed" in out_x1,
                    f"(x1) a billed run_failed must refuse with M6 and say it was billed: {out_x1!r}")
                _ck("Monid search failed (x; the monid run was already billed)" in out_x1,
                    f"(x1) M6 must name the kind and keep its own wording: {out_x1!r}")
                # The M6 template itself must stay character for character (monidread's m11 compares against it):
                # the billing reason is appended at the call site, never baked into the template.
                _ck("billed" not in MSG_M6, f"(x1) the M6 template must not mention billing: {MSG_M6!r}")
                _ck([c for c in x_calls if c[0] != "monid"] == [],
                    f"(x1) a billed run_failed spent a burner read: {x_calls}")
                _ck(not x1_rl.exists() or cos.jload(x1_rl, []) == [],
                    f"(x1) a billed run_failed recorded a burner slot: {cos.jload(x1_rl, [])}")

                # (x2) the money class under auto means an empty wallet, so it falls back to exactly one burner read
                # (brief B5), and M12 is never printed there; M6/M4 wording is never used for it either.
                x2_rl = tmp / "x2-xreads.json"
                x_calls = []
                _x2_err = __import__("io").StringIO()
                with __import__("contextlib").redirect_stderr(_x2_err):
                    out_x2 = run_x(["search", "q"], rl_path=x2_rl, runner=_burner_x,
                                   monid_runner=_monid_x(
                                       json.dumps({"error": "no balance", "error_class": "money", "billed": False},
                                                  ensure_ascii=True)),
                                   source="auto", now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(len([c for c in x_calls if c[0] != "monid"]) == 1,
                    f"(x2) the money class under auto must spend exactly one burner read: {x_calls}")
                _ck('"source": "burners-fallback"' in out_x2,
                    f"(x2) the money fallback must be labelled burners-fallback: {out_x2!r}")
                _ck(len(cos.jload(x2_rl, [])) == 1,
                    f"(x2) the money fallback must record exactly one burner slot: {cos.jload(x2_rl, [])}")
                _ck(not out_x2.startswith("refused:") and MSG_M12.format(reason="no balance") not in out_x2,
                    f"(x2) auto must never print M12 for the money class: {out_x2!r}")
                _ck(_x2_err.getvalue().strip().startswith("note: monid search failed (no balance)"),
                    f"(x2) the money fallback must print the M2-style note: {_x2_err.getvalue()!r}")
                _ck("burner read would not fix" not in out_x2 and "Monid search failed" not in out_x2,
                    f"(x2) the money class must never print M6/M4: {out_x2!r}")
                # (x2) the same class under an explicit monid source is M12, not M4, and spends no burner read
                x_calls = []
                out_x2b = run_x(["search", "q"], rl_path=tmp / "x2b-xreads.json", runner=_burner_x,
                                monid_runner=_monid_x(
                                    json.dumps({"error": "no balance", "error_class": "money", "billed": False},
                                               ensure_ascii=True)),
                                source="monid", now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(out_x2b == MSG_M12.format(reason="no balance"),
                    f"(x2) the money class under --source monid must be M12: {out_x2b!r}")

                # (x3) an unbilled transport failure still falls back exactly as today: one burner read, labelled
                x3_rl = tmp / "x3-xreads.json"
                x_calls = []
                with __import__("contextlib").redirect_stderr(__import__("io").StringIO()):
                    out_x3 = run_x(["search", "q"], rl_path=x3_rl, runner=_burner_x,
                                   monid_runner=_monid_x(
                                       json.dumps({"error": "x", "error_class": "transport", "billed": False},
                                                  ensure_ascii=True)),
                                   source="auto", now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(len([c for c in x_calls if c[0] != "monid"]) == 1,
                    f"(x3) an unbilled transport failure must spend exactly one burner read: {x_calls}")
                _ck('"source": "burners-fallback"' in out_x3,
                    f"(x3) the fallback payload must be labelled: {out_x3!r}")
                _ck(len(cos.jload(x3_rl, [])) == 1,
                    f"(x3) expected exactly one burner stamp: {cos.jload(x3_rl, [])}")

                # (x4) `--source` anywhere after the kind: the flag is stripped, never searched for
                x_calls = []
                out_x4 = run_x(["search", "--source", "burners", "coding agent"],
                               rl_path=tmp / "x4-xreads.json", runner=_burner_x, monid_runner=_monid_x(
                                   json.dumps({"left_before": None, "source": "monid", "rows": 1,
                                               "result": [{"tweet_id": "1"}]}, ensure_ascii=True)),
                               now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(x_calls == [("search", "coding agent")],
                    f"(x4) `--source burners` before the query must reach the burner stub: {x_calls}")
                _ck('"source": "burners"' in out_x4, f"(x4) the burner payload must be labelled: {out_x4!r}")

                # (x5) the same flag in the middle: `a b` reaches Monid, in order, with no flag text
                x_calls = []
                out_x5 = run_x(["search", "a", "--source", "monid", "b"],
                               rl_path=tmp / "x5-xreads.json", runner=_burner_x, monid_runner=_monid_x(
                                   json.dumps({"left_before": None, "source": "monid", "rows": 1,
                                               "result": [{"tweet_id": "1"}]}, ensure_ascii=True)),
                               now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(x_calls == [("monid", "a b")],
                    f"(x5) a mid-query `--source monid` must join the rest as `a b`: {x_calls}")
                _ck('"source": "monid"' in out_x5, f"(x5) the monid payload was mangled: {out_x5!r}")
                # (x5) a bogus inline value is never stripped: the query text keeps it and auto still runs
                x_calls = []
                with __import__("contextlib").redirect_stderr(__import__("io").StringIO()):
                    out_x5b = run_x(["search", "a", "--source=bogus", "b"],
                                    rl_path=tmp / "x5b-xreads.json", runner=_burner_x,
                                    monid_runner=_monid_x(json.dumps({"error": "x", "error_class": "transport",
                                                                      "billed": False}, ensure_ascii=True)),
                                    source="auto", now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(x_calls[0] == ("monid", "a --source=bogus b"),
                    f"(x5) an unknown --source=<v> must stay in the query text: {x_calls}")
                _ck(len([c for c in x_calls if c[0] != "monid"]) == 1,
                    f"(x5) an unknown --source=bogus must not change the mode: {x_calls}")
                _ck('"source": "burners-fallback"' in out_x5b,
                    f"(x5) the fallback payload must be labelled: {out_x5b!r}")

                # (x6) E4: a `tweet` argument monidread would reject for free must not cost a paid slot. The class and
                # the text are exactly what the real run produces (M4 with monidread's own reason), the paid runner is
                # never called, and no Monid slot is recorded.
                globals()["MONID_RL"] = tmp / "x6-monid-reads.json"
                x6_calls = []

                def _paid_x6(kind, arg):
                    x6_calls.append((kind, arg))
                    _ck(False, f"(x6) an unusable tweet argument must not reach the paid read: {kind} {arg}")

                out_x6 = run_x(["tweet", "abc", "--source", "monid"], rl_path=tmp / "x6-xreads.json",
                               runner=_burner_x, monid_runner=_paid_x6,
                               now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(out_x6 == MSG_M4.format(kind="tweet",
                                            reason="tweet read needs the numeric id or a status URL"),
                    f"(x6) a non-id tweet argument must refuse with M4, unchanged: {out_x6!r}")
                _ck(x6_calls == [], f"(x6) a non-id tweet argument spent a paid read: {x6_calls}")
                _ck(not (tmp / "x6-monid-reads.json").exists()
                    or cos.jload(tmp / "x6-monid-reads.json", []) == [],
                    f"(x6) a non-id tweet argument recorded a Monid slot: "
                    f"{cos.jload(tmp / 'x6-monid-reads.json', [])}")
                # (x6) the crash guard: the same refusal must refuse, never raise. `json.loads` runs on both the paid
                # and the free-refusal path, so a `text` bound only on the paid one turns this into an
                # UnboundLocalError, and a raise escapes selfcheck() as a traceback instead of a named FAIL.
                globals()["MONID_RL"] = tmp / "x6c-monid-reads.json"
                x6c_calls = []

                def _paid_x6c(kind, arg):
                    x6c_calls.append((kind, arg))
                    return '{"left_before": null, "source": "monid", "rows": 1, "result": {"tweet_id": "1"}}'

                try:
                    out_x6c = run_x(["tweet", "abc"], rl_path=tmp / "x6c-xreads.json", runner=_burner_x,
                                    monid_runner=_paid_x6c, source="monid",
                                    now_fn=now_fn, sleep_fn=sleep_fn)
                except Exception as _x6c_exc:  # noqa: BLE001 - the point of the case is that nothing escapes
                    out_x6c = f"raised {type(_x6c_exc).__name__}: {_x6c_exc}"
                _ck(out_x6c == MSG_M4.format(kind="tweet",
                                             reason="tweet read needs the numeric id or a status URL"),
                    f"(x6) a non-id tweet argument must refuse with M4 and never raise: {out_x6c!r}")
                _ck(x6c_calls == [], f"(x6) the crash guard spent a paid read: {x6c_calls}")
                _ck(not (tmp / "x6c-monid-reads.json").exists()
                    or cos.jload(tmp / "x6c-monid-reads.json", []) == [],
                    f"(x6) the crash guard recorded a Monid slot: "
                    f"{cos.jload(tmp / 'x6c-monid-reads.json', [])}")
                # The two argument shapes monidread accepts still cost their slot and reach the paid read.
                for ok_arg in ("1234567890", "https://x.com/someone/status/1234567890"):
                    globals()["MONID_RL"] = tmp / "x6b-monid-reads.json"
                    (tmp / "x6b-monid-reads.json").unlink(missing_ok=True)
                    x6_calls = []

                    def _paid_x6b(kind, arg):
                        x6_calls.append((kind, arg))
                        return json.dumps({"left_before": None, "source": "monid", "rows": 1,
                                           "result": {"tweet_id": "1"}}, ensure_ascii=True)

                    out_x6b = run_x(["tweet", ok_arg, "--source", "monid"],
                                    rl_path=tmp / "x6b-xreads.json", runner=_burner_x,
                                    monid_runner=_paid_x6b, now_fn=now_fn, sleep_fn=sleep_fn)
                    _ck(x6_calls == [("tweet", ok_arg)],
                        f"(x6) a readable tweet argument was refused before the read: {x6_calls}")
                    _ck(not out_x6b.startswith("refused:"),
                        f"(x6) a readable tweet argument must not be refused: {out_x6b!r}")
                    _ck(len(cos.jload(tmp / "x6b-monid-reads.json", [])) == 1,
                        f"(x6) a readable tweet argument must record its slot: "
                        f"{cos.jload(tmp / 'x6b-monid-reads.json', [])}")
            finally:
                globals()["monid_precheck"] = real_pre_x
                globals()["monid_cli_missing"] = real_missing_x
                globals()["MONID_RL"] = real_rl_x

            # (y) an empty Monid wallet falls back to the burners under `auto` (brief B5). Nothing can be charged on
            # an empty wallet, so the read is answered by exactly one burner read and the note is M7B; an explicit
            # monid source still refuses with M7; a floor that could NOT be read (M8) stays terminal everywhere,
            # because an unchecked floor could overdraw the wallet. The floor check stays free and ahead of every
            # slot, so a floor refusal records zero Monid slots and zero Monid reads.
            real_missing_y, real_rl_y = globals()["monid_cli_missing"], globals()["MONID_RL"]
            real_bal_y, real_min_y, real_reads_y = _mr.balance_usd, _mr.min_balance, _mr.MONID_READS
            try:
                globals()["monid_cli_missing"] = lambda: False
                # The real monid_precheck is left in place on purpose: the fallback decides on the class it reports,
                # so a stubbed precheck would not test the routing. Only the wallet read underneath it is stubbed.
                globals()["MONID_RL"] = tmp / "y-monid-reads.json"
                _mr.MONID_READS = tmp / "y-monid-reads-usage.json"
                _mr.min_balance = lambda env=None: 0.10
                y_burner_calls = []

                def _burner_y(kind, arg):
                    y_burner_calls.append((kind, arg))
                    return '{"left_before": null, "result": [{"id": "1"}]}'

                def _paid_y(kind, arg):
                    _ck(False, f"(y) an empty wallet must not attempt a paid monid read: {kind} {arg}")

                # (y1) auto + a balance below the floor: one burner read, one burner slot, zero Monid slots, M7B
                _mr.balance_usd = lambda env=None: 0.02
                y1_rl, y1_mrl = tmp / "y1-xreads.json", tmp / "y1-monid-reads.json"
                globals()["MONID_RL"] = y1_mrl
                y_burner_calls = []
                y1_err = __import__("io").StringIO()
                with __import__("contextlib").redirect_stderr(y1_err):
                    out_y1 = run_x(["search", "q"], rl_path=y1_rl, runner=_burner_y, monid_runner=_paid_y,
                                   source="auto", now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(len(y_burner_calls) == 1,
                    f"(y1) a balance under the floor must spend exactly one burner read: {y_burner_calls}")
                _ck(out_y1.startswith("{") and '"source": "burners-fallback"' in out_y1,
                    f"(y1) the floor fallback payload must be labelled burners-fallback: {out_y1!r}")
                _ck(len(cos.jload(y1_rl, [])) == 1,
                    f"(y1) expected exactly one burner slot: {cos.jload(y1_rl, [])}")
                _ck(not y1_mrl.exists() or cos.jload(y1_mrl, []) == [],
                    f"(y1) a floor refusal must record zero Monid slots: {cos.jload(y1_mrl, [])}")
                _ck(y1_err.getvalue().strip() == MSG_M7B.format(bal=0.02, floor=0.10),
                    f"(y1) the stderr note must be M7B: {y1_err.getvalue()!r}")
                _ck("refused:" not in y1_err.getvalue() and y1_err.getvalue().startswith("note:"),
                    f"(y1) M7B must be a note, never a refusal: {y1_err.getvalue()!r}")
                _ck("$0.02" in y1_err.getvalue() and "$0.10" in y1_err.getvalue(),
                    f"(y1) M7B must show both amounts at 2 decimals: {y1_err.getvalue()!r}")

                # (y2) the same balance under an explicit monid source: M7, nothing spent at all
                y2_rl, y2_mrl = tmp / "y2-xreads.json", tmp / "y2-monid-reads.json"
                globals()["MONID_RL"] = y2_mrl
                y_burner_calls = []
                out_y2 = run_x(["search", "q"], rl_path=y2_rl, runner=_burner_y, monid_runner=_paid_y,
                               source="monid", now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(out_y2 == MSG_M7.format(bal=0.02, floor=0.10),
                    f"(y2) --source monid under the floor must be M7, unchanged: {out_y2!r}")
                _ck(y_burner_calls == [] and not y2_rl.exists(),
                    f"(y2) M7 under monid spent a burner read: {y_burner_calls}")
                _ck(not y2_mrl.exists() or cos.jload(y2_mrl, []) == [],
                    f"(y2) M7 under monid recorded a Monid slot: {cos.jload(y2_mrl, [])}")

                # (y3) an unreadable balance is terminal everywhere: M8, no burner read, no slot, no paid attempt
                for y3_mode in ("auto", "monid"):
                    _mr.balance_usd = lambda env=None: None
                    y3_rl, y3_mrl = tmp / f"y3-{y3_mode}-xreads.json", tmp / f"y3-{y3_mode}-monid-reads.json"
                    globals()["MONID_RL"] = y3_mrl
                    y_burner_calls = []
                    out_y3 = run_x(["search", "q"], rl_path=y3_rl, runner=_burner_y, monid_runner=_paid_y,
                                   source=y3_mode, now_fn=now_fn, sleep_fn=sleep_fn)
                    _ck(out_y3 == MSG_M8.format(floor=0.10),
                        f"(y3) an unchecked floor must stay M8 under {y3_mode}: {out_y3!r}")
                    _ck(y_burner_calls == [] and not y3_rl.exists(),
                        f"(y3) an unreadable balance spent a burner read under {y3_mode}: {y_burner_calls}")
                    _ck(not y3_mrl.exists() or cos.jload(y3_mrl, []) == [],
                        f"(y3) an unreadable balance recorded a Monid slot under {y3_mode}")

                # (y4) the monidread money class means the same thing: fall back under auto, refuse under monid
                _mr.balance_usd = lambda env=None: 5.0
                y4_rl, y4_mrl = tmp / "y4-xreads.json", tmp / "y4-monid-reads.json"
                globals()["MONID_RL"] = y4_mrl
                y_burner_calls = []

                def _money_y(kind, arg):
                    return json.dumps({"error": "no balance", "error_class": "money", "billed": False},
                                      ensure_ascii=True)

                with __import__("contextlib").redirect_stderr(__import__("io").StringIO()):
                    out_y4 = run_x(["search", "q"], rl_path=y4_rl, runner=_burner_y, monid_runner=_money_y,
                                   source="auto", now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(len(y_burner_calls) == 1 and '"source": "burners-fallback"' in out_y4,
                    f"(y4) the money class must fall back to one burner read under auto: {y_burner_calls} {out_y4!r}")
                _ck(len(cos.jload(y4_rl, [])) == 1,
                    f"(y4) the money fallback must record exactly one burner slot: {cos.jload(y4_rl, [])}")
                y_burner_calls = []
                out_y4b = run_x(["search", "q"], rl_path=tmp / "y4b-xreads.json", runner=_burner_y,
                                monid_runner=_money_y, source="monid", now_fn=now_fn, sleep_fn=sleep_fn)
                _ck(out_y4b == MSG_M12.format(reason="no balance"),
                    f"(y4) the money class under --source monid must refuse with M12: {out_y4b!r}")
                _ck(y_burner_calls == [],
                    f"(y4) M12 under monid spent a burner read: {y_burner_calls}")

                # (z) `billed` fails CLOSED: only a clearly false value lets a read fall back. Every other shape
                # (`"true"`, 1, a dict, a list, 2.5, `" TRUE "`) counts as billed, so a payload we do not
                # understand can never spend a second paid read. `False`, `None`, 0, `"false"` and `""` are
                # unbilled and fall back exactly as before, and a missing key is passed as None, so an older
                # payload stays unbilled.
                for shape, want_billed in [(True, True), ("true", True), (" TRUE ", True), (1, True),
                                           (2.5, True), ({"value": True}, True), ([1], True),
                                           (False, False), (None, False), (0, False), (0.0, False),
                                           ("false", False), ("", False)]:
                    _ck(_billed_true(shape) is want_billed,
                        f"(z) billed {shape!r} was read as {_billed_true(shape)!r}, want {want_billed!r}")
                for _zi, shape in enumerate(("true", 1, {"value": True}, [1])):
                    z_rl = tmp / f"z{_zi}-xreads.json"
                    globals()["MONID_RL"] = tmp / f"z{_zi}-monid-reads.json"
                    y_burner_calls = []
                    with __import__("contextlib").redirect_stderr(__import__("io").StringIO()):
                        out_z = run_x(["search", "q"], rl_path=z_rl, runner=_burner_y,
                                      monid_runner=lambda kind, arg, b=shape: json.dumps(
                                          {"error": "boom", "error_class": "transport", "billed": b},
                                          ensure_ascii=True),
                                      source="auto", now_fn=now_fn, sleep_fn=sleep_fn)
                    _ck(y_burner_calls == [],
                        f"(z) a billed {shape!r} run spun the burner lane: {y_burner_calls}")
                    _ck(not z_rl.exists() or cos.jload(z_rl, []) == [],
                        f"(z) a billed {shape!r} run recorded a burner slot: {cos.jload(z_rl, [])}")
                    _ck(out_z.startswith("refused:") and "already billed" in out_z,
                        f"(z) a billed {shape!r} run must refuse with M6 and say it was billed: {out_z!r}")
            finally:
                globals()["monid_cli_missing"] = real_missing_y
                globals()["MONID_RL"] = real_rl_y
                _mr.balance_usd, _mr.min_balance, _mr.MONID_READS = real_bal_y, real_min_y, real_reads_y
    except AssertionError as e:
        print(f"cosctl selfcheck: FAIL ({e})")
        return 1
    finally:
        if saved_source is None:
            os.environ.pop("COS_XREAD_SOURCE", None)
        else:
            os.environ["COS_XREAD_SOURCE"] = saved_source
        for _k_mn, _v_mn in saved_monid_env.items():
            if _v_mn is None:
                os.environ.pop(_k_mn, None)
            else:
                os.environ[_k_mn] = _v_mn

    # Derive the count from the case markers in this function so it can never drift from the real coverage.
    import inspect as _inspect
    import re as _re
    _src = _inspect.getsource(selfcheck)
    _cases = {m for m in _re.findall(r"^\s*#\s*\(([a-z])\)", _src, _re.M)}
    print(f"cosctl selfcheck: OK ({len(_cases)} checks)")
    return 0


# --- cos84: parallel Redraft threads ------------------------------------------------------------------------
TAG_RE = __import__("re").compile(r"redraft-\d+-\d{8}-\d{6}(?:-\d+)?")
DID_RE = re.compile(r"^[Dd]([1-9][0-9]*)$")
V2_SIGNALS = ("blind_judge", "angles_tested", "hooks_tested", "wave_caught")
LEGACY_SIGNALS = ("topic_source", "cta", "replaces_idea_id", "redraft_token")
WHY_IDEA = re.compile(r"^(?:Repurpose of @\w+ \d+|Experiment from @\w+ \d+|Quote of @\w+ \d+|No source post|"
                      r"Repackage of @\w+ \d+|Wave from @\w+ \d+)", re.I)
VISUAL_FMT = re.compile(r"image|graphic|carousel|chart|visual|how-cooked", re.I)
COOKED = re.compile(r"how cooked (?:is|are) your\b", re.I)
GROK_BOT = re.compile(r"\bgrok\s+bot\b", re.I)
_LEGACY_CHECK_OVERRIDE = None
_ID_LOCK_HELD = threading.local()


@contextlib.contextmanager
def _idea_cli_lock(canon):
    held = getattr(_ID_LOCK_HELD, "held", None)
    if held is None:
        held = set()
        _ID_LOCK_HELD.held = held
    if canon in held:
        yield
        return
    with cos.flock(cos.RDIR / "locks" / f"idea-cli-{canon}.lock"):
        held.add(canon)
        try:
            yield
        finally:
            held.discard(canon)


def _canon_did(did):
    m = DID_RE.fullmatch(str(did or "").strip())
    if not m:
        raise ValueError(f"draft id must look like D<number> (got {did!r})")
    return "D" + m.group(1)


def draft_mode(d):
    if not isinstance(d, dict):
        raise ValueError("draft must be an object")
    if "idea_version" in d:
        iv = d.get("idea_version")
        if isinstance(iv, bool) or not isinstance(iv, int) or iv != 2:
            raise ValueError("invalid idea_version (only top-level 2 is supported)")
        return "v2"
    if any(k in d for k in V2_SIGNALS):
        return "v2"
    if any(k in d for k in LEGACY_SIGNALS) or WHY_IDEA.match(str(d.get("why") or "").strip()):
        return "legacy"
    return "post"


def _v2_format_problem(d, mode=None):
    mode = mode or draft_mode(d)
    if mode != "v2":
        return None
    df = d.get("dashboard_format")
    if df is None or df == "":
        return None
    if str(df) != str(d.get("format") or ""):
        return "dashboard_format cannot override the locked v2 format"
    return None


def visual_needed(d):
    fmt = str(d.get("format") or "")
    if VISUAL_FMT.search(fmt):
        return True
    if d.get("image_path") or d.get("media") or d.get("image_text") or d.get("graphic"):
        return True
    if d.get("how_cooked") or d.get("how-cooked") or d.get("chart") or d.get("map"):
        return True
    for k, v in d.items():
        if str(k).endswith("_note") and v and re.search(r"chart|map", str(v), re.I):
            return True
    text = str(d.get("text") or d.get("draft") or "")
    return bool(COOKED.search(text) or GROK_BOT.search(text))


MEDIA_NAME_RE = re.compile(r"[0-9a-f]{32}\.(?:png|jpe?g|webp)")


def _open_trusted_dir(path, *, create=False):
    """Open an absolute dir without following symlinks; None when missing (unless create)."""
    path = Path(path)
    if not path.is_absolute():
        path = Path(cos.DIR) / path
    parts = [x for x in path.parts if x and x != os.sep]
    fd = os.open(os.sep, os.O_RDONLY | _O_DIRECTORY | _O_CLOEXEC)
    try:
        for part in parts:
            try:
                nfd = os.open(part, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=fd)
            except FileNotFoundError:
                if not create:
                    os.close(fd)
                    return None
                try:
                    os.mkdir(part, 0o700, dir_fd=fd)
                except FileExistsError:
                    pass
                nfd = os.open(part, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=fd)
            os.close(fd)
            fd = nfd
        out, fd = fd, None
        return out
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass


def _resolve_asset_path(value, *, key):
    root = Path(cos.DIR).resolve()
    raw = Path(str(value).strip()).expanduser()
    joined = raw if raw.is_absolute() else root / raw
    lexical = Path(os.path.normpath(str(joined)))
    if not raw.is_absolute():
        try:
            common = os.path.commonpath([str(root), str(lexical)])
        except ValueError:
            raise ValueError(f"{key} escapes the project root") from None
        if common != str(root):
            raise ValueError(f"{key} escapes the project root")
    if os.path.realpath(str(joined)) != str(lexical):
        raise ValueError(f"{key} must not use symlinks")
    return lexical


def _canon_asset_fields(obj):
    out = dict(obj)
    for key in ("image_path", "media"):
        val = out.get(key)
        if not isinstance(val, str) or not val.strip():
            continue
        if key == "media" and MEDIA_NAME_RE.fullmatch(val.strip()):
            continue
        out[key] = str(_resolve_asset_path(val, key=key))
    return out


def _local_image_problem(d):
    ip = d.get("image_path")
    if not isinstance(ip, str) or not ip.strip():
        return "v2 visual card requires image_path to an existing local image"
    try:
        p = _resolve_asset_path(ip, key="image_path")
    except ValueError as e:
        return f"v2 visual card image_path is invalid: {e}"
    try:
        if not p.is_file() or not os.access(str(p), os.R_OK):
            return f"v2 visual card image_path is not a readable local file: {ip}"
    except OSError:
        return f"v2 visual card image_path is not a readable local file: {ip}"
    return None


def _receipt_dir():
    return Path(cos.DIR) / "state" / "gate"


def _receipt_path(canon):
    return _receipt_dir() / f"{canon}.ok"


def _write_locked_file(dir_path, name, data, *, mode=0o600):
    gd = _open_trusted_dir(dir_path, create=True)
    tmp = f".{name}.{os.getpid()}.{os.urandom(4).hex()}.tmp"
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_CLOEXEC, mode, dir_fd=gd)
        try:
            os.fchmod(fd, mode)
            with os.fdopen(fd, "wb") as f:
                fd = None
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
        finally:
            if fd is not None:
                os.close(fd)
        try:
            st = os.lstat(name, dir_fd=gd)
        except FileNotFoundError:
            st = None
        if st is not None and not stat.S_ISREG(st.st_mode):
            raise OSError("untrusted target file")
        os.replace(tmp, name, src_dir_fd=gd, dst_dir_fd=gd)
        tmp = None
    finally:
        if tmp is not None:
            try:
                os.unlink(tmp, dir_fd=gd)
            except OSError:
                pass
        os.close(gd)


def _read_trusted_file(dir_path, name):
    gd = _open_trusted_dir(dir_path, create=False)
    if gd is None:
        raise FileNotFoundError(name)
    try:
        ffd = os.open(name, os.O_RDONLY | os.O_NONBLOCK | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=gd)
        try:
            st = os.fstat(ffd)
            if not stat.S_ISREG(st.st_mode):
                raise OSError("not a regular file")
            chunks = []
            while True:
                b = os.read(ffd, 65536)
                if not b:
                    break
                chunks.append(b)
            return b"".join(chunks)
        finally:
            os.close(ffd)
    finally:
        os.close(gd)


def _receipt_matches(path, draft):
    path = Path(path)
    try:
        data = _read_trusted_file(path.parent, path.name)
        gh.verify(draft, path.parent)
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return data == gh.draft_hash(draft).encode("utf-8") + b"\n"


def _invalidate_receipt(canon):
    gd = _open_trusted_dir(_receipt_dir(), create=False)
    if gd is None:
        return
    try:
        for ext in ("ok", "gate_a.json", "gate_b.json", "gate_c.json"):
            try:
                os.unlink(f"{canon}.{ext}", dir_fd=gd)
            except FileNotFoundError:
                continue
    finally:
        os.close(gd)


def _publish_receipt(canon, content, extension="ok"):
    gd = _open_trusted_dir(_receipt_dir(), create=True)
    name = f"{canon}.{extension}"
    tmp = f".{name}.{os.getpid()}.{os.urandom(6).hex()}.tmp"
    try:
        try:
            st = os.lstat(name, dir_fd=gd)
        except FileNotFoundError:
            st = None
        if st is not None and not stat.S_ISREG(st.st_mode):
            raise OSError("untrusted gate receipt target")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_CLOEXEC, 0o600, dir_fd=gd)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "wb") as f:
                fd = None
                f.write(content.encode("utf-8"))
                f.flush()
                os.fsync(f.fileno())
        finally:
            if fd is not None:
                os.close(fd)
        os.replace(tmp, name, src_dir_fd=gd, dst_dir_fd=gd)
        tmp = None
    finally:
        if tmp is not None:
            try:
                os.unlink(tmp, dir_fd=gd)
            except OSError:
                pass
        os.close(gd)


def _draft_by_id(canon, *, rows=None):
    if rows is None:
        rows = cos.jload(cos.DRAFTS, [])
    for x in rows:
        if not isinstance(x, dict):
            continue
        try:
            xid = _canon_did(x.get("id"))
        except ValueError:
            continue
        if xid == canon:
            return x
    return None


def _write_gate_in(canon, d):
    item = _canon_asset_fields(d)
    txt = d.get("text") if d.get("text") is not None else d.get("draft")
    txt = "" if txt is None else str(txt)
    item["id"] = canon
    item["text"] = txt
    item["draft"] = txt
    gate_in = Path(cos.DIR) / "state" / "gate-in"
    path = gate_in / f"{canon}.json"
    data = json.dumps({"items": [item]}, indent=1, ensure_ascii=False, allow_nan=False).encode("utf-8")
    _write_locked_file(gate_in, path.name, data)
    return item, path


def _gate_file(did):
    try:
        canon = _canon_did(did)
    except ValueError:
        return None, None
    d = _draft_by_id(canon)
    if d is None:
        return None, None
    _item, path = _write_gate_in(canon, d)
    return d, path


def _reject_json_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


def _reject_json_float(value):
    try:
        num = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"invalid JSON number: {value}") from None
    if not math.isfinite(num):
        raise ValueError(f"nonfinite JSON number: {value}")
    return num


def _load_json_strict(path):
    raw = Path(path).read_text(encoding="utf-8")
    return json.loads(raw, parse_constant=_reject_json_constant, parse_float=_reject_json_float)


def _item_from_file(path, *, require_text=True):
    obj = _load_json_strict(path)
    if not isinstance(obj, dict):
        raise ValueError("the file must hold one draft object (or {items:[one]}) with a text")
    if "postlab_import" in obj:
        raise ValueError("Post Lab v6 import metadata is server-managed")
    if "items" in obj:
        if "postlab_v6" in obj:
            raise ValueError("Post Lab v6 marker must be on the draft item")
        items = obj.get("items")
        if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
            raise ValueError("the file must hold exactly one draft object (or {items:[one]})")
        obj = items[0]
        if "postlab_import" in obj:
            raise ValueError("Post Lab v6 import metadata is server-managed")
    if "postlab_v6" in obj and obj["postlab_v6"] is not True:
        raise ValueError("Invalid Post Lab v6 marker")
    has_text, has_draft = "text" in obj, "draft" in obj
    if has_text and has_draft and obj.get("text") != obj.get("draft"):
        raise ValueError("supplied text and draft disagree")
    text = None
    if has_text and obj.get("text") is not None:
        text = obj.get("text")
    elif has_draft and obj.get("draft") is not None:
        text = obj.get("draft")
    if has_text or has_draft:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a nonblank string")
    elif require_text:
        raise ValueError("the file must hold one draft object (or {items:[one]}) with a text")
    obj = dict(obj)
    if "replaces_idea_id" in obj:
        rid = obj.get("replaces_idea_id")
        if isinstance(rid, bool) or not isinstance(rid, int) or rid <= 0:
            raise ValueError("replaces_idea_id must be a positive integer")
    if text is not None:
        if has_text:
            obj["text"] = text
        if has_draft:
            obj["draft"] = text
    if text is not None and "text" not in obj:
        obj["text"] = text
    for k in ("id", "pushed", "saved", "accepted_ext_id"):
        obj.pop(k, None)
    mode = draft_mode(obj)
    prob = _v2_format_problem(obj, mode)
    if prob:
        raise ValueError(prob)
    return obj


def _prepare_add_item(item):
    item = dict(item)
    mode = draft_mode(item)
    if mode in ("v2", "legacy"):
        item["idea_version"] = 2
    prob = _v2_format_problem(item, draft_mode(item))
    if prob:
        raise ValueError(prob)
    return _canon_asset_fields(item)


def add_draft_cmd(path):
    try:
        item = _prepare_add_item(_item_from_file(path))
    except (OSError, ValueError, json.JSONDecodeError) as e:
        return 2, f"add-draft failed: {e}"
    try:
        did = cos.add_draft(item)
    except ValueError as e:
        return 2, f"add-draft failed: {e}"
    except OSError:
        return 1, "add-draft failed: could not save draft (locked write failed)"
    canon = did
    with _idea_cli_lock(canon):
        d = _draft_by_id(canon)
        if d is None:
            gate_path = Path(cos.DIR) / "state" / "gate-in" / f"{canon}.json"
        else:
            try:
                _item, gate_path = _write_gate_in(canon, d)
            except OSError:
                return 1, f"add-draft failed: could not write gate input for {canon}"
    return 0, f"{did} saved (unique id, locked). Gate input: {gate_path}. Next: cosctl.py gate {did}"


def update_draft_cmd(did, path):
    try:
        canon = _canon_did(did)
    except ValueError as e:
        return 2, f"update-draft failed: {e}"
    try:
        item = _item_from_file(path, require_text=False)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        return 2, f"update-draft failed: {e}"
    with _idea_cli_lock(canon):
        existing = _draft_by_id(canon)
        if existing is None:
            return 1, f"No draft {canon}."
        if os.path.lexists(cos.reservation(existing)):
            return 1, f"Delivery reserved. Run python3 cosctl.py delivery-status {canon}."
        if existing.get("pushed"):
            return 1, f"{existing.get('id', canon)} is already pushed; make a new draft instead."
        try:
            existing_mode = draft_mode(existing)
        except ValueError as e:
            return 1, f"update-draft failed: {e}"
        old_idea = existing.get("replaces_idea_id")
        old_tok = existing.get("redraft_token")
        if "replaces_idea_id" in item:
            if old_idea is not None and item.get("replaces_idea_id") != old_idea:
                return 1, "update-draft failed: replaces_idea_id cannot be changed"
        if "redraft_token" in item:
            if old_tok not in (None, "") and item.get("redraft_token") != old_tok:
                return 1, "update-draft failed: redraft_token cannot be changed"
        if "replaces_idea_id" in item and not item.get("redraft_token"):
            if old_idea is None:
                claim = {}
            elif isinstance(old_idea, bool):
                return 1, "update-draft failed: saved replaces_idea_id is not a valid idea id"
            else:
                try:
                    old_id = int(old_idea)
                except (ValueError, TypeError):
                    return 1, "update-draft failed: saved replaces_idea_id is not a valid idea id"
                if old_id <= 0:
                    return 1, "update-draft failed: saved replaces_idea_id is not a valid idea id"
                claim = cos.idea_claim(old_id)
            claim = claim or {}
            if old_tok not in (None, "") or claim.get("token"):
                return 1, "update-draft failed: replacement update needs the saved redraft_token"
        if existing.get("original_format") not in (None, ""):
            item["original_format"] = existing["original_format"]
        if existing.get("archetype") is not None:
            item["archetype"] = existing["archetype"]
        merged = dict(existing)
        merged.update(item)
        if "text" not in merged and "draft" in merged:
            merged["text"] = merged.get("draft")
        if "draft" in existing or "draft" in item:
            item["draft"] = merged.get("text")
            merged["draft"] = merged.get("text")
        try:
            merged = _canon_asset_fields(merged)
        except ValueError as e:
            return 1, f"update-draft failed: {e}"
        try:
            merged_mode = draft_mode(merged)
        except ValueError as e:
            return 1, f"update-draft failed: {e}"
        if merged_mode == "v2":
            merged["idea_version"] = 2
            merged_mode = draft_mode(merged)
        elif existing_mode == "post" and merged_mode != "post":
            merged["idea_version"] = 2
            merged_mode = draft_mode(merged)
        prob = _v2_format_problem(merged, merged_mode)
        if prob:
            return 1, f"update-draft failed: {prob}"
        fields = {k: v for k, v in merged.items() if k not in ("id", "pushed", "saved", "accepted_ext_id")}
        try:
            ok, msg = cos.update_draft(canon, fields)
        except ValueError as e:
            return 1, f"update-draft failed: {e}"
        if not ok:
            return 1, msg
        try:
            _invalidate_receipt(canon)
        except OSError:
            return 1, f"update-draft failed: could not invalidate the gate receipt for {canon}"
        d = _draft_by_id(canon)
        if d is not None:
            try:
                _write_gate_in(canon, d)
            except OSError:
                return 1, f"update-draft failed: could not write gate input for {canon}"
        return 0, f"{canon} updated. Next: cosctl.py gate {canon}"


def _trusted_output_dir(value):
    p = Path(value)
    if not p.is_absolute():
        p = Path(cos.DIR) / p
    lexical = Path(os.path.normpath(str(p)))
    if os.path.realpath(str(p)) != str(lexical):
        raise ValueError("output directory must not be or use a symlink")
    return lexical


def gate_steps(d, path, receipt_dir):
    draft_mode(d)
    py = sys.executable
    pth = Path(path)
    if not pth.is_absolute():
        pth = Path(os.path.normpath(str(Path(cos.DIR) / pth)))
    rd = _trusted_output_dir(receipt_dir)
    if not pth.is_absolute():
        pth = Path(cos.DIR) / pth
    steps = []
    steps.append(("lint-ideas", [py, "rules/ideas/lint-ideas.py", str(pth), "--gate-dir", str(rd), "--gate-a-only"]))
    steps.append(("lint-drafts", [py, "rules/reply-bot/lint-drafts.py", str(pth)]))
    if visual_needed(d):
        steps.append(("lint-images", [py, "rules/images/lint-images.py", str(pth)]))
    return steps


def _proc_output(r):
    parts = []
    for attr in ("stdout", "stderr"):
        v = getattr(r, attr, None)
        if isinstance(v, bytes):
            v = v.decode("utf-8", "replace")
        if v:
            parts.append(str(v))
    return "\n".join(parts).strip()


def _run_step(name, argv, runner):
    try:
        r = runner(argv)
    except subprocess.TimeoutExpired:
        return f"{name}: FAIL\ntimed out", 1
    except Exception as e:  # noqa: BLE001
        return f"{name}: FAIL\ncould not run: {e}", 1
    if r is None or not hasattr(r, "returncode"):
        return f"{name}: FAIL\nmissing result", 1
    rc = r.returncode
    if isinstance(rc, bool) or not isinstance(rc, int):
        return f"{name}: FAIL\nmissing return code", 1
    out = _proc_output(r)
    if rc == 0:
        stdout = getattr(r, "stdout", None)
        if isinstance(stdout, bytes):
            stdout = stdout.decode("utf-8", "replace")
        if not str(stdout or "").strip():
            return f"{name}: FAIL\nvalidator exited 0 with no success output", 1
        return f"{name}: OK", 0
    return f"{name}: FAIL" + (f"\n{out[:900]}" if out else "\n(no output)"), 1


def _load_py_module(relpath, name):
    import importlib.util
    p = Path(PROJECT_ROOT) / relpath
    if p.is_symlink() or os.path.realpath(str(p)) != os.path.normpath(str(p)):
        raise RuntimeError(f"refusing symlinked validator module {relpath}")
    spec = importlib.util.spec_from_file_location(name, p)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {relpath}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _legacy_check(item, path):
    checker = _LEGACY_CHECK_OVERRIDE
    if checker is None:
        mod = _load_py_module("rules/ideas/lint-ideas.py", "cosctl_lint_ideas")
        checker = getattr(mod, "check_legacy_saved", None)
        ld = _load_py_module("rules/reply-bot/lint-drafts.py", "cosctl_lint_drafts")
    else:
        ld = None
    if not callable(checker):
        return ["legacy idea checker check_legacy_saved is unavailable"]
    try:
        fs = checker(dict(item), ld, Path(path))
    except Exception as e:  # noqa: BLE001
        return [f"legacy idea check failed to run: {e}"]
    if not isinstance(fs, (list, tuple)):
        return ["legacy idea check returned an invalid result"]
    return [str(x) for x in fs]


def _default_runner(argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=120, cwd=str(cos.DIR))


def _gate_early_fail(canon, verify_only, line):
    if verify_only:
        try:
            _invalidate_receipt(canon)
        except OSError:
            line += f"\nreceipt: FAIL\ncould not invalidate the gate receipt for {canon}"
    return 1, line + f"\nGATE FAIL for {canon} (push only on PASS: cosctl.py push {canon} --approved-by-ali)"


def _gate_unlocked(canon, runner=None, *, verify_only=False):
    rows = cos.jload(cos.DRAFTS, [])
    d = _draft_by_id(canon, rows=rows)
    if d is not None and (postlab_v6._seed(d) is not None or (
            d.get("postlab_v6") is True and postlab_v6._claims_v6_confirmation(d))):
        # Both gate modes can invalidate receipts on failure.
        return 1, f"postlab-v6: FAIL\nGATE FAIL for {canon}: confirmed delivery has immutable gate receipts."
    if not verify_only:
        try:
            _invalidate_receipt(canon)
        except OSError:
            return 1, (f"receipt: FAIL\ncould not invalidate the gate receipt for {canon}\n"
                       f"GATE FAIL for {canon} (push only on PASS: cosctl.py push {canon} --approved-by-ali)")
    runner = runner or _default_runner
    if d is None:
        return _gate_early_fail(canon, verify_only, f"draft: FAIL\nNo draft {canon}.")
    try:
        cos._validate_saved_route(d, rows)
        postlab_v6.check(d, now=datetime.now(timezone.utc))
    except ValueError as e:
        return _gate_early_fail(canon, verify_only, f"postlab-v6: FAIL\n{e}")
    try:
        mode = draft_mode(d)
    except ValueError as e:
        return _gate_early_fail(canon, verify_only, f"mode: FAIL\n{e}")
    prob = _v2_format_problem(d, mode)
    if prob:
        return _gate_early_fail(canon, verify_only, f"format: FAIL\n{prob}")
    try:
        item = _canon_asset_fields(d)
    except ValueError as e:
        return _gate_early_fail(canon, verify_only, f"image-path: FAIL\n{e}")
    txt = d.get("text") if d.get("text") is not None else d.get("draft")
    txt = "" if txt is None else str(txt)
    item["id"] = canon
    item["text"] = txt
    item["draft"] = txt
    lines, bad = [], 0
    with tempfile.TemporaryDirectory(prefix="cos-gate-") as td:
        try:
            base = _trusted_output_dir(td)
            in_dir, rec_dir = base / "input", base / "receipts"
            for sub in (in_dir, rec_dir):
                os.mkdir(sub, 0o700)
                os.chmod(sub, 0o700)
            in_dir = _trusted_output_dir(in_dir)
            rec_dir = _trusted_output_dir(rec_dir)
        except (ValueError, OSError) as e:
            return _gate_early_fail(canon, verify_only, f"output-dir: FAIL\n{e}")
        snap_name = f"{canon}.json"
        snap_bytes = json.dumps({"items": [item]}, indent=1, ensure_ascii=False, allow_nan=False).encode("utf-8")
        snap_path = in_dir / snap_name
        try:
            _write_locked_file(in_dir, snap_name, snap_bytes, mode=0o600)
        except OSError:
            return _gate_early_fail(canon, verify_only, "snapshot: FAIL\ncould not write the private gate snapshot")
        if visual_needed(d):
            imgprob = _local_image_problem(d)
            if imgprob:
                lines.append(f"image-path: FAIL\n{imgprob}")
                bad += 1
        for name, argv in gate_steps(d, snap_path, rec_dir):
            line, step_bad = _run_step(name, argv, runner)
            lines.append(line)
            bad += step_bad
        if mode == "legacy":
            try:
                fs = _legacy_check(item, snap_path)
            except Exception as e:  # noqa: BLE001
                fs = [f"legacy idea check could not load: {e}"]
            fs = list(dict.fromkeys(str(x) for x in fs if str(x).strip()))
            if fs:
                lines.append("legacy-idea: FAIL\n" + "\n".join(fs)[:900])
                bad += 1
            else:
                lines.append("legacy-idea: OK")
        try:
            snap_after = _read_trusted_file(in_dir, snap_name)
        except OSError:
            snap_after = None
        if snap_after != snap_bytes:
            lines.append("snapshot: FAIL\nthe gate snapshot bytes changed while validators were running")
            bad += 1
        want = gh.draft_hash(item) + "\n"
        if bad == 0:
            try:
                gh.verify(item, rec_dir, "a")
                if verify_only:
                    gh.verify(item, _receipt_dir(), marker=True)
                else:
                    if not post_gate.review(item, rec_dir):
                        raise ValueError("review failed")
                    gh.verify(item, rec_dir)
                lines.append("Gates A, B and C passed")
            except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.TimeoutExpired) as exc:
                lines.append(f"receipt: FAIL\n{exc}")
                bad += 1
        if not verify_only and (not bad or (rec_dir / f"{canon}.gate_b.json").exists()):
            try:
                for stage in "abc":
                    ext = f"gate_{stage}.json"
                    if (rec_dir / f"{canon}.{ext}").exists():
                        _publish_receipt(canon, _read_trusted_file(rec_dir, f"{canon}.{ext}").decode(), ext)
            except OSError:
                lines.append("receipt: FAIL publishing review evidence")
                bad += 1
        if bad == 0:
            cur = _draft_by_id(canon)
            if cur is None or cur != d:
                lines.append("snapshot: FAIL\nthe saved draft changed while the gate was running")
                bad += 1
        if bad == 0 and not verify_only:
            try:
                _publish_receipt(canon, want)
            except OSError:
                lines.append(f"receipt: FAIL\ncould not publish gate receipt for {canon}")
                bad += 1
        if bad and verify_only:
            try:
                _invalidate_receipt(canon)
            except OSError:
                lines.append(f"receipt: FAIL\ncould not invalidate the gate receipt for {canon}")
        if MANUAL_REVIEW_MODE and not verify_only:
            lines.append("Manual review active. Hold for Ali in chat before dashboard push.")
        lines.append(f"GATE {'PASS' if not bad else 'FAIL'} for {canon} (push only on PASS: cosctl.py push {canon} --approved-by-ali)")
        return (1 if bad else 0), "\n".join(lines)


def gate_locked(did, runner=None, *, verify_only=False):
    try:
        canon = _canon_did(did)
    except ValueError as e:
        return 2, f"Invalid draft id: {e}"
    runner = runner or _default_runner
    with _idea_cli_lock(canon):
        return _gate_unlocked(canon, runner=runner, verify_only=verify_only)


def gate_cmd(did, runner=None):
    rc, log = gate_locked(did, runner=runner)
    if not rc and MANUAL_REVIEW_MODE:
        d = _draft_by_id(_canon_did(did)) or {}
        tag, target = d.get("redraft_token"), d.get("replaces_idea_id")
        if target and isinstance(tag, str) and TAG_RE.fullmatch(tag):
            with cos.flock(cos.RDIR / "locks" / f"idea-{target}.lock"):
                claim = cos.idea_claim(target) or {}
                if claim.get("token") == tag and claim.get("state") == "open":
                    cos.jsave(cos.RDIR / "awaiting" / f"{tag}.json", {"idea_id": target})
    return rc, log


def _sanitize_push_outcome(canon, out):
    D = cos.Delivery
    messages = {
        D.ACCEPTED: (0, f"{canon} pushed to the dashboard."),
        D.COMPLETE: (0, f"{canon} was already pushed to the dashboard."),
        D.PENDING: (3, f"{canon} unconfirmed. Run python3 cosctl.py delivery-status {canon}."),
        D.CONFLICT: (1, f"{canon} delivery evidence conflict. Investigate before retrying."),
        D.OWNER_CHANGED: (1, f"{canon} committed but claim ownership changed. Do not resend."),
        D.SUPERSEDED: (1, f"Refused: {canon} is superseded or already replaced."),
        D.QUEUED: (1, f"Refused: {canon} has an active queue entry."),
        D.REJECTED: (1, f"Dashboard rejected {canon}."),
        D.REFUSED: (1, f"Refused: {canon} has no eligible delivery."),
    }
    return messages[out] if isinstance(out, D) else (1, f"Push failed for {canon}.")


def _dispatch(canon, d, push=None, reconcile=False):
    try:
        result = cos._deliver_draft(canon, reconcile_only=True) if reconcile else (push or cos._deliver_draft)(canon)
    except Exception:
        result = cos.Delivery.PENDING if os.path.lexists(cos.reservation(d)) else cos.Delivery.REFUSED
    return _sanitize_push_outcome(canon, result)


def delivery_status_cmd(did):
    try:
        canon = _canon_did(did)
    except ValueError:
        return 2, "usage: cosctl.py delivery-status D3"
    with _idea_cli_lock(canon):
        d = _draft_by_id(canon)
        if not d:
            return 1, f"No draft {canon}."
        return _dispatch(canon, d, reconcile=True)


def push_cmd(did, runner=None, push=None, *, approved_by_ali=False):
    if MANUAL_REVIEW_MODE and approved_by_ali is not True:
        return 1, ("Refused: MANUAL_REVIEW_MODE is active (Option B auto-push paused). "
                   "Get Ali's chat approval and run cosctl.py push <D#> --approved-by-ali.")
    try:
        canon = _canon_did(did)
    except ValueError as e:
        return 2, f"Invalid draft id: {e}"
    with _idea_cli_lock(canon):
        d = _draft_by_id(canon)
        if d is None:
            return 1, f"No draft {canon}."
        if os.path.lexists(cos.reservation(d)):
            return _dispatch(canon, d, reconcile=True)
        if d.get("pushed"):
            return 0, f"{canon} was already pushed to the dashboard."
        marker = _receipt_path(canon)
        if not _receipt_matches(marker, d):
            try:
                _invalidate_receipt(canon)
            except OSError:
                return 1, f"Refused: {canon} has no passing gate and its stale receipt could not be cleared."
            return 1, (f"Refused: {canon} has no passing gate for its current text. Run "
                       f"cosctl.py gate {canon} first (POST-ROUTER.md).")
        try:
            mode = draft_mode(d)
        except ValueError:
            try:
                _invalidate_receipt(canon)
            except OSError:
                return 1, f"Refused: {canon} has an invalid idea version and its receipt could not be cleared."
            return 1, f"Refused: {canon} has an invalid idea version."
        prob = _v2_format_problem(d, mode)
        if prob:
            try:
                _invalidate_receipt(canon)
            except OSError:
                return 1, f"Refused: {canon}: {prob} and its receipt could not be cleared."
            return 1, f"Refused: {canon}: {prob}."
        rc, txt = gate_locked(canon, runner=runner, verify_only=True)
        if rc != 0:
            try:
                _invalidate_receipt(canon)
            except OSError:
                return 1, f"Refused: {canon} failed the gate re-check and its receipt could not be cleared.\n{txt}"
            return 1, f"Refused: {canon} failed the gate re-check before push.\n{txt}"
        d2 = _draft_by_id(canon)
        if d2 is None or not _receipt_matches(_receipt_path(canon), d2):
            try:
                _invalidate_receipt(canon)
            except OSError:
                return 1, f"Refused: {canon} changed while re-checking the gate and its receipt could not be cleared."
            return 1, f"Refused: {canon} changed while re-checking the gate. Run cosctl.py gate {canon} again."
        if "replaces_idea_id" in d:
            rid = d.get("replaces_idea_id")
            if isinstance(rid, bool) or not isinstance(rid, int) or rid <= 0:
                try:
                    _invalidate_receipt(canon)
                except OSError:
                    return 1, f"Refused: {canon} has an invalid replaces_idea_id and its receipt could not be cleared."
                return 1, f"Refused: {canon} has an invalid replaces_idea_id."
        return _dispatch(canon, d, push)


def redraft_result_cmd(tag, status, message):
    if not TAG_RE.fullmatch(tag or ""):
        return "redraft-result failed: the tag must look like redraft-<idea>-<yyyymmdd>-<hhmmss>"
    if status not in ("replaced", "held", "killed", "failed"):
        return "redraft-result failed: status must be replaced, held, killed or failed"
    if status == "replaced":
        target = int(tag.split("-")[1])
        with cos.flock(cos.RDIR / "locks" / f"idea-{target}.lock"):
            claim = cos.idea_claim(target) or {}
            did = claim.get("by_draft")
            draft = _draft_by_id(did) if did else None
            if (claim.get("token") != tag or claim.get("state") != "replaced" or not draft
                    or draft.get("redraft_token") != tag or draft.get("replaces_idea_id") != target
                    or not draft.get("pushed") or os.path.lexists(cos.reservation(draft))
                    or not re.fullmatch(r"vpscos-" + did + r"-[a-f0-9]{8}", draft.get("accepted_ext_id", ""))):
                return "redraft-result failed: replacement is unconfirmed"
    path = cos.RDIR / "results" / f"{tag}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    cos.jsave(path, {"tag": tag, "status": status, "message": (message or "")[:400], "at": cos.now_s()})
    return f"result saved for {tag}: {status}"


def parallel_selfcheck() -> int:
    """Offline: locks, unique draft ids, one winner per card, no double replace. No network, no dashboard, no X."""
    import threading
    global _LEGACY_CHECK_OVERRIDE

    def _ck(c, m):
        if not c:
            raise AssertionError(m)

    saved = (cos.DIR, cos.REPO, cos.DRAFTS, cos.RDIR, cos.DRAFTS_LOCK, cos.subprocess)
    saved_override = _LEGACY_CHECK_OVERRIDE
    saved_key = os.environ.get("COS_GATE_KEY_PATH")
    saved_review = post_gate.review
    def fixture_review(item, folder):
        for stage in "bc":
            r = gh.receipt(item, stage, reviewer_model=gh.MODEL, failed_checks=[], checks={
                k: dict(status="PASS", evidence=item["text"]) for k in gh.CHECKS[stage]},
                weakest_line=item["text"])
            (folder / f"{item['id']}.gate_{stage}.json").write_text(json.dumps(r))
        return True
    post_gate.review = fixture_review
    try:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            os.environ["COS_GATE_KEY_PATH"] = str(root / "test.key")
            (root / "state" / "gate").mkdir(parents=True)
            cos.DIR = cos.REPO = root
            cos.DRAFTS, cos.RDIR, cos.DRAFTS_LOCK = root / "state/drafts.json", root / "state/redraft", root / "state/.drafts.lock"

            # (a) 12 threads add drafts at once: 12 unique ids, none lost
            ids, errs = [], []
            def add(i):
                try:
                    ids.append(cos.add_draft({"format": "post", "text": f"text {i}"}))
                except Exception as e:  # noqa: BLE001
                    errs.append(e)
            ts = [threading.Thread(target=add, args=(i,)) for i in range(12)]
            [t.start() for t in ts]; [t.join() for t in ts]
            _ck(not errs and len(set(ids)) == 12, f"(a) ids {sorted(ids)} errs {errs}")
            _ck(len(cos.jload(cos.DRAFTS, [])) == 12, "(a) a draft was lost")

            # (b) claim rules
            c = lambda idea, tok: cos.claim_problem(idea, tok)
            _ck(c(1, None) is None and c(1, "redraft-1-20261207-100000") is None, "(b) no claim: anything goes")
            cos.jsave(cos.RDIR / "claims/idea-5.json", {"token": "redraft-5-20261207-100001", "state": "open"})
            _ck(c(5, "redraft-5-20261207-100001") is None, "(b) owner may push")
            _ck("superseded" in (c(5, "redraft-5-20261207-100000") or ""), "(b) older token must be refused")
            _ck(c(5, None) is None, "(b) a manual push is allowed")
            cos.jsave(cos.RDIR / "claims/idea-6.json", {"token": "redraft-6-20261207-100002", "state": "replaced"})
            _ck("already replaced" in (c(6, "redraft-6-20261207-100002") or ""), "(b) no second replace on one claim")
            _ck(c(6, None) is None, "(b) manual push after a closed claim")

            # (c) two threads push for the same card at once: exactly one drop, the other is refused
            drops, lock = [], threading.Lock()
            class FakeSub:
                PIPE = subprocess.PIPE; TimeoutExpired = subprocess.TimeoutExpired; CalledProcessError = subprocess.CalledProcessError
                @staticmethod
                def run(argv, **kw):
                    if "cos-status" in argv:
                        assert argv[-2:] == [FakeSub.ext, FakeSub.sha]
                        result = dict(version=1, area="ideas", bot="vps-cos", batch_id=FakeSub.batch,
                                      ext_id=FakeSub.ext, file_sha=FakeSub.sha, status="accepted",
                                      row_ref="9", reason="accepted")
                        return subprocess.CompletedProcess(argv, 0, json.dumps(result).encode(), b"")
                    with lock:
                        raw = kw["input"]
                        doc = json.loads(raw)
                        item, = doc["items"]
                        assert item["images"] == [] and item["quote_url"] is None
                        FakeSub.ext, FakeSub.batch = item["id"], doc["batch_id"]
                        FakeSub.sha = cos.hashlib.sha256(raw).hexdigest()
                        drops.append(item["replaces_idea_id"])
                    time.sleep(0.05)
                    return subprocess.CompletedProcess(argv, 0, b"", b"")
            cos.subprocess = FakeSub
            cos.jsave(cos.RDIR / "claims/idea-9.json", {"token": "redraft-9-20261207-100003", "state": "open"})
            mk = lambda text, tok: cos.add_draft({"format": "post", "text": text, "replaces_idea_id": 9, "redraft_token": tok})
            win, old = mk("winner text", "redraft-9-20261207-100003"), mk("older text", "redraft-9-20261207-100000")
            for did, text in ((win, "winner text"), (old, "older text")):
                item = _draft_by_id(did)
                fixture_review(item, root / "state/gate")
                _publish_receipt(did, json.dumps(gh.receipt(item)), "gate_a.json")
                _publish_receipt(did, gh.draft_hash(item) + "\n")
            res = {}
            th = [threading.Thread(target=lambda d=d: res.__setitem__(d, cos._deliver_draft(d))) for d in (win, old, win)]
            [t.start() for t in th]; [t.join() for t in th]
            _ck(drops == [9], f"(c) expected one drop for card 9, got {drops}")
            _ck(res[win] in (cos.Delivery.ACCEPTED, cos.Delivery.COMPLETE), f"(c) winner: {res[win]}")
            _ck(res[old] is cos.Delivery.SUPERSEDED, f"(c) older must be refused: {res[old]}")
            _ck(cos.idea_claim(9)["state"] == "replaced", f"(c) claim not closed: {cos.idea_claim(9)}")
            _LEGACY_CHECK_OVERRIDE = lambda it, ld, path: []
            def fake_push_runner(argv):
                if "--gate-dir" in argv:
                    folder = Path(argv[argv.index("--gate-dir") + 1])
                    (folder / f"{old}.gate_a.json").write_text(json.dumps(gh.receipt(_draft_by_id(old))))
                return subprocess.CompletedProcess(argv, 0, "OK", "")
            _ck(cos._deliver_draft(win) is cos.Delivery.COMPLETE, "(c) double push of one draft")
            _ck(drops == [9], "(c) still one drop")
            rcp, txtp = push_cmd(win, approved_by_ali=True, runner=fake_push_runner)
            _ck(rcp == 0 and "already pushed" in txtp, f"(c) push_cmd duplicate: {rcp} {txtp}")
            rcp, txtp = push_cmd(old, approved_by_ali=True, runner=fake_push_runner)
            _ck(rcp != 0 and ("superseded" in txtp or "already replaced" in txtp), f"(c) push_cmd superseded: {rcp} {txtp}")
            _ck(drops == [9], "(c) push_cmd caused another drop")
            _LEGACY_CHECK_OVERRIDE = saved_override

            # (d) mode routing and gate step builders
            _ck(draft_mode({"idea_version": 2}) == "v2", "(d) explicit v2")
            for k in ("blind_judge", "angles_tested", "hooks_tested", "wave_caught"):
                _ck(draft_mode({k: None}) == "v2", f"(d) inferred v2 {k}")
            for k in ("topic_source", "cta", "replaces_idea_id", "redraft_token"):
                _ck(draft_mode({k: "x"}) == "legacy", f"(d) legacy {k}")
            _ck(draft_mode({"why": "Repurpose of @foo 123 body"}) == "legacy", "(d) legacy why")
            _ck(draft_mode({"why": "Repackage of @foo 123"}) == "legacy", "(d) legacy repackage why")
            _ck(draft_mode({"format": "text", "text": "plain"}) == "post", "(d) post mode")
            for bad_v in (1, "2", True, None):
                try:
                    draft_mode({"idea_version": bad_v})
                    _ck(False, f"(d) invalid version {bad_v!r} accepted")
                except ValueError:
                    pass
            tmp_steps_path = root / "state/gate-in/step.json"
            tmp_steps_path.parent.mkdir(parents=True, exist_ok=True)
            names = [x[0] for x in gate_steps({"idea_version": 2, "format": "text", "image_text": "cap"},
                                               tmp_steps_path, root / "state/gate-tmp")]
            _ck(names == ["lint-ideas", "lint-drafts", "lint-images"], f"(d) v2 visual steps {names}")
            names = [x[0] for x in gate_steps({"why": "Repurpose of @foo 1", "format": "text", "text": "how cooked is your setup"},
                                               tmp_steps_path, root / "state/gate-tmp")]
            _ck(names == ["lint-ideas", "lint-drafts", "lint-images"], f"(d) legacy cooked steps {names}")
            names = [x[0] for x in gate_steps({"format": "text", "text": "Grok Bot setup", "format_note": "chart"},
                                               tmp_steps_path, root / "state/gate-tmp")]
            _ck(names == ["lint-ideas", "lint-drafts", "lint-images"], f"(d) post visual steps {names}")

            def _runner(fail=None, write_marker=True, inspect=None):
                calls = []
                def run(argv):
                    script = Path(str(argv[1])).name if len(argv) > 1 else ""
                    calls.append(script)
                    gd = None
                    gp = None
                    for i, a in enumerate(argv):
                        if a == "--gate-dir" and i + 1 < len(argv):
                            gd = Path(argv[i + 1])
                        if str(a).endswith(".json"):
                            gp = Path(a)
                    rc, out = 0, "OK"
                    if inspect is not None:
                        rc, out = inspect(script, argv, gp)
                    elif fail == script:
                        rc, out = 1, "bad"
                    if rc == 0 and write_marker and gd is not None and gp is not None and gp.exists():
                        data = json.loads(gp.read_text(encoding="utf-8"))
                        it = data["items"][0]
                        gd.mkdir(parents=True, exist_ok=True)
                        (gd / f"{it['id']}.gate_a.json").write_text(
                            json.dumps(gh.receipt(it)),
                            encoding="utf-8")
                    return subprocess.CompletedProcess(argv, rc, out, "")
                return run, calls

            _ck(main(["redraft-result", "redraft-9-20261207-100003", "replaced", "ok"]) == 0, "confirmed")
            _ck(main(["redraft-result", "redraft-9-20261207-100000", "replaced", "no"]) == 1, "unconfirmed")
            # (e) add/update/gate v2, receipts, modes and push verification
            f = root / "item.json"
            f.write_text(json.dumps({"items": [{"format": "post", "text": "hello world", "replaces_idea_id": 3}]}), encoding="utf-8")
            arc, out = add_draft_cmd(f); _ck(arc == 0 and out.startswith("D") and "Gate input" in out, out)
            nid = out.split()[0]
            saved_item = next(x for x in cos.jload(cos.DRAFTS, []) if x["id"] == nid)
            _ck(saved_item.get("idea_version") == 2, f"(e) new idea input not stamped v2: {saved_item}")
            _ck((root / "state" / "gate-in" / f"{nid}.json").exists(), "(e) gate input file not written in the temp tree")
            run_ok, calls = _runner()
            rc, txt = gate_cmd(nid, runner=run_ok)
            _ck(rc == 0 and "GATE PASS" in txt, txt)
            _ck("lint-ideas.py" in calls and "lint-drafts.py" in calls and "lint-posts.py" not in calls, f"(e) v2 routes {calls}")
            marker = root / "state/gate" / f"{nid}.ok"
            want = gh.draft_hash(saved_item) + "\n"
            _ck(marker.read_text(encoding="utf-8") == want, "(e) receipt content mismatch")
            run_fail, _cfail = _runner(fail="lint-drafts.py")
            rc, txt = gate_cmd(nid, runner=run_fail)
            _ck(rc == 1 and "GATE FAIL" in txt, txt)
            _ck(not marker.exists(), "(e) failed gate left a receipt")
            run_nomark, _cnm = _runner(write_marker=False)
            rc, txt = gate_cmd(nid, runner=run_nomark)
            _ck(rc == 1 and "receipt: FAIL" in txt, txt)
            _ck(not marker.exists(), "(e) missing staged receipt published a marker")
            rc, txt = gate_cmd(nid, runner=run_ok); _ck(rc == 0, txt)

            ds = cos.jload(cos.DRAFTS, [])
            for x in ds:
                if x["id"] == nid:
                    x["draft"] = "stale alias"
                    x["original_format"] = "thread"
                    x["archetype"] = 7
            cos.jsave(cos.DRAFTS, ds)
            uf = root / "update.json"
            uf.write_text(json.dumps({"text": "hello updated", "draft": "hello updated", "format": "text",
                                      "original_format": "text", "archetype": 9}), encoding="utf-8")
            urc, uout = update_draft_cmd(nid, uf)
            _ck(urc == 0 and uout.startswith(f"{nid} updated."), uout)
            upd = next(x for x in cos.jload(cos.DRAFTS, []) if x["id"] == nid)
            _ck(upd.get("idea_version") == 2, f"(e) update lost version: {upd}")
            _ck(upd.get("draft") == "hello updated", f"(e) stale alias not synced: {upd}")
            _ck(upd.get("original_format") == "thread" and upd.get("archetype") == 7, f"(e) preserved fields lost: {upd}")
            _ck(not marker.exists(), "(e) update did not invalidate receipt")
            gate_in = json.loads((root / "state/gate-in" / f"{nid}.json").read_text(encoding="utf-8"))
            _ck(gate_in["items"][0]["draft"] == "hello updated", "(e) gate-in draft not synchronized")

            called = []
            rc, txt = push_cmd(nid, approved_by_ali=True, runner=run_ok, push=lambda x: called.append(x) or cos.Delivery.ACCEPTED)
            _ck(rc != 0 and not called, f"(e) push without marker: {rc} {txt}")
            rc, txt = gate_cmd(nid, runner=run_ok); _ck(rc == 0, txt)
            marker.write_text("deadbeef\n", encoding="utf-8")
            rc, txt = push_cmd(nid, approved_by_ali=True, runner=run_ok, push=lambda x: called.append(x) or "bad")
            _ck(rc != 0 and not called and not marker.exists() and "Refused:" in txt, f"(e) forged receipt: {rc} {txt}")
            rc, txt = gate_cmd(nid, runner=run_ok); _ck(rc == 0, txt)
            called.clear()
            rc, txt = push_cmd(nid, approved_by_ali=True, runner=run_ok, push=lambda x: called.append(x) or cos.Delivery.ACCEPTED)
            _ck(rc == 0 and called == [nid] and "pushed to the dashboard" in txt, f"(e) fake delivery: {rc} {txt} {called}")
            _ck(marker.exists(), "(e) successful push removed receipt unexpectedly")

            jf = root / "judge.json"
            jf.write_text(json.dumps({"items": [{"format": "text", "text": "judge text", "why": "No source post",
                                                  "topic_source": "test", "cta": "none",
                                                  "blind_judge": {"score": 18, "weakest_line": "x", "rounds": 1}}]}), encoding="utf-8")
            jrc, jout = add_draft_cmd(jf); _ck(jrc == 0 and jout.startswith("D"), jout)
            jid = jout.split()[0]
            rc, txt = gate_cmd(jid, runner=run_ok); _ck(rc == 0, txt)
            review_path = root / "state/gate" / f"{jid}.gate_c.json"
            altered = json.loads(review_path.read_text())
            altered["weakest_line"] = "stale review"
            review_path.write_text(json.dumps(altered))
            called.clear()
            rc, txt = push_cmd(jid, approved_by_ali=True, runner=run_ok, push=lambda x: called.append(x) or "pushed to the dashboard")
            _ck(rc != 0 and not called, f"(e) stale reader push not refused: {rc} {txt} {called}")
            _ck(not (root / "state/gate" / f"{jid}.ok").exists(), "(e) failed verify did not invalidate marker")

            cf = root / "changed.json"
            cf.write_text(json.dumps({"format": "post", "text": "changed one", "replaces_idea_id": 4}), encoding="utf-8")
            crc, cout = add_draft_cmd(cf)
            _ck(crc == 0 and cout.startswith("D"), cout)
            cid = cout.split()[0]
            rc, txt = gate_cmd(cid, runner=run_ok); _ck(rc == 0, txt)
            ds = cos.jload(cos.DRAFTS, [])
            for x in ds:
                if x["id"] == cid:
                    x["text"] = "changed two"
            cos.jsave(cos.DRAFTS, ds)
            called.clear()
            rc, txt = push_cmd(cid, approved_by_ali=True, runner=run_ok, push=lambda x: called.append(x) or "pushed to the dashboard")
            _ck(rc != 0 and not called and not (root / "state/gate" / f"{cid}.ok").exists(), f"(e) changed text: {rc} {txt}")

            img = root / "visual.png"
            img.write_bytes(b"\x89PNG\r\n\x1a\nfake")
            imf = root / "image_item.json"
            imf.write_text(json.dumps({"items": [{"format": "graphic", "text": "visual card", "image_path": str(img),
                                                   "image_text": "cap", "alt": "alt", "source_line": "SOURCE: test",
                                                   "why": "No source post", "topic_source": "t", "cta": "none"}]}), encoding="utf-8")
            imrc, imout = add_draft_cmd(imf); _ck(imrc == 0 and imout.startswith("D"), imout)
            imid = imout.split()[0]
            run_im, calls_im = _runner()
            rc, txt = gate_cmd(imid, runner=run_im)
            _ck(rc == 0 and "lint-images.py" in calls_im, f"(e) visual gate: {rc} {txt} {calls_im}")
            img.unlink()
            rc, txt = gate_cmd(imid, runner=run_im)
            _ck(rc == 1 and "image-path: FAIL" in txt, txt)
            _ck(not (root / "state/gate" / f"{imid}.ok").exists(), "(e) image removal left marker")

            legacy = cos.add_draft({"format": "text", "text": "legacy text", "why": "Repurpose of @foo 123",
                                    "topic_source": "x", "cta": "none"})
            _LEGACY_CHECK_OVERRIDE = lambda it, ld, path: []
            run_leg, calls_leg = _runner()
            rc, txt = gate_cmd(legacy, runner=run_leg)
            _ck(rc == 0 and "legacy-idea: OK" in txt, txt)
            _ck("lint-ideas.py" in calls_leg and "lint-drafts.py" in calls_leg and "lint-posts.py" not in calls_leg, f"(e) legacy routes {calls_leg}")
            _ck((root / "state/gate" / f"{legacy}.ok").exists(), "(e) legacy receipt missing")
            _LEGACY_CHECK_OVERRIDE = lambda it, ld, path: ["legacy check failed"]
            rc, txt = gate_cmd(legacy, runner=run_leg)
            _ck(rc == 1 and "legacy-idea: FAIL" in txt and "legacy check failed" in txt, txt)
            _ck(not (root / "state/gate" / f"{legacy}.ok").exists(), "(e) legacy failed left marker")
            _LEGACY_CHECK_OVERRIDE = None

            post = cos.add_draft({"format": "post", "text": "plain post body"})
            run_post, calls_post = _runner()
            rc, txt = gate_cmd(post, runner=run_post)
            _ck(rc == 0 and "GATE PASS" in txt, txt)
            _ck("lint-ideas.py" in calls_post and "lint-drafts.py" in calls_post and "lint-posts.py" not in calls_post, f"(e) post routes {calls_post}")

            post_id = cos.add_draft({"format": "post", "text": "standalone start"})
            sf = root / "signal_update.json"
            sf.write_text(json.dumps({"topic_source": "new source", "cta": "none", "why": "No source post"}), encoding="utf-8")
            s_rc, sout = update_draft_cmd(post_id, sf)
            _ck(s_rc == 0 and sout.startswith(f"{post_id} updated."), sout)
            sp = next(x for x in cos.jload(cos.DRAFTS, []) if x["id"] == post_id)
            _ck(sp.get("idea_version") == 2, f"(e) added idea signals not stamped: {sp}")

            badf = root / "bad.json"
            badf.write_text(json.dumps({"format": "post", "text": "a", "draft": "b"}), encoding="utf-8")
            brc, bmsg = add_draft_cmd(badf)
            _ck(brc == 2 and "add-draft failed" in bmsg, "(e) divergent alias accepted")
            badf.write_text(json.dumps({"format": "text", "text": "x", "idea_version": 2, "dashboard_format": "article"}), encoding="utf-8")
            brc, bmsg = add_draft_cmd(badf)
            _ck(brc == 2 and "add-draft failed" in bmsg, "(e) dashboard override accepted")
            badf.write_text(json.dumps({"format": "text", "text": "x", "idea_version": 1}), encoding="utf-8")
            brc, bmsg = add_draft_cmd(badf)
            _ck(brc == 2 and "add-draft failed" in bmsg, "(e) invalid version accepted")
            badf.write_text(json.dumps({"text": "downgrade", "idea_version": 1}), encoding="utf-8")
            urc, umsg = update_draft_cmd(nid, badf)
            _ck(urc != 0 and "update-draft failed" in umsg, "(e) version downgrade accepted")

            rc, txt = gate_cmd("D0", runner=run_ok); _ck(rc != 0, f"(e) invalid did gate {rc} {txt}")
            rc, txt = gate_cmd("D01", runner=run_ok); _ck(rc != 0, f"(e) leading zero gate {rc} {txt}")
            rc, txt = push_cmd("../etc", runner=run_ok); _ck(rc != 0, f"(e) invalid did push {rc} {txt}")

            _ck("saved" in redraft_result_cmd("redraft-3-20261207-100000", "held", "kill check failed"), "(f) result")
            _ck(json.loads((cos.RDIR / "results/redraft-3-20261207-100000.json").read_text())["status"] == "held", "(f) result file")
            _ck("failed" in redraft_result_cmd("../etc/passwd", "held", "x"), "(f) tag validation")
            _ck("failed" in redraft_result_cmd("redraft-3-20261207-100000", "bogus", "x"), "(f) status validation")
    except AssertionError as e:
        print(f"cosctl parallel selfcheck: FAIL ({e})")
        return 1
    finally:
        cos.DIR, cos.REPO, cos.DRAFTS, cos.RDIR, cos.DRAFTS_LOCK, cos.subprocess = saved
        if saved_key is None:
            os.environ.pop("COS_GATE_KEY_PATH", None)
        else:
            os.environ["COS_GATE_KEY_PATH"] = saved_key
        post_gate.review = saved_review
        _LEGACY_CHECK_OVERRIDE = saved_override
    print("cosctl parallel selfcheck: OK (6 groups)")
    return 0


def show_cmd(rest):
    if len(rest) == 2 and rest[0] == "--draft":
        try:
            canon = _canon_did(rest[1])
        except ValueError:
            print("draft id must look like D<number>", file=sys.stderr)
            return 2
        try:
            draft = _draft_by_id(canon)
        except TypeError:
            print("invalid drafts list", file=sys.stderr)
            return 2
        if draft is None:
            print(f"No draft {canon}.", file=sys.stderr)
            return 2
        print(json.dumps(draft, indent=1))
        return 0

    if rest and rest != ["--brief"]:
        print("usage: cosctl.py show [--brief | --draft D3]", file=sys.stderr)
        return 2
    if not rest:
        Path(DIR, "state").mkdir(parents=True, exist_ok=True)
    print(cos.MEM.read_text() if cos.MEM.exists() else "(no memory)")
    print(json.dumps([t for t in cos.jload(cos.TASKS, []) if not t.get("done")], indent=1))
    drafts = cos.jload(cos.DRAFTS, [])
    if not rest:
        print(json.dumps(drafts, indent=1))
        return

    print("Drafts")
    if not isinstance(drafts, list):
        print("(invalid drafts list)")
    else:
        for draft in drafts:
            pushed = draft.get("pushed", False) if isinstance(draft, dict) else None
            try:
                canon = _canon_did(draft.get("id")) if isinstance(pushed, bool) else None
            except ValueError:
                canon = None
            if canon is None:
                print("(invalid draft record)")
                continue
            status = "pushed" if pushed else "saved"
            print(f"{canon} {status}")
    print("Use cosctl.py show --draft D3 to read one full draft.")
    return 0


def _show_selfcheck():
    from io import StringIO
    from unittest.mock import patch

    def run(*args):
        out, err = StringIO(), StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = main(["show", *args])
        return rc, out.getvalue(), err.getvalue()

    try:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            state = root / "state"
            with patch.object(sys.modules[__name__], "DIR", root), patch.multiple(
                cos, DIR=root, MEM=state / "memory.md", TASKS=state / "tasks.json",
                DRAFTS=state / "drafts.json",
            ):
                hint = "Use cosctl.py show --draft D3 to read one full draft.\n"
                assert run("--brief") == (0, "(no memory)\n[]\nDrafts\n" + hint, ""), "empty brief"
                rc, out, err = run("--draft", "D3")
                assert rc == 2 and not out and err and not state.exists(), "empty lookup and read-only state"

                rc, out, err = run()
                assert rc is None and out == "(no memory)\n[]\n[]\n" and not err, "empty legacy show"
                assert state.is_dir(), "legacy state directory"

                memory = "Fixture mémoire\n"
                task = {"id": "T1", "text": "open task ☃"}
                saved = {"id": " d7 ", "pushed": False, "text": "BODY_SAVED 雪"}
                pushed = {"id": "D3", "pushed": True, "text": "BODY_PUSHED été", "extra": [1, 2]}
                legacy = {"id": "D5", "text": "BODY_LEGACY"}
                malformed_flags = [
                    {"id": f"D{index}", "pushed": flag, "text": "BODY_INVALID_FLAG"}
                    for index, flag in enumerate(("false", 1, 0, None, [], {"private": "FLAG_PRIVATE"}), 10)
                ]
                drafts = [
                    saved, "INVALID_ROW", {"id": "INVALID_ID", "text": "BODY_INVALID"},
                    *malformed_flags, pushed, legacy,
                ]
                cos.MEM.write_text(memory, encoding="utf-8")
                cos.jsave(cos.TASKS, [task, {"id": "T2", "done": True, "text": "COMPLETED_TASK"}])
                cos.jsave(cos.DRAFTS, drafts)

                prefix = memory + "\n" + json.dumps([task], indent=1) + "\n"
                rc, out, err = run()
                legacy_output = prefix + json.dumps(drafts, indent=1) + "\n"
                assert rc is None and out.encode() == legacy_output.encode() and not err, "exact legacy bytes"
                brief = (
                    prefix + "Drafts\nD7 saved\n"
                    + "(invalid draft record)\n" * (2 + len(malformed_flags))
                    + "D3 pushed\nD5 saved\n" + hint
                )
                rc, out, err = run("--brief")
                assert "BODY_" not in out and "FLAG_PRIVATE" not in out, "brief omits draft bodies and flag values"
                assert (rc, out, err) == (0, brief, ""), "brief order and status"
                assert run("--draft", " d3 ") == (0, json.dumps(pushed, indent=1) + "\n", ""), "one full draft"

                for args in [("--bad",), ("--brief", "D3"), ("--draft",), ("--draft", "D3", "D7"),
                             ("--draft", "D0"), ("--draft", "D99")]:
                    rc, out, err = run(*args)
                    assert rc == 2 and not out and err, f"show arguments {args!r}"

                cos.jsave(cos.DRAFTS, None)
                assert run("--brief") == (0, prefix + "Drafts\n(invalid drafts list)\n" + hint, ""), "invalid list"
                rc, out, err = run("--draft", "D3")
                assert rc == 2 and not out and err, "lookup in an invalid list"
    except AssertionError as e:
        print(f"cosctl show selfcheck: FAIL ({e})")
        return 1
    print("cosctl show selfcheck: OK")
    return 0


def _v6_saved_rows():
    rows = json.loads(cos.DRAFTS.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("Invalid saved drafts")
    return rows


def v6_card_cmd(args):
    if len(args) != 1 or not re.fullmatch(r"[1-9][0-9]*", args[0]):
        print("usage: cosctl.py v6-card <idea-id>", file=sys.stderr)
        return 2
    try:
        idea_id = int(args[0])
        row = postlab_v6.parent_for(idea_id, _v6_saved_rows())
        result = {"idea_id": idea_id, "postlab_v6": row is not None}
        if row is not None:
            handle, status = postlab_v6.source_identity(row)
            result.update(draft_id=row["id"], accepted_ext_id=row["accepted_ext_id"],
                          original=row.get("topic_source", f"https://x.com/{handle}/status/{status}"))
    except (OSError, ValueError):
        print("v6-card failed: invalid target, saved drafts or ancestry", file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0


def v6_links_cmd(args):
    if args:
        print("usage: cosctl.py v6-links", file=sys.stderr)
        return 2
    try:
        rows = _v6_saved_rows()
    except (OSError, ValueError):
        print("v6-links failed: saved drafts unavailable or invalid", file=sys.stderr)
        return 2

    targets = set()
    written = failed = 0
    for row in rows:
        draft_id, ext_id = row.get("id"), row.get("accepted_ext_id")
        for idea_id, (seed_id, seed_ext, _) in postlab_v6.SEEDS.items():
            if draft_id == seed_id or ext_id == seed_ext:
                targets.add(idea_id)
        if "postlab_import" not in row:
            continue
        proof = row["postlab_import"]
        idea_id = proof.get("idea_id") if isinstance(proof, dict) else None
        if type(idea_id) is int and idea_id > 0:
            targets.add(idea_id)
        else:
            failed += 1
            safe_id = (
                draft_id if isinstance(draft_id, str) and re.fullmatch(r"D[1-9][0-9]{0,5}", draft_id)
                else "unknown draft"
            )
            print(f"v6-links failed for {safe_id}: invalid confirmation", file=sys.stderr)

    def reservation_problem(row):
        try:
            path = cos.reservation(row)
            try:
                path.lstat()
            except FileNotFoundError:
                return None
            attempt = cos._read_reservation(path)
            attempt_id = attempt["draft_id"]
            attempt_ext = attempt["ext_id"]
            if (not re.fullmatch(r"D[1-9][0-9]{0,5}", attempt_id)
                    or not re.fullmatch(rf"vpscos-{attempt_id}-[a-f0-9]{{8}}", attempt_ext)
                    or cos.reservation({"id": attempt_id, "replaces_idea_id": attempt["target"]}) != path):
                raise ValueError("Invalid reservation identity")
            matching = [candidate for candidate in rows if candidate.get("id") == attempt_id]
            if len(matching) != 1 or cos.reservation(matching[0]) != path:
                raise ValueError("Invalid reservation draft")
            validated = cos._attempt(matching[0], path)
            if cos._checksum(validated) != cos._checksum(attempt):
                raise ValueError("Changed reservation")
        except (OSError, ValueError, TypeError, AttributeError, KeyError):
            return "invalid delivery reservation, reconciliation required"
        if attempt_id == row["id"]:
            return "unresolved delivery, reconciliation required"
        # A different draft can reserve the same replacement target.
        return None

    by_ext = {row["accepted_ext_id"]: row for row in rows if isinstance(row.get("accepted_ext_id"), str)}
    for idea_id in sorted(targets):
        try:
            row = postlab_v6.parent_for(idea_id, rows)
        except ValueError:
            failed += 1
            print(f"v6-links failed for idea {idea_id}: invalid ancestry", file=sys.stderr)
            continue
        # B2 validated this entire chain, including unique external IDs and links.
        while row is not None:
            problem = reservation_problem(row)
            if problem:
                failed += 1
                print(f"v6-links failed for {row['id']}: {problem}", file=sys.stderr)
            else:
                try:
                    postlab_v6_links.write_manifest(cos.DIR, row, idea_id)
                    written += 1
                except (OSError, ValueError):
                    failed += 1
                    print(f"v6-links failed for {row['id']}: manifest unavailable", file=sys.stderr)
            row = by_ext.get(row.get("postlab_parent_ext_id"))
    print(json.dumps({"written": written, "failed": failed}))
    return 2 if failed else 0


def main(a):
    if not a:
        print(__doc__); return
    c, rest = a[0], a[1:]
    if c in ("remember", "task", "done", "draft", "push", "add-draft", "update-draft", "gate",
             "redraft-result", "x"):
        Path(DIR, "state").mkdir(parents=True, exist_ok=True)
    if c == "remember": print(cos.run_action("remember", " ".join(rest), {"x": 0}))
    elif c == "task": print(cos.run_action("task", " ".join(rest), {"x": 0}))
    elif c == "done": print(cos.run_action("done", " ".join(rest), {"x": 0}))
    elif c == "draft": print(cos.run_action("draft", f"{rest[0]} | {' '.join(rest[1:])}", {"x": 0}))
    elif c == "delivery-status":
        if len(rest) != 1:
            print("usage: cosctl.py delivery-status D3")
            return 2
        rc, txt = delivery_status_cmd(rest[0])
        print(txt)
        return rc
    elif c == "v6-card":
        return v6_card_cmd(rest)
    elif c == "v6-links":
        return v6_links_cmd(rest)
    elif c == "push":
        if not rest or rest[1:] not in ([], ["--approved-by-ali"]):
            print("usage: cosctl.py push D3 --approved-by-ali"); return 2
        rc, txt = push_cmd(rest[0], approved_by_ali=len(rest) == 2)
        print(txt)
        return rc
    elif c == "add-draft":
        if len(rest) != 1:
            print("usage: cosctl.py add-draft <file.json>"); return 2
        rc, out = add_draft_cmd(rest[0]); print(out); return rc
    elif c == "update-draft":
        if len(rest) != 2:
            print("usage: cosctl.py update-draft D3 <file.json>"); return 2
        rc, out = update_draft_cmd(rest[0], rest[1]); print(out); return rc
    elif c == "gate":
        if len(rest) != 1:
            print("usage: cosctl.py gate D3"); return 2
        rc, txt = gate_cmd(rest[0]); print(txt); return rc
    elif c == "redraft-result":
        if len(rest) < 2:
            print("usage: cosctl.py redraft-result <tag> replaced|held|killed|failed <message>")
            return 2
        result = redraft_result_cmd(rest[0], rest[1], " ".join(rest[2:]))
        print(result)
        return int(result.startswith("redraft-result failed"))
    elif c == "show":
        return show_cmd(rest)
    elif c == "x":
        out = run_x(rest)
        print(out)
        # A refusal, an empty read or a bad subcommand is not success: the caller must be able to tell
        # "no data" from "done", or a spent read hides behind an exit 0.
        if out.startswith("refused:") or out == "(no output)" or out.startswith("usage:"):
            return 2
    elif c in ("grok-fetch", "grok-ask", "grok-inbox", "grok-cold-bundle", "grok-idea-bundle", "grok-request"):
        import grok_bridge  # same dir; stdlib only, no side effects on import
        return {"grok-fetch": grok_bridge.fetch_cmd, "grok-ask": grok_bridge.ask_cmd, "grok-inbox": grok_bridge.inbox_cmd,
                "grok-cold-bundle": grok_bridge.cold_bundle_cmd,
                "grok-idea-bundle": grok_bridge.idea_bundle_cmd,
                "grok-request": grok_bridge.request_cmd}[c](rest)
    elif c == "--selfcheck":
        return (_show_selfcheck() or selfcheck() or parallel_selfcheck() or __import__("grok_bridge").selfcheck()
                or __import__("grok_bundle_adapter").selfcheck())
    else:
        print(__doc__)


if __name__ == "__main__":
    rc = main(sys.argv[1:])
    if isinstance(rc, int) and rc != 0:
        sys.exit(rc)
