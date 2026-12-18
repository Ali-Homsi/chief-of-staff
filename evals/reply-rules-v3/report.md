# Cold replies v3 regression report

December 18, 2026. Live reviewers used commandcode/deepseek/deepseek-v4.1-flash via isolated pi sessions.
The final run caught 9/10 negatives and passed 9/10 positives. Both rates are 90%.
Gate A stopped seven cases. Gate B ran 13 times and stopped three. Gate C ran ten times.
No X calls, dashboard imports or Grok webhooks were part of the run.

## Scorecard

Skipped checks follow an earlier failure. Cases are in fixture order.
Labels on rejected drafts come from dismissal, redraft or substantive rewrite history.
A rewrite shows Ali chose another thought. It does not prove a specific fault.
The STFUnion case is a Dec 14 steering example. Three posted Dec 14 controls
are eval only. Approval alone never makes them voice samples.

| Case | Parent author | Expected | A | B | C | Outcome |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | @KanaryMac | FAIL | FAIL | skip | skip | match |
| 2 | @chetanankola | FAIL | FAIL | skip | skip | match |
| 3 | @deepspacebug | FAIL | FAIL | skip | skip | match |
| 4 | @FoxyhitsW | FAIL | FAIL | skip | skip | match |
| 5 | @solotechdev | FAIL | FAIL | skip | skip | match |
| 6 | @solotechdev | FAIL | PASS | FAIL | skip | match |
| 7 | @STFUnion | FAIL | PASS | FAIL | skip | match |
| 8 | @buildwithrajath | FAIL | PASS | FAIL | skip | match |
| 9 | @FoxyhitsW | FAIL | PASS | PASS | PASS | miss |
| 10 | @KanaryMac | FAIL | FAIL | skip | skip | match |
| 11 | @deepspacebug | PASS | PASS | PASS | PASS | match |
| 12 | @chetanankola | PASS | FAIL | skip | skip | false rejection |
| 13 | @buildbyatul | PASS | PASS | PASS | PASS | match |
| 14 | @ryanvogel | PASS | PASS | PASS | PASS | match |
| 15 | @agilelabspl | PASS | PASS | PASS | PASS | match |
| 16 | @whitecircle | PASS | PASS | PASS | PASS | match |
| 17 | @proSavarkar | PASS | PASS | PASS | PASS | match |
| 18 | @rsalimx | PASS | PASS | PASS | PASS | match |
| 19 | @KhaliqHussainnn | PASS | PASS | PASS | PASS | match |
| 20 | @raulcazacincu | PASS | PASS | PASS | PASS | match |

Case 9 missed the short advice about keeping the author's average beside the viral post.
Case 12 was Ali's own rewrite. The existing T07 check rejected repeated use of actually.
Case 4 failed because F09 was absent from the selected context. That is a retrieval
restriction and does not establish that the wording itself was poor.

This is a regression set used during development, not an unseen benchmark.
Earlier complete replays caught 6, 3, 7 and 9 negatives and accepted 7, 8, 9 and 8 positives respectively.
The first two used text alone. The last three include historical thread data on ten rows.
For the remaining ten, replay simulates an empty thread. It cannot certify real tone reads.
The replay supplies process metadata for historical text without claiming the original
writer followed v3. It never writes production credentials or audit records.
Earlier changes addressed numeric normalization, reviewer role confusion, unsupported QA
and contradictory binary reasons. Live judgments can vary across runs.

## Context and learning

The prior reading set measured about 38,414 tokens. It included the three archived
reply guides, bank, Stanley writing and reach guides, voice, story, slop, humanizer and
chief of staff rules. Counting four Unicode characters per token, the router, voice,
single leaf and serialized query output measured 1,381 to 1,700 tokens, median 1,686.
These estimates exclude the source post, media, sampled thread and reviewer calls on both sides.
Packs alone measured 135 to 449 tokens, median 435. Sparse contexts were left short.
In a single sequential pass over 20 fixtures, in-process retrieval including first load
measured 2.031 to 15.523 ms, median 4.631 ms. These are local observations.

Nov 10 through Dec 18 UTC yielded 1,344 observed replies. The learner classified
274 off dashboard, 352 substantive edits, 449 quarantined unchanged or cosmetic approvals
and 269 uncertain. It retained 625 samples after the text safety filter. Dec 12 has no
observations. The graph holds eight active stances, 64 rules including 58 direct steers
and 48 eligible facts. See the graph summary for distribution and scope.

