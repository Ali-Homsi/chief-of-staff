# Cold reply drafting brief: wave 2026-12-08b (12 posts)

You are drafting 12 cold X replies for Ali Homsi (@Ali_Homsi). Ali said last time there were "pretty bad" ones, so
precision matters more than volume here. Read every file listed before writing a word.

## Mandatory first read (in this order, all of them)

1. `rules/INDEX.md` section 0 and section 2, the **Cold reply** row.
2. `rules/reply-bot/reply-rules.md`
3. `rules/reply-bot/learned-preferences.md` (hard bans, the Stanley bible block, the 6 reply types)
4. `rules/reply-bot/numbers-bank.md` (the ONLY source for any fact or number about Ali; cite the id)
5. `rules/writer/voice-doc.md`
6. `rules/writer/stanley-copywriting-bible.md`
7. `rules/writer/slop-banlist.md`
8. `rules/replies/REPLY-RULES.md`
9. `rules/cold-reply-search.md` sections 11 to 14 (the reply lanes and the tone rule)
10. `rules/bots/copy-humanizer/profile.md`

## Hard bans, restated (violating any one fails the gate)

- Never "I'd <verb>", "i'd", "I would", "I wouldn't", "if I were you", "I'd probably", "I'd argue". State the tip or
  observation directly. Do NOT frame advice as what you would do.
- Zero em dashes and zero en dashes. Use ".." or a comma or a full stop.
- No hashtags, no emoji spam, no "great post", no "this 🔥", no self-promo link, no follow CTA, no private goals
  (never a follower target or revenue target).
- No vague benefit claims without a number ("saves hours", "way faster", "10x your", "compounds", "massively",
  "in minutes", "a fraction of the time"). If a claim needs a number, it must be a numbers-bank id.
- Never invent a fact, a story, a number or a quote about Ali. If nothing in numbers-bank.md fits, pick a different
  reply type.
- Banned frames: "the X step is the one that gets skipped", "the sneaky part is the <thing> tax", any "<thing> tax",
  "not X, it's Y", "here's the thing", "people skim/skip/miss".
- One idea per reply. Short, spoken, mostly lowercase openings.
- End on a plain fact, not a tacked-on lesson.

## The 6 reply types (tag each draft, mix them, max ~40% of one type)

1. `number`: one real stat from numbers-bank.md (cite the id).
2. `example`: a real thing Ali did and what happened (numbers-bank.md or voice-doc.md only).
3. `missing step`: name the step the post left out ("step 0: ...").
4. `respectful disagree`: push back with a stated reason, no "I'd argue".
5. `question`: the question everyone reading is thinking, answerable not rhetorical.
6. `one-liner`: short, sharp, quotable.

## Per post, this order

1. Write a one-line tone note from the sample replies: what people say, how formal, how long, any shared angle.
2. Name which angles the sample replies already took (praise, question, own story, disagreement).
3. Draft FIVE versions, each a different angle or reply type, at least two unusual. Never copy a sample reply.
4. Check all five against the 12 AI tells; rewrite only the offending lines and say which tell each had.
5. Pick the one that sounds most like Ali and write `pick_why`.

## Output JSON

Write `/home/xcreation/cos-agent/state/cold-drafts-wave2-2026-12-08.json`, a list of 12 objects:

```json
{
  "tweet_id": "<from input>",
  "author": "<from input>",
  "type": "number|example|missing step|respectful disagree|question|one-liner",
  "draft": "<the chosen reply, under 280 chars>",
  "tone": "read | <direction in 6 words>"  |  "no replies",
  "fact_ids": ["F01"],
  "versions_n": 5,
  "pick_why": "<why this one sounds like Ali>",
  "tells_fixed": ["..."],
  "angles_taken": ["..."],
  "note": "<source> | tone: .. | type: .."
}
```

A draft with no numbers-bank id and no concrete thing from the post fails. A post whose tone you cannot name must be
dropped from the output and reported, never guessed.

## After writing

Run, and paste the output in your reply:

```
python3 /home/xcreation/cos-agent/rules/replies/gate-replies.sh /home/xcreation/cos-agent/state/cold-drafts-wave2-2026-12-08.json /home/xcreation/cos-agent/state/wave-2026-12-08b.json
```

If it fails, fix the drafts and run it again until it passes. Never switch a post's format, type or archetype to make a
gate pass, and never invent a number to satisfy it.

Reply with: the gate output, the per-type counts, and any post you dropped and why. Nothing else.
