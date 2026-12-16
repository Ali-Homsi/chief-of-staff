# Slice 1b (cosctl.py) implementation report

Date: 2026-12-15
Scope: `/home/xcreation/cos-agent/cosctl.py` only, plus this report.
No commits, no file writes via shell, no live commands, no tests or selfchecks run.

## Delivered

- Registered `grok-idea-bundle` in `cosctl.main` command tuple and dispatch map via `grok_bridge.idea_bundle_cmd`; updated the top docstring usage.
- Added `draft_mode`, `gate_steps`, `gate_locked`, and `push_cmd`; kept `gate_cmd(did, runner=None)` as a wrapper around `gate_locked`.
- Mode rules: explicit top-level `idea_version: 2` or inference from `blind_judge`, `angles_tested`, `hooks_tested`, `wave_caught`; legacy signals (`topic_source`, `cta`, `replaces_idea_id`, `redraft_token`, idea why prefixes); otherwise post. Invalid version values including bool fail.
- Ingest and update rules: reject divergent supplied `text` and `draft`, reject invalid versions and downgrades, reject divergent `dashboard_format` on v2, stamp `idea_version: 2` on new idea `add-draft` inputs and when an update introduces idea signals to a standalone post, preserve existing `original_format` and recorded `archetype`, and synchronize the old `draft` alias on updates.
- Gate rules: canonical `D[1-9][0-9]*` ids, one per-ID outer lock at `cos.RDIR/locks/idea-cli-D#.lock` with reentrant in-process tracking for `push_cmd` calling `gate_locked`, no `DRAFTS_LOCK` held across `cos` calls, gate-in snapshots `{items:[{...saved, draft: text}]}`, temporary absolute receipt directories, in-process imported `check_legacy_saved` for legacy cards, v2 local readable `image_path` check for visual cards, named step results with timeout/missing-output handling, staged hash verification, atomic receipt publish only after all checks pass and the saved snapshot still matches, and receipt invalidation on update, gate start, and failed push verification.
- Push rules: require an existing exact matching marker first, run `gate_locked(..., verify_only=True)` for v2 under the same outer lock without minting authorization, invalidate and refuse on failure before calling `cos.push_draft` once, preserve already-pushed and superseded outcomes, and map failures to non-zero exit codes in `main`.
- Updated `parallel_selfcheck`: fake success runners write temporary gate markers; added coverage for mode routing, gate step visual detection, all three gate modes, missing and forged receipts, failed later lint, metadata-only judge change on push verification, stale alias synchronization, update invalidation, image removal, changed text, no push on failure, duplicate and superseded redraft pushes, fake delivery, invalid ids, and ingest failures.

## Deviations and notes

- No test, selfcheck, or live command was executed, per task rules.
- Legacy mode calls the imported `check_legacy_saved` from `rules/ideas/lint-ideas.py`, which is delivered by slice 5. The selfcheck injects an override for that checker so slice 1's selfcheck can run offline without depending on slice 5 file contents; production gate code still imports the real slice 5 function.
- `push_cmd` calls `gate_locked` while holding the per-ID outer lock. To avoid a self-deadlock on the same lock, `_idea_cli_lock` tracks held canonical ids per thread and re-enters only for the same id.
- Gate receipt matching requires the exact emitted hash plus trailing newline, matching `lint-posts.py` and slice 5's `write_receipts`.
- `add-draft` and `update-draft` command strings were preserved for existing callers; `main` now maps their failure output to exit code 2.

## Unrun checks

- `python3 cosctl.py --selfcheck` was not run.
- No live gate, push, add-draft, update-draft, or `grok-idea-bundle` command was run.
