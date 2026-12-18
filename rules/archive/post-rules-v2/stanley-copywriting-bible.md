# Stanley copywriting bible (Ali Homsi, Dec 8, 2026): THE copywriting law

**Source (law):** https://x.com/stanleybystan/status/2129954372952244384 , the X Article "Why Everything Written With AI Sounds the Same (And How to Fix It)" by Stanley (@stanleybystan), posted Dec 7, 2026.
**Verbatim transcript (article body, 5 prompts, 7 images transcribed):** `from-x/stanley-copywriting-bible/TRANSCRIPT.md` (box `/workspace/x-growth/from-x/stanley-copywriting-bible/`, VPS `~/grokbot-mirror/x-growth/from-x/stanley-copywriting-bible/`).
**Gap audit (every instruction mapped to where it is enforced):** `from-x/stanley-copywriting-bible/GAP-AUDIT.md`.
**Ali's order (Dec 8):** "ingest these rules and extend our writer rules based on them.. treat this as a your bible .. I expect all copy writing jobs to follow these exact rules both on vps and here".

## 0. Scope and precedence (HARD)

- **Scope: every copywriting job.** Posts, quote-posts, post ideas, threads, X Articles and long-form, hooks and titles, cold replies, own replies, clip takes, image text, emails and newsletters. Stanley: "It works the same way outside X."
- **This bible wins every copywriting conflict** with older writer, hook, idea and reply rules. Where an older rule is stricter, the stricter rule stays.
- **Ali's standing bans still win over the bible** (they are stricter or about different things): **zero em/en dashes** (the bible says one is fine; Ali's ban is zero), no "I'd <verb>" / "i would" / "if I were you", no vague benefit claims without a sourced number, no invented numbers (every number needs `facts`), no http(s) in a public post body, no private goals, post links to Ali stay required in messages to Ali.
- **Bots never post, reply, quote, like or DM.** Ali does the live actions.
- Public weight digits still come only from `x-algo-weights-verified.md`. Article statistics (13 of 20, 8 of 10, 5 of 31, "about twice as varied") may be used publicly only with Stanley's URL as the source in `facts` (`num:<value>|<url read this turn>`), worded no stronger than he says.

## 1. Rules (each with Stanley's exact words)

### Why a topic alone fails

**CB-01 Never write from a topic alone. Every brief carries the point, the audience, the story bible and the style profile.**
- "Those chats didn't know anything about the person asking, so each one wrote the kind of tweet about consistency it had seen the most. Your AI does the same thing with your emails, newsletters and posts when you only give it a topic."
- "Fundamentally, it comes down to what you give AI. If it knows your stories, numbers, and the way you talk, it writes like you (instead of like the rest of the internet)."
- "I want you to write [a post / an email / a newsletter] about [topic] that sounds like me, not like AI. The one thing I want the reader to walk away with: [point]."
- Brief must name: type, topic, `point` (one takeaway), `audience` ("who this is for").
- Gate: `copy_bible.point`, `copy_bible.audience`.

### Step 1: story

**CB-02 Keep a story bible with 6 areas and list the entries each draft uses.**
- "The simplest way to give AI your story is a story bible, one doc with what AI needs to know about you. A good one covers 6 areas:" **Your story** ("Where you started, the moments that changed things and what you're building now."), **Your numbers** ("Results, milestones and before/afters, each with a date."), **Stories you retell** ("The 5 to 10 you keep telling, each with what happened and what you took from it."), **Your opinions** ("What you believe that most people in your space don't, and what you're against."), **Your audience** ("Who you write for and what they're stuck on, in their own words if you have them."), **Your voice rules** ("Words you use, words you'd never say and how you open and close a post.").
- Ali's bible: `rules/writer/story-bible.md`. Every draft lists the entries used in `copy_bible.story_bible`.
- Gate: `copy_bible.story_bible` non-empty.

**CB-03 Numbers are real and carry a date.**
- "Your numbers. Results, milestones and before/afters, each with a date." and "2 or 3 real numbers".
- Numbers come only from `reply-bot/numbers-bank.md` (dated ids F01+), `x-algo-weights.json`, or a URL read this turn. Dated past facts are written as past facts (RULES.md / ali-facts.md).
- Gate: existing `facts` backing in lint-posts / lint-ideas / fact-check-drafts.

