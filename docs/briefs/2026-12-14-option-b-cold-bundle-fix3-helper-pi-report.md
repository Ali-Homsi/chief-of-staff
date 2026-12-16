# Option B fix round 3 | helper slice | 2026-12-14

Implementer report for `docs/briefs/2026-12-14-option-b-cold-bundle-fix3.md`, following
`docs/briefs/2026-12-14-option-b-cold-bundle.md` (the original contract, gates and mandatory reads),
`-fix1.md`, `-fix2.md` and `-fix2-addendum.md`. Every earlier fix-round change is preserved untouched: the unknown
delivery count handling, CLI path validation, the module and `push_cold` docstrings, the unlabelled-row and null-page
refusals, raw media evidence, extra-ID validation, the schema text cap, strict tone provenance and batch/uncertain-ID
reporting.

## Files

- `state/cold_hunt_helper.py` (only source file changed).
- `docs/briefs/2026-12-14-option-b-cold-bundle-fix3-helper-pi-report.md` (this report, the only side file).

No commits, no test or selfcheck runs, no live reads, no X or dashboard action, no secrets, no writes outside those
two files. Read-only anchors read, not modified: the mandatory rule files listed in the brief,
`/home/xcreation/Repos/x-creation/docs/grok/schemas.v1.json` lines 1-8 and 130-202.

## Changed functions

### `READY_ROW_KEYS`, `READY_SCALAR_FIELDS`, `READY_COUNT_FIELDS` (new constants, beside `RAW_ROW_KEYS`)

The normalized names a routine may add to a raw v2 row. They make a mixed row recognisable and say which normalized
fields are resolved as scalars and which as counts.

### `_ready_stated(row, field)` (new, small helper)

Whether the row itself states a normalized field. `author` also counts when only `handle` is stated, matching
`_normalize_ready_parent`.

### `_mixed_parent_entry(row, raw_entry, ready_entry, ready_holds)` (new)

One canonical entry from a row carrying both forms, resolved field by field. It reuses `_normalize_raw_parent`,
`_normalize_ready_parent`, `_count_or_none`, `_tco_map` and `_expand_tco`; no normalizer is duplicated.

- Gate 1 evidence joins both forms: `references` is the ordered union of the raw `referenced_tweets` types and the
  stated normalized `references`, so a `replied_to` or `retweeted` hidden in either form still drops the row.
- Text: the raw note-derived text wins when it carries content (`note_tweet.text` before `text`, per the contract),
  otherwise the stated normalized text; the chosen text is then expanded with this post's own `url` entities, so a
  mixed row keeps the full note text and its real links.
- Profile, time, language and URL resolve independently: a stated normalized value wins, a blank string counts as a
  gap the raw join fills (`reply_settings: ""` is a real value), and each field falls back on its own, so a partial
  profile never blocks another field.
- Counts: a stated normalized metric wins, a genuine `0` included, validated through `_count_or_none`; an absent or
  `null` metric falls back to the raw `public_metrics` and user join; a stated but malformed metric adds
  `malformed explicit <field>` and falls back to the raw value.
- Attachments: a stated `media` list is used whole. If the raw `attachments.media_keys` names more attachments than
  the stated list covers, `explicit media covers X of Y raw attachment(s)` is held, so no required attachment is
  silently discarded.
- Quote and card: a complete stated quote or card is used as it is (with `includes` missing), otherwise the raw join
  or raw entity derivation supplies it. A stated quote naming a different author than the raw quote join is held.
- `expanded_urls`: every valid explicit URL in order, followed by the raw entity URLs it does not repeat.
- Holds: a supplied join is never reported missing. The filtered holds are `unresolved author` /
  `unresolved author join` (dropped when an author is known), `unresolved quote join` (dropped when a quote is
  present), `incomplete card` (dropped when a card is present), and the raw `unresolved media key` /
  `media key ... has no playable url` holds (dropped when the row stated its own attachment list, which the count
  conflict above then covers). Malformed explicit evidence from `_normalize_ready_parent` is always kept, and
  conflicts are appended. Duplicates are removed in place.

### `normalize_bundle_parent(row, includes, source)`

The `raw and ready` refusal is gone. The row is described as raw (any `RAW_ROW_KEYS`) and/or normalized (any
`READY_ROW_KEYS`); both forms are normalized with the existing normalizers and, when both are present, merged by
`_mixed_parent_entry`. A fully raw row and a fully normalized row take exactly the path and produce exactly the entry
they did before. Id validation, the source requirement, `tweet_id` and `source` assignment are unchanged, and the
docstring now describes per-field resolution.

### Offline selfchecks (by inspection only), group 14

