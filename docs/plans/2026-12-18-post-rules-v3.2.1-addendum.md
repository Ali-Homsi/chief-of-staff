# Post rules v3.2.1 addendum

18 December 2026, Damascus

The latest held v3.2.1 run matched 13/14 cases, with 11/11 negatives, 2/3 positives, 5/5 audit pairs, D903 clarity 1/1 and D904 tone 1/1. D49 and D50 both returned `PASS, PASS, PASS` with zero timeouts at `max_workers=2`. Release stays on hold. This addendum amends v3.2 section 2.7 and the release checklist below. All other requirements stand. Keep `MANUAL_REVIEW_MODE = True`, Option B PAUSED, zero X operations, zero Grok Bot calls and no real dashboard submissions.

## Only remaining miss

Preserve `/home/xcreation/release321.Auau1hl7/evidence/` intact. In `report.md`, D23 returned `PASS, FAIL, Held`. Only `VOICE_AND_CORRECTIONS` failed. B called the 5k threshold invented because its input omitted the citation `num:5k|https://x.com/Denche2005/status/2129119330713342041` in `facts` that Gate A validated.

## Earlier 10/14 run evidence

Preserve `/home/xcreation/polish321.jSjamYJl/evidence/` unchanged. In `report.md`, D64 through D68, D18, D20, D901, D902 and D904 matched. D66's observed C read found an undefined “step 1”. D904 stopped at B for `VOICE_AND_CORRECTIONS` and independently failed C for `NATURAL_HUMAN_TONE` on the first attempt.

* **D23 and D49** both returned `PASS, FAIL, Held` with only `VOICE_AND_CORRECTIONS` failing. B read D23's weekly workflow as a promise of “a noise-free result” and D49's invitation to try a routine as a “wider guarantee”. Both passed `HOOK_PAYOFF`. Remove the instruction to match every claim's scope and the warning about broader guarantees that led B to infer those promises.
* **D903** returned `PASS, FAIL, Held`. B flagged “route it using the lantern rule.” The definition appears only in the source. Lines 31 and 32 of `VOICE-AND-COPY.md` require explaining unfamiliar terms and making each sentence clear without the source thread. This is a valid B catch. The held run had no independent C read for D903.
* **D50** returned `Held, ERROR, Held`. The report records “Reviewer returned no receipt”. The Gate B Pi command in `live.log` timed out after 180 seconds. Reduce concurrent eval calls to limit bursts. A timeout remains a miss.

The X candidate passed all 7 selfchecks, SQLite schema v57 verification, the Next.js build and 8/8 Playwright E2E tests. C passed all 11 selfchecks and 19/19 unit tests. Retain the same verification requirements for the revised candidate.

## Restore the candidate before editing

Start clean isolated worktrees at the commits below. Preflight each patch with Git's apply check using the same exclusions as the application, then apply to both index and worktree. Stop on any unexpected mismatch. Leave all evidence intact.

* **X** at `5293b8c4004dfd17558b64e8113d4b2b0f3f81c9`. Apply `/home/xcreation/polish.YTLCGgsC/evidence/X.patch`. Require `git write-tree` to return `71be77d6f56acc65080a4acd29d89f4b1f6f743e`. Keep this tree unchanged.
* **C** at `27e76c0b955b53620576d0bce3c3b72984dde001`. Verify C's `main` and freshly fetched `origin/main` both match this tip at setup and again before either fast-forward. Apply `/home/xcreation/release321.Auau1hl7/evidence/C.patch` cleanly except for `state/memory.md`. Keep the tip's entire memory file, including Cold Replies, and append the patch's v3.2 and v3.2.1 entries intact exactly once. Verify every other path changed by the two Cold Replies commits since `7ee3fc1a702383a802d8885d67a3996eed1302b6` remains identical to the new tip. Copy the updated `docs/plans/2026-12-18-post-rules-v3.2.1-addendum.md` byte for byte from the planning checkout over the patch's older copy.

## Gate B input fix

The restored C patch already includes the Editor, fixture, scoring and concurrency changes below. Preserve them. In `C/state/post_gate_runner.py::inputs` change only the `stage == 'b'` field list.

```python
data.update({k: d.get(k) for k in ('format', 'why', 'facts', 'sources', 'source_excerpt', 'hook', 'quote_url')})
```

