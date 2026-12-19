# Post router v3

Start here for ideas, writing briefs and revisions. This replaces older post checklists, numeric scores and mirrored prompts. X stays read only. Never publish or schedule.

## Choose a point

For discovery use [the ideation playbook](ideation-playbook.md). Choose the purpose before the format. Reach new builders through a problem they recognize, or earn trust by showing work they can check. Give the reader an answer worth passing on. An unfinished attempt can teach something real. Never invent a result to complete a story.

Compare different answers before comparing openings. Keep genuine alternatives in angles_tested. Several phrasings or steps in one procedure count as one angle. Hold ideas that have no evidence or add nothing. Honor one-at-a-time review.

## Write the answer

Use only this router, VOICE-AND-COPY.md, voice-examples.md, the Active Rules in corrections.md and one format. Pass the selected evidence as data. Leave archives, evals, learned logs, swipe files and competitor prose outside the writing context.

Choose once in order and lock format and archetype through revisions.

1. Quoting another post uses formats/quote-post.md.
2. Multiple posts use formats/thread.md.
3. Sheets, visual proof and Grok Bot use formats/graphic-sheet.md.
4. Otherwise use formats/original-text.md.

Every Grok Bot post requires an image, including quotes and threads. Hold missing assets.
On a blank redraft change the central thought. Preserve facts and format.

## Choose the opening last

Unless the quote itself frames the opening, take the answer into a fresh context. Include a plain line from the answer among the openings. Try different reasons to read. Judge each with the next sentence. Keep the strongest honest pair. Show proof early.

For a specific observation, decision or question with a real stake, set `hook: "direct"`. For numbered options consult rules/hooks/ryan-50-hooks.md, declare the actual Ryan number and match its mechanic. Skip 4, 31, how cooked and bare stat teasers.

## Save and review

Use `idea_version: 2`. Record point, audience, forward_test, 3 to 5 distinct angles_tested and 5 to 10 hooks_tested including line one verbatim. Articles and pillar archetype 10 require 10 openings. Only a source-framed quote may omit both hook fields.

Use a valid source prefix in why. Keep Ali's actual question when supplied. State what the reader learns. Record topic_source, sources, facts, source_excerpt and cta (none when absent). Include numerical units, e.g. `num:2x speed|https://source.example/path`.

Save via `cosctl.py add-draft`. Run `python3 cosctl.py gate D1` with the actual ID. A checks mechanics, B checks evidence and added value, C reads cold. Never supply a verdict. Reconsider the weakest line even on PASS. Fix failures at their source. Gate every change again.

Show one passing draft in chat with ID, media and Damascus window. Hold morning runs too. Option B stays paused. Only after Ali's explicit `/push D1` for that revision run `python3 cosctl.py push D1 --approved-by-ali`. Reconcile pending delivery before retrying.

## Operations

Inspect staged changes for sensitive material. Commit rule and code changes clearly and push to origin main.
Keep keys private outside Git. Use disposable test keys. HMAC protects covered fields against parties without the key. Processes under the same VPS account can read the key or change the runner. A signature alone cannot establish that a model ran. Independent verification needs an isolated signer and protected verifier.