**CB-04 If you can't back a point with an example, cut it.**
- "If you can't back a point with an example, cut it."
- Gate: `copy_bible.examples` non-empty (a numbers-bank id, a source URL or a story-bible entry per point).

**CB-05 Fill the bible by interview, one question at a time, and keep it reusable.**
- "The fastest way to fill it in is to talk instead of type. Record a voice memo about one story and use the transcript, or have AI interview you."
- "Interview me one question at a time about my story: where I started, the moments that changed things, my numbers and my opinions. Push me for specific numbers and examples. When we're done, turn my answers into a one-page story bible."
- "Interview me one question at a time until you know where I started, 2 or 3 real numbers, one story I tell a lot, one opinion most people in my space don't share, who this is for, and what I'd never say. Push for specifics. If you already know some of this, use it and only ask about what's missing. Save my answers as a story bible I can reuse."
- Matches Ali's standing rule (ask him one question at a time). Bots ask only about what is missing in `story-bible.md` (section "Gaps"). Never mass-interview Ali.
- Note: "what I'd never say" in Stanley's prompt is an instruction to an AI, not copy. The "I'd <verb>" ban applies to every draft, not to this prompt.

**CB-06 Only use details Ali gave. Never invent a story, number or quote. If one is needed, ask.**
- "Only use details I gave you. Never invent a story, number or quote. If you need one, ask me."
- Gate: numbers need `facts`; a quoted span of 5+ words needs `quote_sources`; fact-check-drafts for replies.

### Step 2: style

**CB-07 Include Ali's style profile, the story bible and up to two verified contributions in each brief.**
- **Ali's writing only, Dec 16, 2026 Damascus.** Apply `rules/RULES.md` section 5 to all drafting, examples, learning passes and briefs. Use verified self-written posts and replies or just the substantive insight Ali personally added. Ignore unchanged approvals, generated redrafts, cosmetic edits and uncertain authorship, including historical examples. Direct feedback still applies. This restriction overrides sample counts in the source quotations and prompts below. For whole-post patterns take up to 20 verified self-written posts. Leave gaps when evidence is missing.
- "Your story is WHAT you say. Your style is HOW you say it."
- "Here are my last 20 posts. Write a style profile from them: how long my sentences are, words I use a lot, words I never use, how I open and close posts, and my punctuation habits."
- "We pasted it in with her story bible and 2 of her past posts."
- "Read my last 20 posts (or the samples I paste below) and write down how I write: sentence length, words I use a lot, words I never use, and how I open and close."
- Ali's profile: `rules/writer/voice-doc.md` (+ `slop-banlist.md`, `../reply-bot/learned-preferences.md`). Only evidence verified under section 5 can update this profile.
- Gate: `copy_bible.style_profile` names the file and date used.

