# Slice 2 Pi Report: Request-by-ID Staging, Resolver CLI, 50 Cap, Follow-up Preplanning | 2026-12-15

- [x] Slice 2 implemented and reported (implementation only; no tests, selfchecks, compiles, CLI or live runs executed, per brief)

## Files changed (slice ownership respected)

- `/home/xcreation/cos-agent/grok_bridge.py`
- `/home/xcreation/cos-agent/cosctl.py`

No other file was written. `state/cold_hunt_helper.py` (Slice 3) and `grok_bundle_adapter.py` (Slice 1) are untouched; the adapter is imported, not duplicated.

## Contract A: staged request and ID-only webhook (`grok_bridge.py`)

- `REQ_DIR = DIR / "state" / "grok-requests"`, `REQ_ID_RE = ^vps-[A-Za-z0-9_-]{1,76}$` (fullmatch everywhere), `STAGED_KINDS = ("x_fetch", "cold_hunt_bundle")`.
- `stage_request(payload, req_dir=None) -> Path`: creates the directory with mode `0o700` when missing, refuses a symlinked, non-directory or non-private directory, refuses an existing or symlinked destination, writes a per-process `O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_NONBLOCK` temp at `0o600`, `flush` + `os.fsync`, `os.chmod(tmp, 0o400)`, commits with no-clobber `os.link(tmp, dest)`, and always `os.unlink`s the temp in `finally`. The file holds the exact complete request JSON, no wrapper envelope.
- `send(..., log_kind=None)`: the log line records the true `kind` while the wire body stays whatever was passed.
- `send_staged(payload, conf=None, opener=..., log=None, now_ts=None, req_dir=None, sender=None)`: when `sender is None` the config preflight and `MAX_PER_HOUR=60` guard run BEFORE staging, so a refused call writes no file; staging runs BEFORE the webhook; any staging error returns `(False, safe_msg)` with no inline fallback and zero sends; the webhook is called once with exactly `{"id": rid}`. Prints the staged path plus the id and inbox path on acceptance, never the URL or token.
- `fetch_cmd`: new `--dry-run` (supported by adding `dry-run` to the boolean flag set in `_flags`), refuses `--dry-run --wait`, live path uses `send_staged`. `cold_bundle_cmd` live path uses `send_staged`. `ask_cmd` (`kind: "message"`) is unchanged and stays inline; `grok-inbox`, `--wait`, `--timeout`, `--dry-run` behavior preserved.

## Safe read-only resolver (`grok_bridge.py`, `cosctl.py`)

- `read_staged_request(rid, req_dir=None)`: strict single id, directory must exist, not be a symlink; opens with `O_RDONLY|O_NOFOLLOW|O_NONBLOCK` inside the resolved directory, verifies `S_ISREG` and a private mode (no group/other bits), parses JSON, requires `doc["id"] == rid` and a stageable `kind`.
- `request_cmd(rest, req_dir=None)`: exactly one positional id, exit 2 on bad args or a bad id (flags, globs, traversal, dots), exit 3 on a missing, invalid, symlinked, non-private or mismatched file, otherwise prints the document and exits 0.
- `grok_bridge.py` now has `main()` and `if __name__ == "__main__"` dispatching `resolve <id>` and `--selfcheck`, exit 2 on anything else. Import stays side-effect free.
- `cosctl.py`: `grok-request` added to the docstring and the dispatch map, `grok-fetch` and `grok-cold-bundle` usage lines updated, and `--selfcheck` now also runs `grok_bundle_adapter.selfcheck()`.

## 50 cap, `--followup`, and the `--wait` adapter

