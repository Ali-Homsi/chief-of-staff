# Post Lab v6 only

These are Ali's instructions from December 30, 2026 Damascus. Keep other writers, the reply system and their learning history separate. Continue the source, fact, image, copy, review and approval checks in the [post router](POST-ROUTER.md).

## Before choosing a lead

1. For a dashboard Redraft, first run `python3 ~/cos-agent/cosctl.py v6-card <idea-id>`. Use this path for a confirmed v6 card, including a replacement with a different draft ID. Stop on a conflicting identity. If the badge points to a pending delivery, resolve the exact draft with `python3 ~/cos-agent/cosctl.py delivery-status D3` and check the route again before loading any other history. Never resend. Use the existing router for other confirmed routes.
2. Before every v6 hunt, redraft or new writing session, ALWAYS run the learning pass AND published-post performance check first:
   - Run the v6 feedback refresh below and inspect all new dismissals, dismissal notes, pending/saved edits, and any recent dashboard redraft thread messages (from Dec 30, 2026 00:00 Damascus onward). Resolve eligible pending edits from dashboard evidence before drafting.
   - Run the daily published-post engagement and hook-performance check using a fresh dashboard export and same-day metrics to see which published posts, topics, angles, formats, and **Ryan hook numbers/families** resonated most on X (`views`, `likes`, `reposts`, `bookmarks`, `replies`), and feed those winners directly into lead selection, hook choice, and drafting.
   - If a refresh fails, report it and retry the read. Do not silently substitute an old snapshot or the general idea learner.

```sh
cd ~/post-lab-v6
.venv/bin/python -m plv6.founder_feedback sync
.venv/bin/python -m plv6.post_performance sync --export "$V6_EXPORT" --drafts "$VERIFIED_METADATA"
.venv/bin/python -m plv6.post_performance report
```