Three new fixture groups, placed after the raw-bundle block:

- **Mixed metrics with an explicit zero**: a mixed row with `views: 0`, `likes: 3`, `replies: 0`, `reposts: 1`,
  `followers: 1500`, partial profile strings, a supplied attachment, supplied quote and card, and no `includes` at
  all. Asserts the stated zero survives over the raw `impression_count: 800`, the profile fields are all used, the
  note text is kept, the quote, media, card and ordered `expanded_urls` are kept, Gate 1 evidence is `["quoted"]`
  with `lang == "en"`, the canonical URL is built, and `holds == []` (no false join holds).
- **Partial attachments**: the same raw row with `media_keys: ["3_1", "3_2"]` and one stated attachment. Asserts the
  stated attachment and metric are kept and the holds are exactly `unresolved author join`, `unresolved quote join`,
  `explicit media covers 1 of 2 raw attachment(s)`, proving supplied attachments no longer mask a genuinely missing
  join and a short attachment list is held rather than trimmed.
- **Mixed evidence through the whole parser**: one gate-passing mixed parent with no `includes` and a stated quote
  and attachment. Asserts `retained == 1`, `held == 0`, the candidate keeps no holds and carries the supplied quote
  author and attachment.

## Assumptions

- The raw join stays the author when a stated author disagrees with it (the row is held either way), so the canonical
  status URL is never attached to a handle only the normalized field names.
- A stated `quoted: null` next to a resolvable raw quoted join uses the raw quote and records no conflict: the join is
  proof of the quote, and reporting "no quote" would silently discard verified evidence. A stated malformed or
  incomplete quote is still held by the existing normalized validation.
- Reference types are unioned rather than compared, because Gate 1 must fail closed on a reply or retweet hidden in
  either form; this is stricter than either form alone and never loosens a drop.
- A blank stated string is treated as a gap for every scalar field except `reply_settings`, where `""` is one of the
  accepted values.
- A raw media key the stated attachment list does not cover is a hold, not a guess: the schema and the delivery
  checks already refuse a lost attachment, and this names the shortfall before drafting.
- The normalized-form probe was widened from `author`/`views` to `READY_ROW_KEYS`. None of those keys occurs in a v2
  tweet object (`public_metrics`, `author_id`, `note_tweet`, `entities`, `attachments`), so a purely raw row is still
  read as raw.

## Deviations

1. Four new hold strings are introduced (`malformed explicit <field>`, `explicit media covers X of Y raw
   attachment(s)`, `explicit author disagrees with the raw author join`, `explicit quote disagrees with the raw quote
   join`). The brief requires holding a range of conflicts and malformed explicit evidence that had no existing
   wording; no existing hold string was changed or removed.
2. A row that carries both forms is no longer counted in `drops["bad_row"]`. That is the point of the brief; the
   ambiguity refusal it replaces is removed rather than kept as an option, and no selfcheck asserted it.
3. The chosen text comes from the raw form when it has content, and a stated normalized text is link-expanded with the
   row's own `url` entities. The brief asks to retain the full note text and entity expansion, and the expansion is
   limited to tokens this post's own entities resolve.
4. Syntax was checked with an in-memory `ast.parse` of the file only (no import, no bytecode, no execution, no
   selfcheck), matching the previous fix round. Nothing else was run.

## Gate status

Not run. Compile and both entry-point probes are the orchestrator's, `python3 state/cold_hunt_helper.py --selfcheck`
and `python3 cosctl.py --selfcheck` are Ali's. Each added selfcheck fixture was re-read against the code paths it
exercises (the mixed merge, the hold filter and the parser's retained/held counters) by inspection only.

## Unresolved risks

- A routine that adds a half-copied attachment list to a raw row now holds that row (`explicit media covers ...`) until
  the shortfall is re-read. That is fail-closed, but it stops a wave if the routine ever truncates `media`.
- The count comparison counts raw `attachments.media_keys` entries, so a raw key the includes cannot resolve plus a
  stated list of the same length records no conflict; the unresolved key is then silent because the stated list is
  taken as the authority. Real bundles either carry a stated list that covers the keys or no stated list at all.
- An explicit author that disagrees with the raw join stays held; if the routine ever renames a handle mid-flight the
  card waits for a re-read instead of shipping.

## Out of scope this round

`docs/briefs/2026-12-14-option-b-cold-bundle-fix3-addendum.md` appeared after this brief and asks for three further
changes (bundle language filtering, media survival through the importer with GIF mapping and poster checks, and an
stdin/byte-count check in the delivery stub). It was not implemented here, because this task was scoped to
`-fix3.md` only. Nothing in the mixed-parent work blocks it.
