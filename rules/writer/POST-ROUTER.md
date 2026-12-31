# Post router v3

V4 stays isolated. Never send it this stack. Every draft or revision requires an independent PASS. No scores, publishing or scheduling.

For Post Lab v6, start with [the v6 route](postlab-v6.md) before discovery, writing or loading personal examples. For a dashboard Redraft resolve the card with `python3 ~/cos-agent/cosctl.py v6-card <idea-id>` first. V6 uses the isolated refresh, a 24-hour limit on original X posts through submission and the graph guidance there. The shared idea history, voice examples and personalized corrections below apply only outside v6.

## Ryan's checklist

Discovery uses [ideation](ideation-playbook.md). Apply [Ryan's guide](https://x.com/ryangrowthh/status/2118723940638138486) here without loading it.

1. Picture one builder on X. What hurts, how familiar is it, what must they decide?
2. One point. Name the object and stakes. Trace input, action and result. Show how to find each requested metric and what result calls for what action. Explain findings and opinions.
3. Prove it early. Keep units, dates and limits. Never invent outcomes.
4. Speak plainly to one person. Use active verbs and words a 12-year-old follows. Vary sentence length, one thought per line, short phone blocks. Cut filler.
5. Pay off the opening. End with a useful conclusion, small next action or real question suited to trust. No engagement asks.

Compare real answers before openings. Count one procedure once. Hold recaps and unsupported ideas.

### Keep the original reason to care

For a sourced idea, follow the [source review](ideation-playbook.md#preserve-the-reason-people-cared) before choosing a supporting example. Capture the audience, stakes and likely reaction in your own words. Give the writer this short brief and verified evidence. Keep the original wording, distribution numbers and private speculation out of the writing prompt.

For a repurpose, put a neutral summary of the original appeal in `source_excerpt` separately from the facts supporting the new contribution. Keep that summary fixed across revisions unless the source was misunderstood. In `why` retain the reader's question or promise and identify what Ali adds. Check both against the original before saving, including imported candidates. Return a narrowed brief to research. Each angle must still deliver what the reader came for.

After the blind read, compare the reason C gives for reading on with the source brief. If the actual public payoff wandered, hold the card and replace the angle or the example. A previous pass on different instructions does not settle this question. Regate the revised card and apply the delivery rules below.

### Make it useful to a founder

For a sourced upgrade, apply the [founder decision check](ideation-playbook.md#choose-a-founder-decision) before writing. Look for an answer in the replies, check Ali's actual experience and research what would make the opposite answer better. Keep the question, both findings and their limits together. In `source_excerpt` separate the original interest from independent support and state what the comparison can settle. Keep private details and reach out of copy. An unresolved idea can wait while the next one proceeds.

For each researched idea compare [Ryan's openings](../hooks/ryan-founder-openings.md) with a plain line after the answer exists. Apply this to fresh editorial drafts, imported ideas and revisions. Recheck the winning first line and the payoff against the actual public text and image after every edit. A draft can pass the factual checks and still be wrong for this audience.

For Post Lab sourced work on the VPS, use the [private operator procedure](/home/xcreation/post-lab-v6/docs/breakouts.md#founder-review-for-sourced-ideas). Automatic candidates retain their direct openings. A numbered rewrite is a fresh manual candidate.

For a first-person workflow or recommendation, check [Ali’s current position](../ali-facts.md#current) before writing. Supply the verified roles and any relevant conflict to the writer and evidence editor. Check implied endorsements in the hook, body and graphic together. Keep the question from a source even when Ali’s answer uses different tools.

Use a dark background with readable text and links for private HTML post reviews. Keep the actual post images in their approved style.

## Write

For v6 follow [the v6 route](postlab-v6.md) and one format. For other routes load only this router, VOICE-AND-COPY.md, voice-examples.md, Active Rules in corrections.md and one format. Supply selected evidence and the short audience brief as data. Exclude archives, logs and competitor prose.

Lock the first matching format and archetype.

1. Quotes use formats/quote-post.md.
2. Multiple posts use formats/thread.md.
3. Visuals and Grok Bot use formats/graphic-sheet.md.
4. Otherwise use formats/original-text.md.

Require images on all Grok Bot posts, including quotes and threads. Blank redraft means new central thought, same facts and format.

## Write the opening last

Unless the quote frames it, compare five approaches in fresh context. Try claim, callout, puzzle, outcome, disagreement, story, count or proof. Include a plain line from the body. Move the strongest detail up. Read the pair aloud. Does line one earn line two through benefit, novelty, curiosity, emotion or identity? Can a short post stand alone?

For Post Lab v6 original posts (`postlab_v6: true` without `quote_url`), `hook: "direct"` is banned: every original v6 post MUST declare and match a real numbered Ryan hook (`1..50`, skipping 4 and 31) from `rules/hooks/ryan-50-hooks.md` or `rules/hooks/ryan-founder-openings.md`, with distinct hooks across a batch. Only source-framed Direct QTs may omit a numbered Ryan hook. Outside v6, `hook: "direct"` remains available for specific observations, decisions or questions with stakes. Skip 4, 31, how cooked and bare stat teasers.

## Review

Use `idea_version: 2`. Record point, audience, forward_test, 3 to 5 distinct angles_tested and 5 to 10 hooks_tested including line one verbatim. Articles and pillar archetype 10 require 10 openings. Only a source-framed quote may omit both hook fields.

Use a valid source prefix in why. Keep Ali's actual question. State what readers learn. Record topic_source, sources, facts, source_excerpt and cta (none if absent). Include units, e.g. `num:2x speed|https://source.example/path`.

Save via `cosctl.py add-draft`. Run `python3 cosctl.py gate D1` for the actual ID. A checks mechanics, B evidence and value, C is a fresh agent reading public words only. Never self-approve. Reconsider the weakest line even on PASS. Return each failed line, reason and fix to the original drafter. Regate every edit. Hold on missing review or two failed repairs.

**Requested post-idea batches and dashboard Redraft clicks (Ali, Dec 30, 2026 Damascus):** when Ali asks for post ideas, push each qualifying card straight to Post Ideas via `python3 cosctl.py push D1 --approved-by-ali` immediately as soon as it passes all gates (A, B, and C, plus 24-hour freshness, strict outlier bar, viral-analyst breakdown, and numbered Ryan hook for v6), without waiting for the rest of the batch or a second `/push` confirmation (respect any explicit hold/local-only request), then show the pushed cards and IDs in chat inside copy-ready fenced `text` blocks (never `>` blockquotes). Dashboard Redraft clicks also authorize auto-pushing the gated replacement directly onto that card and recording `cosctl.py redraft-result <tag> replaced "<one line>"`. For single ad-hoc drafts, articles, or unrequested/scheduled runs, show one passing draft in chat with ID, media and Damascus window and push only after Ali's explicit `/push D1` for that revision. Option B stays paused. Reconcile pending delivery before retry.

## Operations

Check for secrets. Commit and push scoped work to origin main. Keep keys private. Use disposable test keys. HMAC cannot prove model execution to the same account. That needs an isolated signer and protected verifier.