**CB-08 End on a plain fact instead of a lesson.**
- "...and end on a plain fact instead of a lesson." (Maya's profile) and "The lesson at the end is gone, because her profile says to end on a fact."
- Ali's style profile adopts this rule. Gate: tell T11.

**CB-09 Same fix twice means it goes into the profile.**
- "Then keep adding to it. Any time you fix the same thing in a draft twice (cutting "game-changer," adding a number, swapping "utilize" for "use"), add it to the profile so you don't have to fix it a third time."
- Copy Humanizer and the CoS append the fix to `../reply-bot/learned-preferences.md` (and the Learned section of `voice-doc.md`) after two independent verified contributions under section 5. The two-way sync carries it.

### Step 3: 5 versions

**CB-10 Write 5 versions in one go, each built on a different story or angle. Never stop at the first answer.**
- "The first answer AI gives you is its most typical one, so ask for 5 versions in one go, each built on a different story."
- "Write 5 versions of this post and use a different story or angle in each. Make 2 of them unusual, and tell me which one sounds most like me."
- "Write 5 different versions and use a different story or angle in each."
- "Asking for more than one version has the most research behind it."
- "If we'd stopped at version 1, we'd have posted the one about her mom."
- Applies to posts, ideas, hooks (a hook lab batch counts its 5 as angles), long-form and replies. Hook count rules stay: 10 hook variations for posts (HOOK-RULES), 10 title/hook versions for pillar pieces (Stanley reach §3). The 5 versions are whole drafts, the 10 are first lines. Both are required.
- Gate: `copy_bible.versions` (>=5, each `{angle, text}`, distinct angles); replies `versions_n >= 5`.

**CB-11 At least 2 of the 5 are unusual.**
- "Make at least 2 of them unusual."
- Gate: `copy_bible.unusual` lists 2+ version numbers.

**CB-12 One story or angle per post. Do not cram.**
- "It crams 3 stories into one post, and the lesson tacked on at the end gives it away."
- "It still squeezes 3 stories into 6 lines, though, which is what step 3 fixes."
- Synthesis posts weave advice (WRITER-RULES B3), not stories: at most one story per post.
- Gate: `copy_bible.stories_used` has 0 or 1 entries.

**CB-13 Pick the version that sounds most like Ali, and say why. Show all 5 to Ali.**
- "Show me all 5 and tell me which one sounds most like me and why."
- Pick test from the five-versions image: version 1 "cute, but where's it going?", version 2 "true. so what?", version 4 "a list, not a post", version 5 "stops before anything happens", version 3 "the one we'd post". "Version 3 is the one we'd post, because her teardown and the owner's own words do the talking." So the pick must: go somewhere (something happens), answer "so what", be a post and not a list, and let the real thing (a real quote, proof or result, never invented) do the talking.
- Gate: `copy_bible.pick {index, why}`; replies `pick_why`. The card shown to Ali lists all 5 and the pick.

**CB-14 Sameness is checked across the batch.**
- "13 of them opened with the same line, "Nobody remembers your best post."" and "8 of them opened with the same three words, "Most freelance designers..."" and "You could clean up all 20 of our tweets, and 13 of them would still open with "Nobody remembers your best post."" (editing afterward does not fix it; the versions must differ at the source).
- Gate: batch check fails when two idea or post items (three replies) open with the same first 3 words; process check fails when 3+ of the 5 versions open with the same 3 words.

### Step 4: AI tells

**CB-15 Check each version for the 12 AI tells, then rerun the check on the pick.**
- "Check each one for AI tells ("not X, it's Y," groups of three, same-length sentences, stock openers, summary closers, favorite AI words, filler words, choppy fragments, runs of questions, too many em dashes, a lesson tacked on the end, big claims nobody can check) and fix those lines."
- "Last, run the version you picked through a checklist of AI tells (the full list is below)."
- "Check this draft for these 12 AI tells: "not X, it's Y," groups of three, same-length sentences, stock openers, summary closers, favorite AI words, filler words, choppy fragments, runs of questions, too many em dashes, a lesson tacked on the end, and big claims nobody can check. Rewrite only the lines that have one, and tell me which tell each line had."
- Gate: `copybible.text_tells` on the final text (hard FAILs), `copy_bible.tells_check.checked_versions >= number of versions`, `final_pass: true`.

**CB-16 Rewrite only the lines that have a tell, and say which tell each line had.**
- "Rewrite only the lines that have one, and tell me which tell each line had."
- Gate: `copy_bible.tells_check.lines` = list of `{line, tell, fix}` (empty list when clean).

**CB-17 A tell is a flag, not proof, and one does not sink a post. The hard FAILs are the patterns the image names.**
- "A tell doesn't prove AI wrote something (plenty of people loved em dashes long before AI did), and one won't sink a post."
- Gate behavior: patterns that are unambiguous FAIL; borderline single hits (one filler word, two questions in a row, three same-length sentences, a plain triple) print WARN for a human read and do not block.

### The 12 tells (image "12 AI tells and how to fix them": AI line crossed out -> fix)

| ID | Tell | Stanley's example and fix | Gate |
|---|---|---|---|
| T01 | "Not X, it's Y" | ~~It's not about posting more. It's about posting better.~~ -> post fewer, better posts. | FAIL |
| T02 | Groups of three | ~~Clear, concise, and compelling.~~ -> clear. | FAIL for an adjective triad, WARN for other single-word triples (concrete lists like "the cups, the menu board, the window sign" are fine, they are in Stanley's own picked post) |
| T03 | Same-length sentences | ~~I wrote the post. I hit publish. I waited all day.~~ -> I posted it and checked my phone for 6 hours. | FAIL for 4+ consecutive sentences within 1 word of each other (3 is WARN); list lines exempt |
| T04 | Stock openers ("Here's the thing") | ~~Here's the thing: your first line matters.~~ -> your first line decides if anyone reads the second. | FAIL; also stock openers Stanley measured ("Nobody remembers your best post.", "Most freelance designers...", "Most accounts don't fail on X because...") |
| T05 | Summary closers ("That's the game") | ~~Show your work. That's the game.~~ -> it got 48k views. | FAIL |
| T06 | Favorite AI words (delve, leverage, unlock) | ~~Leverage AI to unlock your authentic voice.~~ -> use AI to write like you. | FAIL (delve, leverage, unlock, elevate, utilize, game-changer, tapestry, testament, seamless, supercharge, harness, empower, moreover, furthermore, "in today's") |
| T07 | Filler words (just, really, actually) | ~~I really just wanted to actually help.~~ -> I wanted to help. | FAIL for 2+ fillers or a stacked pair, WARN for one |
| T08 | Choppy fragments | ~~Week 2. 31 views. Brutal.~~ -> week 2, my best post got 31 views. | FAIL for 2+ consecutive 1 to 3 word sentences that end in a period (Ali's ".." pause and unpunctuated short lines are not fragments) |
| T09 | Runs of questions | ~~Want clients? Need time? Tired of guessing?~~ -> if you want more clients... | FAIL for 3 in a row, WARN for 2 |
| T10 | Em dashes everywhere | ~~AI is fast, but generic, and readers notice (original with dashes).~~ -> AI is fast, but readers notice when it's generic. | FAIL for any em/en dash or double hyphens (Ali's ban is zero) |
| T11 | A lesson tacked on | ~~...and that's why consistency matters.~~ -> (cut it. end on the last real line.) | FAIL on the closing line |
| T12 | Big claims | ~~This will change everything.~~ -> this saved me 2 hours a week. (only with a sourced number) | FAIL for big-claim phrases; `vague-claims.py` keeps the benefit-claim ban |

**CB-18 (T10 detail) Em dashes.** Stanley: "Em dashes are the tell people joke about most, so use them sparingly. One in a post is fine, and three in a paragraph is a tell." **Conflict, resolved to Ali: zero.**

### The last 10%

**CB-19 Ali does the last 10%.**
- "Then make the last 10% yours. Nicolas Cole splits the work 10/80/10. You do the first 10%, AI does the middle 80%, and you do the last 10%, where you cut the fluff and "polish the rhythm.""
- Embedded post (@Nicolascole77, https://x.com/Nicolascole77/status/2126687583895740701): "1. You do the first 10%: Identify proven templates, clarify the angle, and structure the prompt. 2. AI does the middle 80%: Generates variations, fills out frameworks, and handles initial drafts. 3. You do the final 10%: Inject personal taste, cut fluff, and polish the rhythm before publishing. AI is an execution engine. Your judgment directs the machine."
- Stack: Ali gives the angle or idea (first 10%), the bots draft and check (middle 80%), Ali cuts fluff and polishes rhythm before he posts (last 10%). Every card says what is left for him (`copy_bible.ali_last_10`). Bots never post.

**CB-20 Every version obeys the dash ban, not just the pick.** Gate: dash in any version fails.

### Specifics

**CB-21 No blanks to fill in.** The topic-only cold email is "just the topic: 5 blanks to fill in" ("Hi [Owner's Name], I'm [Your Name]..."). A draft containing an unfilled `[Placeholder]` is a topic-only draft. Gate: FAIL in replies; WARN in posts (allowed only inside a copy-paste prompt card).

**CB-22 Real specifics beat generic copy.** The good email has a named place, a day, a number and one real customer ("I buy my coffee at Third Street on Saturday mornings", "about 60 of them", "One customer drives 40 minutes every week just for them"). Replies and cold outreach name one concrete thing from the target post (also in `slop-banlist.md`). Never invent those details (CB-06).

**CB-23 One-run brief.** "If you'd rather run one prompt instead of 4, this one does all 4 steps." Use the mega prompt below (verbatim) as the base of every delegated drafting brief. The draft JSON carries a `copy_bible` block proving it ran (shape in `WRITER-RULES.md` G).

## 2. The mega prompt (verbatim, base of every drafting brief)

```
I want you to write [a post / an email / a newsletter] about [topic] that sounds like me, not like AI. The one thing I want the reader to walk away with: [point].

Before you write anything:
1. Interview me one question at a time until you know where I started, 2 or 3 real numbers, one story I tell a lot, one opinion most people in my space don't share, who this is for, and what I'd never say. Push for specifics. If you already know some of this, use it and only ask about what's missing. Save my answers as a story bible I can reuse.
2. Read my last 20 posts (or the samples I paste below) and write down how I write: sentence length, words I use a lot, words I never use, and how I open and close.

Then:
3. Write 5 different versions and use a different story or angle in each. Make at least 2 of them unusual. Only use details I gave you. Never invent a story, number or quote. If you need one, ask me.
4. Check each one for AI tells ("not X, it's Y," groups of three, same-length sentences, stock openers, summary closers, favorite AI words, filler words, choppy fragments, runs of questions, too many em dashes, a lesson tacked on the end, big claims nobody can check) and fix those lines.
5. Show me all 5 and tell me which one sounds most like me and why.
```

**Stack mapping (adapt names, never weaken a rule):** "Stanley / Stanley app" -> Chief of Staff / X Writer / Copy Humanizer / the pi DeepSeek helper. "Interview me" -> bots read `story-bible.md` first and ask Ali only what is missing, one question at a time. "my last 20 posts" -> `voice-doc.md` plus up to 20 verified self-written samples under RULES.md section 5. Raw feed snapshots are never a style source. "Show me all 5" -> the idea card or draft note lists all 5 and the pick; the dashboard card carries only the pick. Step 4 is run by `copybible.py` (machine) plus the drafter (judgment).

## 3. Pre-ready checklist (every copy item, every flow; no item is "ready" with any box open)

1. [ ] Brief had type, topic, `point`, `audience`, story bible entries, style profile, 2 past posts (CB-01, 02, 07).
2. [ ] Every point has an example or a source; points without one are cut (CB-04).
3. [ ] Every number has a date and a `facts` source; no invented story, number or quote (CB-03, 06).
4. [ ] 5 versions exist, each a different story or angle, 2+ unusual, not 3+ opening with the same words (CB-10, 11, 14).
5. [ ] The post has one story or angle, no cramming, and it goes somewhere with a "so what" (CB-12, 13).
6. [ ] The pick and the reason are written down; all 5 are shown to Ali (CB-13).
7. [ ] Each version and the pick were checked for the 12 tells; each fixed line says which tell it had; final pass is clean (CB-15, 16, T01 to T12).
8. [ ] Zero em/en dashes, no "I'd <verb>", no vague benefit claims, no http(s) in the post body, no private goals (Ali's bans).
9. [ ] Ends on a plain fact, not a lesson or a summary closer (CB-08, T05, T11).
10. [ ] No unfilled `[placeholder]` blanks (CB-21).
11. [ ] Same fix made twice in this draft? Added to the style profile (CB-09).
12. [ ] Card says what is left for Ali's last 10% (cut fluff, polish rhythm) (CB-19).
13. [ ] Reach pack gates also pass: Forward Test, cover, no body links, <=6/day (`../strategy/stanley-reach-hard-rules.md`).

## 4. Gates and files

- `writer/copybible.py` (12 tells, stock openers, process fields, batch sameness; `--selfcheck`), called by `writer/lint-posts.py`, `ideas/lint-ideas.py`, `replies/lint-replies.py` (so also `replies/gate-replies.sh`).
- Draft JSON `copy_bible` block (posts, ideas): `{point, audience, story_bible[], style_profile, examples[], stories_used[], versions[{angle,text}]x5+, unusual[], pick{index,why}, tells_check{checked_versions, lines[{line,tell,fix}], final_pass}, ali_last_10, quote_sources?}`. Replies: `versions_n`, `pick_why`.
- Closing mantra (unchanged, Stanley reach pack): "Write the post one person would send to one friend, then stay for the first hour."
