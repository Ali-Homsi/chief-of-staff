# Post writing v3 change record

Baseline e6a8ac15f2b0c708a1de9b66ee84743ec3ab7a0a on origin main. The plan was included in this restore point.

## V3 created

* `evals/post-rules-v3/cases.json`
* `evals/post-rules-v3/inventory.md`
* `evals/post-rules-v3/report.md`
* `evals/post-rules-v3/run_eval.py`
* `evals/post-rules-v3/test_gates.py`
* `rules/archive/post-rules-v2/README.md`
* `rules/writer/POST-ROUTER.md`
* `rules/writer/VOICE-AND-COPY.md`
* `rules/writer/corrections.md`
* `rules/writer/formats/graphic-sheet.md`
* `rules/writer/formats/original-text.md`
* `rules/writer/formats/quote-post.md`
* `rules/writer/formats/thread.md`
* `rules/writer/gate-b-editor.md`
* `rules/writer/gate-c-reader.md`
* `rules/writer/gate_hash.py`
* `rules/writer/voice-examples.md`
* `state/post_gate_runner.py`

## V3 modified

* `.gitignore`
* `AGENTS.md`
* `cos.py`
* `cosctl.py`
* `rules/INDEX.md`
* `rules/RULES.md`
* `rules/ideas/lint-ideas.py`
* `rules/writer/lint-posts.py`
* `rules/writer/vague-claims.py`

## V3 archived with five line redirects

* `rules/hooks/HOOK-RULES.md` to `rules/archive/post-rules-v2/HOOK-RULES.md`
* `rules/hooks/hook-bank.md` to `rules/archive/post-rules-v2/hook-bank.md`
* `rules/ideas/IDEA-RULES.md` to `rules/archive/post-rules-v2/IDEA-RULES.md`
* `rules/strategy/stanley-reach-hard-rules.md` to `rules/archive/post-rules-v2/stanley-reach-hard-rules.md`
* `rules/writer/WRITER-RULES.md` to `rules/archive/post-rules-v2/WRITER-RULES.md`
* `rules/writer/ideation-playbook.md` to `rules/archive/post-rules-v2/ideation-playbook.md`
* `rules/writer/ryan-greg-context.md` to `rules/archive/post-rules-v2/ryan-greg-context.md`
* `rules/writer/stanley-copywriting-bible.md` to `rules/archive/post-rules-v2/stanley-copywriting-bible.md`
* `rules/writer/voice-doc.md` to `rules/archive/post-rules-v2/voice-doc.md`

## V3 baseline verification

Each invocation exited 0. The suite uses temporary receipts and a simulated dashboard callback. The 12 offline unit tests passed. The separate live command `python3 evals/post-rules-v3/run_eval.py` exited 1 because D49 failed the cold reader tone check. Option B remains paused. The regression uses the original local media paths. Fresh checkouts need these assets and the configured Pi provider to reproduce the live run.

```sh
python3 cosctl.py --selfcheck
python3 rules/writer/anti-gaming.py --selfcheck
python3 rules/writer/copybible.py --selfcheck
python3 rules/writer/lint-posts.py --selfcheck
python3 rules/writer/vague-claims.py --selfcheck
python3 rules/ideas/lint-ideas.py --selfcheck
python3 rules/images/lint-images.py --selfcheck
python3 rules/reply-bot/lint-drafts.py --selfcheck
python3 state/idea_hunt_helper.py --selfcheck
python3 state/idea_learn_helper.py --selfcheck
python3 state/cold_hunt_helper.py --selfcheck
python3 -m unittest discover -s evals/post-rules-v3
```

## Baseline inventory

A indicates added and M indicates modified.

