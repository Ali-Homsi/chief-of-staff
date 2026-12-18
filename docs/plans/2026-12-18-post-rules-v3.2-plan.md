# Post-Writing Rules v3.2 Polish Plan

18 December 2026, Damascus

## 1. Scope and release criteria

This is a design for the implementation and two independent reviews. All commands below belong to that later work. The planning deliverable is this file alone.

Use these path prefixes and compare against these exact commits.

* `C/` is `/home/xcreation/cos-agent` at `7ee3fc1a702383a802d8885d67a3996eed1302b6`.
* `X/` is `/home/xcreation/Repos/x-creation` at `5293b8c4004dfd17558b64e8113d4b2b0f3f81c9`.

Keep manual review on and Option B paused. A green eval does not lift the pause. No X operations, real dashboard submissions, automatic retries, provider changes or production probes in verification fixtures. Use isolated implementation worktrees, especially for X, whose main checkout runs Python immediately. Follow the project review loop. Give DeepSeek and Astra the same final diffs, fixture results and release evidence. Recheck any changed work.

Four invariants govern the patch. A queue row identifies the revision that supplied its content. A redraft replaces one open card with a coherent set of fields. CoS reports success only after the importer commits that exact submission. Every eval failure must come from the stage and check specified before the run.

## 2. Implementation workstreams

### 2.1 HIGH 1. Protect queued ideas and preserve revision identity

**Importer.** In `X/scripts/grok_import.py::_idea_in_place`, keep the missing, status, posted and scheduled guards. Add a preflight query for the target ID with a specific queue refusal. Repeat the predicate in the final conditional update, inside the existing item savepoint.

```sql
AND NOT EXISTS (
  SELECT 1 FROM post_queue AS q
  WHERE q.kind = 'idea' AND q.ref_id = post_ideas.id
    AND q.status IN ('queued','posting')
)
```

This matches `X/web/lib/queries.ts::openIdeas`. The unique live index also covers failed rows, which are still open for redrafting. Do not copy that wider filter. Require exactly one row changed before inserting history. On refusal return `("rejected", reason, None)`. Only the rejection ledger may change. Leave the idea, badge, edits, history and queue untouched. Surface the same early refusal in `X/scripts/cos_redraft.py::_open_idea` to avoid starting doomed work. The importer remains authoritative.

**Schema.** The v56 `post_queue` has text, media and quote fields, but no revision identifier. Add one nullable `idea_grok_item TEXT` at the end of its fresh DDL in `X/scripts/db.py::SCHEMA`. Store the full external marker to distinguish two deliveries of the same D number. Keep old rows NULL. Text equality, timestamps and the current parent cannot prove the original revision. Never guess a badge or overload another field.

* In `db.init`, after v56, guard v57 with `v < 57`. Take `BEGIN IMMEDIATE`, recheck the version inside the lock, use `_has_col` before ALTER, stamp `PRAGMA user_version = 57` only after success, commit or roll back. Never downgrade a newer version. No new index or table rebuild. A repeated connect must do no migration work.
* Update `_queue_selfcheck`'s exact column list, current-version assertions throughout `db.py` and `X/web/lib/db.ts::SCHEMA_VERSION` to 57. Keep historical migration thresholds and the jitter maximum of 56. Test fresh, populated v56, interrupted v56 with column present, concurrent initialization and repeat initialization. Verify IDs, statuses, quotes, image arrays, legacy single images, settings and indexes survive.

**Both enqueue paths.** In `X/scripts/post_queue.py`, use one helper to read the authoritative `post_ideas.grok_item` and validate the expected revision. Bind the database value in both INSERTs, in `enqueue` for back, top and pinned, and in `enqueue_top_batch` for each idea. Clip rows get NULL. Capture and check the revision in the same write transaction as insertion. Never take the badge from client input.

* Serialize the final target, live-row and revision checks with the writes. Begin an immediate transaction before those reads on an idle connection, respecting an existing caller transaction. For a batch, recheck every planned target under the write lock before any supersession or insert. Refusal rolls back every change and retains the existing failed-item and not-run response shape. Remove the early commit in `_free_live`. Keep the watch-list side effect after commit. `X/scripts/queue_slots.py::shift_queue_down` currently commits internally. Make it the final transactional step for top placement so its commit covers the inserts and shift together. Avoid an earlier commit or further transactional work after it. Commit back and pinned inserts directly. Preserve click order, slot math and the existing partial-stop semantics of sequential back scheduling.
* A lock alone cannot detect an old browser tab. In `X/web/lib/queries.ts` expose the exact encoded CoS marker as nullable `PostIdea.cos_revision` alongside `draft_id` using `extractDraftId`. Pass it from `X/web/components/IdeaCard.tsx` through `PostMenu.tsx` and all three `ScheduleButton.tsx` placements, and from `BulkBar.tsx::{scheduleAll,topAll}` on the idea target. In `X/web/lib/writes.ts::{QueueTarget,queueInput,queueAddTopBatch}` validate it, forward `--expected-revision=VALUE` for singles and `expected_revision` in batch JSON. Extend `post_queue.py::{parser,main}` accordingly. Compare the complete marker, including its suffix. Reject a missing or stale marker for a CoS target and a supplied marker for a different or anonymous target with a refresh prompt. Native ideas, QuickPost and clips need no marker. No change to Post now.
* In `X/web/lib/queries.ts::{QueueRow,scheduleBoard}` select `q.idea_grok_item` directly. Remove the live parent subquery entirely. Map local idea rows through `extractDraftId` for queued, posting and failed states. NULL, malformed, anonymous and clip snapshots show no chip. Keep the separate leftover X idea branch and the existing conditional `data-testid="idea-draft-id"` in `X/web/components/ScheduleBoard.tsx`. No component rewrite. Edits, moves, shifts, status transitions and pins never restamp a snapshot.
* A failed D49 can coexist with a new D71. In `post_queue.py::{_row_fields,cancel_ref,_restore_idea,pin}`, carry the snapshot through both SELECT and RETURNING paths. If a CoS revision differs or is unprovable against a CoS parent, allow cancellation without restoring stale fields and refuse reactivation of the old failed row. Check pin eligibility again in the guarded write. Normal same-revision restore and native cancellation stay intact. Ali can enqueue the new revision to supersede the failure.

