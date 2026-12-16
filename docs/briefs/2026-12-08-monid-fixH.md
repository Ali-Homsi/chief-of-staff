# Fix brief H: a persistent `burners` override for X reads (Ali, Dec 8)

Files: `/home/xcreation/cos-agent/cosctl.py` ONLY. 15-minute cap.

## Why

Ali asked for a way to completely override Monid and use the burners. The dashboard switch is deferred, so the switch
lives here for now. It must be a **stored** setting, not just an env var, so it survives across turns without Ali having
to export anything.

`COS_XREAD_SOURCE` already works as an env override, and `--source burners` already works per call. What is missing is a
persisted default that a later process reads with no env var and no flag.

## H1 Store the default in `state/x-source.json`

New file: `~/cos-agent/state/x-source.json`, shape `{"source": "auto"|"monid"|"burners", "updated_at": "<ISO Z>"}`.
It lives in `state/`, which is the only place this project writes settings.

## H2 Resolution order

`resolve_source(flag=None, env=None)` becomes, highest priority first:

1. the `--source` flag on the call
2. `COS_XREAD_SOURCE` from the environment
3. `state/x-source.json`
4. `auto`

Keep M1 exactly as it is: an unknown value from the flag or the env is still refused with M1. For the stored file, an
unknown or unreadable value must fall back to `auto` silently rather than refuse, because a corrupt settings file must
never block every read. Add that rule as a comment.

Keep the signature call-compatible: `resolve_source(flag)` and `resolve_source(flag, env)` must behave as today when no
file exists. Add an optional `path` parameter defaulting to the real file so selfcheck can point it at a temp file.

## H3 The command: `cosctl.py set-source <auto|monid|burners>`

Add a subcommand `set-source` next to `remember`/`task` in `main()`:

- `python3 cosctl.py set-source burners` writes the file and prints exactly
  `source default is now burners (applies to every X read with no --source flag and no COS_XREAD_SOURCE)`.
- `python3 cosctl.py set-source` with no argument, or with a value not in `SOURCES`, prints
  `usage: set-source auto|monid|burners` and exits 2.
- Unknown subcommand handling elsewhere must not change.

Also make `x status` report it: the existing `source_mode` field already shows the resolved mode, and once H2 lands it
will show `burners` when the file says so. Do not add a second field.

Update the module docstring's usage block to list the new subcommand.

## H4 Selfcheck

Add cases, next free marker letter after the highest existing one:
- no file, no flag, no env -> `auto`
- file `burners`, no flag, no env -> `burners`
- file `burners` + env `monid` -> `monid` (env beats file)
- file `burners` + flag `auto` -> `auto` (flag beats all)
- file with junk (`{"source":"sft"}`) or not JSON -> `auto`, and no refusal
- `set-source` with a valid value writes the file and prints the documented line; with a bad or missing value prints the
  usage line and exits 2

Every case must use a temp path, never the real `state/x-source.json`.

## Rules

- Edit ONLY `cosctl.py`. Do not touch `monidread.py`, `xread.py`, `state/cold_hunt_helper.py`, docs or rules.
- Edit/write tools only, no bash writes, no git. Do NOT run anything.
- M1-M12, M7B, M2B and the `usage: x ...` line must stay byte-identical. The existing `x status` stub passthrough must
  still hold.
- Do not weaken any existing assertion.
- HARD 15-MINUTE CAP.

When done write `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-fixH-pi-report.md`. Reply with at most 10 lines.
