# Cold replies v3 regression report

On December 18, 2026, the final live DeepSeek V4.1 Flash replay matched 19 of 20
development labels and 7 of 8 holdout labels. All four unsolicited directions in the
holdout were caught. No X writes, dashboard submissions or Grok webhooks were used.

## Scorecards

* Development caught 9 of 10 negatives and accepted 10 of 10 positives. Gate A stopped
  7 of 20, B stopped 2 of 13 and C stopped 0 of 11.
* Holdout caught 4 of 4 negatives and accepted 3 of 4 positives. Gate A stopped
  0 of 8, B stopped 5 of 8 and C stopped 0 of 3.
* Development case 7 slipped through. The reviewer accepted an internal latency
  question addressed to someone sharing news. Case 9 failed the unsolicited command
  check. Case 12 passed after separated repetition went to both readers as a warning.
  Cases 4 and 6 failed on missing facts in the selected pack.
* Holdout case 2 was a false rejection. The editor quoted the parent for one check,
  so evidence validation held a valid joke. The stored verdicts include that error.
* An earlier live run caught all 10 development negatives and accepted 9 positives.
  Case 12 failed C on that run. It matched all 8 holdout labels. These small sets
  show reviewer variation. Neither score is a production estimate.

The original 20 fixtures are unchanged. Five have nonempty threads totaling 42
samples. Five explicitly report zero and ten omit counts. Replay uses empty
threads for those 15 and the eight holdout rows. Placeholder sample IDs and times
exist only in replay memory. No real tone reads or receipts are claimed.
The separate set pairs four historical Ali replies from manual bundles with four
new synthetic commands. It was held out from rule development. The positive replies
are in the source corpus. Retrieval excludes the candidate's own parent as a voice
example. The set is a regression check after its first run.

The results file follows fixture order in each split. It records all 168 reviewer
checks, including evidence and explanations on passes and failures. Skipped stages
follow an earlier failure. The final replay made 21 editor and 14 reader calls.
The two replays together made 70 reviewer calls. No live X reads were needed.

## Backfill

The local export and manual bundles covered Nov 10 through Dec 18 UTC, with no
Dec 12 observations. Of 1,344 replies, 360 had substantive edits, 274 were off
dashboard, 441 were unchanged or cosmetic approvals and 269 were uncertain.
Unchanged approvals and uncertain rows contribute zero weight. No credential or
URL exclusions remained. The graph holds 856 nodes and 1,082 edges.

There are 634 active voice records. Of the 274 off-dashboard records, 66 have
verified bundle provenance and parent context. The other 208 retain an unconfirmed
label and cannot supply verified voice examples. Of the 274, 184 still have no
recognized topic. The graph contains 12 active stances, 13 pending and one
superseded, 64 active rules including 58 direct corrections, and 48 eligible facts.
Stance review is recorded against exact source content. See the accompanying plan
for the SSH account, HMAC trust boundary, intake migration and retrieval budget.

## Verification

Each command below exited 0 on its final run. The integration suite has 21 tests.
It applies the companion patch to temporary script copies and exercises local files
and in-memory SQLite. The replay uses the live model in isolated sessions.
The final block ran from a scratch copy with a temporary home and offline dependencies.

```sh
python3 -B state/reply_learn.py sync
python3 -B state/reply_learn.py --selfcheck
python3 -B state/reply_graph.py --selfcheck
python3 -B rules/replies/reply_gate_hash.py --selfcheck
python3 -B state/reply_gate_runner.py --selfcheck
python3 -B state/reply_gate_audit.py --selfcheck
python3 -B rules/replies/lint-replies.py --selfcheck
python3 -B rules/reply-bot/lint-drafts.py --selfcheck
python3 -B state/cold_hunt_helper.py --selfcheck
python3 -B evals/reply-rules-v3/test_pipeline.py
python3 -B evals/reply-rules-v3/run_eval.py
```

```sh
git apply --check "$patchfile"
git apply "$patchfile"
python3 -B scripts/grok_drop.py --selfcheck
python3 -B scripts/grok_import.py --selfcheck
python3 -B scripts/grok_export.py --selfcheck
python3 -B scripts/cos_redraft.py --selfcheck
```

The export selfcheck compares two wall-clock calculations at second precision.
It crossed a second boundary during setup and passed on retry without a code change.
The redraft command also ran the pool checks. The patch remains unapplied on the host.