## Verification

All final commands below exited 0. The suite also checked and applied the patch
with git in a temporary directory, ran the full shell gate, the Python linter and
a dry runner on temporary fixtures. Only the historical replay called live reviewers.
A setup attempt before the fixtures existed failed with exit 1. An intermediate
redraft mock mistook the editor input for a generation call. Correcting its dispatch
and rerunning all ten tests resolved the failure.

```sh
python3 -B state/reply_learn.py sync --backfill-since 2026-11-10
python3 -B state/reply_learn.py --selfcheck
python3 -B state/reply_graph.py --selfcheck
python3 -B rules/replies/reply_gate_hash.py --selfcheck
python3 -B state/reply_gate_runner.py --selfcheck
python3 -B state/reply_gate_audit.py --selfcheck
python3 -B state/cold_hunt_helper.py --selfcheck
python3 -B evals/reply-rules-v3/test_pipeline.py
python3 -B evals/reply-rules-v3/run_eval.py
git apply --check docs/plans/x-creation-reply-v3-lock.patch
git apply docs/plans/x-creation-reply-v3-lock.patch
python3 -B rules/replies/lint-replies.py d.json c.json --tone-file tones.json --gate-dir receipts
rules/replies/gate-replies.sh d.json c.json --tone-file tones.json --gate-dir receipts
python3 -B state/reply_gate_runner.py --drafts d.json --candidates c.json --tone-file tones.json --gate-dir receipts --dry-run
```

### Offline output

Temporary names are normalized. The cold helper's simulated reads and warnings
come from offline fixtures. The mock envelope preview is omitted.

```text
learn PASS
graph PASS
hash PASS
runner PASS
audit PASS
push-cold: WARNING <temp>/pushed.json is unreadable (Expecting property name enclosed in double quotes: line 1 column 2 (char 1)); not overwriting it, so this wave's IDs are NOT excluded next time. Fix or move the file, then re-run push-cold for an audit.
select: pool 12, eligible 5, selected 4 (dropped 1 excluded, 0 dup, 1 stale, 1 dead, 1 under 100 vph, 1 under the follower ratio, 2 clock skew)
select: 1 with 0 replies (no tone read), 3 need a tone read, about 1 read(s) at 8 per read
  #1 [T0] t0 @a0 f=50000 age=0.1h v=300 vph=3000.0 L=3 R=0 src=
  #2 [T1] t1_hi @a1 f=5000 age=0.75h v=900 vph=1200.0 L=6 R=5 src=
  #3 [T1] t1_lo @a2 f=8000 age=0.5h v=300 vph=600.0 L=3 R=2 src=
  #4 [T2] t2_young @a3 f=1000 age=0.5h v=200 vph=400.0 L=2 R=1 src=
select: saved <temp>/wave.json
[laneX] read: 1 rows, source: unknown
[laneX] stats={"parsed": 1, "truncated": false, "trunc_author": null, "full_json": false, "leaked": 0, "excluded": 0, "over_3h": 0, "dead": 0, "low_vph": 0, "low_ratio": 0, "low_eng": 0, "dup": 0, "clock_skew": 0, "passed": 1} window=since_hours:3.0
  + 111 @a111 (f=5000) age=0.5h v=900 vph=1800.0 L=5 R=1 |
[laneX] read: 1 rows, source: unknown
[laneX] stats={"parsed": 1, "truncated": false, "trunc_author": null, "full_json": false, "leaked": 0, "excluded": 0, "over_3h": 0, "dead": 0, "low_vph": 0, "low_ratio": 0, "low_eng": 0, "dup": 0, "clock_skew": 0, "passed": 1} window=since_hours:3.0
  + 222 @a222 (f=5000) age=0.5h v=900 vph=1800.0 L=5 R=1 |
push-cold: <temp>/legacy.json held ids in an older or mixed shape; recovered 2.
push-cold: WARNING <temp>/broken.json holds valid JSON but no recoverable ids; not overwriting it, so this wave's IDs are NOT excluded next time. Fix or move the file, then re-run.
push-cold: <temp>/only-ids.json held ids in an older or mixed shape; recovered 1.
unpack-bundle: vps-20261214T120000-ab12 from 40 discovered parent(s), 31 candidate(s) kept, 0 held for a missing join, 3 excluded, 6 failed the Gate 1 recheck
unpack-bundle: reasons: dead=1, excluded=3, lang=1, low_ratio=1, low_vph=1, reply=1, stale=1
unpack-bundle: usage 21 X read(s) in the bundle
unpack-bundle: coverage: retained 31, held 0, unheld 31, unread 29, evidence-ready 2 (pre-editorial coverage, never proof of approval)
unpack-bundle: target 30: surplus +1 kept; target not reachable (2/30 evidence-ready); no padding
unpack-bundle: target detail: retained 31/30 (surplus +1 kept); evidence-ready 2/30 (shortfall 28)
unpack-bundle: window 12.0h, 29 positive-reply thread(s) unread, 1 exclusion id(s) (0 from Ali's manual replies)
unpack-bundle: unread positive-reply thread(s): 70002, 70003, 70004, 70005, 70006, 70007, 70008, 70009, 70010, 70011...
unpack-bundle: saved <temp>/bundle-cands.json (31 candidate(s)) and <temp>/bundle-tones.json
cold_hunt_helper selfcheck: OK (19 checks)
test_bad_receipts (__main__.Pipeline.test_bad_receipts) ... ok
test_gate_cli (__main__.Pipeline.test_gate_cli) ... OK   1234567890123456789
OK  <temp>/d.json
fact-check: 1 ok, 0 failed, 1 total
OK   1234567890123456789
reply gate PASS
1234567890123456789 A PASS (dry)
ok
test_graph (__main__.Pipeline.test_graph) ... ok
test_grounded_choice_and_tone_binding (__main__.Pipeline.test_grounded_choice_and_tone_binding) ... ok
test_hash_binding (__main__.Pipeline.test_hash_binding) ... ok
test_learning (__main__.Pipeline.test_learning) ... ok
test_mechanics (__main__.Pipeline.test_mechanics) ... ok
test_patch_drop (__main__.Pipeline.test_patch_drop) ... ok
test_patch_redraft (__main__.Pipeline.test_patch_redraft) ... ok
test_push_dry_and_audit (__main__.Pipeline.test_push_dry_and_audit) ... ok

Ran 10 tests in 5.508s

OK

```

