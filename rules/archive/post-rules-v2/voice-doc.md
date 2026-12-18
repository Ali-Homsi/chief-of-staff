# Voice doc: Ali Homsi (@Ali_Homsi)

## Current guidance, Dec 16, 2026 Damascus

**Ali's writing only, Dec 16, 2026 Damascus.** Apply `rules/RULES.md` section 5 to all drafting, examples, learning passes and briefs. Use verified self-written posts and replies or just the substantive insight Ali personally added. Ignore unchanged approvals, generated redrafts, cosmetic edits and uncertain authorship, including historical examples. Direct feedback still applies.

For posts and replies, distinguish Ali's own source material from generated phrasing. Use only his exact verified words to infer style. If he supplies an idea in a brief, retain the insight without adopting the resulting draft as his language. Include that limit in every review and handoff.

## Typical reply moves

Use the parent and thread to decide what needs answering. Use [the current reply instructions](../../reply-bot/learned-preferences.md) and [manual check](../../replies/REPLY-RULES.md). No unverified habits or historical averages carry forward.

## Replies with the most engagement

Engagement is for analytics. A popular reply must pass the same authorship check as any other example. Ignore all legacy lists of example replies.

## Rules for drafts

1. Only draft. Ali posts himself.
2. Keep the hard bans and facts checks. Use only the numbers bank for personal facts in replies. Do not invent stories, numbers or opinions.
3. Keep replies spoken and specific. Address the person directly. Cut recaps, forced reactions and unnecessary conclusions.
4. Flag meaningful paid usage. Follow the Stanley rules for the brief, story, five options, unusual angles, choice and twelve checks. Use up to two eligible examples, even if an older prompt asks for more. Keep the story and facts gates in place.

## Learned from edits

For each review, match by ID and compare the final text with every generated version, including the last redraft. Check for evidence of Ali's authorship. Ignore unchanged approvals, cosmetic changes, selections and deletions alone. Record only his substantive addition with source, baseline and attribution. Require two independent verified contributions for a pattern. Do not turn repeated AI wording into a habit. Explicit instructions apply immediately.

## AI Slop Banlist (auto-updated weekly)
Last updated: 2026-11-30

Hard bans for ALL drafts (replies, posts, hooks, threads). Every drafting bot must check this section before writing:
- **"X is what most people miss" / "what most people miss" / "the part most people ignore"** (Ali flagged Nov 27, 2026 as a dead-giveaway AI slop tell). Write the concrete point or plain praise directly instead ("that's gold..", "that part matters a lot").
- **"It's not X, it's Y" / "That's not X , it's Y"** antithetical contrast frames. Just state what it is directly.
- **Em dashes ** anywhere in any draft. Use `..`, a comma, or a period instead.
- **"Here's the thing" / "Let that sink in" / "Read that again" / "Game changer" / "Quietly doing X" / "Unlock" / "Delve" / "Tapestry" / "Testament to"**. Use plain, conversational words.
- **Observer/narrator filler ("curious how...", "the part I'd study...")** that echoes the author's post back to them. Ask the direct question or give a concrete reaction.
- **"I'd <verb>..." / "i'd ..." / "I would ..." / "I wouldn't ..." / "if I were you" / "I'd probably" advice framing** (Ali flagged Nov 29, 2026 as a clear AI-slop signal; hard ban after a @ryanvogel redraft repeated it). Never frame a tip as what you would do. Write the useful observation or tip directly ("an action log with undo can do a lot for trust", not "i'd keep each agent to one job"). A pre-push lint in `/workspace/x-growth/reply-bot/lint-drafts.py` rejects these in draft text.
- **"Here's why X matters" / "Why this matters:" / "This is why it matters"** announcing a point before making it (Graphite counts put "this matters" at about 116x and "why _ matters" at about 92x pre-ChatGPT web text, per Tejas Kumar, Oct 2026). Just make the point ("caching fixed most of it for us").
- **Trailing "-ing" significance clause ("..., highlighting its importance" / "underscoring" / "showcasing" / "emphasizing")** tacked onto a fact (2 to 5x human rate, Reinhart et al., PNAS 2025). End the sentence at the fact, or add the real reason ("shipped it in a weekend, that's fast").
- **Drama fragments ("Not a detail. A design decision." / "Not luck. Process.")** that restate the line before for effect. This is the fragment cousin of "It's not X, it's Y". Say it once in a normal sentence ("that was a smart call on the design").
- **Stock metaphors in place of the fact ("load-bearing", "carries the argument", "a dial worth turning", "moves the needle")**. Say the plain thing ("that's the part everything else depends on", "worth tweaking").
- **Reply that could sit under any post: generic praise plus a slogan ("Great insights! Thanks for sharing." / "Love this perspective. Consistency is key.")**. Name one specific thing from their post ("the onboarding drop from 40% to 12% is wild.. what changed?").
- **Tacked-on engagement question that ignores the post ("What's your take on the future of AI?" / "What do you think?" / "Curious to hear your thoughts!")**. Ask about something concrete they said, or skip the question ("did you keep the free tier after that?").

- **Stanley's 12 AI tells (Ali, Dec 8, 2026, hard)**: "not X, it's Y"; groups of three ("clear, concise, and compelling"); same-length sentences in a row; stock openers ("Here's the thing", "Nobody remembers your best post.", "Most freelance designers..."); summary closers ("That's the game"); favorite AI words (delve, leverage, unlock, elevate, utilize, game-changer); filler words (just, really, actually); choppy fragments ("Week 2. 31 views. Brutal."); runs of questions; em dashes (zero for Ali); a lesson tacked on the end ("...and that's why consistency matters."); big claims nobody can check ("This will change everything."). Rewrite only the lines that have one and say which tell each line had. Enforced by `rules/writer/copybible.py`.
- **Vague benefit or result claims with no sourced number** (Ali, Dec 7, 2026). Hard ban on time, effort or growth savings that are not backed by a real number from `reply-bot/numbers-bank.md` or a cited source in the same sentence. Banned: "saves hours", "save hours", "half the morning", "way faster", "compounds way faster", "in minutes", "10x your", "doubles", "massively", "tons of", "a fraction of the time". "saves 2 hours a week" is allowed only when "2" is in the draft's facts. A claim with no number always fails. Enforced by `rules/writer/vague-claims.py`.

## Style profile fields (Stanley copywriting bible CB-07, Dec 8, 2026)

Measure sentence length, vocabulary, openings, endings and punctuation only from verified self-written samples. Leave unknown fields open. A fragment supports only the words Ali added. Never use a fragment to infer the length or structure of a complete post. Keep CB-08's plain factual ending.

## Standing rule: Ryan hooks (Ali, Dec 6, 2026)

Every new post or post idea opens with a hook pattern from @ryangrowthh's Dec 3 "50 X hooks" list (/workspace/x-growth/hooks/ryan-50-hooks.md, loaded at the start of every drafting run). Priority: curiosity gap (#17-24), then side-picking (#7-16), then numbers as proof (#25-32), then save-worthy promise (#33-43). Tag each draft with the hook # and vary hooks across a batch. Existing rules still win: skip #31 and any "I'd" variant, no em dashes, no "how cooked is your <object>", no private goals, and only real numbers.
