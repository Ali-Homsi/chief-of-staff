# Bridge ID fix1 Pi report | 2026-12-15

- [x] Fix1 implemented and reported (implementation only; no tests, selfchecks, compiles, CLI or live runs executed)

## Files changed

- `/home/xcreation/cos-agent/grok_bridge.py`

That is the only file written, so the original brief's slice 2 ownership (`grok_bridge.py` and `cosctl.py`) is respected and `cosctl.py` needed no change for these three fixes. `grok_bundle_adapter.py`, `state/cold_hunt_helper.py`, the rules folder and all state files are untouched. No commit, no live action, no X read.

## 1. Private directory resolved once through a no-follow descriptor

- `_open_req_dir(req_dir=None, create=False)` replaces the old path-only `_req_dir`. It opens the directory with `os.open(dir, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_NONBLOCK)` and verifies the descriptor with `os.fstat`: regular directory, `st_uid == os.geteuid()`, no group/other permission bits. A symlinked directory, a non-directory, another user's directory or a `0755` directory is refused. `create=True` only ever makes a missing directory `0700`; `create=False` (every read) never creates anything.
- `stage_request` now does all work relative to that descriptor (`dir_fd=` / `src_dir_fd=` / `dst_dir_fd=`): the duplicate check is `os.stat` with `follow_symlinks=False`, the temp file is `O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_NONBLOCK` at `0o600`, `fchmod(0o400)` after `fsync`, publication is still a no-clobber `os.link`, and the temp file is unlinked only when this call actually created it (`created` flag), so a failed `O_EXCL` never removes another file.
- `read_staged_request` opens the file relative to the same verified descriptor with `O_RDONLY|O_NOFOLLOW|O_NONBLOCK`, checks `S_ISREG`, file ownership and private mode by `fstat`, and converts any open failure (missing, symlink, unreadable) into a safe `ValueError` with only the error class name. The old resolver accepted a `0755` directory with a private file; it is now refused.

## 2. Thread dedupe before tier assignment in `plan_followup`

- `threads` and `thread_ids` are merged through a `thread_by_id` map: first plan position decides order, and the largest known `replies` count decides the tier. Duplicate parents are no longer queried in both the low and high tier (the reported `replies: 1` plus `replies: 20` case). Staleness and exclusion checks still run per entry before the dedupe, the parent is still unioned into `post_batches` exactly once, and `source_by_id` hints are kept.

## 3. `send()` no longer posts a full staged request inline

- `send(...)` gained `req_dir=None` and routes any payload whose `kind` is in `STAGED_KINDS` (`x_fetch`, `cold_hunt_bundle`) to `send_staged(payload, conf=conf, opener=opener, log=log, now_ts=now_ts, req_dir=req_dir)`, so the injected transport, config, log and clock all carry through.
- Recursion is avoided because `send_staged` posts the ID-only body `{"id": rid}`, which has no `kind` and therefore stays on the inline path. The teammate message path (`kind: "message"`) is unchanged and still logs its own kind. The staged path still logs the true kind via `log_kind`.

## Synthetic coverage added (no tests run)

`selfcheck()` keeps every existing check, and the old `send` fixture was replaced as asked:

- The old fixture now uses a temp request directory and a real dummy `x_fetch` (`{"user": "Ali_Homsi", "limit": 3}`), asserts the wire bytes are exactly `{"id": "vps-1"}`, asserts the staged file holds the whole request and that the log records `x_fetch`.
- `_staging_selfcheck` adds: a direct `send()` of a full `cold_hunt_bundle` stages and sends only the id; a `message` still goes inline in full; a `0755` directory with a private file is refused on read; a symlinked directory is refused on read.
- `plan_followup` coverage adds a parent listed at `replies: 1` in `threads` and `replies: 20` in `thread_ids`: one query, one parent id, packed in the high tier, plus one `post_batches` entry per parent.

## Deviations and unrun checks

- Ownership is verified for both the directory and the staged file (`st_uid == os.geteuid()`). That is fail-closed and matches the "verify ownership" instruction; it was not in the old code.
- The directory is opened read-only even for staging, with every write done through `dir_fd`; this keeps one verified descriptor per operation without reopening a mutable path.
- `cosctl.py` was deliberately left untouched: none of the three fixes changes its interface, and the brief limits this task to `grok_bridge.py` plus this report.
- No tests, selfchecks, compiles, CLI probes, network or live runs were executed. Ali's offline gates (`python3 cosctl.py --selfcheck`, `python3 state/cold_hunt_helper.py --selfcheck`) remain unrun and unclaimed.
