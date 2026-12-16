# Option B fix round 2 | helper slice | 2026-12-14

Implementer report for `docs/briefs/2026-12-14-option-b-cold-bundle-fix2.md`, following
`docs/briefs/2026-12-14-option-b-cold-bundle.md` (the original contract, gates and mandatory reads) and
`docs/briefs/2026-12-14-option-b-cold-bundle-fix1.md`. Every prior fix-round change is preserved unchanged:
unlabelled rows refused, null pages refused, raw media evidence kept, extra-ID validation, the schema's required
text cap, strict tone provenance and batch/uncertain-ID reporting.

## Files

- `state/cold_hunt_helper.py` (only source file changed).
- `docs/briefs/2026-12-14-option-b-cold-bundle-fix2-helper-pi-report.md` (this report, the only side file).

No commits, no test runs, no live reads, no X or dashboard action, no secrets, no writes outside those two files.
Read-only anchors were read, not modified: `~/Repos/x-creation/scripts/grok_drop.py` lines 150-203 and 275-292,
`scripts/grok_import.py` lines 1525-1605, `docs/grok/schemas.v1.json` lines 1-8 and 130-202.

## Changed functions

### 1. Raw evidence, from raw input through delivery

- New `TCO_RE`, `_url_entities`, `_tco_map`, `_expand_tco`, `_card_from_entities`, `_parent_card` (placed beside
  `_expand_entity_urls`).
  - `_tco_map` maps a t.co path to its real target, `unwound_url` first then `expanded_url`, from the tweet's and the
    note's own entities. A token with no real target is never mapped.
  - `_expand_tco` replaces only whole t.co tokens that appear in the text and have a target. A token that is the
    prefix of a longer token, or glued to surrounding text, is left exactly as it was, so no prefix and no prose is
    ever rewritten.
- `_expand_entity_urls` now shares `_url_entities` (same ordered, de-duplicated output) and still leaves text alone.
- `_normalize_raw_parent`: the chosen full text (note text, else tweet text) is link-expanded with its own entities,
  and `card` is no longer hardcoded `None`: `_parent_card` keeps a supplied card when it has a real title and URL,
  else derives a preview only from an entity that has both a title and a URL (with `description`, plus `domain`
  derived from the real URL host), else returns nothing and records no hold.
- `_quote_from_tweets`: the quoted text is expanded with the quoted tweet's own entities, so the quote reads as it
  really reads.
- `_normalize_ready_parent`: media is validated instead of copied blind. A non-list `media`, a non-object entry, an
  entry with no `src` string, and a malformed `poster` each add an explicit hold (`attachments are malformed`,
  `attachment N is not an object`, `attachment N has no source URL`, `attachment N has a malformed poster`). Entries
  are otherwise kept exactly as supplied, so raw media metadata (media_key, alt_text, variants, dimensions) stays
  local evidence.
- `build_cold_item`: post-projection proof now also covers source URLs. If an attachment `src` or `poster`, a card
  `title` or `url`, or a quoted post's `url` would be lost or shortened by the cold schema, the item is held with
  its id and reason. The attachment-count check is unchanged; the per-entry compare only runs when the counts
  agree, so a dropped entry is still reported as a lost attachment. Extra evidence keys never reach the dashboard:
  the envelope is still built from the named schema keys only and `sanitize` projects each nested object to its
  schema fields.

### 2. Bundle proof requirements in `push_cold`

- A candidates document with a `bundle_id` now refuses `--allow-no-tone` and `--skip-fact-check` before any
  submission (`nothing was sent`, exit 1), because the bundle's own tone read and fact check are what the bundle
  exists to prove. A candidates file without `bundle_id` keeps both legacy overrides exactly as before.
- The hints that used to point at those flags now only offer them on the legacy path (`or pass --allow-no-tone`
  only when there is no bundle id), so the tool never advises a flag it will refuse.
- Docstrings updated (module usage section and `push_cold`).

### 3. Unambiguous acceptance in `submit_cold_part`

- New `DROP_NAME_RE`, `IMPORT_SUMMARY_RE`, `IMPORT_STUB_RE`, `SWEEP_LINE`, `SWEEP_STUB`, `PENDING_LINE_RE`,
  `REFUSED_LINE_RE` and pure `parse_drop_result(text, want)`.
- Acceptance is read from the real two-line shape of `grok_drop.py`: an optional `dropped <name>` line whose name
  matches what `drop()` writes (`YYYYMMDDTHHMMSSZ-8hex.json`), then exactly one result line, which must be
  one of:
  - the importer's own summary as printed by `grok_import.py` line 1588:
    `grok_import: <n> files, <n> items accepted, <n> duplicate, <n> rejected` with the optional
    `, <n> re-sent files skipped` suffix;
  - the exact sweep line `imported by the sweep, see Settings > Grok bots` (and its bare offline stub form
    `imported by the sweep`, which the existing selfcheck uses);
  - the offline stub form `<n> items accepted`.