**Proof.** Extend the importer, queue and DB selfchecks. Enqueue D49 with `scheduled_at` NULL on the parent. Try D71 while queued, then posting. Assert exact rejected ledger entries, unchanged full rows and zero new history. Cover a colliding clip ID, another idea, cancelled, posted and failed queue rows, plus the independent X schedule guard. Exercise both race orders with two connections. Queue first blocks redraft. Redraft first rejects the stale single or whole top batch without a shift, watch-list write or lost failed row. Verify one new history row after a legal replacement. Show failed D49 beside open D71 and verify cancel, cancel-ref, cancel-all and pin cannot restore D49 over D71. Test WAL contention as a clean refusal or unconfirmed outcome, never success.

### 2.2 HIGH 2. Replace quote and media together

**Wire contract.** In `C/cos.py::_push_draft_locked`, for every `replaces_idea_id` set `item["quote_url"] = d.get("quote_url") or None` and `item["images"] = media_names` after verification and successful required uploads. An empty list explicitly removes old media. Missing required media, failed upload, invalid nonempty URL or a changed image still stops delivery. New cards may omit absent fields. A nonquote draft can omit the URL. Since `C/cosctl.py::update_draft_cmd` merges fields, permit an explicit JSON null in `schema_fails` only on a nonquote to remove an existing URL. Omission during a partial local edit still means unchanged. Null never grants a quote exemption.

In `X/scripts/grok_import.py::{_ideas,_idea_in_place}`, use field presence instead of truthiness. `validate` already accepts null for optional fields in `X/docs/grok/schemas.v1.json`. Keep the URL validator strict, reject empty strings and malformed URLs, and store a validated trimmed URL or SQL NULL. No schema edit needed.

* For a redraft, compute the replacement flags in `_ideas` where the envelope is available and pass them to `_idea_in_place`. A versioned CoS item (`_draft_item(it)` is present, including an encoded ID or standalone `draft_id`) is a complete replacement. Even an older sender omitting quote or images clears the missing field. For an unversioned `bot == "vps-cos"` replacement, also clear an omitted quote. Preserve the existing text-only `cos_redraft.py::redraft_idea` contract for omitted images on that unversioned path.
* For other legacy redrafts an omitted key retains its old value. Explicit null quote clears it. An explicit image list replaces in order, including `[]`. Retain existing validation for image names, duplicates, count, size and availability. Apply all fields in the one guarded UPDATE. Change the current standalone D71 selfcheck that expects the previous quote to survive. Add a separate legacy omission control.
* Keep `openIdeas` converting a stored URL to its status ID for scheduling. Share that conversion with `ideaPostTexts`. Preserve existing bare IDs and NULL.

**Mounted cards.** In `X/web/components/IdeaCard.tsx` extend the existing render-time previous-prop comparison. Keep the stable idea key and RunButton log. Compare a revision tuple of ID, draft ID and full CoS marker, the normalized quote, and an ordered image value signature such as `JSON.stringify(idea.images ?? [])`. On revision change reset parts via `cardText`, quote to `idea.quote_ref ?? ""`, images to a copy of the incoming list, and stale picker and error state even if the body is identical. On a field-only change reset just that field. Equal values on a routine refresh must preserve unsaved edits. Derive `quoteId` and PostMenu inputs from the updated state.

* Remove the ID-only `savedMedia` overlay and its `onMediaSaved` plumbing from `X/web/components/IdeasQueue.tsx` and `IdeaCard.tsx`. Keep busy tracking, bulk locking, selection and dismissal. Extend `X/web/lib/queries.ts::ideaPostTexts` and its `X/web/app/actions.ts` result type to read text, ordered images, normalized quote and revision together. Both `BulkBar` paths use that single click-time row after matching its revision against the displayed selection. Refuse on mismatch before submitting. Retain the Python check for a race after the read. This also handles a completed media save before revalidation arrives.
* Guard asynchronous add/remove and edit saves. Capture the revision at start, ignore old completions and errors after replacement, and clear the corresponding busy flag safely. Pass the expected revision to `setIdeaImages` and `setIdeaEdit` through `X/web/app/actions.ts` and `X/web/lib/writes.ts`. Check the expected marker in the SQL UPDATE, including the NULL case for native cards. For non-CoS rows read the actual marker in the write wrapper, verify its CoS projection is null and bind the actual value using `grok_item IS ?` in the update. A stale write returns the existing changed-card error. Client cleanup alone cannot undo a late database write.

**Proof.** Cover URL A to B, A to null, omitted CoS fields, legacy omission, invalid URL, images A to B, reorder and removal, and an invalid image causing no partial change. Add `X/web/e2e/post_revisions.py` using Python Playwright, a fresh scratch DB and local fixture media. Exercise a mounted D49 to D71 refresh via the existing `AutoRefresh` visibility event, without a full reload. Include unchanged text, draft-only, quote-only and image-only changes, a fresh equivalent array, unsaved edits, a stale upload response, a prior saved attachment and a bulk action immediately after save. Check the actual quote input, previews, badges and resulting scratch queue records for singles and both bulk paths. Cover failed and anonymous rows, native cards and clips. Use an ephemeral loopback test instance, block nonlocal requests, stub unrelated jobs and clean up on exit. Never invoke a publisher or use a live DB copy.

### 2.3 HIGH 3. Confirm delivery from the committed item ledger

