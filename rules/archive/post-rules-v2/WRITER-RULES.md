# Post writer rules (every post, thread, article, quote-post and image text)

Added Dec 7, 2026 (COS-83) after card #11 ("copy link 20x. like 0.7x...") reached the dashboard without the writer and hook rules. This is the single checklist every drafter (VPS Chief of Staff, its DeepSeek sub-agents, X Writer, X Hook Lab, Copy Humanizer) follows. It sits next to `../RULES.md` and does not replace it. Where two rules disagree, the stricter one wins.

## 0. Stanley copywriting bible wins (Ali, Dec 8, 2026)

**Treat `stanley-copywriting-bible.md` as the bible.** Every copywriting job (posts, quote-posts, ideas, threads, Articles, hooks and titles, cold and own replies, clip takes, emails) follows its numbered hard rules word for word. **On any copywriting conflict, the bible wins over everything below.** Exceptions, because Ali's standing bans are stricter: zero em/en dashes (Stanley allows one), no "I'd <verb>", no vague benefit claims without a sourced number, no invented numbers (every number needs `facts`), no http(s) in a public post body, no private goals. Real conflicts and how they were resolved: `../../from-x/stanley-copywriting-bible/GAP-AUDIT.md` (copy: `from-x/stanley-copywriting-bible/GAP-AUDIT.md` under `/workspace/x-growth/`). Gate: `copybible.py` via `lint-posts.py`.

**Stanley copywriting bible musts (verbatim summary, paste into every drafting brief):** (1) never write from a topic alone: the brief carries the one `point`, the `audience`, the story bible (`writer/story-bible.md`) and Ali's style profile (`writer/voice-doc.md`) plus up to two verified self-written examples or original contributions under RULES.md section 5, excluding unchanged approvals, generated redrafts, cosmetic edits and uncertain authorship; (2) only use details Ali gave: never invent a story, number or quote, if you need one, ask him (one question at a time); (3) if you can't back a point with an example, cut it; (4) write 5 versions in one go, each built on a different story or angle, at least 2 unusual, one story per post; (5) pick the version that sounds most like Ali and say why, show Ali all 5; (6) check each version for the 12 AI tells ("not X, it's Y", groups of three, same-length sentences, stock openers, summary closers, favorite AI words, filler words, choppy fragments, runs of questions, too many em dashes, a lesson tacked on the end, big claims nobody can check), rewrite only the lines that have one and say which tell each line had; (7) end on a plain fact instead of a lesson; (8) Ali does the last 10% (cut fluff, polish rhythm); (9) a repeated fix enters the profile only after two independent qualifying contributions. Ali's stricter bans still win: zero em dashes, no "I'd <verb>", no vague benefit claims without a sourced number, no invented numbers, no http(s) in a post body.

## A. Load before every draft (paste the paths into every delegated drafting brief)

**First, read [Ryan, Greg and complete context](ryan-greg-context.md) and both full sources it identifies.** Apply the sentence check before writing each line, including revisions. Include the sources, the current decisions and the check in every writing brief.

