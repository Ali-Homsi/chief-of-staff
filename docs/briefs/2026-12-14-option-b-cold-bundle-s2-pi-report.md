# Option B cold bundle, Slice 2 (unpack and deliver) | Pi implementation report

Slice: `Slice 2 | unpack and deliver` of `docs/briefs/2026-12-14-option-b-cold-bundle.md`.
Implementer: Pi (implementation sub-agent). Date: 2026-12-14.

## Files touched

- `state/cold_hunt_helper.py` (only file modified)
- `docs/briefs/2026-12-14-option-b-cold-bundle-s2-pi-report.md` (this report)

No other file, state file, dashboard, mirror, config or schema was read or written. No X read, no bridge request, no
push, no commit. `state/memory.md` untouched.

## Changed functions

New (all in `state/cold_hunt_helper.py`):

- `unpack_bundle_cmd(rest)`: CLI entry point for
  `unpack-bundle INBOX_JSON --out-candidates FILE --out-tones FILE [--max-age-h 12] [--extra-exclude FILE]`.
  Strict flag parsing, distinct in/out paths (resolved), filename must equal `<bundle id>.json`, envelope/manual
  coverage validated, exclusions merged, both documents built before either is written, nonzero refusal leaves the
  previous outputs untouched.
- `parse_cold_bundle(doc, now, exclude_ids, max_age_h)` (pure): envelope validation (`kind`, `ok`, `vps-*` id, ISO
  `fetched_at` not in the future, `source`, `x_reads_used`, `stats`, threads collection), Gate 1 recheck, dedup by
  richness, sort with `candidate_sort_key`, candidates document + tone document + report counters.
- `normalize_bundle_parent(row, includes, source)` (pure), with `_normalize_raw_parent`, `_normalize_ready_parent`,
  `_resolve_media`, `_quote_from_tweets`, `_expand_entity_urls`, `_bundle_page`, `_index_includes`,
  `_bundle_richness`.
- `normalize_bundle_thread(parent, thread)` (pure), with `_normalize_bundle_reply`.
- `manual_parent_ids(rows)` (pure).
- `load_extra_exclusions(path)`.
- `_pop_flag_strict(args, names)`.
- `COLD_WIRE_MAX_BYTES`, `_cold_envelope(batch_id, items)`, `split_cold_envelopes(items, cap, batch_base,
  max_bytes=512*1024)`, `submit_cold_part(body, items, pushed_excl_path)`.
- Constants `BUNDLE_KIND`, `BUNDLE_ID_RE`, `TWEET_ID_RE`, `REPLY_SETTINGS_OK`, `RAW_ROW_KEYS`, `GATE_*`; helpers
  `_count_or_none`, `_iso_dt`.

Modified:

- Module docstring: `unpack-bundle` usage line and the push-cold/unpack paragraphs (part cap, wire size, per-part
  confirmation, no automatic replay).
- `build_cold_item`: pre- and post-sanitize holds for an over-cap parent text, over-cap quote text, more attachments
  than the schema carries, an explicit quote/card that would vanish, and any field the schema would shorten. It now
  returns `(None, reason)` with the tweet id instead of letting `sanitize` clip content to fit.
- `push_cold`: signature, tone check, fact check, duplicate handling, `build_cold_item`, schema projection and problem
  reporting kept. Added bundle provenance (tone `_meta.bundle_id` must match the candidates document) and a hold
  filter that blocks any candidate with a non-empty `holds` list. Replaced the single-envelope cap slicing and single
  submission with preflight `split_cold_envelopes` plus a sequential `submit_cold_part` loop that records a part's ids
  only after a full, unambiguous acceptance.
- `selfcheck`: added groups 14-17 and updated the printed count from 13 to 17.
- `__main__`: added the `unpack-bundle` dispatch branch.

## Behaviour delivered

- Gate 1 is re-applied at unpack time: excluded/answered ids, case-insensitive `OFF_NICHE_HANDLES` and Ali,
  `reply_settings` in `{"everyone","",None}`, `replied_to`/`retweeted` references, English `lang` when present,
  created_at, UTC age window (`--max-age-h`), dead rule, vph, engagement and the follower ratio, missing metrics
  rejected instead of zeroed.
