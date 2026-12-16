# Retire the standalone runner: Pi report | 2026-12-15

- [x] `cos.py` retired to shared helpers only; direct invocation exits 2 (implementation only; no tests, selfchecks or compiles run, per brief and `rules/RULES.md` section 18)

## What changed (`/home/xcreation/cos-agent/cos.py` only)

Removed, all runner-only:

- Header docstring that advertised `serve`, `ask` and `chat`, and the "Gemini 4 Neon / Antigravity" line.
- `sys.path.insert(0, REPO/"scripts")` and `import antigravity` (the only `~/Repos/x-creation` code dependency on import).
- Model selection: `MODEL` / `COS_MODEL`, `HOST`, `PORT` / `COS_PORT`.
- Runner state constants: `HIST`, `LOG`, `CONTEXT_FILES`, `PER_FILE`, `MAX_ROUNDS`, `HIST_TURNS`, and the `@@action` regex `ACTION`.
- The call loop and its prompt assembly: `build_system()`, `turn()`, `history()`, `_append()`.
- The standalone web UI and server, including the health claim: `PAGE`, class `H`, `BaseHTTPRequestHandler`/`ThreadingHTTPServer` import, the `/health` handler and the `<small>` "Neon" label.
- Obsolete imports: `html`, `http.server`. `os` stays (used by `jsave`, `_push_draft_locked`).

Replaced entry point, kept `main()` and its `if __name__ == "__main__":` guard:

```
def main():
    """Retired entry point (Dec 15, 2026): no model, chat, server or state I/O on direct invocation."""
    sys.stderr.write("cos.py is retired. The VPS Chief of Staff runs as the T3 Code thread \"Chief of Staff\"; "
                     "use cosctl.py for helpers.\n")
    sys.exit(2)
```

`serve`, `ask`, `chat` and no-argument runs all land in the same branch: exit 2 with that one stderr line, before any
`state/` or `logs/` mkdir, any file read, any listener or any model call. No replacement provider, model env override
or fallback was added.

Kept, unchanged in behaviour (every helper `cosctl.py` reaches): `DIR`, `REPO`, `MIRROR`, `MEM`, `TASKS`, `DRAFTS`,
`RDIR`, `DRAFTS_LOCK`, `now_s`, `jload`, `jsave`, `flock`, `add_draft`, `update_draft`, `_mark_pushed`, `idea_claim`,
`claim_problem`, `_claim_close`, `safe_mirror`, `read_text`, `run_action` (memory, task, done, draft, mirror and the X
read path through `cosctl.py x`), `_push_draft_locked` (post gate, redraft claim, image gate, media upload, dashboard
drop), `push_draft` (per-draft and per-card locks), `MAX_X_READS`, `SECRETISH`, `DAMASCUS`, and `import subprocess`,
which `cosctl.py` also uses as `cos.subprocess`. `cosctl.py` and every other file were left untouched.

## Static review (no run)

- Import safety: module top level now only builds paths, reads `MAX_X_READS`, compiles one regex and defines functions. No
  `sys.path` change, no third-party import, no file access, no `main()` call on import, so `cosctl.py`'s
  `sys.argv = sys.argv[:1]` guard remains redundant but harmless.
- Every name above was re-grepped after the edit; no reference to `antigravity`, `MODEL`, `HOST`, `PORT`,
  `ThreadingHTTPServer`, `BaseHTTPRequestHandler`, `html`, `CONTEXT_FILES`, `PER_FILE`, `MAX_ROUNDS`, `HIST`, `LOG`,
  `ACTION`, `build_system`, `turn`, `_append`, `PAGE` or `H` survives in the file.
- Structure: single blank line between surviving top-level functions, `main()` last, guard intact; 288 lines.
- Saved data and external files untouched: `state/`, `logs/`, `SYSTEM.md`, `state/history.jsonl`, `logs/turns.log`,
  `ensure.sh`, `rules/` and the mirror are all unmodified.

## Deviations

- Did not read the copy/craft and cold-reply files from the mandatory first-read list (`stanley-copywriting-bible.md`,
  `story-bible.md`, supplements, slop banlist, learned preferences, numbers bank, `cold-reply-search.md`, watchlist,
  lanes, breakout list, exclusions JSON). This slice is one file with no copy output and no cold-hunt flow change.
  Read instead: `AGENTS.md`, `~/Repos/agent-rules/README.md`, `rules/INDEX.md` sections 0-1, `rules/RULES.md` sections
  18-19, `rules/strategy/grok-bridge.md` (batching and Option B), `cos.py` in full, `cosctl.py`'s import header and every
  `cos.*` reference, and `docs/grok/schemas.v1.json` lines 1-8 and 130-202 read-only.
- No compile, selfcheck, test, CLI or live run was executed; the brief leaves compile and static review to the
  orchestrator gate.
- Deliberately left alone though now stale: `ensure.sh` line 7 still starts `python3 cos.py serve`, and `SYSTEM.md` /
  `state/history.jsonl` are still on disk. Both are outside this brief's scope (no service, host or saved-data changes),
  and `serve` now exits 2. The orchestrator may want a follow-up brief for `ensure.sh` and the `SYSTEM.md` reference.
- Changelog draft for the orchestrator: "Retired the standalone agent and kept the shared T3 helpers available."
**Superseded.** The orchestrator restored the original standalone runner after Ali clarified that Neon stays available for manual use.

