---
name: x-article-writer
description: "Write, rewrite, illustrate, format, and caption high-performing X Articles for Ali Homsi (@Ali_Homsi). Use when asked to write an X article, turn courses or research into a long-form X guide, rewrite an article chunk by chunk, generate cover art or level diagrams for an X article, format markdown for the X Articles editor, or draft a <=256-char launch caption for a finished X article."
---

# X Article Writer

End-to-end workflow for planning, drafting, illustrating, formatting, and captioning X Articles. Built directly from the full *Grokbotmaxxing* production session (Dec 13 to 14, 2026) and Ali's standing editorial corrections.

Every rule below exists because an earlier draft got it wrong.

---

## 0. Mandatory Pre-Flight (Before Writing a Single Sentence)

1. **Read both full anchor texts in full for this pass** (never rely on summaries, checklists, memory, or links):
   - **Ryan (`@ryangrowthh`), *𝕏 Copywriting Masterclass (Dense Guide)*** (`https://x.com/ryangrowthh/status/2118723940638138486`, full reading copy: `https://xitter.gq/ryangrowthh/article/2118723940638138486`) -> check hook tension, scannability, rhythm, word choice, active voice, and zero warm-up.
   - **Greg Isenberg (`@gregisenberg`), *How to get dangerously good with AI agents*** (`https://x.com/gregisenberg/status/2128546860163879229`, local full text: `~/grokbot-mirror/x-growth/research/viral-article-raw/x-articles/gregisenberg_2128546860163879229.txt`) -> check tone, technical depth, progressive skill ramp, copy-paste artifacts, diagram usefulness, and setup prompt structure.
2. **Load local standing rules** (inside `~/cos-agent/rules/`):
   - `rules/writer/ryan-greg-context.md`
   - `rules/writer/stanley-copywriting-bible.md`
   - `rules/writer/voice-doc.md`
   - `rules/writer/story-bible.md`
   - `rules/hooks/ryan-50-hooks.md`
   - `rules/research/viral-article-best-practices-2026-12-06.md`
3. **Never ask Ali to paste or upload a public X link.** Exhaust every authorized fetch route first (`cosctl.py x ...` Monid -> burners, `last30days`, `twscrape`, public mirrors such as `xitter.gq`, and local mirror archives in `~/grokbot-mirror/`). Only report a gap if every available route fails.
4. **Respect model constraints.** If Ali asks to keep weaker/cheaper models out of a writing session or redoes a chunk because a weaker model wrote it, keep all drafting on the primary strong model.

---

## 1. Phase 1: Strategy, Angle & Outline (Grill-Me Mode First)

Never jump straight into drafting a full article before the angle and structure are locked.

1. **Use the interactive `ask_question` tool** for genuine editorial forks (one focused decision at a time, with a clear `(Recommended)` option). Do not dump walls of questions in prose.
2. **Surface contradictions between reference guides upfront** and let Ali pick which rule governs (for example: personal dated timeline vs practical worked-example playbook; recap-plus-question ending vs returning to the opening concrete test).
3. **Never force personal-results framing** when Ali says his own X numbers are not shareworthy yet. Pivot cleanly to a practical playbook, skill ladder, or worked-example guide backed by verifiable sources.
4. **Show brief concrete examples of each direction** whenever Ali asks to choose between structural approaches.
5. **Lock the outline BEFORE writing the opener.** Propose 3 distinct outlines (with a clear recommendation) and lock the structure first. Never ask Ali to approve an opening paragraph before the article's overall content strategy is agreed.

---

## 2. Phase 2: Opener & Roadmap Architecture

1. **The opener must earn the title immediately.** Open on a concrete "that's me" recognition test or friction point that pulls the reader straight into the promise. Compare the opener's punch directly against Greg Isenberg's opener before showing it.
2. **Explain every scale before citing its numbers.** Never drop `Level 0` or `Level 6` into the opening paragraphs without first defining what the ladder measures.
3. **Make the upfront diagnostic act as a 1-to-1 roadmap.** Each item in the opening self-assessment (e.g., *How good are you at X?*) must map cleanly to a section below, and every section's question must genuinely match its role title (for example, `Level 1 · Personal assistant` must ask a personal-assistant question, not an unrelated doc-lookup question).

---

## 3. Phase 3: Draft Chunk by Chunk

- **Never draft the whole article in one shot** (context drifts and mistakes compound).
- **Never draft paragraph by paragraph** (too slow).
- **Draft in logical chunks** (e.g., Opener + Roadmap + first 1 to 2 sections, then 2 to 3 sections per chunk).
- **Treat Ali's edited chunks as ground truth.** When he pastes back his edited chunk, lock every wording and structural choice he made, never revert his edits, and match his updated terminology in all subsequent chunks (for example, if he renames a bonus level to `Level 7 · Master of Puppets`, propagate that exact name everywhere).

---

## 4. Phase 4: Consistent Section Anatomy & Reusable Prompts Rule

Keep **one consistent skeleton** across every instructional section:

