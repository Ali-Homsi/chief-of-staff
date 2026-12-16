# Option B fix round 1 | helper slice | 2026-12-14

Implementer report for the helper slice of `docs/briefs/2026-12-14-option-b-cold-bundle-fix1.md`, following
`docs/briefs/2026-12-14-option-b-cold-bundle.md` and its mandatory reads, hard limits and original gates.

## Files

- `state/cold_hunt_helper.py` (only source file changed).
- `docs/briefs/2026-12-14-option-b-cold-bundle-fix1-helper-pi-report.md` (this report, the only side file).

No commits, no test runs, no live reads, no X or dashboard action, no secrets, no writes outside the two files above.

## Changed functions

- `_bundle_page`: an object that carries `includes` but no `data` is now refused as an includes-only page instead of
  being read as one parent row. `data: null` still means zero rows inside an explicit `data` page.
- `manual_parent_ids` / new `_manual_parent`: `None` (missing or null `manual_replies`) raises instead of reading as
  "Ali answered nothing". A row whose `replied_to` reference and explicit parent id disagree, or that carries two
  different `replied_to` ids, raises instead of picking one. A valid `[]` still returns an empty set.
- `_normalize_bundle_reply`: directness is proved only by a matched `replied_to`, a matched explicit parent id, or a
  normalized `direct: true`. Absence of a signal is no longer inferred as direct. A retweet, two parents, or a
  normalized flag that contradicts the references makes the row unusable (dropped). Reply likes fall back to the raw
  `public_metrics.like_count` while an explicit normalized `likes` (including 0) still wins.
- `normalize_bundle_thread(parent, thread, shared_users=None)`: users join the shared bundle includes, then the
  thread's own `includes`, then the nested replies page's `includes` (most local wins). A positive-reply parent with
  no provable direct sample stays `unread`; a genuine 0-reply parent stays read.
- `parse_cold_bundle`: requires `source == "grokbot-x-api"` exactly; requires an explicit `manual_replies` key (a
  valid `[]` accepted) and validates it; requires a `threads` object; requires `parents` or top-level `data` and
  refuses null either way. Manual parent IDs are applied inside the pure parser (report adds `manual_excluded`) as
  well as in the command wrapper.
- `unpack_bundle_cmd(rest, now=None)`: optional clock for the offline selfcheck only (no CLI flag, public command
  form unchanged). Still validates manual replies before parsing and leaves the previous outputs untouched on any
  refusal or argument error.
- `push_cold`: bundle tone provenance stays strict. A tone document with no `_meta.bundle_id`, or one that names a
  different bundle, is refused with guidance to use the matching `unpack-bundle --out-tones` output for that bundle
  and never a legacy or foreign tone file. A failed part now always reports the part's batch id, the grok_drop count
  it parsed (0 when none) and every uncertain tweet id, including on exception, timeout or zero, with no replay.
- `selfcheck` group 14/17: `_bp(0)` now really has 0 replies and `_bp(1)` 2, matching their thread fixtures. The
  unpack command selfcheck injects `now_b` through the new optional clock. Added compact regressions for: missing or
  null `manual_replies`, conflicting manual parents, manual exclusions applied by the pure parser, wrong/missing
  source, missing/null `threads`, null/missing `parents`, includes-only `parents`, directness with no signal /
  nested / contradicted evidence, raw `public_metrics.like_count`, shared users plus nested replies-page includes,
  zero-reply vs unread parents, and a bundle tone file with no provenance.

## Assumptions

- `source` must be exactly `grokbot-x-api`; a bundle from any other transport is refused whole.
- An explicit 0-reply parent is read (`unread: false`), a missing thread for a positive-reply parent is unread.
- The new `now` argument on `unpack_bundle_cmd` is a selfcheck-only clock; it is not reachable from the CLI.
- `normalize_bundle_thread` keeps its old two-argument behaviour; the third argument is optional.

## Deviations

None.

## Gate status

Not run. Per the brief, implementers do not run tests or `--selfcheck`; the file was syntax-checked by compiling it in
memory and every altered selfcheck was re-read for consistency by inspection. Ali owns
`python3 state/cold_hunt_helper.py --selfcheck`.

## Unresolved risks

- A real routine bundle that omits `manual_replies` or `threads`, or sends replies without a `replied_to` /
  `direct: true` signal, will now be refused or left unread. That is the intended fail-closed behaviour but it can
  stop a whole wave until the routine sends the full contract shape.
- `manual_excluded` is a new report key only; no existing consumer reads `report` keys destructively.