- Threads: a positive reply count is only marked read with at least one usable distinct direct sample; nested samples,
  empty pages, missing threads and explicit `unread` are recorded unread and retained. Zero replies are
  `found=0, unread=false, replies=[]`. The tone document carries `_meta` (bundle id, fetched_at, source, usage) and is
  compatible with `load_tone_doc` / `tone_state_for`.
- Delivery: cap read from `schemas["areas"]["cold"]["max_items"]`, 512 KiB wire limit, exact UTF-8 byte count on the
  body that is sent, `vps-cos-cold-<stamp>-<nonce>-pN` ids, no empty parts, an oversized singleton aborts the whole
  plan before any submission, dry run writes nothing, and a part that is short, rejected, nonzero, timed out,
  ambiguous or unrecordable stops the rest with the uncertain ids named for reconciliation.

## Assumptions

- `parse_cold_bundle` is pure: it does not read the follower map or any file, so `followers` comes only from the
  bundle. A row with no follower count keeps the follower ratio skipped and is flagged `followers_unverified`, which
  is how the existing Gate 1 path behaves when no count is known.
- `includes` may be a sibling of `parents` at the root or inside the page (`{"data":...,"includes":...}`); local
  includes win over shared ones. Thread reply pages use their own local includes.
- A `direct` flag on a thread reply is trusted only when no parent link exists to contradict it. The contract says
  only a `replied_to` link to the root proves directness, so a linked `replied_to`/`in_reply_to` always decides, and a
  conversation id is never used.
- `--max-age-h` accepts any finite positive number of hours (no invented ceiling); a non-finite, zero or negative
  value, a repeated flag, an unknown flag or an empty value refuses the call before anything is read or written.
- Tone provenance is enforced when the candidates document carries `bundle_id` (bundle waves); legacy waves with no
  `bundle_id` keep the old behaviour.
- The Gate 1 numbers in the new bundle path are module constants (`GATE_*`). `run_search_and_filter` was deliberately
  left unchanged as the brief requires, so those literals still exist in their original form.

## Deviations

none.

## Compile status

`python3 -m py_compile state/cold_hunt_helper.py` passes. No test or selfcheck was run, per the brief's acceptance
rules; the offline gates are Ali's (`python3 state/cold_hunt_helper.py --selfcheck`).

## Selfcheck coverage added (not yet executed)

Group 14: canonical and raw equivalent bundles, long `note_tweet` text, quote and media joins, explicit card,
manual reply forms (explicit parent, `replied_to` reference, null parent refused), exclusions, off-niche/Ali in mixed
case, locked `reply_settings`, age and velocity boundaries, 0-reply/unread/nested/direct thread cases, bad (`ok:false`)
and empty successful responses, 31 retained of 40 discovered, `unpack_bundle_cmd` success plus bad-input and
bad-flag refusals with the previous outputs unchanged, extra-exclude forms.

Group 15: 1 part at 31, 51 -> 50+1, 101 -> 50+50+1, exact byte limit and one byte under it, byte-only split with
escaped Unicode under the item cap, `p1..p10`, oversized late singleton aborts with no subprocess call, concatenated
ids equal the input order, every `bytes` equals the body that is sent.

Group 16: dry run lists every part and writes nothing, two sequential parts accepted and all 51 ids recorded, a short
count on part two stops before part three and records only part one's 50 ids, `imported by the sweep` accepted and
recorded, an unreadable exclusions file stops with success reported but nothing recorded and the file left alone.

Group 17: over-cap parent text held, five attachments held, a normal and an over-cap quote, a bundle `holds` row
blocked, and another bundle's tone document refused as proof.

## Unresolved risks

1. The new selfcheck assertions remain unverified at runtime. Ali runs the selfchecks unless he explicitly requests a run.
2. The clip/lost-attachment holds in `build_cold_item` also apply to legacy (non-bundle) waves, where a quote or media
   set that used to be silently shortened is now held with a reason. This is the brief's intent ("never shrink
   content to fit") but it is a user-visible change on the old path.
3. Orchestrator update after fix2. `submit_cold_part` reports parsed counts and safe failure reasons. It suppresses
   raw subprocess output. An unavailable acceptance count is reported as unknown.
4. Orchestrator update after fix2. A missing discovery source on any parent now refuses the entire bundle
   before either output is written. Both previous output files remain intact.
5. The Gate 1 thresholds exist twice (bundle constants and the unchanged `run_search_and_filter` literals). They match
   today; a future change must update both or refactor search, which this slice was not allowed to touch.