`X/scripts/grok_drop.py::main` acknowledges an inbox write. `import_dropped` may report busy, failed, still running or taken by the sweep with exit 0. `X/scripts/grok_import.py::run` also exits 0 on item refusal. Its `import_file` commits `grok_files`, `grok_items` and the idea together, keyed per item by `(area, ext_id, file_sha)`. Use that existing proof. Keep the two-line forced protocol, `command_ok` allowlist, media command, timeouts and unrelated bots unchanged.

**Local status lookup.** Add `cos_status(conn, ext_id, sha)` and the local CLI `python3 -I scripts/grok_import.py cos-status EXT_ID SHA256` in X. No SSH command or HTTP endpoint. Validate a canonical encoded CoS ID and 64 lowercase hex characters. Open the importer DB through a SQLite read-only URI with a short timeout, never `db.connect()` or schema initialization. The C caller clears the same path overrides as `grok_drop._import_env`. Use a bound query in one consistent read. Select the file SHA from the ledger. Echo the requested ID only for file-level refusals or pending results.

```sql
SELECT f.sha AS file_sha, f.status AS file_status, f.area, f.bot, f.batch_id,
       i.ext_id, i.status AS item_status, i.row_ref
FROM grok_files AS f
LEFT JOIN grok_items AS i
  ON i.file_sha = f.sha AND i.area = 'ideas' AND i.ext_id = ?
WHERE f.sha = ?
```

Return one JSON object with `version=1`, `area`, `bot`, `batch_id`, `ext_id`, `file_sha`, `status`, `row_ref` and a bounded reason code. No raw content or stderr. Exit 0 means the lookup completed. Invalid arguments exit 2, lookup failure exits 1. Treat missing, inconsistent, unparseable, extra or mismatched output as unconfirmed. Verify identities again in C. Interpret the result as follows.

* **accepted** requires an imported file for `ideas`, `vps-cos`, the exact batch, ID and SHA, an accepted item and a canonical positive decimal `row_ref`. A replacement also requires `row_ref == str(replaces_idea_id)`. A matching commit found after a sweep or lost acknowledgement is equally valid.
* **duplicate** means a duplicate item, with no new delivery credit. An identical file replay leaves the original accepted ledger row intact. Only that exact previously accepted tuple can reconcile an attempt. A prior acceptance under another SHA, a shared D number, an aggregate count or a different row never suffices.
* **rejected** covers the exact refused item or a whole-file refusal for those bytes, including an envelope failure with no item row. A known pre-write refusal from `grok_drop` also fails without marking. Surface a safe reason such as active queue. Never parse success from prose.
* **pending** covers no committed proof, lock contention, a running importer, timeout, lost response, unavailable lookup or malformed evidence. A contradictory row reference or identity is an integrity error held for investigation. Never report success on this path.

**One attempt per approved revision.** In `C/cos.py::{_deliver_draft,_push_draft_locked}`, retain the gate, claim and upload checks and existing lock order. Serialize the single-item envelope exactly once to UTF-8 bytes. Hash those exact bytes with SHA-256 and pass them unchanged in binary mode to `grok_drop.py --forced`. Do not reserialize for lookup. Before starting the drop, durably record the attempt under ignored `state/redraft/deliveries/` using a private atomic file, fsync and rename. Key replacements by idea ID and new cards by draft ID. Include draft ID, reviewed hash, target, original claim owner, external ID, batch, file SHA and uploaded basename. Use `idea-N.json` or `draft-DN.json`, mode 0600, and a private parent directory. Read strictly and fail closed on invalid files. Keep this metadata outside user-editable draft JSON. Failure to reserve stops the send.

* Query status after the attempt, including ambiguous process failures. Keep pending reservations through process restarts. A repeat approved push for the same draft reconciles first, without another upload, ID, batch or submission. Block `update_draft_cmd` and any other delivery against the reserved draft or target until resolved. A definite refusal releases the reservation and leaves the draft editable and the claim unconsumed. A duplicate without exact proof remains a conflict. An ambiguous pre-send crash requires an operator to establish non-delivery before releasing the reservation. Never expire it into an automatic resend.
* Add `C/cosctl.py delivery-status D49` to reconcile an existing authorized attempt under the same locks, without sending anything. Recheck the stored draft identity, target and claim ownership. Only a proven acceptance can call `_mark_pushed`, persist the media and accepted external ID, then `_claim_close`. Keep the reservation until both writes finish. On interruption resume idempotently, even if `pushed` is already true. Check the pending record before the existing already-pushed returns. Reject corrupt records or changed drafts. Never close another token's claim. For a manual replacement close only the same open owner observed at submission. An ownership conflict after a commit must be reported separately and must never trigger resubmission.
* Coordinate `X/scripts/cos_redraft_pool.py::Pool.enqueue` and `Pool._set_claim` with the same per-idea lock around claim changes. While a replacement is unresolved, refuse another claim for that card and prevent timeout or a worker result from consuming the pending claim. Pool bookkeeping can free a slot. Keep other cards independent. Surface that refusal in `X/scripts/cos_redraft.py` before starting a new worker. Acquire pool locks before the per-idea lock, never in reverse. In `C/cosctl.py::redraft_result_cmd` require a matching confirmed replacement before recording `replaced`. Return nonzero through `main` for an unconfirmed replacement and update the CLI selfcheck. Keep ordinary held, killed and failed worker results distinct from delivery.
* In `C/cosctl.py::{push_cmd,_sanitize_push_outcome,main}` propagate typed outcomes with allowlisted messages. Return 0 for confirmed acceptance or a known completed delivery, 1 for rejection, conflict or failure, 3 for unconfirmed pending and 2 for usage. Name the reconciliation command on pending. Do not feed raw importer output to a success-prefix matcher. Keep current approval and receipt rechecks for every new send.