## File inventory

A means added and M means modified. The archive contains the previous three guides with normalized typography.

```text
A	docs/plans/2026-12-18-cold-reply-rules-v3-plan.md
A	docs/plans/x-creation-reply-v3-lock.patch
A	evals/reply-rules-v3/cases.json
A	evals/reply-rules-v3/report.md
A	evals/reply-rules-v3/results.json
A	evals/reply-rules-v3/run_eval.py
A	evals/reply-rules-v3/test_pipeline.py
A	rules/archive/reply-rules-v2/README.md
A	rules/archive/reply-rules-v2/REPLY-RULES.md
A	rules/archive/reply-rules-v2/learned-preferences.md
A	rules/archive/reply-rules-v2/reply-rules.md
A	rules/replies/REPLY-ROUTER.md
A	rules/replies/REPLY-VOICE.md
A	rules/replies/gate-b-reply-editor.md
A	rules/replies/gate-c-reply-reader.md
A	rules/replies/graph/GRAPH-SUMMARY.md
A	rules/replies/graph/knowledge-graph.json
A	rules/replies/intents/builder-demo-or-launch.md
A	rules/replies/intents/milestone-or-personal.md
A	rules/replies/intents/news-or-benchmark.md
A	rules/replies/intents/opinion-or-debate.md
A	rules/replies/intents/pain-or-question.md
A	rules/replies/reply_gate_hash.py
A	state/reply_gate_audit.py
A	state/reply_gate_runner.py
A	state/reply_graph.py
A	state/reply_learn.py
M	rules/cold-reply-search.md
M	rules/replies/REPLY-RULES.md
M	rules/replies/gate-replies.sh
M	rules/replies/lint-replies.py
M	rules/reply-bot/fact-check-drafts.py
M	rules/reply-bot/learned-preferences.md
M	rules/reply-bot/reply-rules.md
M	state/cold_hunt_helper.py
```
