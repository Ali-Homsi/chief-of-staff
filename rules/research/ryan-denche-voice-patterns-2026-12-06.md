# Ryan and Denche: voice patterns for long posts

Built Sunday, Dec 6, 2026, about 5:10 PM Asia/Damascus (UTC+3), for the Day 1 rewrite. **Only the raw files on the box were used.** No Grok Bot X reads, no web search, no web fetch.

Sources: `research/ryan-denche-raw/ryan-p1.json`, `ryan-p2.json`, `ryan-p3.json`, `ryan-all.json`, `denche-p1.json`, `denche-p2.json`, `denche-all.json`, plus Ryan's and Denche's posts in `research/viral-article-raw/bookmarks-raw.json`. 55 distinct posts of 240 characters or more were pulled and sorted by views (working file: `day1-redo/rd-long.txt`). Metrics are snapshots from those files. Format: views / bookmarks.

Caveat: many long posts in the raw files are cut at about 280 characters, ending in a t.co link, because the full note text wasn't saved. Patterns below come from the posts that are complete. The partial ones were used only for openers.

Posts studied most closely:

| Post | Views / bm | Shape |
|---|---|---|
| Denche "my 𝕏 account has a team of 8. none of them are human." https://x.com/Denche2005/status/2127822536259850669 | 264k / 3.5k | roster + rules + "what changed" + catch |
| Denche "if you post on X and don't use Grok Bot like this, you're wasting hours" https://x.com/Denche2005/status/2129119330713342041 | 128k / 1.6k | 7 dash steps + one-line closer |
| Denche "Grok Bots run my 𝕏 account while I'm at my 9-5." https://x.com/Denche2005/status/2126745690537865255 | 96.8k / 1.4k | time-of-day sections + catch + what not to do |
| Ryan "How to be an elite 𝕏 copywriter:" https://x.com/ryangrowthh/status/2127285497299189936 | 44.8k / 936 | 17 bullets + one-line verdict |
| Denche "how to make f*ck you money on X" https://x.com/Denche2005/status/2129144496889999726 | 34.8k / 433 | the play + 5 steps + what not to do + bookmark close |
| Denche "stop guessing what to post." https://x.com/Denche2005/status/2127718142411522500 | 21.6k / 253 | 7 dash steps + payoff line |
| Ryan "How to land your dream marketing job (boring but has an insane hit rate):" https://x.com/ryangrowthh/status/2128777076471910769 | 7.1k / 103 | 7 ">" steps + era line |
| Ryan "28 tips to become an elite 𝕏 copywriter:" https://x.com/ryangrowthh/status/2128185931123532235 | 6.3k / 181 | countdown list |
| Denche "8 ways to make money on X with under 10K followers (with receipts)" https://x.com/Denche2005/status/2126861705032413269 | 4.9k / 56 | 8 blocks, each with ">" lines and a "mine:" receipt |

## 1. Openers

Both open on a claim or a result. Neither warms up, and neither opens on a question unless the whole post is the question.

- **Denche: a result, then the proof as stacked fragments.**
  - "Grok Bots run my 𝕏 account while I'm at my 9-5." then "0 → 7.2K followers. 27M impressions. 2 months."
  - "my 𝕏 account has a team of 8. none of them are human."
- **Denche: a direct challenge.**
  - "if you post on X and don't use Grok Bot like this, you're wasting hours"
  - "stop guessing what to post."
  - "I'm begging you:"
- **Denche: a lowercase "how to" headline, often with no colon.** "how to make f*ck you money on X", "how to write a viral post on X".
- **Ryan: a Title-case promise ending in a colon, often with a parenthetical subtitle.**
  - "How to land your dream marketing job (boring but has an insane hit rate):"
  - "How to go viral on ANY social platform (without getting lucky):"
  - "28 tips to become an elite 𝕏 copywriter:" then "(each one more powerful than the last)"
- **Ryan: a casual pitch line.**
  - "Pretty cool Grok Bot use case that makes your Bots 10x better at literally anything:"
  - "Let me help you make some extra cash with Grok Bot..."

**Line 2 is almost always proof or the promise restated, never context.** Denche: "28M impressions and $5,338 in X payouts in 2 months. while working a 9-5."

## 2. Setup line, then "the play"

Denche bridges hook to list with one short line:
- "here's the exact setup, bot by bot."
- "here's the setup 👇"
- "here's how I use it to plan a week of posts in one sitting:"
- "the system is simple:"

Then a one-line summary of the whole system as a chain with ">":
- "the play: get Grok Bot > one bot per job > give each one a schedule > you approve, you post"
- "the play: get paid by X > get paid by brands > get paid for what you know"

Sometimes the play is a two-beat line instead: "let bots do the DATA. you do the posting."

## 3. Sections and lists