**Proof.** Extend `X/scripts/grok_import.py::selfcheck` with a real scratch file import, exact status lookup, rejected file without an item, item rejection, duplicate ID under changed bytes, same-file replay, precommit invisibility on a second connection and sweep completion. Retain `grok_drop.py::selfcheck` coverage of forced busy, timeout and sweep. In `C/cosctl.py::parallel_selfcheck` replace the count-only FakeSub. In `C/evals/post-rules-v3/test_gates.py::test_delivery_metadata` replace the old exit-0 “ok” stub. Assert the exact wire hash including Unicode, external ID, D number, batch, target, quote and images. Test all four states, no-op exit 0, wrong SHA, area, bot, batch, ID and row, a different accepted item, bad JSON, nonzero exit, timeout, repeated pending, delayed acceptance, interrupted local finalization and a newer claim. Assert persisted state and call counts. Two concurrent pushes produce one send, one accepted mark and at most one matching claim closure. Exercise pool deferral and release with fake starters. Use disposable files and subprocess doubles only on the C side.

### 2.4 HIGH 4. Use one representation for claims and their evidence

In `C/rules/writer/vague-claims.py` make one parser produce the matched span, normalized decimal value, kind (count, duration, percent, speed or result multiplier) and canonical unit. Reuse it for claims and backing. Keep the public `find_vague_claims(text, backed)` contract used by replies.

1. In `SPEED` and `speed_value`, capture the numeric operand independently from the multiplier operator. Resolve word numbers before suffix handling. Strip an x only as the operator after digits. Keep twice, thrice, half the time, decimals, spelled tens and existing speed synonyms. Consume the longest span first so “six times faster” never becomes a second claim for “six times”.
2. Extend `SPELLED` and the digit path with the same bounded result grammar. Permit qualifiers such as more, new and paying before recognized result nouns. Match “twice as many installs” as a ratio on installs. Require the ratio and the metric. A count of two installs or a speed factor of two cannot back it. Normalize plurals and abbreviations via an explicit alias map, including minute, minutes and mins. Preserve percent, scales, compact numbers and existing numeric/algorithm checks. Keep ordinal and article exceptions. Avoid an unrestricted word gap.
3. In `C/rules/writer/lint-posts.py::{backed_numbers,claim_backing,check}` and `C/rules/ideas/lint-ideas.py::{_backed_ok,content_fails,check_legacy_saved}` use the shared parser. Validate bank IDs, algorithm keys and `num:VALUE|URL` before parsing the value. Read supported evidence from both facts and sources. Ignore digits in links and descriptive metadata. Do not harvest numbers from why. Preserve the existing source requirement even when a low-level helper accepts an already trusted value.
4. Match typed spans once, including digits in text and image_text. The general digit loop must recognize a supported typed span without demanding a second bare number. Suppress only the overlapping heuristic for a supported claim. Never add a unit-bearing fact's number to a global fallback set. Keep explicit legacy unitless counts and durations working where already supported. No unitless escape for ratios. Keep the distinct algorithm weight and conversion bans, URL and list exclusions, and small nonclaim counts. Check two claims with the same number independently, even within one sentence.

**Required parameterized tests.** Add these to `vague-claims.py::selfcheck` and `C/evals/post-rules-v3/test_gates.py::test_claims`. For each substantive case assert unbacked failure, compatible success and incompatible failure. At Gate A use a clean full card, keep the opener in hooks_tested and assert the entire failure list is empty for positives. Repeat in image_text on a valid visual fixture, through both facts and sources, and exercise the legacy and standalone consumers.

* “six times faster” accepts `6x speed`, rejects `5x speed` and `6 users`. Assert `speed_value("six times faster") == "6"`.
* “saves 5 minutes” accepts trusted `5 minutes` and the trusted value form `num:5 minutes` in helper tests, plus `num:5 minutes|https://example.org/study` in a card. Reject `5 followers`, `5 hours`, `50 minutes`, a naked URL and an unsourced card entry. Repeat for “in five minutes” and the existing explicit unitless 5 control.
* “five new subscribers” accepts `5 new subscribers` and rejects `5 followers`. “twenty paying users” accepts `20 paying users` and rejects `20 installs`. Preserve new and paying when normalizing the source so a general existing user count cannot substantiate paying users. Include digit equivalents.
* “twice as many installs” accepts `2x installs`, rejects `2 installs`, `2x speed` and `2x users`. Retain “twice as fast”, “ten times faster”, “3x faster”, “half the time”, “two more customers” and the prior result cases.
* “saves 5 minutes and adds five new subscribers” fails with only the duration backed. “one thing”, “first line”, “a second model”, “a user”, “one more step” and “office hours” pass without evidence. Preserve reply behavior on its existing bank inputs.

### 2.5 Approval, operator instructions and bank delegation

* In `C/cos.py::turn` recognize only a full, trimmed, case-insensitive `/push D3` command with exactly one positive canonical draft number. Use a horizontal whitespace separator, reject extra tokens, multiline instructions, a missing ID and invalid IDs locally. Only this user command passes `approved_by_ali=True` to `push_draft`. Explain the explicit consent in a comment. Keep the public default false, the CLI flag mandatory, and the same `push_cmd` gate and claim checks. A model action or a quoted command cannot grant approval.
* Update `C/AGENTS.md` lines 34, 94, 114 and 115 and the adjacent redraft instructions, plus `C/OPERATOR.md` around line 64. Use `python3 cosctl.py gate D3`, followed only on explicit approval by `python3 cosctl.py push D3 --approved-by-ali`. Describe one mechanical path for all modes, with lint-ideas, lint-drafts, conditional lint-images and the existing legacy supplement, then B and C. Explain pending reconciliation and how to report refusals. Align `X/scripts/cos_redraft.py::{_t3_idea_brief,_parallel_brief}` and the corresponding result messages. A click scopes one replacement. While manual review is active, show the gated card and await approval in chat before using the flag. Keep the worker claim open while awaiting that decision. Never infer approval from a gate pass.
* In `C/rules/writer/lint-posts.py::main` parse options once, including separate and equals spellings. Keep custom `--bank PATH` for standalone offline lint. On delegation via `--gate-dir`, `--gate-dir=DIR` or `--gate-a-only`, consume an explicit canonical bank path after resolving it, forward only the input and supported gate options, and reject a different bank with a clear usage error before writing receipts. Document the two modes. A custom file must never silently change facts used to issue signed receipts. Missing values, duplicate options and unknown switches exit 2 without traceback. Preserve the delegated exit code.
* Test chat parsing with history and delivery mocked, including lowercase, junk, missing approval, stale receipts and no callback on refusal. Verify the two generated briefs and CLI help. Test both bank spellings, standalone custom evidence, canonical delegation, unsupported overrides, malformed arguments and no accidental default gate directory writes.