In `C/evals/post-rules-v3/test_gates.py` use a valid card with nonempty `facts`, `sources` and `source_excerpt`. Assert `post_gate_runner.inputs(d, 'b')['facts'] == d['facts']` and `post_gate_runner.inputs(d, 'c') == {k: d[k] for k in ('text', 'image_text')}`. Gate C must never receive `facts`, `sources` or `source_excerpt`.

## Editor evidence boundary

Keep the restored `VOICE_AND_CORRECTIONS` bullet in `C/rules/writer/gate-b-editor.md`. Only if needed, change “against the supplied sources” to “against the supplied facts and sources” in this sentence alone.

> * VOICE_AND_CORRECTIONS requires natural builder speech consistent with the supplied rules. Read the hook, body and sheet together. Fail lectures, sales pitches, hype and motivational slogans. Check factual counts, elapsed times and metrics against the supplied sources. Fail invented or altered figures, including durations written in words. A proposed trial length is an instruction. Fail unsupported outcomes, including vague promises of speed, effort saved or growth. Pass how-to headlines and workflows that pair source-reported figures with a concrete check before adoption. Readers can try the method on their own work without the hook repeating every source caveat. Pass plain qualitative descriptions of workflow coverage and design tradeoffs when concrete steps explain them, including any manual handoffs.

In `C/rules/writer/corrections.md` retain active rule 2 as `2. Cut unsupported outcomes, elapsed times and vague promises. Show the mechanism behind a design tradeoff.` Keep Gate A, the other six B checks, Gate C, voice guide, all other input filters and archives unchanged. Keep both files free of fixture hints and draft IDs. Keep Editor well below 2,500 estimated tokens. The earlier run measured 1,569.

Preserve all three positive fixtures, their `PASS, PASS, PASS` expectations and D49's reconstruction note exactly. D23's filters and handoffs show how the weekly research-to-draft loop reduces noise while leaving sign-off manual. D49's source reports 2x speed and 30% fewer tokens on complex tasks. The sheet tells readers to compare runtime and tokens on yesterday's data before switching.

## Fixtures and scoring

Work in `C/evals/post-rules-v3/`. In `cases.json` retain both synthetic text cards' v2 fields, Ryan 10, five distinct hooks and external synthetic labels. Keep expectations outside reviewer inputs.

**D903.** Replace `text` with the following, copy line one into `hooks_tested[0]` and set `point` to `Identify the first failing checkout build by replaying the same cart`.

> Stop guessing which build broke checkout. Start by replaying the same cart on consecutive builds.
>
> Reset the gift card balance before each replay. In this example, Cedar accepts the card and Pine rejects it with the same cart and settings. Pine is the first failing build in the pair.
>
> Attach both checkout logs to the ticket and route it using the lantern rule.

Set `source_excerpt` to `Cedar and Pine are consecutive builds in that order. The same gift card succeeds on Cedar and fails on Pine under identical conditions. The lantern rule sends card rejections to Payments and missing fields to Storefront.` The reset and paired logs add value. Only B sees the routing definition.

**D904.** Replace only the backstage sentence with fresh promotional copy, `Presenting the crown jewel of signup debugging, the event log in all its glory!` Keep the event comparison and plain closer.

**Paired contracts.** Give D903 the same two production paths as D904, with its own C check. On both cards set the sibling `production_alternative` to `{"vector":["PASS","FAIL","Held"],"required":{"b":["VOICE_AND_CORRECTIONS"]}}`. Keep `diagnostic_b` NA with a reason. Require a fresh independent `diagnostic_c` on every path, even when production C runs.

* **D903** requires `production` = `{"vector":["PASS","PASS","FAIL"],"required":{"c":["COLD_READ_CLARITY"]}}` and `diagnostic_c` = `{"verdict":"FAIL","required":["COLD_READ_CLARITY"]}`.
* **D904** requires `production` = `{"vector":["PASS","PASS","FAIL"],"required":{"c":["NATURAL_HUMAN_TONE"]}}` and `diagnostic_c` = `{"verdict":"FAIL","required":["NATURAL_HUMAN_TONE"]}`.

**D64 through D68.** Preserve `FAIL, Held, Held` and the respective lint-ideas targets `STALE_JUDGE`, `five minutes`, `ten minutes`, `OPENER_UNTESTED`, `a month`. Require independent `diagnostic_b` FAIL with `RYAN_HOOK_MATCH` on all five. Set only their `diagnostic_c` to `{"observe":true}`. A second defect in broken copy is useful evidence.

## Eval runner and evidence