1. **Teach the general skill first.** Explain the decision or step being handed off, what goes wrong without it, and how the reader provides their own material.
2. **Give ONE general, paste-unchanged prompt.**
   - Two readers in completely different jobs must be able to paste the exact same prompt without editing a single word.
   - Specify: how to decide, what evidence to check, what to return, and what to do when information is missing or a source breaks.
   - Have the bot ask for missing context or work from the reader's existing chat/files.
   - **HARD BAN inside prompts:** Zero fictional character names (e.g., `"Nadia"`), zero example-specific tools (Slack, Linear, podcast timestamps), zero fictional roles, data, or assumptions.
3. **Show ONE specialized sample output.**
   - Use a short 1-line lead-in naming who the example is for (vary roles across sections: podcast producer, PM, founder, etc.).
   - Every single line of the sample output must trace directly back to an instruction in the general prompt above.
   - Never add a second case-specific prompt or integration walkthrough for the fictional example.
4. **End the section with a real check + pass condition.**
   - Give a concrete check readers can run on their own work.
   - State one crisp pass line (`You pass Level N when ...`) plus a clean 1 to 2 line bridge into the next section.
5. **Explain non-obvious product features inline.** Never name-drop a feature like **Teach a task** without a brief plain-English explanation of what it is and what it does.
6. **Close the playbook with a one-page setup prompt** that lets the reader's agent walk them through the entire ladder one step at a time on a recurring job of their choice, followed by a return to the opening test (and clean source attribution + one closing question).

---

## 5. Phase 5: Context, Continuity & Voice Check (Before Showing Any Chunk)

Run this sentence-by-sentence audit before delivering any draft or revision:

1. **Cold-reader context check:** Read up to each sentence as someone who never saw the planning chat. Can they tell who is acting, where the action happens, what every term refers to, and why this sentence follows the previous one?
2. **Zero vague instructions:** Cut or sharpen any line that makes a reader pause to decode. Example caught in session: *"Say why out loud."* (In the screen recording? To the LLM? In the chat?) Always specify the exact medium and actor.
3. **Prompt-to-prose linkage:** Check every prompt directly against the paragraph above it. If the prompt solves a different or shallower problem than the lead-in just described, rewrite it so the connection is unmistakable.
4. **Purge rejected premises everywhere:** If an example, framing, or workflow was rejected, remove it from body prose, prompts, diagrams, and the ending. Never let a rejected premise creep back in.
5. **Ali's standing voice & banlist rules:**
   - Plain spoken English, short scannable paragraphs, active voice.
   - **Zero em dashes (U+2014), en dashes (U+2013), or spaced double hyphens** (use commas, periods, colons, `·`, or `..` where casual).
   - **Zero `"I'd <verb>"`, `"i would"`, `"I wouldn't"`, `"if I were you"`.**
   - **Zero AI tells (Stanley T01 to T12):** no `"not X, it's Y"`, no adjective triads, no stock openers (`"Here's the thing"`, `"Most people..."`), no summary closers (`"That's the game"`), no favorite AI words (`delve`, `leverage`, `unlock`, `elevate`, `game-changer`, `seamless`), no filler words (`just`, `really`, `actually`, `basically`, `literally`), no choppy fragment stacks, no runs of 3+ questions, no tacked-on moral/lesson.
   - **Zero vague benefit claims** without a sourced number (no `"saves hours"`, `"10x"`, `"in minutes"`, `"way faster"`).
   - **Zero invented stats, quotes, or private goals.**

---

## 6. Phase 6: Cover Art & Body Visuals

### Cover art
- Model simplicity and visual punch on proven minimalist winners (clean focal illustration, no cluttered text wall).
- **Never put the full title or extra text overlays on the cover** unless Ali explicitly asks.
- When Ali gives composition edits (e.g., center the eyes, make objects spiral instead of moving straight, keep the void perfectly round), apply only those exact adjustments without mutating the rest of the artwork.

### Body visuals (diagrams)
- **Placement & usefulness:** Follow Greg Isenberg's standard: one genuinely useful workflow/decision diagram per key level or concept, placed right where it clarifies the step, with ~5 nodes or fewer and a takeaway title.
- **Visual style:** Match the article's **cover theme** (not Greg's literal aesthetic).
- **CRITICAL RULE (General default case, NEVER the fictional example):** Every diagram must show the reusable rule or decision flow that applies to any reader (e.g., *One-time detail -> leave in chat; Reusable rule -> save and test*), NOT the podcast or Slack example. Inspect every diagram after generation and regenerate any that depict a specific example.

---

## 7. Phase 7: X Articles Editor Formatting & Deliverables

1. **Always deliver clean Markdown (`.md`)** ready to copy-paste straight into X's Articles drafter. Never switch to a clickable HTML file when Ali needs copyable article text.
2. **Preserve existing formatting during revisions.** Never strip bold labels, headings, or clean block structure when editing a chunk.
3. **X Articles editor blockquote quirk:** Blank lines inside Markdown blockquotes split into separate quote bars when pasted into X's editor. Keep multi-line quote blocks separated by single line breaks (no blank lines inside a quote), and note **Shift + Enter** inside the X editor when editing manually.
4. **Provide clean verified source links at handoff** (e.g., exact course URLs) so Ali can hyperlink them directly inside the X editor.