### 2.6 Quote identity, locked formats and HMAC limits

* In `C/rules/writer/gate_hash.py` extract `status_identity(url)` from the existing anchored `status_url` validator. Return an ASCII case-folded handle and the exact 5 to 25 ASCII status digits as a string. Preserve supported X and Twitter hosts, paths and query/fragment handling. No substring, numeric prefix, substring host or float comparison. Parse the anchored `Quote of @handle <id>` prefix with a complete ID boundary and allow trailing explanatory prose.
* Share a quote validation helper between `gate_hash.quote` and `C/rules/ideas/lint-ideas.py::schema_fails`. Every non-null quote URL must be valid and appear as its own exact trimmed entry in the string list `sources`. A generic URL, `why`, unrelated excerpt, `quote_sources` or a partial URL cannot substitute. For a Quote of prefix require both identities to match, even if a hook is supplied. Require a URL for quote formats and Quote of cards. Return specific missing-source, handle and status errors. Keep the URL-only ordinary post subject to regular hook rules. Only a declared, consistent, sourced quote with both hook fields omitted may use the exemption in `process_fails`, `content_fails`, `template` and receipt validation. Gate B still judges whether the quoted source actually supplies the frame.
* In `C/rules/writer/formats/quote-post.md` and `C/rules/writer/POST-ROUTER.md` show the canonical v2 shape as `format: text` or `format: graphic` with Quote of attribution, matching quote_url, sources and source_excerpt. Omit dashboard_format or make it equal to format. Preserve legacy `quote` and `quote-post` recognition with valid evidence. Never pair `format: quote` with `dashboard_format: text` or relax `cosctl._v2_format_problem`. Keep hooks 4 and 31 banned.
* Fix mismatched positive fixtures in `lint-ideas.py::selfcheck` (12 versus 12345 and 15 versus 15345) and `test_gates.py::{test_quote_frame,test_delivery_metadata}` (123 versus 12345, missing sources). Retain the old mismatches as negatives. Test case-only handle differences, different handle, prefix ID, missing, unrelated and malformed sources, spoofed host, invalid digits, mismatched hook-bearing quote, ordinary URL with no hook, partial hook pair, valid graphic quote and rejected format override. Verify source changes invalidate receipts.
* Put the trust statement in the router and the report generator so it survives regeneration of `C/evals/post-rules-v3/report.md`. HMAC authenticates covered receipt fields against unauthenticated tampering by parties without the key. It assumes trusted code and processes under a single VPS account. A same-UID process can read `~/.config/cos-agent/gate-receipt.key`, sign fabricated results or change the runner. A signature alone cannot establish that a model ran. Defense against that actor requires OS-level isolation, a separately controlled signer and protected verification. Keep key material outside Git, private permissions and disposable test keys. No key contents in evidence.

### 2.7 Production parity and independent diagnostic expectations

**Run the real mechanical path.** In `C/evals/post-rules-v3/run_eval.py::evaluate` replace the direct `runner.run` shortcut. `C/state/post_gate_runner.py::pipeline` only invokes lint-ideas before review. Exercise `C/cosctl.py::gate_cmd` itself in each isolated worker.

1. Import from the repo root, using `cosctl.post_gate` as runner to avoid two module instances. Create a temporary state tree per case with only that draft, an empty gate directory, private locks and a disposable `COS_GATE_KEY_PATH`. Scope and restore `cosctl.cos.DIR`, `DRAFTS`, `DRAFTS_LOCK` and `RDIR` per case. Keep `PROJECT_ROOT` pointing at C. Supply a recording subprocess runner with `cwd=ROOT`, captured stdout and stderr, real commands and the production timeout. Preserve the original absolute asset paths. No live state or production key access.
2. Assert the exact `gate_steps` sequence and outcomes, including the synchronized text/draft snapshot, image checks when `visual_needed`, and `_legacy_check` where applicable. Log full per-validator output before `_run_step` truncation. Gate A passes only if all required mechanics and its signed receipt pass. An isolated lint-ideas receipt cannot override a later failure. Read published B and C evidence and verify the final marker on successes. A missing fixture asset, bad invocation, timeout, malformed evidence, absent expected stage or receipt error is a failed eval, never a successful negative catch.
3. Keep production short-circuiting. Run `diagnostic(d, stage)` only for requested stages, separately from production, using the existing live input filters and fresh tool-free contexts. No diagnostic receipt, marker, prompt hint or previous verdict. C receives only text and image_text. Validate complete check sets, verdicts, verbatim evidence and weakest_line. Allow at most the existing one retry for malformed diagnostic output. Never retry a valid verdict for a better result.

**Score by origin.** In `C/evals/post-rules-v3/cases.json` replace flat mixed expectations with explicit `production`, `diagnostic_b` and `diagnostic_c` entries. Give production an ordered A/B/C verdict vector and required codes keyed by stage. Give each diagnostic a verdict and required codes, or an explicit NA reason. In `run_eval.py::main` use a pure scorer shared with `test_gates.py::test_regression_reasons`. Match every required code in its own stage only. For A use the named validator's exact diagnostic tag or quoted offending span. For B and C require the corresponding failed check and valid evidence. PASS means no failures. Held means no invocation or receipt. Fail unknown stages, empty negative expectations, missing cases, duplicate IDs and invalid NA. Additional valid failures in the targeted failing stage may be reported. No cross-stage search through logs.

