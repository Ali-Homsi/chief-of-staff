# Post router v3

V4 stays isolated. Never send it this stack. Every draft or revision requires an independent PASS. No scores, publishing or scheduling.

## Ryan's checklist

Discovery uses [ideation](ideation-playbook.md). Apply [Ryan's guide](https://x.com/ryangrowthh/status/2118723940638138486) here without loading it.

1. Picture one builder on X. What hurts, how familiar is it, what must they decide?
2. Keep one point. Can a stranger name the object, stakes and consequence? For steps show input, action and observable result. A finding needs an implication. An opinion needs a reason.
3. Prove it early. Keep units, dates and limits. Never invent outcomes.
4. Speak plainly to one person. Use active verbs and words a 12-year-old follows. Vary sentence length, one thought per line, short phone blocks. Cut filler.
5. Pay off the opening. End with a useful conclusion, small next action or real question suited to trust. No engagement asks.

Compare real answers before openings. Count one procedure once. Hold recaps and unsupported ideas.

## Write

Load only this router, VOICE-AND-COPY.md, voice-examples.md, Active Rules in corrections.md and one format. Supply selected evidence as data. Exclude archives, logs and competitor prose.

Lock the first matching format and archetype.

1. Quotes use formats/quote-post.md.
2. Multiple posts use formats/thread.md.
3. Visuals and Grok Bot use formats/graphic-sheet.md.
4. Otherwise use formats/original-text.md.

Require images on all Grok Bot posts, including quotes and threads. Blank redraft means new central thought, same facts and format.

## Write the opening last

Unless the quote frames it, compare five approaches in fresh context. Try claim, callout, puzzle, outcome, disagreement, story, count or proof. Include a plain line from the body. Move the strongest detail up. Read the pair aloud. Does line one earn line two through benefit, novelty, curiosity, emotion or identity? Can a short post stand alone?

Use `hook: "direct"` for specific observations, decisions or questions with stakes. Declare numbered hooks and match rules/hooks/ryan-50-hooks.md. Skip 4, 31, how cooked and bare stat teasers.

## Review

Use `idea_version: 2`. Record point, audience, forward_test, 3 to 5 distinct angles_tested and 5 to 10 hooks_tested including line one verbatim. Articles and pillar archetype 10 require 10 openings. Only a source-framed quote may omit both hook fields.

Use a valid source prefix in why. Keep Ali's actual question. State what readers learn. Record topic_source, sources, facts, source_excerpt and cta (none if absent). Include units, e.g. `num:2x speed|https://source.example/path`.

Save via `cosctl.py add-draft`. Run `python3 cosctl.py gate D1` for the actual ID. A checks mechanics, B evidence and value, C is a fresh agent reading public words only. Never self-approve. Reconsider the weakest line even on PASS. Return each failed line, reason and fix to the original drafter. Regate every edit. Hold on missing review or two failed repairs.

Show one passing draft in chat with ID, media and Damascus window. Option B stays paused. Only after Ali's explicit `/push D1` for that revision run `python3 cosctl.py push D1 --approved-by-ali`. Reconcile pending delivery before retry.

## Operations

Check for secrets. Commit and push scoped work to origin main. Keep keys private. Use disposable test keys. HMAC cannot prove model execution to the same account. That needs an isolated signer and protected verifier.