```text
M	.gitignore
M	cosctl.py
A	docs/briefs/2026-12-17-grok-cold-speed-spec.md
A	docs/plans/2026-12-18-post-rules-v3-plan.md
M	grok_bridge.py
M	grok_bundle_adapter.py
M	rules/INDEX.md
M	rules/RULES.md
A	rules/archive/voice-audit-2026-12-16.md
M	rules/bots/chief-of-staff/routines.md
M	rules/cold-reply-search.md
M	rules/ideas/IDEA-RULES.md
M	rules/ideas/learned-ideas.md
M	rules/ideas/swipe-file.md
M	rules/memory/chief-of-staff-rules.md
M	rules/memory/chief-of-staff-supplement-20261208-copybible.md
M	rules/replies/REPLY-RULES.md
A	rules/reply-bot/lanes-fast.json
M	rules/reply-bot/learned-preferences.md
M	rules/reply-bot/numbers-bank.md
M	rules/reply-bot/reply-rules.md
M	rules/strategy/grok-bridge.md
M	rules/writer/WRITER-RULES.md
M	rules/writer/ideation-playbook.md
M	rules/writer/stanley-copywriting-bible.md
M	rules/writer/voice-doc.md
M	state/cold_hunt_helper.py
M	state/memory.md
```

## V3.1 remediation, Dec 18, 2026

Starting revision 24a3a85483aab0701347f0560bcb6061ac6d01aa. Option B post delivery stays paused pending independent reviews and Ali's approval. Key material lives outside git. Set COS_GATE_KEY_PATH to a disposable path outside a checkout for offline signing tests.

### Chief of Staff changes

* `cos.py`
* `cosctl.py`
* `evals/post-rules-v3/cases.json`
* `evals/post-rules-v3/inventory.md`
* `evals/post-rules-v3/report.md`
* `evals/post-rules-v3/run_eval.py`
* `evals/post-rules-v3/test_gates.py`
* `rules/INDEX.md`
* `rules/RULES.md`
* `rules/bots/chief-of-staff/routines.md`
* `rules/bots/x-writer/setup.md`
* `rules/cold-reply-search.md`
* `rules/ideas/lint-ideas.py`
* `rules/replies/REPLY-RULES.md`
* `rules/strategy/stanley-reach-hard-rules.md`
* `rules/writer/POST-ROUTER.md`
* `rules/writer/gate-b-editor.md`
* `rules/writer/gate-c-reader.md`
* `rules/writer/gate_hash.py`
* `rules/writer/lint-posts.py`
* `rules/writer/ryan-greg-context.md`
* `rules/writer/stanley-copywriting-bible.md`
* `rules/writer/vague-claims.py`
* `rules/writer/voice-doc.md`
* `rules/writer/voice-examples.md`
* `state/memory.md`
* `state/post_gate_runner.py`

### Dashboard changes

x-creation main at 5293b8c4004dfd17558b64e8113d4b2b0f3f81c9.

* `docs/grok/schemas.v1.json`
* `scripts/grok_import.py`
* `web/components/IdeaCard.tsx`
* `web/components/ScheduleBoard.tsx`
* `web/lib/queries.ts`

New imports use the encoded external ID. Redrafts update the visible ID without changing the original ledger key. Existing anonymous items cannot be mapped retroactively. The database retains quote URLs and queue actions receive numeric status IDs.

Both Python importer and drop selfchecks, TypeScript checking and an isolated production build exited 0. Rendered fixtures covered D49 and D64, dismissed cards and the absence of a badge on legacy anonymous items. The existing x-web service restarted cleanly and served HTTP 200 on / and /ideas. The served client chunk contained the badge.

### Live checks

The first run caught every negative and passed D49 and D50. D23 failed cold clarity on the label “Active reply threads in corner”. A second run flagged D23 and D50 for clarity and caught D903 early in the editor. The original D23 PNG confirms the label. Its transcription now preserves cell boundaries. No public words changed. Read table cells with the accompanying post and distinguish familiar builder terms from missing instructions. D64, D65 and D67 use primary excerpts recovered from the saved Dec 18 bundle. D66 and D68 use the saved article. No new X or Grok Bot requests were made.

A third run stopped on invalid diagnostic evidence for D67. The eval now retries malformed diagnostic output once and never retries a valid rejection. The editor uses source context to check support. The cold reader judges the post and sheet together. Both still see only their assigned inputs.

### V3.1 offline checks