**Reusable prompts, Ali, Dec 13, 2026.** Follow [Reusable prompts and sample outputs](ryan-greg-context.md#reusable-prompts-and-sample-outputs). Teach the general skill and give a prompt readers can paste unchanged. Specialize only the example output. Include this requirement in every writing brief.

1. `../RULES.md` and `../ali-facts.md`
2. `WRITER-RULES.md` (this file)
3. `voice-doc.md` (Ali's voice, Rules for drafts, Learned from edits, AI Slop Banlist, Ryan hooks rule)
4. `slop-banlist.md` and `../reply-bot/learned-preferences.md`
5. `../hooks/HOOK-RULES.md`, `../hooks/ryan-50-hooks.md`, `../hooks/hook-bank.md`
6. `ideation-playbook.md` (six first principles) and `content-pillars.md` (check 4, "too close to a copy")
7. **MANDATORY:** `../research/x-growth-playbook-2026-12-06.md` sections 3 (10 archetypes + anti-repetition), 4.4 (text-to-image pairing, never duplicate post and image) and 5.3 (7-check pre-flight), plus `../research/ryan-denche-voice-patterns-2026-12-06.md`. Paste sections 3 anatomy of the chosen archetype, 4.4 and 5.3 verbatim into every helper brief.
8. `../reply-bot/numbers-bank.md` and `x-algo-weights-verified.md` (the only number sources)
9. X Writer and X Hook Lab role notes: `x-writer-setup.md`, `../hooks/x-hook-lab-setup.md`
10. **`../strategy/stanley-reach-hard-rules.md` (Ali, Dec 8, 2026)**  -  Forward Test, YouTube packaging, cover rules, no body links, ≤6/day queue note, first-line promise, first-hour ops pointer

11. **`stanley-copywriting-bible.md` (THE copywriting bible, Ali Dec 8, 2026) and `story-bible.md`**: paste the bible's mega prompt, the 12 tells and the musts above into the brief. The brief must state `point` and `audience`; a topic alone is invalid.

A brief that only says "follow the rules" without these paths is not a valid brief.

## A2. Kill check before drafting (Ali, Dec 7, after D10-redraft)

Before a single word is drafted, decide whether the idea lives. Kill it (do not redraft it) when it is too close to a copy (content-pillars check 4), a roundup, or a recap of a topic that already has a pile of copies (algorithm-weights recaps are killed unless Ali overrides). Never publish our own internal rules or checklists (pre-flight, gates, lint) as content. Record the decision in `kill_check` with a reason.


## A3. Anti-gaming (Ali, Dec 7)

A draft's format and archetype are locked from the idea or source (the repurpose rule keeps format, hook frame and structure). When a gate fails, fix the content. Never switch format or archetype, and never drop the image requirement, just to pass the gate. An image-needed card waits for its image (held, not pushed). A text-format list or swipe-file title must deliver the promised items in the body (e.g. "25 prompts" must include the 25 prompts). Enforced by `writer/anti-gaming.py`.

## B. What a post must be

1. **Value-first long form.** Dense, tactical teaching the reader can use today, in the tone of @ryangrowthh and @Denche2005. Default 400 to 1,200 characters of post text. A 60 to 150 character pointer post is allowed only when the image carries a 250+ word payload that teaches (Apple Notes, swipe file, XML prompt card, roadmap) and the text still has a hook plus one concrete takeaway line. A list of numbers with a colon is not a pointer post, it is a teaser.
2. **One working setup on one topic.** Never a roundup, a cheat sheet of facts, or a recap. The reader must end with a setup they can copy (steps, prompt, config, schedule).
3. **Synthesis.** 3 to 5 distinct pieces of advice from high-performing posts by at least 3 different creators on that same topic, woven into one setup in Ali's framing, unattributed in the text. Keep a private source map (direct `https://x.com/...` links plus metrics read) in the draft record, never in the post.
4. **Too-close-to-a-copy check** (`content-pillars.md` section 4). Drop any draft that is a recap of a viral algorithm post that already has a pile of copies, reuses a source's first line or list order, or claims a result Ali has not earned.
5. **Single niche:** X growth + Grok Bot / AI agent setups (RULES.md 12). External proof engines (RULES.md 13).

## C. Hook (see `../hooks/HOOK-RULES.md`)

The first line is a hook from Ryan's 50 (`ryan-50-hooks.md`), tagged with its number (`hook: #12`), priority curiosity gap 17-24, side-picking 7-16, numbers as proof 25-32, save-worthy 33-43. Write 10 variations, keep the strongest. Never a bare stat list. Vary hook numbers across a batch.

**Stanley packaging (HARD):** For pillar / packaged pieces, write **10** title/hook versions and cut any that make a reader stop to work out what you mean. Borrow structure from the 10 biggest YouTube titles on the topic (last year, sorted by views). Spend as much time on title, cover, and first line as on the piece.

## D. Voice (voice-doc.md)

Mostly lowercase, spoken, short lines, ".." for pauses, plain words. No em or en dashes. No hashtags, no emoji walls, no all-caps emphasis. Hard ban: "I'd <verb>", "i would", "I wouldn't", "if I were you". Every banlist frame in `slop-banlist.md`. No bolted-on CTA ("thoughts?", "bookmark this", follow asks). No private goals.

## D2. Plain spoken English (Ali, Dec 7)

A non-technical follower must understand line 1 and every line. No code filenames (param.rs), code identifiers, internal metric names (dwell, not dwelled, click-then-dwell, vqv), raw weight numbers or numbers in parentheses without a human explanation. Line 1 states a concrete payoff or proof (real number, named tool, @handle) in at most about 22 words; a counted "5-check" alone is not proof.

## D3. Archetype (playbook section 3)

Every post declares one of the 10 archetypes, differs from the previous 2 drafts, and matches its anatomy: #1 pointer 60-150 chars with a 250-600 word image payload; #2 short headline plus chart; #3 hook plus 5-8 bare imperative lines, no sub-headers; #4 10-28 one-line rules; #6 real number in line 1; #7 quote-post with quote_url; #9 45-190 chars. Numbered sub-headers only in #5 or #10. Post text and image never repeat each other (4.4).

## E. Numbers (real-numbers rule)

Every number in the post text and in the image text needs a source in the draft's `facts` field: a `numbers-bank.md` id (F01+), an `x-algo-weights.json` key, or a URL read this turn with the date. Worded no stronger than the source. Never round in the stronger direction, never "x" a weight into a multiplier, never derive a conversion ("one mute erases 83 likes") the source does not state. Unverified numbers are cut.


## E2. Vague benefit claims (Ali, Dec 7)

Hard ban: never write a time, effort or growth benefit unless the same sentence has a real number backed by `numbers-bank.md`, an `x-algo-weights` key, or a URL cited this turn. Banned examples: "saves hours", "save hours", "half the morning", "way faster", "compounds way faster", "in minutes", "10x your", "doubles", "massively", "tons of", "a fraction of the time". "saves 2 hours a week" is allowed only when "2" is in `facts`. A claim with no number always fails. Enforced by `writer/vague-claims.py` inside `lint-posts.py`, `ideas/lint-ideas.py` and `replies/lint-replies.py`.

## F. Image rule

Follow `../images/IMAGE-RULES.md`. **Who makes the file (do not flip):** on the Grok Bot side, X Visual Studio still makes images; on the VPS, the Chief of Staff makes post-idea images itself on the server, following those same craft rules (RULES.md 9). An image-format draft is never pushed before its image file exists and `../images/lint-images.py` passes: every digit on the image passes rule E, the source footer names file and commit or URL, the image never repeats the post text, and text and image are pushed together.

## G. Gate before any card exists

Run `python3 ~/cos-agent/rules/writer/lint-posts.py <draft.json>` (box: `/workspace/x-growth/rules/writer/lint-posts.py`) plus `../reply-bot/lint-drafts.py`. Exit 0 is required before `cosctl.py draft` saves it as ready and before any push. `cosctl.py push` refuses a draft without a matching gate pass (`state/gate/<id>.ok`). Never push by calling `grok_drop.py` or `grok_import.py` directly.

Draft JSON shape for the gate:
```json
{"items": [{"id": "D15", "format": "post+image", "hook": 21, "text": "...", "image_text": "every word and digit on the image", "image_path": "/home/xcreation/cos-agent/notes/...png", "facts": ["F06", "algo:share_via_copy_link", "https://x.com/... read 2026-12-07"], "sources": ["https://x.com/a/status/1", "https://x.com/b/status/2", "https://x.com/c/status/3"], "pointer": false, "archetype": 3, "previous_archetypes": [1, 6], "kill_check": {"too_close_to_copy": false, "roundup": false, "recap": false, "reason": "..."}, "preflight": {"archetype": "...", "anti_template": "...", "forward_test": "a friend who ...", "dwell": "...", "packaging": "...", "negative_signal": "...", "voice": "..."}, "hooks_tested": ["...5 to 10..."], "source_map": "...", "copy_bible": {"point": "...", "audience": "...", "story_bible": ["S3", "T1"], "style_profile": "rules/writer/voice-doc.md (date)", "examples": ["F01"], "stories_used": ["T1"], "versions": [{"angle": "...", "text": "..."}], "unusual": [2, 4], "pick": {"index": 3, "why": "..."}, "tells_check": {"checked_versions": 5, "lines": [{"line": "...", "tell": "T08", "fix": "..."}], "final_pass": true}, "ali_last_10": "cut fluff, polish rhythm"}}]}
```


## G2. Stanley reach preflight (Ali, Dec 8, 2026)

Full pack: `../strategy/stanley-reach-hard-rules.md`. Before ready/push:

1. **Forward Test (mandatory):** `preflight.forward_test` names the one friend-kind a reader would DM this to. If empty or vague, rewrite the first line **3 ways** (CoS / X Writer) and re-test. No ready mark without it.
2. **First-line promise:** Line 1 keeps the exact promise the title/cover makes. Prefer a "that's me" moment, a story with a twist coming, or a straight promise.
3. **Cover:** Few words or one diagram. **Never** repeat the full title on the cover image.
4. **No outbound links in post body:** `text` must not contain `http://` or `https://`. Put links in the image or a self-reply only. (Messages to Ali may still include URLs.)
5. **Queue note:** Recommend ≤6 top-level posts/day (Stanley; overrides Max burst publishing). Half of slots for popping/QT when advising the queue.
6. **Dwell / send:** Write so people finish and would send it to one friend (mantra).

`lint-posts.py` enforces Forward Test wording and rejects http(s) in `text`.

## G3. Stanley copywriting bible gate (Ali, Dec 8, 2026)

`copybible.py` (called by `lint-posts.py`, `ideas/lint-ideas.py`, `replies/lint-replies.py`) fails a draft that: hits one of the 12 AI tells (T01 to T12, hard patterns), opens with a stock opener, has no `copy_bible` block (point, audience, story_bible, style_profile, examples, stories_used, 5+ versions with distinct angles, 2+ unusual, pick with why, tells_check with final_pass, ali_last_10), crams 2+ stories, quotes 5+ words without `quote_sources`, or opens 2+ items of one batch with the same first 3 words. Borderline single hits print WARN for a human read. The 5 versions are whole drafts; the 10 hook variations (HOOK-RULES) and the 10 title/hook versions (Stanley reach, pillar pieces) still apply on top.

## H. Pause

The VPS Chief of Staff follows only pauses Ali gives it directly in its own thread. A pause of the Grok Bot side (the Grok Bot Chief of Staff and its teammate bots) does not pause the VPS Chief of Staff.