* D64 through D68 require production FAIL, Held, Held. In order require lint-ideas `STALE_JUDGE`, “five minutes”, “ten minutes”, `OPENER_UNTESTED` and “a month”. Each must separately fail diagnostic B on `RYAN_HOOK_MATCH` and pass diagnostic C per the pinned report. Extra B findings cannot replace the required one.
* D18 and D20 require the same production vector with both “needs a Ryan hook” and `OPENER_UNTESTED`. Mark diagnostic B explicitly inapplicable because neither has a declared template and `gh.template` would raise. Mark diagnostic C explicitly outside this historical missing-hook test. Show both reasons in the report. Never invent a hook or claim a live read.
* D901 and D902 must pass A, fail B on `RYAN_HOOK_MATCH` and `NATURAL_CLOSER` respectively, and hold C. D903 must pass A and B and fail C on `COLD_READ_CLARITY`.
* Add one previously unseen synthetic text-only D904 with complete v2 evidence. Use a correct Ryan 10 stop/start opener about tracing a failed signup, one concrete event-log comparison, a single conspicuously promotional sentence in the middle and a plain final action. Avoid mechanical banned tokens, unsupported metrics and solicitation. Keep the synthetic label and expected failure outside reviewer inputs. Require A PASS, B PASS and production C FAIL on `NATURAL_HUMAN_TONE`. An early B catch, diagnostic C catch or a different cold failure alone is a miss. Do not tailor the prompts, relax the tone rubric or special-case any ID.
* D23, D49 and D50 must pass all three production stages. In the D49 fixture annotation and tracked inventory, distinguish the already pushed, ignored `C/state/drafts.json` record with only the 30% fact from the eval reconstruction with the source excerpt and `num:2x speed|https://x.com/bot/status/2132945446033133958` as well. Leave historical state untouched. No new public claim or retroactive gate credit.

Add offline scorer mutations for the right code in the wrong stage, A text masquerading as B, diagnostic C required failure absent, wrong diagnostic verdict, omitted second code, missing validator, forced lint-drafts or lint-images failure after clean lint-ideas, and a reviewer error. Include a successful diagnostic C failure assertion on mocked evidence. Verify no B/C call on A failure and no C call on B failure. Generate the report and update `C/evals/post-rules-v3/inventory.md` from one complete live run with per-stage outcomes, NA reasons, missing checks, evidence, timestamps, model, input hashes, retry counts, context sizes and dynamic group totals. Keep historical runs labeled. The target is 14 cases, 11 negatives, 3 positives, 5 diagnostic pairs and zero misses. Derive counts from the manifest and results. A failed or partial run must exit nonzero and cannot reuse a previous green report.

## 3. Verification and release procedure

These are future implementation commands. Run tests and the live reviewer eval under Ali's test authorization. Production steps belong to the authorized deployment operator in a quiet release window. Keep this planning session read-only outside the plan. Use Bash with the implementation worktrees as the current directories for the first two blocks.

### 3.1 Isolated tests and evidence

From the X worktree, use the Node 22 runtime specified by `web/bin/x-web`. Install locked dependencies inside that worktree if needed. The new E2E command must refuse a default or production DB, use a throwaway browser context, write redacted assertions under `docs/checks/` and return nonzero on any missed assertion.

```bash
set -euo pipefail
export PATH="$HOME/.nvm/versions/node/v22.23.2/bin:$PATH"
(
  scratch=$(mktemp -d)
  export X_DB="$scratch/fixture.db" X_GROK_INBOX="$scratch/inbox"
  export X_MEDIA_DIR="$scratch/media" X_POST_MEDIA_DIR="$scratch/post-media"
  export COS_REDRAFT_STATE="$scratch/redraft" PYTHONDONTWRITEBYTECODE=1
  python3 scripts/db.py --init --path "$X_DB"
  python3 scripts/db.py --selfcheck
  python3 scripts/queue_slots.py --selfcheck
  python3 scripts/post_queue.py --selfcheck
  python3 scripts/grok_import.py --selfcheck
  python3 scripts/grok_drop.py --selfcheck
  python3 scripts/cos_redraft_pool.py --selfcheck
  python3 scripts/cos_redraft.py --selfcheck
  test "$(sqlite3 -readonly "$X_DB" 'PRAGMA user_version')" = 57
  test "$(sqlite3 -readonly "$X_DB" 'PRAGMA integrity_check')" = ok
  (cd web && npm ci && npm run typecheck && npm run build)
  python3 web/e2e/post_revisions.py --selfcheck
  python3 web/e2e/post_revisions.py --fixture-root "$scratch"
)
```

From the C worktree, keep the existing fixture media available at the recorded absolute paths. Check the configured Pi reviewer is available before the live run. The offline checks must never invoke it. Use private temporary directories outside either checkout and remove disposable keys and scratch DBs after verification.

```bash
set -euo pipefail
export PATH="$HOME/.nvm/versions/node/v22.23.2/bin:$PATH"
(
  keydir=$(mktemp -d)
  export COS_GATE_KEY_PATH="$keydir/test.key" PYTHONDONTWRITEBYTECODE=1
  python3 cosctl.py --selfcheck
  python3 rules/writer/anti-gaming.py --selfcheck
  python3 rules/writer/copybible.py --selfcheck
  python3 rules/writer/vague-claims.py --selfcheck
  python3 rules/writer/lint-posts.py --selfcheck
  python3 rules/ideas/lint-ideas.py --selfcheck
  python3 rules/reply-bot/lint-drafts.py --selfcheck
  python3 rules/images/lint-images.py --selfcheck
  python3 state/idea_hunt_helper.py --selfcheck
  python3 state/idea_learn_helper.py --selfcheck
  python3 state/cold_hunt_helper.py --selfcheck
  python3 -m unittest discover -v -s evals/post-rules-v3
  command -v pi
  python3 evals/post-rules-v3/run_eval.py
)
```