- **Denche section headers start with ">" and a lowercase label.** "> the team", "> the rules", "> what changed", "> morning", "> during the day", "> night", "> step 1: unlock X payouts", "> what not to do".
- **Denche numbered items: a short name, a note in brackets, then one plain line on the next row.** "1. researcher (every morning)" / "scans the accounts in my niche and shows me the posts that took off, plus the patterns behind them".
- **Denche dash lists are lowercase imperatives with no end punctuation.** "- create a bot called "growth spy"", "- connect it to X", "- have it pull what they posted when they had under 5K followers", "- every Monday, it checks if you're following the rules". The verbs repeat on purpose: "ask it", "have it", "tell it".
- **Receipts inside a list.** "> mine: $5,338.31 in 2 months", "> mine: 20+ deals under 6K followers, $30-100 per post".
- **Arrows for cause and effect.** "outlier posts in my niche, scanned overnight → ideas ready when I wake up", "big tech/AI news breaks → phone ping + 2 drafts in minutes".
- **Ryan uses "•" or ">" bullets, Sentence-case, mostly one line each.** "• Write 10 hooks, trim to 3, then iterate until 1 is perfect", "> Pick 10 companies you'd kill to work for".
- **Ryan adds parenthetical examples and asides.** "(really, very, just)", "(e.g., build a hook writing app for your clients)", "(actually insane)", "(ideally multiple)".
- **Ryan's countdown lists** run from 28 to 1, each item one imperative: "19. Write the post first, the hook last".

## 4. Line length, breaks, punctuation

- One idea per line and a blank line between blocks. Paragraphs are 1 to 2 lines. Ryan's rule: "Keep paragraphs to 1-5 lines max", "Vary sentence length. Prioritize short lines".
- Denche writes short sentences with periods, even inside lowercase text: "the catch: bots don't make you good. they make you fast." Two- and three-word sentences are normal: "2 months.", "steal", "Few." (Ryan).
- **Caps for one word of emphasis.** Denche: "DATA", "SHOTS", "WHY", "ONE". Ryan: "ANY", "REAL". Never a whole line.
- **The colon is the main hinge.** "the play:", "the catch:", "what not to do:", "mine:". No semicolons. No em dashes in any post read (Ryan uses a spaced hyphen once: "Phase 1 - learning the skill").
- Emoji: Denche uses "👇" occasionally after "here's the setup". Ryan uses almost none in long posts. (Ali's voice doc still bans 👇.)

## 5. How numbers are written

- **Compact with uppercase K and M for reach.** "7.2K followers", "27M impressions", "29M+", "28.7M".
- **Exact cents for money proof.** "$7,910.64", "$2,572.33", "$5,338.31".
- **A "+" for floors.** "30+ brand deals", "50+ people", "20+ closed".
- Small counts as digits: "8 Grok Bots. 1 human.", "write 10, keep 1", "first 20 minutes", "2-10x your size".
- **Time windows next to results.** "in 68 days", "2 months", "in 7 days".
- **Percent deltas as their own fragment.** "impressions up 92%. engagements up 93%."
- **"→" for a before and after.** "0 → 9K followers".

## 6. Transitions and recurring words

- **Denche:** "the play", "the catch", "what not to do", "what changed", "the rules", "mine:", "here's the setup", "turns out", "you end up with", "you stop guessing. you start repeating what works.", "steal formats, never words", "bots pitch, I write", "messy is fine".
- **Ryan:** "Basically", "literally", "insane", "cheat code", "golden", "high ROI", "by definition", "Rinse and repeat", "Do this and you're in the top 1%.", "Bookmark this for your next post.", "btw".
- **Both name bots by job** ("researcher", "reply radar", "hook lab", "analytics coach", "post-mortem", "sponsorship hunter", "comment miner", "growth spy").

## 7. Closers

The last line is a short verdict, an order, or a reframe. Never a summary paragraph.

- **Denche reframe:**
  - "everyone studies big accounts. study them when they were small."
  - "the catch: bots don't make you good. they make you fast."
  - "you end up with a week of content built on what your niche already wants to read."
- **Denche order:**
  - "bookmark this and build 1 bot this week."
  - "pick 2. master them. then add the next one."
  - "bookmark this and come back when you make your first dollar on X."
- **Ryan verdict:**
  - "Do this and you're in the top 1%."
  - "Basically a full marketing team, in one click."
  - "Basically a hyper-intelligent specialist employee on autopilot."
  - "Rinse and repeat"

## 8. Shapes they actually use (allowed) vs. AI cadence (still banned)

They do use some contrast lines, so those shapes are allowed **only in these exact forms**:
- "the catch: X don't do A. they do B." (Denche)
- "steal formats, never words" (Denche)
- "people buy from people, not bots" (Denche)
- "Clarity > clever" (Ryan)

Still banned, because neither uses them and Ali's banlist forbids them:
- "here's the thing", "here's why X matters", "let that sink in"
- "it's not X, it's Y" with a reveal, and drama fragments ("Not luck. Process.")
- "most people miss / ignore / skip", "the real part", "the part no one talks about"
- tidy triads of abstract nouns, trailing "-ing" significance clauses, "game changer", "unlock", "leverage"

## 9. Applied to Ali (how the patterns meet his voice doc)

- Stay lowercase. Denche's lowercase style already matches Ali. Use Ryan's structure (colon promise, parenthetical subtitle, verdict close) without his Title-case.
- Keep ".." for Ali's pauses, at most 1 or 2 per post. Use Denche's period-separated fragments for proof lines.
- Use ">" section headers, "the play:" chains, "mine:" receipts with Ali's real numbers only, and "→" for cause and effect. Skip their CAPS emphasis: Ali's voice doc bans all-caps.
- Close with a Denche reframe or order, or a Ryan "basically" verdict. No follow ask, no "bookmark this" (Ali's voice doc: no CTA bolt-on), and no period on the last line (voice doc: he never ends on a period).