- `COLD_MAX_API_READS = 50`, `--max-api-reads` (default 50, whole number >= 1) wired through `_bundle_options`, `_parse_bundle_args` and `gate1["max_api_reads"]` (default output unchanged apart from that key).
- `--followup FILE` added to `_parse_bundle_args`; `plan_followup(followup_doc, exclude_ids, max_age_h, now=None)` is pure: validates the schema (`vps.cold_followup.v1`), accepts object or bare-id entries in `post_ids` / `threads` / `thread_ids`, rejects malformed ids, reply counts and timestamps (a naive or non-timezone `created_at` is refused), drops ids in `exclude_ids` or stale (`age_h >= max_age_h` when `created_at` is present), unions thread parents into the post batches with the plan order preserved and both collections deduped, keeps the plan's `source` hints in `source_by_id`, batches posts at 100 per `followup:posts:<n>`, and packs threads into 512-character `(conversation_id:A OR ...) is:reply` queries at 6 per query for 1 to 5 or unknown replies, 3 per query for 6 to 14, and 1 per query for 15 and above.
- `build_cold_bundle(..., followup=None)` attaches the block only when it carries work, in the contract key order `post_batches`, `source_by_id`, `thread_queries`. An empty or absent plan omits `followup` entirely.
- The `--dry-run` stderr summary now also reports `max_api_reads` and either the follow-up counts or "no follow-up ids retained".
- `cold_bundle_cmd --wait` adapts the result through `grok_bundle_adapter.adapt_cold_bundle` before `_bundle_result_problem`, `_bundle_parent_count` and `_bundle_thread_count`, turning any adapter `ValueError` into exit 3 with the safe "bad result collection" message, and reports `x_reads_used` next to `max_api_reads` plus an explicit line when the run spent more than the cap.

## Offline selfcheck coverage added

`selfcheck()` keeps every existing check and now also runs `_staging_selfcheck()` plus the extended `_cold_bundle_selfcheck()`:

- Staging happens before the webhook; the directory is `0700`, the file `0400` and regular; the file holds the whole payload; the logged `kind` is the true kind for both storable kinds.
- A duplicate id is refused with no overwrite and no second send; a non-directory target, a non-private directory, a symlinked directory and a symlinked request file are refused.
- A missing config and a spent rate guard refuse before any directory or file is created; malformed or unstaged payload shapes are refused up front with nothing written.
- `ask_cmd` still sends inline with `kind: "message"` through the module transport and stages nothing; `grok-fetch --dry-run` prints the request, stages nothing, sends nothing and refuses `--dry-run --wait`.
- The resolver reads a valid id and refuses traversal, dots, a `.json` suffix, flags, globs, an over-long id, a missing id, a symlink, a mismatched id, a wrong kind and a world-readable file; `request_cmd` returns 0, 2 and 3 as specified.
- `--max-api-reads` default 50, valid overrides, and refusals for 0, negative, fractional, boolean, string and missing values at both the option and parser layers; `--followup` parsing and its refusals.
- `plan_followup` covers the exact contract example (exclusions, staleness, thread union, `source_by_id`, thread query text and keys), bare-id lists, empty plans, 250 ids chunking as 100/100/50, the 6/3/1 thread packing tiers, unknown reply counts, 512-character bounds, non-mutation, and refusals for malformed plans, ids, reply counts and timestamps.
- `build_cold_bundle` omits `followup` when empty, keeps the contract key order when present, carries `max_api_reads` in `gate1` and refuses a malformed block.
- `--wait` counts the Dec 15 raw shape correctly through the adapter (`includes.posts`, `_spec`, `referenced_posts`, `repost_count`, bare-list threads, `+00:00`), rejects a non-UTC `fetched_at` with exit 3, reports reads against the cap, and a `--followup` dry run reports the attached counts.

## Deviations

- Follow-up threads whose `replies` count is exactly `0` are not packed into a thread query, because there is nothing to read; `post_ids` are unaffected. The contract only emits `replies >= 1`.
- Unknown or missing reply counts are treated as the low tier (6 per query), and the three tiers are packed in ascending order (low, then mid, then high) so small threads keep priority.
- `threads` and `thread_ids` parents are unioned into `post_batches` (an unread thread still needs a fresh parent), and `source_by_id` carries the plan's `source` hints only for retained ids.
- `read_staged_request` refuses a staged file that is readable by group or other, not only a symlinked or irregular one, following the review clarification to refuse non-private files.
- `_cold_bundle_selfcheck` pins `new_id` to a per-run counter inside its temp tree so repeated runs in one second cannot collide on a staged id; production `new_id` is unchanged.
- Non-private existing request directories are refused rather than repaired with `chmod`, per the same clarification.
- Slice 1's adapter is imported at module load (`import grok_bundle_adapter`); it is stdlib only and has no import side effects.
- No tests, selfchecks, compiles, CLI, network or live runs were executed. Ali's offline gates (`python3 cosctl.py --selfcheck`, `python3 state/cold_hunt_helper.py --selfcheck`) remain unrun.