Require exit 0 from every command. Verify a fresh report with zero unexpected outcomes and active stages at most 2,500 estimated tokens. Record genuine failures and corrective changes. Never select favorable individual verdicts from different runs.

### 3.2 Scope, scans and commits

Update `C/state/memory.md` and `X/CHANGELOG.md` with the project-specific dated change records. Include the existing untracked v3.1 plan and this v3.2 plan in C. If using a clean worktree, bring the two exact files over from the planning checkout and verify byte equality. Before fast-forwarding, ensure identical untracked copies are safely preserved outside the destination or commit the two plans first on the planning checkout during implementation. Never overwrite an untracked change. X already has unrelated local edits in `agent-rules/models.md` and `agent-rules/pi.md`, untracked briefs and `typescript`. Leave them intact. Never stage entire trees, runtime state, generated builds, keys or unrelated files.

From C, with only the intended changes in the implementation worktree, stage the allowlist.

```bash
git add AGENTS.md OPERATOR.md cos.py cosctl.py state/memory.md \
  docs/plans/2026-12-18-post-rules-v3.1-plan.md docs/plans/2026-12-18-post-rules-v3.2-plan.md \
  rules/ideas/lint-ideas.py rules/writer/{gate_hash.py,lint-posts.py,vague-claims.py,POST-ROUTER.md} \
  rules/writer/formats/quote-post.md evals/post-rules-v3/{cases.json,run_eval.py,test_gates.py,report.md,inventory.md}
```

From X, stage the corresponding allowlist. Preserve `ScheduleBoard.tsx` and `grok_drop.py` unchanged unless a focused regression assertion requires a change.

```bash
git add CHANGELOG.md scripts/{db,post_queue,grok_import,cos_redraft,cos_redraft_pool}.py \
  web/lib/{db,queries,writes}.ts web/app/actions.ts web/e2e/post_revisions.py \
  web/components/{IdeaCard,IdeasQueue,BulkBar,PostMenu,ScheduleButton}.tsx
```

Run the following checks separately in each worktree before committing. Use a provisioned Gitleaks version with the stdin command. It was absent from the planner's PATH. An operator may use an equivalent approved offline scanner with redaction. Record its command and result. Do not waive the check if the binary is missing. Inspect the complete staged changes locally without printing sensitive values. The punctuation screen covers all added lines, including the complete new plans. Review any exception as actual syntax, such as a CLI option, Markdown alignment row, literal detector or SQL comment. No prose exceptions.

```bash
set -euo pipefail
git diff --cached --name-status
git diff --cached --check
command -v gitleaks
git diff --cached --no-color -U0 | gitleaks stdin --redact=100 --no-banner
python3 - <<'PY'
import re, subprocess
patch = subprocess.check_output(["git","diff","--cached","--no-color","-U0"], text=True)
name, line, hits = "", 0, []
for s in patch.splitlines():
    if s.startswith("+++ b/"):
        name = s[6:]
    elif s.startswith("@@ "):
        line = int(re.search(r"\+(\d+)", s)[1])
    elif s.startswith("+"):
        body = s[1:]
        prose = re.sub(r"(?<![\w-])-{2}[A-Za-z][A-Za-z0-9-]*\b", "", body)
        if re.search(r"[\u2013\u2014]|-{2}", prose):
            hits.append((name, line))
        line += 1
print("Punctuation locations requiring review", hits)
PY
```

Resolve every location and inspect option-like matches in prose. Require zero secrets and zero forbidden punctuation in added prose, including generated explanations. Keep proof excerpts exact. Remove the global punctuation replacement in `run_eval.py` for verbatim evidence. Flag forbidden prose before release and record the original verdict faithfully. Confirm both reviewers have the staged file lists and no unreviewed changes remain. Commit with the matching command in each worktree.

```bash
git commit -m "Confirm dashboard imports and tighten post gates and regression evidence"
```

```bash
git commit -m "Protect queued revisions and synchronize dashboard redrafts"
```

### 3.3 Release from the final source commits

Use the approved deployment window for the merge, migration, production build and restart. X Python becomes live at merge. Hold dashboard deliveries while the two revisions are transitioning. Have the deployment operator back up the DB using SQLite backup before the X merge. Verify the backup and retain the prior build and both previous SHAs for rollback. Run the following in a fresh shell with the reviewed commit IDs and operator-approved absolute paths supplied. The live DB and service log are operator inputs only. No credentials enter the commands.

```bash
set -euo pipefail
C=/home/xcreation/cos-agent
X=/home/xcreation/Repos/x-creation
export PATH="$HOME/.nvm/versions/node/v22.23.2/bin:$PATH"
: "${C_SHA:?}" "${X_SHA:?}" "${LIVE_DB:?}" "${DB_BACKUP:?}" "${WEB_LOG:?}"
test "$(git -C "$C" branch --show-current)" = main
test "$(git -C "$X" branch --show-current)" = main
test ! -e "$DB_BACKUP"
(umask 077 && sqlite3 -readonly "$LIVE_DB" ".backup '$DB_BACKUP'")
test "$(sqlite3 -readonly "$DB_BACKUP" 'PRAGMA integrity_check')" = ok
git -C "$X" merge --ff-only "$X_SHA"
git -C "$C" merge --ff-only "$C_SHA"
test "$(git -C "$X" rev-parse HEAD)" = "$X_SHA"
test "$(git -C "$C" rev-parse HEAD)" = "$C_SHA"
git -C "$C" ls-files --error-unmatch docs/plans/2026-12-18-post-rules-v3.{1,2}-plan.md
cd "$X"
python3 scripts/db.py --init --path "$LIVE_DB"
test "$(sqlite3 -readonly "$LIVE_DB" 'PRAGMA user_version')" = 57
test "$(sqlite3 -readonly "$LIVE_DB" "SELECT count(*) FROM pragma_table_info('post_queue') WHERE name='idea_grok_item'")" = 1
git diff --quiet HEAD web/
cd web
npm run typecheck
build_start=$(date +%s)
npm run build
test -s .next/BUILD_ID
built=$(stat -c %Y .next/BUILD_ID)
test "$built" -ge "$build_start"
test "$built" -gt "$(git log -1 --format=%ct HEAD)"
test "$built" -gt "$(git log -1 --format=%ct HEAD .)"
test "$(git rev-parse HEAD)" = "$X_SHA"
git diff --quiet HEAD .
cat .next/BUILD_ID
stat -c '%y' .next/BUILD_ID
```

