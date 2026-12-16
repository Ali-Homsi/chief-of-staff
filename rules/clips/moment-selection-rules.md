# Clip Moment Selection Rules (Adapted from Clip Bot Preset)

Source template: Clip Bot (`grokbot://app/v1/bot-template?id=-L1yFJ5mtwPgn3O_iYUo_`), adapted Nov 26, 2026 for Ali's `x-creation` clips workflow.

## Scope Boundary
- **Transcript-only selection:** Only select moments from episodes that are already approved and locally transcribed in `x-creation`.
- **No video editing:** Never download, cut, trim, burn captions into, or render any source video.
- **Workflow unchanged:** Keep the `transcript_ready` webhook trigger, `grok.clips.v1` drop + importer, `clips_what_works` guidance, `voice-doc.md` takes (`take_a` / `take_b`, no em dashes, no AI slop, no private goals, every take includes a specific answerable engagement question tied to the clip idea, never generic "thoughts?" / "agree?" / "what do you think?"), and never post to X.

## Adapted Clip Bot Selection Rules
1. **Length and focus (hard 60s cap):** Each moment runs **20 to 60 seconds** (`end_s - start_s` between `20` and `60`, enforced strictly before submission so every moment fits native X clipping's 1-minute cap) and holds **one standalone idea**.
2. **Clean boundaries:** Start and end on **whole sentence boundaries** with a **brief beat of air at both ends** (never cut mid-sentence or mid-thought) while still staying at or under **60 seconds**.
3. **Strict transcript fidelity:** **Never invent a quote, speaker, or timestamp**; every excerpt and `start_s`/`end_s` must trace directly to the stored transcript segments.
4. **Tiered scoring (`strong` / `maybe` / `skip`):** Score candidates internally as `strong`, `maybe`, or `skip` (combining Clip Bot's standalone-idea check with `clips_what_works`: concrete numbers, dated forecasts, contrarian mechanisms, sharp standalone claims; skip generic advice, filler, and context-dependent jokes). Submit only the top **5 to 8 `strong` moments** per episode.
5. **Engagement on every take:** Every `take_a` and `take_b` must include a way for people to engage. Usually that's a related question viewers can actually answer from their own experience, tied to the clip's idea. Never generic prompts like "thoughts?", "agree?", or "what do you think?".

## Takes
- Write `take_a` and `take_b` as distinct angles on the same moment, in Ali's voice (`voice-doc.md`), 1 to 560 characters, with no em dashes or en dashes and no "I'd / I would / if I were you" framing.
- Each take must include a specific, answerable engagement question tied to that clip's idea, not a generic closer.
- Do not invent facts, numbers, or speakers; stay inside the moment's quote and timestamps.
- Never mention private goals (monetization targets, follower goals, and the like).
