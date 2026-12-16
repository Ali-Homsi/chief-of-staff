# Slice 3 Pi Report: Helper Adapter Integration, Coverage Reporting, Follow-up Plan | 2026-12-15

- [x] Slice 3 implemented and reported (implementation only; no tests, selfchecks, compiles, CLI entry points or live runs executed, per brief)

## Files written (slice ownership respected)

- `/home/xcreation/cos-agent/state/cold_hunt_helper.py`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-15-bridge-id-s3-pi-report.md`

No other file was written. `grok_bundle_adapter.py` (Slice 1), `grok_bridge.py` and `cosctl.py` (Slice 2) are untouched; the adapter is imported, not duplicated.

## What changed

### 1. Common adapter wiring

- Added `_ROOT_DIR = Path(__file__).resolve().parent.parent`, inserted it into `sys.path` when missing, and imported `adapt_cold_bundle` from `grok_bundle_adapter`.
- `parse_cold_bundle` now calls `adapt_cold_bundle(doc)` before its own validation, so every caller gets the Dec 15 raw shape normalized once. No adapter rule is copied into the helper.
- `unpack_bundle_cmd` calls `adapt_cold_bundle(doc)` after the inbox filename/id check and before `manual_parent_ids`. An adapter `ValueError` is refused with exit 1 and nothing written.
- Every existing Gate 1 check, hold rule, direct-reply proof rule, `push-cold` guard and bundle override ban is unchanged.

### 2. `--out-followup` and `--target`

- Added pure `build_followup_plan(cand_doc, tone_doc, max_age_h)` producing `vps.cold_followup.v1`:
  - `schema`, `source_bundle_id`, current UTC `created_at`, `max_age_h`
  - `post_ids` for retained candidates with nonempty `holds`, carrying `id`, `source`, `created_at`, `reasons`
  - `threads` for retained candidates with `replies >= 1` whose tone entry is `unread: true`, carrying `id`, `replies`, `created_at`
  - candidate priority order preserved and ids deduped.
- `unpack_bundle_cmd` now accepts `--out-followup FILE` and `--target N` through `_pop_flag_strict`. `--target` defaults to 30, must be a whole number >= 1, and is reporting-only; it never caps survivors.
- The inbox, `--out-candidates`, `--out-tones` and optional `--out-followup` must resolve to distinct files.
- The follow-up plan is built only after candidates and tones build cleanly, and is written atomically with `_atomic_write_json`.
- Docstring usage lines updated at the top of the file and in `unpack_bundle_cmd`.

### 3. Usage, coverage, goal and surplus reporting

- `parse_cold_bundle` now reports `x_reads_used`, bundle `stats`, `held_ids`, `unread_thread_ids`, and `threads_unassigned` plus its reply-row count when present. Existing report keys are unchanged.
- `unpack-bundle` now prints:
  - `usage N X read(s)` with `discovery_specs`, `thread_queries`, `thread_parents`, `search_page_cap`, `thread_replies_unassigned` when supplied
  - target result: `surplus +N kept`, `target met (N/N)` or `target not reachable (N/target); no padding`
  - held count with the first 10 ids
  - unread positive-reply thread count (existing line) plus the first 10 ids
  - `threads_unassigned` group and reply-row counts when present
  - follow-up plan path and post/thread counts when written.

### 4. Offline selfcheck

- `selfcheck()` keeps all existing checks and adds group 18 (count raised to 18). It covers:
  - `+00:00` `fetched_at` normalization; naive and `+03:00` refusal
  - `includes.posts` quote resolution
  - `_spec` to `source` mapping for `lane:`, `watch:`, `breakout`, `followup:posts:`; unknown `_spec` refused
  - `referenced_posts` `reposted`/`replied_to` dropped and `quoted` kept
  - `repost_count` `0` preserved, both counts absent dropped as `missing_metrics`, unequal pair refused
  - bare list `threads[pid]`: direct read vs `[]` unread vs nested-only unread
  - `manual_replies` with `referenced_posts`
  - `--out-followup` contents, distinct-path refusal, and Contract B shape compatibility
  - reporting of usage, coverage counters, held and unread ids, `threads_unassigned`, `<30` shortfall text, and `>30` surplus with all 31 retained.

## Assumptions

- `threads_unassigned` is a mapping of group key to reply rows (as in the Dec 15 raw bundle), so the report carries both the group count and the reply-row count.
- `build_followup_plan` uses the current UTC time for its own `created_at`; every other field is derived from the two documents.
- The follow-up plan is a local hint file only; it neither wakes Grok nor grants any read.
- The adapter call is idempotent, so the unpack-path call and the `parse_cold_bundle` call are safe together.

## Deviations

- Used read-only shell inspection (`ls`, `grep`, `wc`, `head`, `tail`) to locate anchors and inspect file shapes. No shell writes, `rm`, tests, builds, `tsc`, `npm`, CLI entry points, network calls, X actions or config reads were performed.
- Added extra `report` keys beyond the named ones (`bundle_stats`, `held_ids`, `unread_thread_ids`, `target`, `surplus`, `goal`, `followup`, `threads_unassigned_replies`) to satisfy the reporting contract without breaking existing keys. No existing key changed.
- `threads_unassigned` is reported as both group count and reply-row count, because the real Dec 15 bundle stores a mapping of groups to reply rows and the brief asks for a count without defining which level.
- No tests, selfchecks, compiles, CLI or live runs were executed. `python3 state/cold_hunt_helper.py --selfcheck` is written but unrun; Ali owns the offline gate.

## Gate status

- Not run, per brief: `python3 state/cold_hunt_helper.py --selfcheck`.
- Implementation is expected to be exercised by the orchestrator's entry-point probe (`unpack-bundle --invalid`) and Ali's offline gate.

## Unresolved risks

- `state/cold_hunt_helper.py` now imports `grok_bundle_adapter.py` at module load, so the helper requires Slice 1's file at the repo root. That is the intended contract.
- The follow-up plan's own `created_at` is time-dependent; selfcheck asserts only a UTC `Z` form.
- The selfcheck additions are unrun and may need a small adjustment if an existing fixture interacts with the new adapter call in a way not visible from static reading.