Never use a worktree build as evidence of what is served. If any final web edit, commit or merge follows the build, redo the parity checks, production build and restart. Before restarting, confirm no dashboard activity, unmatched web job starts or due publishing jobs. Check again immediately before the restart. If busy, wait for a quiet window. Use the authorized service operator for the system unit.

```bash
test "$(sqlite3 -readonly "$LIVE_DB" "SELECT count(*) FROM pura_schedule WHERE status IN ('queued','posting') AND julianday(due_at) <= julianday('now')")" = 0
test "$(sqlite3 -readonly "$LIVE_DB" "SELECT count(*) FROM post_queue WHERE status='posting' OR (status='queued' AND julianday(scheduled_at) <= julianday('now'))")" = 0
awk '$1=="[x-web]" && $2=="job" && $4=="start" {n[$3]++}
     $1=="[x-web]" && $2=="job" && $4=="exit" && n[$3]>0 {n[$3] -= 1}
     END {for (j in n) if (n[j]>0) exit 1}' "$WEB_LOG"
before=$(systemctl show x-web.service -p MainPID --value)
systemctl restart x-web.service
systemctl is-active --quiet x-web.service
after=$(systemctl show x-web.service -p MainPID --value)
test "$after" -gt 0
test "$before" != "$after"
systemctl show x-web.service -p MainPID -p ActiveEnterTimestamp
for route in / '/create?tab=ideas' '/create?tab=scheduled'
do
  test "$(curl --noproxy '*' -sS --retry 5 --retry-connrefused --max-time 10 -o /dev/null -w '%{http_code}' "http://xcreation.warmline.io:3090$route")" = 200
done
asset=$(grep -rlF --include='*.js' 'idea-draft-id' .next/static/chunks | sed -n '1p')
test -n "$asset"
curl --noproxy '*' -fsS --max-time 10 "http://xcreation.warmline.io:3090/_next/${asset#.next/}" | cmp - "$asset"
```

Record source SHAs, build ID, timestamps, restarted PID and the three HTTP results. Require a byte match for the served badge chunk. On failure keep delivery paused, report the failed step and restore the known good compatible application build with the deployment operator. Keep the additive column. Never roll back later user writes by blindly restoring the backup. No restart by killing processes.

Push the exact reviewed main branches without force, then verify both remote tips. A diverged main requires reconciliation, fresh review and renewed build parity for any changed web revision.

```bash
git -C "$X" push origin main
git -C "$C" push origin main
for repo in "$X" "$C"
do
  test "$(git -C "$repo" rev-parse HEAD)" = "$(git -C "$repo" ls-remote origin refs/heads/main | cut -f1)"
  git -C "$repo" log -1 --format='%H %cI %s'
  git -C "$repo" status --short --untracked-files=normal
done
```

## 4. Verification Checklist

DeepSeek and Astra each score every line PASS, FAIL or BLOCKED with a file, test or release artifact. Record the two reviewed SHAs. A missing run or unconfirmed deployment stays BLOCKED. Only all PASS clears the review.

- [ ] **Q1** Queued and posting ideas reject D71 without mutating D49 or history. Inactive rows and unrelated clips behave correctly.
- [ ] **Q2** Fresh, populated, repeated and interrupted migrations preserve data. Both enqueue paths snapshot the authoritative marker and reject stale single and bulk requests.
- [ ] **Q3** Scheduled D49 remains D49 beside D71. Legacy unknown rows stay unbadged. Cancel and pin cannot restore an older revision over a newer one.
- [ ] **R1** Quote replacement, explicit clearing, CoS omission, legacy retention, ordered media and invalid input all pass importer tests.
- [ ] **R2** Mounted UI and single and bulk payloads match the incoming revision. Equal refreshes preserve local edits. Late uploads cannot overwrite a redraft.
- [ ] **D1** Exact committed ID, SHA, area, bot, batch and row prove acceptance. Rejection, duplicate, pending, timeout, malformed output and mismatches never produce false success.
- [ ] **D2** Reconciliation survives interruption and concurrency without duplicate uploads, submissions or claim closure. Superseded owners remain protected.
- [ ] **N1** Every claim pair in 2.4 passes in helpers and full cards, including wrong-unit, mixed-claim, image and safe prose controls.
- [ ] **O1** Operator docs, both redraft briefs, exact chat approval, CLI refusal and bank delegation agree. All post modes still require the complete gate.
- [ ] **S1** Quote handle, status, sources, exemption, hook bans and locked formats agree in code, fixtures and documentation.
- [ ] **S2** Router and regenerated report state the same-UID HMAC limitation. Tampered, unsigned, stale and simulated receipts still fail production verification.
- [ ] **E1** Eval runs every applicable mechanical validator in isolation. Stage mutations fail scoring. D18 and D20 have explicit diagnostic reasons. All five audit pairs are evidenced.
- [ ] **E2** One fresh live report matches every expectation. D904 reaches production C and fails tone. D49 passes, its provenance is clear and all three positives pass.
- [ ] **G1** Both plans are tracked. Both scoped diffs pass secret, punctuation and whitespace checks. Change records and fresh test results are included. Unrelated files are untouched.
- [ ] **G2** Final production BUILD_ID postdates source commits. Safe restart, served build and HTTP 200 checks are evidenced. Both origin main tips equal the reviewed SHAs. Manual review remains active.
