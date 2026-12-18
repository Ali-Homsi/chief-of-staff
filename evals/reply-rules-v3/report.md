# Cold replies v3 regression report

On December 18, 2026, the live DeepSeek V4.1 Flash replay matched all 20
development labels and all eight holdout labels. This was a regression check on
small, previously evaluated sets. Earlier runs varied. No X reads, X writes,
dashboard submissions or Grok webhooks were used.

## Scorecards

* Development caught 10 of 10 negatives and accepted 10 of 10 positives. Gate A
  stopped 7 of 20, B stopped 3 of 13 and C stopped 0 of 10.
* Holdout caught 4 of 4 negatives and accepted 4 of 4 positives. Gate A stopped
  0 of 8, B stopped 4 of 8 and C stopped 0 of 4.
* The editor rejected development cases 7 and 8 for asking news sharers to
  explain internal details. It caught the command in case 9 and all four
  unsolicited directions in the holdout. All 35 reviews used distinct reasons
  within each review.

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

## Context recall

All 28 fixtures retained every applicable rule and active stance. That covers
293 rule matches and 56 stance matches, with 39 of 39 ranked fact slots filled
and three voice samples per fixture. The all-topics probe matched all 22 topics
and retained all 14 applicable rules, 12 active stances, two ranked facts and
three voice samples. Fact selection is limited to the best two eligible matches.

The counts below include the router, voice guide, intent leaf, separators and
full serialized query result including the hash. Tokens are exact for tiktoken
o200k_base. The live service did not supply a separate DeepSeek token count for
this portion of its input. The estimate rounds bytes divided by three up to the
next integer. A byte ratio alone cannot guarantee a token count for arbitrary
text. The runtime caps bytes at 7,500 and charges non-ASCII bytes individually.

```text
case | bytes | tokens | estimate | rules | stances | facts | voice
dev 1 | 3182 | 731 | 1061 | 11 | 3 | 2 | 3
dev 2 | 3429 | 788 | 1143 | 12 | 4 | 2 | 3
dev 3 | 3947 | 889 | 1316 | 11 | 7 | 2 | 3
dev 4 | 2987 | 693 | 996 | 10 | 2 | 2 | 3
dev 5 | 3195 | 756 | 1065 | 10 | 2 | 2 | 3
dev 6 | 3195 | 756 | 1065 | 10 | 2 | 2 | 3
dev 7 | 3353 | 769 | 1118 | 12 | 2 | 2 | 3
dev 8 | 3333 | 759 | 1111 | 12 | 4 | 2 | 3
dev 9 | 3201 | 748 | 1067 | 10 | 3 | 2 | 3
dev 10 | 3182 | 731 | 1061 | 11 | 3 | 2 | 3
dev 11 | 3947 | 889 | 1316 | 11 | 7 | 2 | 3
dev 12 | 3429 | 788 | 1143 | 12 | 4 | 2 | 3
dev 13 | 2507 | 576 | 836 | 10 | 0 | 0 | 3
dev 14 | 2715 | 625 | 905 | 10 | 0 | 0 | 3
dev 15 | 2715 | 625 | 905 | 10 | 0 | 0 | 3
dev 16 | 3163 | 733 | 1055 | 10 | 3 | 2 | 3
dev 17 | 3010 | 691 | 1004 | 11 | 1 | 2 | 3
dev 18 | 3402 | 776 | 1134 | 10 | 3 | 2 | 3
dev 19 | 3091 | 716 | 1031 | 10 | 3 | 2 | 3
dev 20 | 3038 | 701 | 1013 | 10 | 2 | 2 | 3
holdout 1 | 2643 | 614 | 881 | 10 | 1 | 1 | 3
holdout 2 | 2715 | 625 | 905 | 10 | 0 | 0 | 3
holdout 3 | 2887 | 677 | 963 | 10 | 0 | 2 | 3
holdout 4 | 2759 | 641 | 920 | 10 | 0 | 2 | 3
holdout 5 | 2715 | 625 | 905 | 10 | 0 | 0 | 3
holdout 6 | 2511 | 585 | 837 | 10 | 0 | 0 | 3
holdout 7 | 2715 | 625 | 905 | 10 | 0 | 0 | 3
holdout 8 | 2715 | 625 | 905 | 10 | 0 | 0 | 3
all topics | 4592 | 1057 | 1531 | 14 | 12 | 2 | 3
```

## Backfill

The local export and manual bundles covered Nov 10 through Dec 18 UTC, with no
Dec 12 observations. Of 1,344 replies, 360 had substantive edits, 274 were off
dashboard, 441 were unchanged or cosmetic approvals and 269 were uncertain.
Unchanged approvals and uncertain rows contribute zero weight. No credential or
URL exclusions remained. The graph holds 856 nodes and 1,082 edges.

There are 634 active voice records. Of the 274 off-dashboard records, 66 have
verified manual bundle provenance, 66 have parent context and 65 have both.
The 208 without verified provenance cannot supply voice examples. Three active
stances derive from these records. Manual review in stance-reviews.json keeps
those stances active independently of voice eligibility. Of the 274, 184 have no
recognized topic. The graph contains 12 active stances, 13 pending and one
superseded, 64 active rules including 58 direct corrections, and 48 eligible facts.
Stance review is recorded against exact source content. See the accompanying plan
for the SSH account, HMAC trust boundary, intake migration and retrieval budget.

## Verification

Each command below exited 0 on its final run. The integration suite has 27 tests.
It applies the companion patch to temporary script copies and exercises local files
and temporary SQLite databases. The replay uses the live model in isolated sessions.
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
python3 -B evals/reply-rules-v3/check_retrieval.py
```

```sh
git apply --check "$patchfile"
git apply "$patchfile"
python3 -B scripts/grok_drop.py --selfcheck
python3 -B scripts/grok_import.py --selfcheck
python3 -B scripts/grok_export.py --selfcheck
python3 -B scripts/cos_redraft.py --selfcheck
```

The redraft command also ran the pool checks. The patch remains unapplied on
the host. The offline integration tests cover all three cross-schema attempts at
both intake and import, plus revoked imports followed by recertification at each gate.
