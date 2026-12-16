# AI Slop Banlist (Copy Humanizer rule pack)

Extracted from `writer/voice-doc.md` (canonical: box `/workspace/x-growth/voice-doc.md`, section `## AI Slop Banlist`, maintained by Copy Humanizer's weekly slop research). If the canonical section is newer, refresh this copy. Applies to every post, hook, thread, article, image text and reply.

## AI Slop Banlist (auto-updated weekly)
Last updated: 2026-11-30

Hard bans for ALL drafts (replies, posts, hooks, threads). Every drafting bot must check this section before writing:
- **"X is what most people miss" / "what most people miss" / "the part most people ignore"** (Ali flagged Nov 27, 2026 as a dead-giveaway AI slop tell). Write the concrete point or plain praise directly instead ("that's gold..", "that part matters a lot").
- **"It's not X, it's Y" / "That's not X — it's Y"** antithetical contrast frames. Just state what it is directly.
- **Em dashes (`—`)** anywhere in any draft. Use `..`, a comma, or a period instead.
- **"Here's the thing" / "Let that sink in" / "Read that again" / "Game changer" / "Quietly doing X" / "Unlock" / "Delve" / "Tapestry" / "Testament to"**. Use plain, conversational words.
- **Observer/narrator filler ("curious how...", "the part I'd study...")** that echoes the author's post back to them. Ask the direct question or give a concrete reaction.
- **"I'd <verb>..." / "i'd ..." / "I would ..." / "I wouldn't ..." / "if I were you" / "I'd probably" advice framing** (Ali flagged Nov 29, 2026 as a clear AI-slop signal; hard ban after a @ryanvogel redraft repeated it). Never frame a tip as what you would do. Write the useful observation or tip directly ("an action log with undo can do a lot for trust", not "i'd keep each agent to one job"). A pre-push lint in `/workspace/x-growth/reply-bot/lint-drafts.py` rejects these in draft text.
- **"Here's why X matters" / "Why this matters:" / "This is why it matters"** announcing a point before making it (Graphite counts put "this matters" at about 116x and "why _ matters" at about 92x pre-ChatGPT web text, per Tejas Kumar, Oct 2026). Just make the point ("caching fixed most of it for us").
- **Trailing "-ing" significance clause ("..., highlighting its importance" / "underscoring" / "showcasing" / "emphasizing")** tacked onto a fact (2 to 5x human rate, Reinhart et al., PNAS 2025). End the sentence at the fact, or add the real reason ("shipped it in a weekend, that's fast").
- **Drama fragments ("Not a detail. A design decision." / "Not luck. Process.")** that restate the line before for effect. This is the fragment cousin of "It's not X, it's Y". Say it once in a normal sentence ("that was a smart call on the design").
- **Stock metaphors in place of the fact ("load-bearing", "carries the argument", "a dial worth turning", "moves the needle")**. Say the plain thing ("that's the part everything else depends on", "worth tweaking").
- **Reply that could sit under any post: generic praise plus a slogan ("Great insights! Thanks for sharing." / "Love this perspective. Consistency is key.")**. Name one specific thing from their post ("the onboarding drop from 40% to 12% is wild.. what changed?").
- **Tacked-on engagement question that ignores the post ("What's your take on the future of AI?" / "What do you think?" / "Curious to hear your thoughts!")**. Ask about something concrete they said, or skip the question ("did you keep the free tier after that?").


- **Stanley's 12 AI tells (Ali, Dec 8, 2026, hard)**: "not X, it's Y"; groups of three ("clear, concise, and compelling"); same-length sentences in a row; stock openers ("Here's the thing", "Nobody remembers your best post.", "Most freelance designers..."); summary closers ("That's the game"); favorite AI words (delve, leverage, unlock, elevate, utilize, game-changer); filler words (just, really, actually); choppy fragments ("Week 2. 31 views. Brutal."); runs of questions; em dashes (zero for Ali); a lesson tacked on the end ("...and that's why consistency matters."); big claims nobody can check ("This will change everything."). Rewrite only the lines that have one and say which tell each line had. Enforced by `rules/writer/copybible.py`; canonical text `stanley-copywriting-bible.md`.
- **Vague benefit or result claims with no sourced number** (Ali, Dec 7, 2026). Hard ban on time, effort or growth savings that are not backed by a real number from `reply-bot/numbers-bank.md` or a cited source in the same sentence. Banned: "saves hours", "save hours", "half the morning", "way faster", "compounds way faster", "in minutes", "10x your", "doubles", "massively", "tons of", "a fraction of the time". "saves 2 hours a week" is allowed only when "2" is in the draft's facts. A claim with no number always fails. Enforced by `rules/writer/vague-claims.py`.