- Refused as a whole part, with a safe reason and no replay: no result line, a dropped-file line with no result,
  more than one result line (duplicated or contradictory output), a pending line, a refusal, a nonzero rejected
  count, a nonzero duplicate count, a summary claiming accepted items from 0 files, and any count that is not
  exactly the part's item count. An unrecognised result line is refused rather than pattern-matched loosely.
- `submit_cold_part` no longer prints or stores the subprocess output: the `grok_drop rc=...` echo and the
  `info["text"]` field are gone. It now returns only safe counts (`accepted`, `rejected`, `duplicate`, `sweep`,
  `form`, `recorded`) and a reason. Recording still happens only after a full, unambiguous acceptance, and the
  caller still stops before the next part and reports the uncertain part, its ids and the parts already confirmed.

### 4. Offline selfchecks (by inspection only)

- Group 14: added a t.co/entity fixture proving note-level and tweet-level expansion in parent and quoted text, an
  unmapped token left untouched, prefix safety (`aaa` vs `aaab`), a real derived preview card (title, url,
  description, domain), an ordinary post with no card keeping no hold (`held == 0`), and two normalized attachments
  with no `src` held by name.
- Group 15/16: added direct `parse_drop_result` cases for the real summary, the re-sent suffix, the exact sweep
  line, the bare sweep stub and the bare count stub, plus eleven refusals (missing, dropped-only, rejected,
  duplicate, short, contradictory 0-files, pending, refused, unrecognised, two summaries, two stubs). The drop stub
  now returns the real `dropped ...` + full summary form, the sweep run uses the exact real sweep line, and new
  push-level cases prove a duplicated result line stops the part with nothing recorded. Added a bundle wave that
  succeeds with its own matching tone document, records its id, and refuses both legacy overrides with no
  submission and no exclusion write.
- Group 17: added holds for a shortened attachment `src`, a truncated card title and a quoted URL the schema cannot
  carry, alongside the existing over-cap text, quote and attachment cases.

## Assumptions

- A nonzero `duplicate` count in the importer summary is treated as an incomplete acceptance and refused (the
  post may well be on the dashboard already, but the part is then left for reconciliation rather than recorded).
  Zero is the only clean value, exactly as for `rejected`. This also covers the "duplicate output" reading of the
  brief: two result lines are refused before any count is read.
- The dropped-file line is only recognised in its real form and only as the first line. Any other first line makes
  the output two lines, which is refused as ambiguous rather than guessed at.
- `SWEEP_STUB` (bare `imported by the sweep`) stays accepted because the brief says to keep the existing offline
  stub forms; the exact `SWEEP_LINE` is what a real run prints and is also covered.
- "Keep raw media metadata locally" is implemented by keeping each supplied media entry intact in the candidate (and
  the resolved raw entry in the bundle path), not by adding a new separate evidence blob. Only `kind`, `src` and
  `poster` are ever projected into a `grok.cold.v1` item.
- A `poster` that is present but not a non-empty string is treated as malformed media and held, since a dropped
  poster is lost evidence for a video attachment.
- A derived card's `domain` comes from the real URL host (no `www.`), never invented; `description` is only added
  when the entity carries one.

## Deviations

None.

## Gate status

Not run. Per the brief, implementers do not run tests or `--selfcheck`; the file was syntax-checked by compiling it
in memory with `compile()` (no bytecode written to disk) and every altered selfcheck was re-read for consistency by
inspection. The orchestrator owns the static review, the compile probe of both entry points and Ali owns
`python3 state/cold_hunt_helper.py --selfcheck`.

## Unresolved risks

- Acceptance is now strict on shape: if the Grok/dashboard side ever changes `drop()`'s filename or the importer's
  summary line, parts will refuse instead of recording. That is fail-closed and deliberate, but it stops a wave
  until the format is matched again.
- A whole-file re-send (`1 files, 0 items accepted, ..., N re-sent files skipped`) is refused as short. The items
  are already on the dashboard in that case, so the wave stops for reconciliation rather than silently recording.
- A real run that imports more than the submitted part in the same run (a concurrent file) reports
  `accepted != want` and is refused; nothing is replayed and the dashboard can be compared by hand.
- Entities that duplicate the same t.co token with different targets keep the tweet-level target (the first one
  seen). Real API payloads map duplicate tokens identically, so this only matters for a malformed bundle.
