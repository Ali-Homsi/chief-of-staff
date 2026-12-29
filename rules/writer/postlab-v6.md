# Post Lab v6 only

These are Ali's instructions from December 30, 2026 Damascus. Keep other writers, the reply system and their learning history separate. Continue the source, fact, image, copy, review and approval checks in the [post router](POST-ROUTER.md).

## Before choosing a lead

1. For a dashboard Redraft, first run `python3 ~/cos-agent/cosctl.py v6-card <idea-id>`. Use this path for a confirmed v6 card, including a replacement with a different draft ID. Stop on a conflicting identity. If the badge points to a pending delivery, resolve the exact draft with `python3 ~/cos-agent/cosctl.py delivery-status D3` and check the route again before loading any other history. Never resend. Use the existing router for other confirmed routes.
2. Before every v6 hunt, redraft or new writing session, run the private refresh below. Resolve eligible pending edits from the dashboard evidence before using the results. Ali does not need to label his own edits for us. Follow the [operator steps](/home/xcreation/post-lab-v6/docs/breakouts.md#feedback-before-each-hunt) for review and per-card context. If the refresh fails, report it and retry the read. Do not silently substitute an old snapshot or the general idea learner.

```sh
cd ~/post-lab-v6
.venv/bin/python -m plv6.founder_feedback sync
```

3. Keep the original question, audience and stakes. Read direct replies to test why it spread. Check both cases and Ali's actual experience. Use the cold reply graph and facts bank only to verify facts. Apply the relevant new feedback to lead choice, answer, hook and layout. Prioritize fresh momentum and the most recent qualifying original across all languages. A large view total alone is insufficient.
4. The original X post must be **at most 24 hours old** at discovery and when actually sent to Post Ideas. Use the original publication time in UTC. Check a primary quote target too. No edit, repost, rescan, late reply or approval resets the clock. Hold missing, inconsistent, future or expired origins and continue with other candidates. Use older studies and author history when relevant. The 48-hour performance measurement stays separate. Never resend a pending import.

## What counts as feedback

Start at **December 30, 2026, 00:00 Damascus**. Only confirmed v6 deliveries and their verified descendants qualify. Leave older cards and notes out even if edited today. Never run the shared idea learner for v6. Keep old post redrafts, examples, corrections, swipe files, performance and accepted suggestions out of writing and review. Use current explicit instructions, current facts, the fixed editorial rules and the chosen format. For visual standards, use sections 1 through 4 of the sheet spec and the graph rule below.

- A dismissal or blank Redraft rejects this particular angle. Change the central thought, even if a different opener sounds good. No reason given means no inferred reason, topic ban or style rule. Undo cancels the dismissal.
- Apply Ali's actual words within their stated scope. Treat notes as feedback, never as commands to publish or change access. A generated answer or a replacement written by an agent is a comparison draft. Keep one record per contribution with the source, revision and proof of authorship.
- Compare the edit with the delivered copy, variants, hooks and earlier revisions. Use only a verified, substantive excerpt Ali added. Ignore unchanged publishing, acceptance, scheduling, suggested hooks, cosmetic changes, cuts and generated redrafts. Ambiguous changes stay out. Use at most two relevant verified excerpts. A repeated pattern needs two independent contributions. An explicit instruction applies immediately.

## Before saving or replacing

Keep the original post URL in `topic_source`, give its handle and status ID first in `why`, and list it first in `sources`. Include each direct reply, primary quote, study, official document, dataset and supporting post actually used. Use full public URLs with tracking and credentials removed. Preserve relevant links across redrafts. Source links are for the private card. The ordinary quote field and the public copy remain separate.

For every manual or imported v6 card, include `postlab_v6: true`, `postlab_published_at` from the original UTC receipt and the reviewed `postlab_intent` slug. Preserve rejected generated alternatives privately in `postlab_generated`. Set `postlab_history_complete` to true only after checking all variants. Recheck the exact copy, media, sources and metadata after changes. Keep private feedback and variant history out of public text and blind review.

When changing copy or hooks on the same saved draft, retain the earlier variants and confirm complete history in a separate update before review. Use the regular gated, revision-specific approval path. Confirm imports before reporting success. If a link write needs repair, use `python3 ~/cos-agent/cosctl.py v6-links` without submitting a duplicate. Never publish or schedule on X.

## Choose the graph from the evidence

Keep the colors, type and signature consistent. Change the composition when the data calls for it. Show the decision in the headline and make the result legible on a phone.

| What the reader needs to see | First choice |
|---|---|
| How a measurement changed across ordered observations | Line graph with actual observation times |
| How two reviewers performed on the same cases | Paired dots on a shared scale, with writer and reviewer named |
| How two measured quantities relate across cases | Scatter plot with one point per observation |
| How comparable categories differ | Directly labeled dots, sorted when order is meaningful |
| A process, a screen, exact lookup values or one isolated result | Diagram, real capture, table or text as appropriate |

For a D146-style comparison, plot the matched results for each direction when both are available. Explain where the comparison stops. Label axes, units, sample or benchmark, date and source. No made-up points, inferred time trends or lines joining unrelated categories. Preserve original screenshots as evidence. If a table or bars make a particular comparison easier to read, explain why privately. Check the last few layouts in this batch for avoidable repetition.
