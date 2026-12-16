# Slice 2c Implementation Report: idea_hunt_helper.py selfcheck fixtures

File changed: `state/idea_hunt_helper.py`

## Summary
- Replaced the stub `selfcheck()` with a full offline fixture harness using temporary directories only.
- Added the missing `TERMINAL_STATUS` constant used by `_finalize_coverage` (`fresh`, `stale`, `missing`, `partial`, `pending`, `failed`), which would otherwise raise `NameError`.
- Added `_selfcheck_core` covering ingestion, freshness, coverage, context, dedupe, focus, replies, wave, format and QT fixtures.
- Added `_selfcheck_fallback` covering the serial fallback path with an injected runner and temp handoff file.
- No live commands or network calls in fixtures.

## Covered Section 2 Selfcheck Cases

### Raw ingestion and coverage
- Both raw shapes: X-style page with includes and Dec 15 `referenced_posts` / `cold_hunt_bundle` shape.
- Includes are context only and never returned as discovery rows; global user resolves author handle.
- Full notes and malformed files: bad JSON, filename/id mismatch, missing id, bad timestamp, future timestamp, unsupported kind, all recorded in coverage notes.
- Duplicate keys in `keys` and `fetch.fetches` deduped; duplicate row ids across keys merge.
- Conflicting snapshots: later snapshot wins, keys stay fresh; conflicting cold-bundle parent spec raises.
- Future and boundary ages: future beyond tolerance rejected, future within tolerance accepted, exact 12h fresh, 12.001h stale.
- Coverage states: valid empty, partial, pending, stale, failed, missing.
- Actual inbound versus outbound replies: `_own_posts` split, 30-day cutoff, `_originals` drops Ali and replies, pain confirmed only for inbound parent.

### Scoring and context
- Focus exclusions and dedupe: active focus removed by overlapping non-focus; token-subset focus hit; duplicate id, url, normalized text.
- Three handles versus three posts by one handle in wave detection.
- Zero medians no spike and no division by zero; exact 2.5x replies/views spike counts; just below does not.
- Single primary builder gem: evidence true/false cases, origin certainty `primary`, single gem cluster.
- Wave required fields present, including two extractive lines, unused angles, reply velocity and convergence accounts normal.
- 9999 followers included, 10000 excluded, missing bookmarks excluded, bookmark ratio path works.
- Seven-day repeats: repeat_count, repeat signal, author count; over 168h excluded, exact 168h included.
- 12h QT cutoff: 11.9h included with artifact signal, exact 12h excluded.
- Deterministic ties: lane priority and id ordering stable across shuffled input; shared source ids merge.
- `score_candidates` and `score_pool` shapes checked offline.

### Fallback and usage
- Monid result normalized with cost and budget reported; safe reason preserved.
- Truncated stdout never used for rows; handoff payload supplies rows.
- Nonce mismatch terminal with possible charge.
- Terminal refusal (nonzero) stops with no retries and possible charge.
- Ambiguous source terminal.
- Timeout terminal with possible charge.
- Four-call ceiling caps at four distinct queries; duplicate queries skipped; over-length query skipped.
- Burners fallback tagged when stderr/stdout carries `burners-fallback`; untagged burners source kept.
- Missing handoff terminal.

## Validation
- Ran `python3 -m py_compile state/idea_hunt_helper.py`: passed.
- Per instruction, did not run `--selfcheck` or any live command.
- Checked file for non-ASCII, em dash and en dash: zero found.