All eleven selfchecks listed in the baseline verification block above exited 0. Unit discovery exited 0 with 16 tests, including malformed diagnostics, manual consent, all three draft modes, signed and simulated receipts, image swaps and outbound metadata. The archive target and drafting context checks passed. The largest active stage is 1,898 estimated tokens. See report.md for the full live results.

Run four caught the D903 evidence capitalization mismatch before the cold reader and rejected the D23 trial recommendation as a claimed result. Run five matched all ten negatives and passed D23 and D49. D50 failed SCROLL_STOP_PULL based on the first sentence alone. The reader now assesses the full opening line for risk, tradeoff or payoff. A generic promise still fails. D903 names the build explicitly to isolate missing context. Model judgments varied between runs. No result from an earlier run is reused.

### Historical v3.1 live run

`python3 evals/post-rules-v3/run_eval.py`

Audit 5/5 (100%). Negative at A 2/2 (100%). Positive 3/3 (100%). Negative at B 2/2 (100%). Negative at C 1/1 (100%). All negative 10/10 (100%). Unexpected outcomes 0. Exit 0.

| Card | Expected | A | B | C | Result | Diagnostic B | Diagnostic C | Match |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| D64 | FAIL | FAIL | Held | Held | FAIL | RYAN_HOOK_MATCH | PASS | yes |
| D65 | FAIL | FAIL | Held | Held | FAIL | RYAN_HOOK_MATCH, ONE_POINT_CONCRETE_EXAMPLE, VOICE_AND_CORRECTIONS | PASS | yes |
| D66 | FAIL | FAIL | Held | Held | FAIL | RYAN_HOOK_MATCH, VOICE_AND_CORRECTIONS, NATURAL_CLOSER | PASS | yes |
| D67 | FAIL | FAIL | Held | Held | FAIL | RYAN_HOOK_MATCH, VOICE_AND_CORRECTIONS | PASS | yes |
| D68 | FAIL | FAIL | Held | Held | FAIL | RYAN_HOOK_MATCH, VOICE_AND_CORRECTIONS | PASS | yes |
| D18 | FAIL | FAIL | Held | Held | FAIL | n/a | n/a | yes |
| D20 | FAIL | FAIL | Held | Held | FAIL | n/a | n/a | yes |
| D23 | PASS | PASS | PASS | PASS | PASS | n/a | n/a | yes |
| D49 | PASS | PASS | PASS | PASS | PASS | n/a | n/a | yes |
| D50 | PASS | PASS | PASS | PASS | PASS | n/a | n/a | yes |
| D901 | FAIL | PASS | FAIL | Held | FAIL | n/a | n/a | yes |
| D902 | FAIL | PASS | FAIL | Held | FAIL | n/a | n/a | yes |
| D903 | FAIL | PASS | PASS | FAIL | FAIL | n/a | n/a | yes |

## V3.2 correction record

The first evaluation stopped on invalid reviewer evidence. D23 at C and D903 at B had empty failure lists with failed receipts. D904 stopped early at B on VOICE_AND_CORRECTIONS. The runner now scores malformed reads as misses and records the evidence. The signup example distinguishes a server event from a browser event. No verdicts carry forward. Review also caught stale markers after an unversioned replacement, a direct redraft outside the reservation lock and descriptive bank numbers counted as claim evidence.

## V3.2 live run

2026-12-18T15:00:54.099833+00:00 Negative 8/11. Diagnostic pairs 4/5. Positive 1/3. Unexpected outcomes 5. See report.md for evidence.

The pushed record in ignored state/drafts.json had only the 30% fact. This reconstruction adds the source excerpt and num:2x speed|https://x.com/bot/status/2132945446033133958. No retroactive gate credit.

## V3.2.1 live run

2026-12-18T17:08:55.229447+00:00 Matched 14/14. Negative 11/11. Audit pairs 5/5. Positive 3/3. Required diagnostic clarity 1/1. Required diagnostic tone 1/1. Unexpected outcomes 0. See [evidence](report.md).

The pushed record in ignored state/drafts.json had only the 30% fact. This reconstruction adds the source excerpt and num:2x speed|https://x.com/bot/status/2132945446033133958. No retroactive gate credit.