---

## 8. Phase 8: Launch Caption (Share Post Above the X Article Card)

1. **Re-read the final edited article first** (e.g., `review.json` or the final `.md` file) so every level name, count, and promise matches Ali's final edits verbatim (never rely on an older draft version).
2. **Enforce `<= 256` characters by default** for X Article share captions unless Ali asks for a long-form thread or breakdown. Verify exact character length programmatically.
3. **Follow Stanley's 5-version rule (`stanley-copywriting-bible.md`):**
   - Write **5 genuinely distinct caption angles** (at least 2 unusual; never 3+ opening with the same 3 words).
   - Tag hooks from `rules/hooks/ryan-50-hooks.md` (skip #31 and any `"I'd"` variant).
   - Check ALL 5 versions for the 12 AI tells, zero em/en dashes, zero `"I'd"`, zero vague claims, zero `http(s)` links, and zero hashtags in the post body.
   - End on a plain fact (no summary closer, no tacked-on lesson, no generic engagement question).
   - Recommend **1 pick + why**, show **all 5 versions** with exact character counts, and state what is left for Ali's last 10% (plus remind him source links go in a self-reply if desired).
4. **Run offline lint gates** (`rules/writer/copybible.py`, `rules/reply-bot/lint-drafts.py`, `rules/writer/vague-claims.py`, and `rules/writer/lint-posts.py` / `lint-ideas.py` / `lint-images.py` when saving full draft JSONs in `~/cos-agent/notes/`).

---

## 9. Pre-Handoff Verification Checklist

Before sending any chunk, diagram set, or launch caption to Ali:

- [ ] Read both full anchor texts (Ryan + Greg) for this pass?
- [ ] Every section follows the exact same skeleton (general skill -> general prompt -> specialized sample output -> check & pass condition)?
- [ ] **Hide-the-example test:** If you hide every example, can two readers in different jobs paste every prompt unchanged?
- [ ] **Traceability test:** Does every line in every sample output trace back to the general prompt right above it?
- [ ] **Cold-reader test:** Zero undefined terms/scales, zero ambiguous pronouns/actions, zero unexplained product feature names?
- [ ] **Visuals test:** Does every body diagram depict the general default workflow (zero example-specific diagrams)?
- [ ] **X editor test:** Delivered in clean `.md`, bolding preserved, no blank lines splitting Markdown blockquotes?
- [ ] **Voice & lint test:** Zero em/en dashes, zero `"I'd"`, zero AI tells (T01 to T12), zero vague claims, zero body URLs/hashtags, and launch captions `<= 256` chars?

---

## 10. Mistakes to Avoid (Learned From This Session, Dec 13 to 14, 2026)

- **Dec 13:** Asked Ali to upload/paste a public X article when one scraper timed out -> **Fix:** Exhaust `last30days`, `twscrape`, Monid, burners, public mirrors (`xitter.gq`), and local archives before ever reporting a gap. Never ask Ali to paste a public X link.
- **Dec 13:** Wrote a full draft from a personal-results angle when Ali felt his X numbers were not shareworthy yet -> **Fix:** Grill-me the angle and lock the outline first; use worked examples or a skill ladder when personal stats aren't the hook.
- **Dec 13:** Put a fictional character (`"Nadia"`) and case-specific tools (Slack/Linear) inside a copy-paste prompt -> **Fix:** Keep every prompt 100% general and paste-unchanged; keep names, tools, and specifics strictly inside the sample output.
- **Dec 13:** Wrote vague instructions (*"Say why out loud."*) and dropped undefined labels (`Level 0`, `Level 6`) in the opener -> **Fix:** Run the cold-reader context check on every sentence; define every scale before referencing its numbers.
- **Dec 13:** Delivered a clickable HTML preview and stripped bold formatting during a rewrite -> **Fix:** Always deliver clean copyable `.md` for X's Articles drafter and preserve bold formatting across edits.
- **Dec 13:** Blank lines inside Markdown blockquotes broke into separate quote bars in X's editor -> **Fix:** Use single line breaks inside quote blocks (or Shift + Enter in X's editor).
- **Dec 13:** Generated body diagrams illustrating the specific podcast/Slack example instead of the general workflow -> **Fix:** Every body diagram must represent the default reusable decision/workflow; regenerate any diagram tied to a single example.
- **Dec 13:** Drafted a chunk with a weaker model (Astra) and lost tone/depth -> **Fix:** Keep article drafting on the primary strong model and respect explicit model boundaries.
- **Dec 14:** Drafted a long 1,194-char launch caption when Ali wanted a tight share caption above the X Article card -> **Fix:** Default X Article launch captions to `<= 256` characters (5 distinct angles, verified character counts).