In `run_eval.py` change `ProcessPoolExecutor(max_workers=4)` to `ProcessPoolExecutor(max_workers=2)` in `main` only. Keep the production timeout at 180 seconds. Keep the single logged retry for malformed diagnostic output. Never retry a valid judgment or silently rerun a timeout.

* In `validate_case` check both exact paired contracts before any calls. Permit alternatives only for D903 and D904 and observation only for the five audit C reads. Reject missing, swapped or relaxed targets.
* In `evaluate` preserve production short-circuiting. Held means no production call or receipt. Run each non-NA diagnostic in a fresh tool-free context without receipts. Give each C read only `text` and `image_text`, never the source, expected codes or previous verdict.
* In `score` select by exact observed production vector, then enforce that branch's return code, stage, required checks and valid receipts. No match is a miss. Require `validate_read` for every diagnostic before checking the required failure or accepting either observed verdict. Missing, malformed, inconsistent or unavailable reads fail. A diagnostic can never repair a wrong production result.
* In `main` show allowed paths, actual path, required diagnostics and observed C verdicts with findings. Derive totals from the manifest. Count each case once. Report five audit pairs, required diagnostic clarity and required diagnostic tone separately. Write `report.md` with all section 2.7 evidence, including on a miss.
* Update `inventory.md` only after a complete, clean 14/14 run with exit 0. Preserve the history before the first exact `## V3.2.1 live run` heading. Replace that section or create it once, using the final report's timestamp, summary, evidence link and unchanged D49 annotation. Keep exactly one such section. Leave inventory untouched on held or incomplete runs.

## Regression coverage

In `test_gates.py::test_regression_reasons` script production and diagnostic mock calls separately.

* For each of D903 and D904 assert both legal paths and call order. After A passes, expect B, production C and independent C on the primary path, or B and independent C on the alternative. Require the card's own C failure on every independent read and on production C whenever invoked. Reject wrong codes, early A failure, unexpected production C, missing or passing diagnostics, observation in place of a required failure, swapped clarity and tone, and cross-stage substitutions.
* For D64 through D68 accept validated observed `diagnostic_c` PASS and FAIL, including D66's clarity finding. Replace the old assertion rejecting any observed failure. Reject missing or corrupt observations, misplaced observation flags and each missing B hook failure.
* Retain all other mutations, claim controls and D902's required B `NATURAL_CLOSER`. Preserve the distinction between an unsupported elapsed time such as D67's “a week” and its required A finding `OPENER_UNTESTED`.

## Verification delta

Use the same 15 items, Q1 through G2. Keep Q1 through E1 intact, counting the five evidenced audit pairs as defined above. Apply these three updates. Hold on any failed or incomplete prerequisite.

- [ ] **E2** Run section 3.1 in full on both restored worktrees with the delta. Require fresh offline checks and one complete live run, exit 0, 14/14, 11/11 negatives, 3/3 positives, 5/5 audit pairs, required diagnostic clarity 1/1, required diagnostic tone 1/1 and zero misses. Verify the D903 clarity and D904 hype excerpts and the single matching inventory section. Record all active stages below 2,500 estimated tokens. Never combine runs.
- [ ] **G1** Complete section 3.2. Extend C's allowlist only by the two editor rule files, `state/post_gate_runner.py` and `docs/plans/2026-12-18-post-rules-v3.2.1-addendum.md`. Append the dated outcome to `state/memory.md`. Retain X's changelog. Verify v3.1, v3.2 and v3.2.1 byte for byte, preserve untracked originals before fast-forward and protect unrelated edits. Scan both full staged diffs for whitespace, forbidden punctuation and secrets before committing.
- [ ] **G2** Execute all of section 3.3 in the authorized quiet window. Verify backup, fast-forwards, all three tracked plans, schema 57, fresh production build and BUILD_ID timestamps. Recheck jobs before safely restarting `x-web.service`. Require active status, changed PID, all three HTTP 200s and identical served badge bytes. Follow the rollback procedure on failure. Push X and C to `origin main` without force and verify both remote tips. Supply both final SHAs and evidence to the orchestrator, who launches independent DeepSeek and Astra reviews of all 15 items against those pushed SHAs. No internal review launches or inherited signoff. Manual review remains active.

After release, check both C and X for local `polish321-*` branches and their worktrees. Remove only fully merged, unused branches with no attached worktree. Preserve dirty worktrees and evidence. Never force deletion.