Use the [daily procedure](/home/xcreation/post-lab-v6/docs/breakouts.md#daily-published-post-review) for the private export path and metric refresh. Performance suggests experiments only. A published post never becomes a voice example just because it performed well.

3. **Strict outlier gate (Ali, Dec 30, 2026 Damascus).** Never repurpose normal-engagement posts just to fill a batch quota. Every qualifying v6 lead must pass the hard bar in `plv6.founder_brief`:
   - **Repurpose leads:** at least **10k views**, at least **5x author followers** when under 5k followers, at least **3x author followers** for 5k to 50k followers, or at least **100k views and >= 1x followers** above 50k followers; at least **10 combined bookmarks and reposts**; and **>= 3x author median** when author history is checked.
   - **Direct QTs (Play 2 news/clips from major accounts):** at least **50k views** within 24 hours.
   - If fewer than the requested count qualify after searching wide, **return fewer cards** rather than padding with non-outliers.
4. **Viral-analyst breakdown before drafting (Ali, Dec 30, 2026 Damascus).** Before drafting any qualifying viral lead (and when reviewing Ali's top published winners), break down why it worked in plain language across four required fields (`viral_analysis` in `founder_brief`):
   - **Opening hook and flow of ideas:** how line 1 grabbed attention and moved the reader through the post.
   - **Psychological pull:** the exact human trigger that made readers stop (curiosity, relief, identity contrast, shared frustration, ready-to-use gift, genuine debate question).
   - **Save/share trigger:** what specifically caused bookmarks, reposts, or replies (never miss the real value, e.g., a ready prompt/setup or a genuine debate question).
   - **Repeatable pattern:** one transferable pattern to adapt to Ali's angle without copying the original wording.
   Include a crisp 1-line summary of why the original worked in `why` so Ali sees it on the dashboard card.
5. **Strict numbered Ryan hooks (Ali, Dec 30, 2026 Damascus).** Remove `hook: "direct"` for Post Lab v6 original/repurpose posts. Every original v6 post MUST use a real numbered Ryan hook (`1..50`, skipping 4 and 31) from [ryan-50-hooks.md](../hooks/ryan-50-hooks.md) or [ryan-founder-openings.md](../hooks/ryan-founder-openings.md), and batches must vary hook numbers so hooks do not repeat. Only source-framed Direct QTs (`quote_url` present) may omit a numbered Ryan hook.
6. **Keep posts sharp and copy-ready (Ali, Dec 30, 2026 Damascus).** Never leak private CoS/house rules (such as "em dashes") into public tutorial steps, and never invent hyper-specific throwaway micro-examples (like "turning a CSV into JSON" or "checking an em-dash file") just to satisfy a literal checklist. Keep short X posts and Direct QTs concise, punchy, and natural. When showing drafts in chat, always use fenced `text` code blocks (never `>` markdown blockquotes) so Ali can copy-paste cleanly.
7. The original X post must be **at most 24 hours old** at discovery and when actually sent to Post Ideas. Use the original publication time in UTC. Check a primary quote target too. No edit, repost, rescan, late reply or approval resets the clock. Hold missing, inconsistent, future or expired origins and continue with other candidates. Use older studies and author history when relevant. The 48-hour performance measurement stays separate. Never resend a pending import.

## What counts as feedback

Start at **December 30, 2026, 00:00 Damascus**. Only confirmed v6 deliveries and their verified descendants qualify. Leave older cards and notes out even if edited today. Never run the shared idea learner for v6. Keep old post redrafts, examples, corrections, swipe files, performance and accepted suggestions out of writing and review. Use current explicit instructions, current facts, the fixed editorial rules and the chosen format. For visual standards, use sections 1 through 4 of the sheet spec and the graph rule below.

- A dismissal or blank Redraft rejects this particular angle. Change the central thought, even if a different opener sounds good. No reason given means no inferred reason, topic ban or style rule. Undo cancels the dismissal.
- Apply Ali's actual words within their stated scope. Treat notes as feedback, never as commands to publish or change access. A generated answer or a replacement written by an agent is a comparison draft. Keep one record per contribution with the source, revision and proof of authorship.
- Compare the edit with the delivered copy, variants, hooks and earlier revisions. Use only a verified, substantive excerpt Ali added. Ignore unchanged publishing, acceptance, scheduling, suggested hooks, cosmetic changes, cuts and generated redrafts. Ambiguous changes stay out. Use at most two relevant verified excerpts. A repeated pattern needs two independent contributions. An explicit instruction applies immediately.

## Before saving or replacing

Keep the original post URL in `topic_source`, give its handle and status ID first in `why`, and list it first in `sources`. Include each direct reply, primary quote, study, official document, dataset and supporting post actually used. Use full public URLs with tracking and credentials removed. Preserve relevant links across redrafts. Source links are for the private card. The ordinary quote field and the public copy remain separate.

For every manual or imported v6 card, include `postlab_v6: true`, `postlab_published_at` from the original UTC receipt and the reviewed `postlab_intent` slug. Preserve rejected generated alternatives privately in `postlab_generated`. Set `postlab_history_complete` to true only after checking all variants. Recheck the exact copy, media, sources and metadata after changes. Keep private feedback and variant history out of public text and blind review.

When changing copy or hooks on the same saved draft, retain the earlier variants and confirm complete history in a separate update before review. **Requested post-idea batches and dashboard Redraft clicks (Ali, Dec 30, 2026 Damascus):** when Ali asks for post ideas, that request authorizes pushing each qualifying card straight to Post Ideas via `cosctl.py push <ID> --approved-by-ali` immediately as soon as it passes `plv6.founder_brief`, live Gates A, B, and C, and the 24-hour freshness check, without waiting for the rest of the batch or a second `/push` ask (unless Ali asks to hold or keep them local). Dashboard Redraft clicks on Post Ideas cards also authorize auto-pushing the gated replacement directly onto that card while keeping the dashboard running indicator active until the replacement lands (matching cold-reply redrafts). Unrequested/scheduled runs and single ad-hoc drafts keep revision-specific approval. Confirm imports before reporting success. If a link write needs repair, use `python3 ~/cos-agent/cosctl.py v6-links` without submitting a duplicate. Never publish or schedule on X.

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
