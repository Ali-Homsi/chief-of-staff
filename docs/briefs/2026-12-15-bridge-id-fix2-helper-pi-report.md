# Bridge ID Fix2 Helper Pi Report | 2026-12-15

- [x] Helper slice implemented and reported (implementation only; no tests, selfchecks, compiles, CLI entry points or live runs executed, per brief)

## Files written

- `/home/xcreation/cos-agent/state/cold_hunt_helper.py`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-15-bridge-id-fix2-helper-pi-report.md`

No other file was written.

## What changed

### 1. Unread thread source preserved in the follow-up plan

- `build_followup_plan` now carries `source` on every `threads` entry, just as `post_ids` already did. A thread row with no holds still keeps its source in the plan's `threads` section, so both plan sections preserve source.
- Verified in group 18 that `76010` keeps `lane:x-creator-growth` in `threads` (both the in-memory plan and the written file). Group 18 also checks that `76005` keeps `breakout list` in both `post_ids` and `threads`.

### 2. Follow-up generic source resolution

- In `parse_cold_bundle`, when the adapted row's source is the generic `followup` from `_spec` and `source_by_id` has a more specific value for that id, the specific value is used.
- An explicit specific source (anything other than `followup`) still wins. A missing or non-specific `source_by_id` keeps `followup` and never guesses a lane.
- Group 18 now maps `76011` through `source_by_id` to `watchlist.md`, and adds a standalone fixture proving explicit `breakout list` wins over `watchlist.md` while an unmapped follow-up row stays `followup`.

### 3. Coverage and evidence-ready reporting

- `parse_cold_bundle` report now includes `unheld` and `evidence_ready`, with `evidence_ready` computed as retained minus the union of `held_ids` and `unread_thread_ids` (overlap subtracted once). `unread` is also exposed alongside the existing tone counters.
- `unpack-bundle` now reports:
  - `retained`, `held`, `unheld`, `unread`, `evidence-ready` on a coverage line, explicitly labeled pre-editorial coverage and never proof of approval.
  - retained vs target and evidence-ready vs target separately, with distinct surplus/shortfall wording.
  - `goal` only says `target met` for evidence-ready coverage, never for 30 retained when any lack evidence.
  - All retained candidates, including surplus and held rows, remain saved in the candidates document.
- Report keys added/kept: `unheld`, `unread`, `evidence_ready`, `target`, `surplus`, `retained_surplus`, `retained_shortfall`, `evidence_surplus`, `evidence_shortfall`, `shortfall`, `goal`.

### 4. Group 18 temporary directory

- Group 18's CLI fixtures now run in their own `tempfile.TemporaryDirectory`, created at the start of the fixture block and cleaned up in the block's `finally` (with the `load_exclusions` restore). Group 18 no longer writes into the cleaned-up outer temp path.
- Updated the selfcheck docstring to say scoped TemporaryDirectories.

### 5. Fixture assertions

- Group 18 asserts retained/held/unheld/unread/evidence-ready = 4/1/3/2/2, the new coverage and target-detail lines, and the `2/30 evidence-ready` shortfall wording.
- Surplus fixture asserts retained 31, held 0, unheld 31, unread 0, evidence-ready 31 and keeps the 31 candidates.
- Added a 30-retained fixture with one held row (29 evidence-ready) that asserts `target met` is absent from output, the 29/30 shortfall is reported, and all 30 candidates (including the held row) are saved.
- Updated plan assertions for source on both plan sections and the follow-up source tests.

## Deviations

- No tests, selfchecks, compiles, CLI entry points, network calls, X actions or config reads were run, per the brief. `selfcheck()` is updated but unrun.
- Used read-only file inspection only; no shell writes, `rm`, builds, package commands or network were used.
- Group 18 uses an explicitly created `TemporaryDirectory` cleaned in `finally` instead of reindenting the fixture block into the outer `with` block, keeping the diff smaller while giving group 18 its own scoped directory.
- Added `source` to `threads` plan entries and extra report keys, both additive to the Contract B plan and existing report shape.
- Noticed but did not touch: Slice 2 `grok_bridge.plan_followup` already reads `source` from `threads` entries and unions thread ids into post batches, so the added thread source feeds it without any Slice 2 edit here.
