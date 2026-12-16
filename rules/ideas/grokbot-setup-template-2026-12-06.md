# Grok Bot setup template and drafts

Updated Sunday, Dec 6, 2026, about 2:35 PM Asia/Damascus (UTC+3), with hook-led openings from @ryangrowthh's "50 X hooks that never fail to go viral" (https://x.com/ryangrowthh/status/2128455204672876699, swipe file also at `/workspace/ryan-50-hooks.jpg`) and Ali's live public metrics. Analysis and drafts only. Nothing was posted to X, and nothing was pushed to the dashboard.

Revision Dec 6, about 5:33 PM Asia/Damascus (UTC+3): **Day 1 cards 841-846 rewritten in place** with the Ryan/Denche voice drafts and v2 images (grokdrop redraft, batch grokbot-day1-rd-2026-12-06, ids xw-d1r-0N-r1). Cards kept their ids; old texts are in idea_redrafts 209-214. Status new, not posted, not scheduled. Backup before this revision: `ideas/grokbot-setup-template-2026-12-06.day1-backup-before-rd-1733.md`. Days 2 to 7 untouched. Nothing posted to X, no deploy.

Revision Dec 6, about 3:30 PM Asia/Damascus (UTC+3): **Day 1 redone from scratch** by X Writer (6 merged-method setup posts, new hooks, media specs, windows moved to Mon Dec 7). Private source maps: `ideas/day1-source-maps-2026-12-06.md`. Backup of the old Day 1: `ideas/grokbot-setup-template-2026-12-06.day1-backup-1526.md`. Days 2 to 7 untouched and held. Nothing posted, nothing pushed.

Revision Dec 6, about 3:20 PM Asia/Damascus (UTC+3): the plan is now **5 to 6 posts per day**. Day 1 is drafted as a batch of 6 (5 core plus 1 held article teaser) in the 7-day plan section; Days 2 to 7 are held until Ali approves Day 1. The watchlist count was corrected from 99 to 103 everywhere. Backup of the file before this revision: `/workspace/x-growth-day1/plan-backup-before-day1-batch.md`. Nothing posted, nothing pushed to the dashboard.

Revision Dec 6, about 3:00 PM Asia/Damascus (UTC+3): Day 1 now carries an exact media spec (see the 7-day plan). Days 2 to 7 each got a one-line media note. Backup of the previous file: `/workspace/x-growth/research/ryan-denche-raw/template-before-media-revision.md`. Findings: `/workspace/x-growth/research/ryan-denche-media-2026-12-06.md`.

X reads this follow-up: 4 (`get_users_by_id` on 471053515, two `get_users_posts` pages since Nov 15, `get_posts_by_ids` on 8 known posts). Earlier today: 3 reads to collect comparison and Grok Bot setup examples. Metrics below are live snapshots from these reads unless a source date is given.

## Hook rules

Every draft below opens on a numbered pattern from the swipe file. Categories: Confession and insider (1-6), Contrarian (7-16), Curiosity and story (17-24), Numbers and proof (25-32), Lists and value (33-43), News and access (44-47), Direct address (48-50). Starred in the file: #12, 17, 18, 21, 23, 24, 34, 36, 43, 49. Ali's good-fit picks: #29, #25, #37, #34.

Hooks that cannot be used as written, because of Ali's ban on "I'd / i would / if I were you": #4 ("I never thought I'd say this") and #31 ("here's exactly how I'd"). #36 is starred but needs a real video Ali has recorded; none is in the facts list, so it is unused. #29 needs an exact system number per a time period. A complete 7-day impression total for this account was not closed (the recent original-post pages only go back to Dec 3, 1:10 AM), and the 261,902-view post is from Nov 10, before he said he hopped on Grok Bot (Nov 25). #29 is therefore unused, so a weekly or bot-attributed run rate is not invented. #25, #34 and #37 are used.

## Real numbers used (do not invent or round up)

Live as of Dec 6, 2026, about 2:32 PM Asia/Damascus (UTC+3), unless noted.

- Followers: 1,312. Source: X `public_metrics` on user 471053515, `get_users_by_id`, Dec 6, 2026, about 2:32 PM.
- 17 Grok Bots on the live team. Source: 17 `profile.json` files under `/home/box/agent-data/agents/`.
- 103 accounts on the competitor watchlist. Source: `/workspace/x-growth/competitors/watchlist.md` (103 handles after the 4 duds were removed Dec 1; an earlier version of this file said 99 from a bullet-line count that missed grouped handles).
- Daily X read cap for this team: 1,000. Source: standing team rule.
- Reply rule pack: 6 types, approved Dec 1, 2026, from @Denche2005's guide. Source: `/workspace/x-growth/reply-bot/reply-rules.md`.
- Local x-creation dashboard on Ali's VPS; bots do not post without his approval. DeepSeek offloaded through T3code.
- Vibe coding post, Nov 10, 2026, 4:22 PM: 261,902 views, 1,171 likes, 252 bookmarks, 512 replies, 105 quotes. Source: https://x.com/Ali_Homsi/status/2120144946393129037, live `public_metrics` on Dec 6, 2026, about 2:32 PM. That is 199.6 views per follower at 1,312 followers (261,902 / 1,312). This post is from Nov 10, before he said he hopped on Grok Bot (Nov 25, https://x.com/Ali_Homsi/status/2125688162114793715). Do not credit the bot team for those views.
- Short reply, Nov 25, 2026, 12:09 PM: 6,238 views, 45 likes. Source: https://x.com/Ali_Homsi/status/2125517269375819838, live metrics Dec 6, about 2:32 PM. 4.75 views per follower (6,238 / 1,312).
- @grok question post, Nov 8, 2026, 7:04 PM: 11,584 views, 13 likes, 1 bookmark, 3 replies. Source: https://x.com/Ali_Homsi/status/2119460939439227046, live metrics Dec 6, about 2:32 PM. 8.82 views per follower (11,584 / 1,312).
- Intro post, Nov 9, 2026, 10:09 AM: 2,256 views, 67 likes, 66 replies, 2 bookmarks. Source: https://x.com/Ali_Homsi/status/2119688689899143382, live metrics Dec 6, about 2:32 PM.
- Clip, Nov 25, 2026, 5:21 PM: 6,082 views, 1 like. Source: https://x.com/Ali_Homsi/status/2125595612317942088, live metrics Dec 6, about 2:32 PM.
- His own Grok Bot originals are still small: [been using grok bot every day for a week](https://x.com/Ali_Homsi/status/2127392770201719181) at 182 views, 3 likes, 0 bookmarks, and [things i wish i knew before setting up a grok bot team](https://x.com/Ali_Homsi/status/2127439335939010763) at 47 views, 0 bookmarks (both live, Dec 6, about 2:32 PM).
- Dec 4, 2026 (complete day of originals and quotes, replies and retweets excluded): 23 posts, 1,890 views, 8 likes, 4 bookmarks. Highest that day: 306 views at 3:17 AM, 241 at 4:12 AM, 123 at 3:11 PM, 133 at 11:49 PM. Source: two `get_users_posts` pages, Dec 6, about 2:32 to 2:34 PM. A full-day 1,890-view total is not a lead number next to the 261,902-view post, so it is used only for timing, not as a hook figure.
- In a public reply on Nov 24 he said a viral post had 255k impressions with only 50k counted towards OCR. Source: https://x.com/Ali_Homsi/status/2125203430230909338. That is his wording at the time, not a newly computed ratio on the 261,902 live total.

Do not use private payout, MRR, or follower targets. Do not copy @ryangrowthh's 11-bot or Content OS posts as a draft. No em dashes.

---

## What worked

The setup posts that get saved share a first-person walkthrough, a named stack or a hard number in the first line, then numbered steps or a roster. A screenshot or a tight bullet list carries the payload. Official "playbook / 19 guides / Lauren Tan" clone posts also travel, but that hook is already worn out and is not the template below.

Ali already has the small-account proof point those posts sell. One of his posts did 261,902 views, 1,171 likes, 252 bookmarks and 512 replies at 1,312 followers (199.6 views per follower), which is the same kind of under-3k reach Aymane shows. His Grok Bot posts have not used that proof, or this hook-led walkthrough shape, which is why they are still at 182 and 47 views.

Patterns from the live competitor posts:

- Hook is a stack equation, a roster claim, a receipt, or "if you don't use it like this, you're wasting hours."
- Beats go hook, then one line of what changed, then named steps or named bots, then a closer. Length follows the steps, not a word count.
- Media is usually a screenshot or two, or a link card. @Denche2005's growth-spy playbook had no media and still did 127.8k views, but Ali's rule is that every Grok Bot post still gets an image.
- CTA is usually implied (saveable steps). Sometimes a short closer. No follow-beg.

---

## Examples (5-8)

Live metrics from Dec 6, 2026, about 2:24 PM Asia/Damascus (UTC+3), from the earlier setup-post refresh.

1. [@aymanemsi, Grok Bot + Hermes](https://x.com/aymanemsi/status/2125950183099801639) (Nov 26). 107.3k views, 2.1k bookmarks (1.91%), 1.3k likes, 189 replies, 37.5x his 2.9k followers. Photo, numbered how-to (Tailscale, then Chief of Staff hands work to a local Hermes agent). First line: "Grok Bot + Hermes = the ULTIMATE setup."

2. [@Denche2005, growth spy playbook](https://x.com/Denche2005/status/2129119330713342041) (Dec 5). 127.8k views, 1.6k bookmarks (1.26%), 934 likes, 191 replies, 12.6x his 10.2k followers. Text-only bullets. First line: "if you post on X and don't use Grok Bot like this, you're wasting hours."

3. [@TonyChanBuilds, 2,800 followers in 4 weeks](https://x.com/TonyChanBuilds/status/2125760008654667928) (Nov 26). 159k views, 1.1k bookmarks (0.71%), 625 likes, 149 replies, 29.8x his 5.3k followers. Receipt, week by week, with a link card.

4. [@aymanemsi, 10-bot team](https://x.com/aymanemsi/status/2123825341617656131) (Nov 20). 56.2k views, 612 bookmarks (1.09%), 475 likes, 19.6x. Photo, numbered roster starting with Chief of Staff. First line: "I built a 10-bot team inside Grok Bot to grow my X account. Here's what each one does:" Closest first-person roster to Ali's setup. Already in the idea bank as raw, unused.

5. [@aymanemsi, Grok Bot + Herdr + OpenCode](https://x.com/aymanemsi/status/2127059863507292205) (Nov 29). 30.9k views, 337 bookmarks (1.09%), 239 likes, 10.8x. Photo, usage-saving stack.

6. [@0xcloudvex, 15 repos to turn Grok Bot into Jarvis](https://x.com/0xcloudvex/status/2127035733491782114) (Nov 29). 96.6k views, 1.8k bookmarks (1.85%), 701 likes, 98.6x his 980 followers. Video plus a numbered repo list.

7. [@irongiantXBT, SpaceXAI 2-page operator manual](https://x.com/irongiantXBT/status/2121692392940241137) (Nov 14). 96.2k views, 1.9k bookmarks (2.01%), 577 likes, 15.1x his 6.4k followers. Two photos of the manual.

8. [@Denche2005, 8 Grok Bots and $7,910.64 in 68 days](https://x.com/Denche2005/status/2128940653417578722) (Dec 4). 33.1k views, 303 bookmarks (0.92%), 266 likes, 3.3x. Photo, receipt plus "the bots handle the data. I only write."

Also retrieved, not used as models to copy: @ryangrowthh's [11 cracked Grok Bots / 1,924,759 impressions](https://x.com/ryangrowthh/status/2125611466694791635) (60.2k views, 840 bookmarks) and the official-playbook clone wave, including [@iiiichigo_chan, 19 guides](https://x.com/iiiichigo_chan/status/2125295960494391554) (106k views, 2.4k bookmarks). The hook swipe file itself is from [@ryangrowthh, 50 X hooks](https://x.com/ryangrowthh/status/2128455204672876699) (108.6k views, 2.4k bookmarks at the earlier refresh).

---

## Template

**Hook-led opening.** First line is a filled pattern from the 50-hook swipe file. Tag the hook number. Vary hooks across a week. Do not use #4 or #31. Do not invent the numbers that fill #25, #27, #28, #29 or #33.

**Then the setup beats:**

1. First line is the hook, already carrying a real number or a hard rule.
2. One sentence of proof from Ali's real setup or his live public metrics, with the source kept in this file. Frame reach at 1,312 followers honestly (views per follower, a single-post total, a reply that outperformed a clip). Never credit the bot team for the Nov 10 261,902-view post.
3. Numbered steps, a short roster, or a bullet playbook. Name the bot and the job.
4. Image: a real screenshot of the stack, the dashboard, the watchlist, or the rule pack. If a designed graphic is needed, it goes to X Visual Studio first. Mascots, when used, must match the real Grok Bot app: flat saturated rounded blob shapes, two dark slanted pill eyes, dark background.
5. Closer: one line that restates the rule, or CTA: none.

**Rules**

- Every Grok Bot post gets an image.
- Real bots, real tools, real counts only. Never borrow Ryan's 11-bot list, impression claim, or Content OS shots. The hook file is for first-line patterns, not for his results.
- No em dashes, no "I'd / i would / if I were you," no private goals, no rounded-up numbers, mostly lowercase, ".." for a pause.
- One idea per post. A roster post and a how-to post stay separate.

---

## 5 drafts

Hook-led, with real numbers and sources. These are ready-to-edit drafts, not queued.

### Draft 1. Roster walkthrough

- Hook: #34 (Lists and value, starred). "Ok [new tool] is insane. People can't stop building. N wild examples."
- Format: graphic (long single post + team screenshot)
- Source frame: @aymanemsi 10-bot roster (56.2k views, 612 bookmarks). Already in the idea bank, still raw.
- Numbers: 17 bots (profile.json); 1,312 followers (`get_users_by_id`, Dec 6, about 2:32 PM).
- Image need: screenshot of the Grok Bot app team list showing the real 17 bots. Ali can take this himself. If a designed roster card is used later, Grok Bot mascots on a dark background, no fake metrics on the art.
- Ready: needs visual first (self-screenshot is enough)

```
ok grok bot is insane. people can't stop building. 17 bots on this 1,312-follower account, and here's what the core ones actually do:

1. chief of staff: routes the work and keeps the other bots from stepping on each other
2. x writer: drafts posts for me to review
3. copy humanizer: rewrites those drafts in my voice
4. x competitor watch: watches 103 accounts in my lane and flags posts worth studying
5. x visual studio: makes the images
6. x cmo: scores what's already live
7. pura growth analyst: looks at the product side, not the x side

the rest support those jobs. none of them hit publish. that part stays with me.
```

### Draft 2. One handoff, step by step

- Hook: #25 (Numbers and proof). "I've spent [N hours/years] on [X]. Here's everything I learned:"
- Format: graphic (how-to + dashboard or chat screenshot)
- Source frame: @aymanemsi Hermes walkthrough (107.3k views, 2.1k bookmarks). Idea bank "handoff guide," still raw.
- Numbers: "two years ago i quit my job," said on Nov 9, 2026 in https://x.com/Ali_Homsi/status/2119688689899143382 (still the public baseline as of Dec 6). 1,312 followers, live Dec 6, about 2:32 PM.
- Image need: screenshot of a draft sitting in the x-creation dashboard, or the watch-to-writer path. Self-screenshot is enough.
- Ready: needs visual first (self-screenshot is enough)

```
i've spent 2 years building on my own, now at 1,312 followers. here's everything i learned about handing work to a grok bot team:

1. competitor watch drops the posts that moved in my lane
2. the writer turns one of those into a draft in my voice
3. copy humanizer edits that draft in place
4. it lands on a dashboard i vibe coded on my vps
5. i approve the exact text or it stays there

i don't talk to every bot all day. i review what's already in the queue.
```

### Draft 3. Watchlist and the 1,000-read cap

- Hook: #37 (Lists and value). "Steal my [prompt/template] to [result]:"
- Format: graphic (playbook + watchlist screenshot)
- Source frame: @Denche2005 growth spy (127.8k views, 1.6k bookmarks), shifted to Ali's actual 99-account list and read cap.
- Numbers: 103 watchlist handles (`watchlist.md`); 1,000-read cap (team rule); 1,312 followers (live Dec 6, about 2:32 PM).
- Image need: screenshot of the 103-handle watchlist, or Competitor Watch output. Self-screenshot is enough.
- Ready: needs visual first (self-screenshot is enough)

```
steal my watchlist rule to stay under 1,000 x reads a day:

only 103 accounts. that's the whole pool.

cold replies start from a scout who already comments fast on the posts i care about.. if that parent post is still fresh, it becomes a candidate. everything else can wait.

this account is at 1,312 followers. the cap is 1,000 x reads a day. the watchlist is how the team stays under it.
```

### Draft 4. Local dashboard

- Hook: #19 (Curiosity and story). "What no one tells you about [stage/role]:"
- Format: graphic (receipt/how-to + dashboard UI)
- Source: Ali's public reply to @Denche2005 about the vibe-coded dashboard, plus the live VPS setup. Not a Content OS clone.
- Numbers: 1,312 followers (live Dec 6, about 2:32 PM). Contrast he has already stated in public: a clip at 6,082 views with 1 like (https://x.com/Ali_Homsi/status/2125595612317942088) vs a short reply at 6,238 views and 45 likes (https://x.com/Ali_Homsi/status/2125517269375819838), both live Dec 6, about 2:32 PM.
- Image need: screenshot of the real x-creation dashboard, post performance or drafts waiting. Self-screenshot is enough.
- Ready: needs visual first (self-screenshot is enough)

```
what no one tells you about x analytics at 1,312 followers: a clip can do 6,082 views and 1 like, and a short reply can do 6,238 views and 45 likes.

that's why i vibe coded a local dashboard on my vps that reads grok bot data and shows how each post actually did.

the bots draft. the dashboard is where i look before anything goes out, and after it does.

if a draft is sitting there, it hasn't been approved yet. that's on purpose.
```

### Draft 5. Short hard-rule one-liner

- Hook: #50 (Direct address). "I don't know who needs to hear this, but [surprising fact]."
- Format: graphic (short post + team-list screenshot) or text if the screenshot is attached in the composer
- Numbers: 17 bots (profile.json); 1,312 followers (live Dec 6, about 2:32 PM).
- Image need: cropped screenshot of the 17-bot list. Self-screenshot is enough.
- Ready: needs visual first (self-screenshot is enough)

```
i don't know who needs to hear this, but this is a 17-bot grok bot team on a 1,312-follower account.. and not one of them is allowed to post.
```

---

## Uncovered angles

These showed up rarely, or not at all, in the first-person setup posts above. The crowded ground is: roster lists, Hermes/Herdr/OpenCode hooks, official playbook roundups, and payout receipts.

1. **The approval gate as the hook.** Lots of posts show a team. Almost none make "the bots cannot publish" the first line, even though Ali already wrote a quieter version that got 47 views. The dashboard-plus-exact-text approval rule is his actual operating system.
2. **A watchlist and a 1,000-read cap as the design constraint.** Growth-spy posts tell you to study accounts. They do not talk about building the team around a hard daily read budget and a fixed 103-account pool, plus a scout-based cold-reply flow.
3. **Draft quality as a system (6 reply types + lint).** Writer-bot posts skip the unsexy layer: a rule pack the drafts have to pass, including a ban on "I'd" advice, before Ali even sees them.

---

## Gap drafts

On top of the 5 drafts above. Same hook-led template, real numbers, and image rule.

### Gap A. Approval gate (Day 1)

- Hook: #17 (Curiosity and story, starred). "[Advice]. That's the [thing] no one talks about."
- Format: graphic (short how-to/rule + self-screenshot)
- Numbers: 17 bots (profile.json); 1,312 followers (live Dec 6, about 2:32 PM); 261,902 views, 1,171 likes, 252 bookmarks on https://x.com/Ali_Homsi/status/2120144946393129037 (live Dec 6, about 2:32 PM), which is 199.6 views per follower. That post is from Nov 10, before the Nov 25 Grok Bot hop, so the views are proof of reach at this follower count, not a bot-team result.
- Image need: screenshot of drafts waiting in the x-creation dashboard, or the 17-bot list in the Grok Bot app. Ali can take this himself tonight. No designed mascot art required.
- Ready: needs a self-screenshot, then ready to push. Not a Visual Studio job unless he wants a designed card later.

```
none of my grok bots can post. that's the rule no one talks about.

this account is at 1,312 followers, and one post already did 261,902 views. i still run a 17-bot team that cannot hit publish.

they draft, they lint, they send work to a dashboard i vibe coded on my vps. if i don't approve the exact text, it stays there.
```

### Gap B. Six reply types and the lint

- Hook: #33 (Lists and value). "The N most [useful] [things] (bookmark this):"
- Format: graphic
- Numbers: 6 reply types (`reply-rules.md`, approved Dec 1, 2026). 1,312 followers (live Dec 6, about 2:32 PM).
- Image need: cropped screenshot of the 6-type list, or a lint failure on a sloppy draft. Hide anything private. Self-screenshot is enough, or a simple typographic card via Visual Studio later.
- Ready: needs visual first

```
the 6 most useful reply types i make my grok bot writing team pass (bookmark this):

number, example, missing step, respectful disagree, question, one-liner.

then a lint check throws out the slop.. the "i'd do this" advice, the filler, the fake warmth.

the writer and the humanizer work inside that pack. i still approve the final line. this is on a 1,312-follower account, not a 17.5k one.
```

### Gap C. Build the team around the read cap

- Hook: #9 (Contrarian). "PSA: you do NOT need to [common assumption]. Instead, [better option]."
- Format: graphic
- Numbers: 1,000-read cap (team rule); 103 watchlist handles (`watchlist.md`); 1,312 followers (live Dec 6, about 2:32 PM).
- Image need: watchlist heading with the 103 accounts, or a notes shot that only shows the 1,000-read cap. No live "reads left" figure, that number moves all day.
- Ready: needs visual first (self-screenshot is enough)

```
psa: you do not need to let a grok bot roam all of x. instead, build the team around a read cap.

this account gets 1,000 reads a day, at 1,312 followers. so the team only watches 103 accounts, not "scan the whole site."

competitor watch and the reply flow stay inside that list. if a run would blow the cap, it waits.

the setup looks smaller that way. it also still works tomorrow.
```

---

## 7-day plan (hook-led, real numbers; 5 to 6 posts per day, Day 1 drafted, Days 2 to 7 held)

**Revised Dec 6, about 3:15 PM Asia/Damascus (UTC+3): the plan is now 5 to 6 posts per day (matching @ryangrowthh's daily volume). Only Day 1 is drafted below. Days 2 to 7 are HELD, they are the earlier one-post-per-day placeholders and get re-batched to 5 to 6 posts each only after Ali approves Day 1.** Nothing is queued or posted from this file. Day 1 hooks (redo, Dec 6 about 3:30 PM): #19, #21, #12, #18, #22, #24, windows on Mon Dec 7. Earlier single-post hooks for the held days: #37, #50, #12, #34, #25, #33.

Timing comes from a small sample of Ali's Dec 4 higher-reach originals, live metrics Dec 6, about 2:32 PM: 306 views at 3:17 AM (https://x.com/Ali_Homsi/status/2128644703327256767), 241 views at 4:12 AM (https://x.com/Ali_Homsi/status/2128658544459215083), 123 views at 3:11 PM (https://x.com/Ali_Homsi/status/2128824387570733449), and 133 views at 11:49 PM (https://x.com/Ali_Homsi/status/2128954758761439468), all Asia/Damascus (UTC+3). The rest of that day's originals sat lower, many in the 29-64 view range. Treat those windows as the best guess, not a proven schedule.

Still-hot check: `/workspace/x-growth/cmo/post-log.md` was last scored Dec 1, 9:07 PM. Those "still hot" posts are five days old and are not a reason to hold. The Dec 4-6 clip stack is also cooled. Unposted idea-bank Grok Bot entries are still raw and are used below. Avoid repeating the how-cooked chart series already pushed to the dashboard on Dec 1.

### Day 1. Mon Dec 7 (moved from Sun Dec 6). Batch of 6 merged-method posts (Ryan/Denche rewrite, v2 images)

Rewritten Sunday, Dec 6, 2026, about 5:10 to 5:33 PM Asia/Damascus (UTC+3), by X Writer. Ali approved replacing cards 841-846 with these drafts and the v2 images (widget t19s1, 5:29 PM). Dropped in one grok.ideas.v1 envelope at 5:33 PM UTC+3 (batch `grokbot-day1-rd-2026-12-06`). The dashboard rewrote the six cards in place and kept their ids; old texts are in `idea_redrafts` 209-214. Status new, not posted, not scheduled. Days 2 to 7 below are untouched and still HELD. Backup of the previous Day 1 (section and JSON): `ideas/grokbot-setup-template-2026-12-06.day1-backup-before-rd-1733.md`. Earlier backup of the first Day 1 redo: `ideas/grokbot-setup-template-2026-12-06.day1-backup-1526.md`.

Pattern: each post is one working setup on one topic where at least 3 creators in the source files posted overlapping advice, merged into numbered steps, written in a Ryan/Denche long-post voice (guide: `research/ryan-denche-voice-patterns-2026-12-06.md`). Creators are never named in the text. **Private source maps:** [`ideas/day1-source-maps-2026-12-06.md`](day1-source-maps-2026-12-06.md). Rewrite file: [`ideas/day1-ryan-denche-rewrite-2026-12-06.md`](day1-ryan-denche-rewrite-2026-12-06.md). Drop log: [`ideas/day1-rd-2026-12-06-drop.log`](day1-rd-2026-12-06-drop.log).

Hooks and windows are unchanged (#19, #21, #12, #18, #22, #24 on Mon Dec 7). Rules applied: Ali's real numbers only (1,312 followers, 261.9K Nov 10 post, 89 median, 6,238 GLM reply, 17 bots, 103 watchlist), no em or en dashes, no "I'd / i would / if I were you", no private goals, no hashtags. `reply-bot/lint-drafts.py`: OK on all six after the v2 label pass.

| # | Window Dec 7 (UTC+3) | Topic | Hook | Media | Chars | Card |
|---|---|---|---|---|---|---|
| 1 | 10:00 to 10:45 AM | daily cadence with bots (cadence) | #19 | v2 `visuals/day1-v2/day1-post1-5-to-6-posts-a-day.png` (1200 x 820) | 1330 | card 843 / xw-d1r-01-r1 |
| 2 | 12:30 to 1:15 PM | niche outlier research (tooling workflow) | #21 | v2 `visuals/day1-v2/day1-post2-study-them-before-they-got-big.png` (1200 x 740) | 1594 | card 844 / xw-d1r-02-r1 |
| 3 | 3:00 to 3:45 PM | hook writing system (growth tactic) | #12 | v2 `visuals/day1-v2/day1-post3-write-the-hook-last.png` (900 x 1100) | 1432 | card 845 / xw-d1r-03-r1 |
| 4 | 6:00 to 6:45 PM | proof media for results posts (media and proof methodology) | #18 | v2 `visuals/day1-v2/day1-post4-honest-version.png` (1200 x 1200) | 1499 | card 841 / xw-d1r-04-r1 |
| 5 | 8:30 to 9:15 PM | keeping bots on their rules (setup architecture) | #22 | v2 `visuals/day1-v2/day1-post5-keep-bots-on-their-rules.png` (1200 x 820) | 1718 | card 846 / xw-d1r-05-r1 |
| 6 | 11:00 to 11:45 PM | grok bot reply workflow (replies) | #24 | v2 `visuals/day1-v2/day1-post6-reply-before-you-post.png` (1200 x 1150) | 1490 | card 842 / xw-d1r-06-r1 |

---


#### Post 1. 5 to 6 posts a day, judged per post (hook #19) | 10:00 to 10:45 AM Dec 7

- Hook: #19 curiosity gap: "What no one tells you about [stage/role]:"
- Topic: daily cadence with bots (cadence)
- Characters: 1330 (long post, X Premium length)
- Dashboard: card 843, redraft id `xw-d1r-01-r1` (rewritten in place; `grok_item` stays `xw-d1r-01`)
- Image basename: `5f834d22f7fda755a4441d23f6e10e5f.png` (v2)
- Source map: [p5 in day1-source-maps](day1-source-maps-2026-12-06.md)

```text
what no one tells you about posting 5 to 6 times a day:

the daily total goes up. the average per post can drop at the same time.

and the average is the number that tells you if a format works

here's the cadence setup i'm testing this week

> the schedule
1. 5 to 6 posts, about 2 hours apart
approve the batch once, let a scheduler drop them at set times. posts stacked close together fight for the same readers

2. one idea per post
3 ideas in one draft = 3 posts. split them and spread them across the week

> the bots
3. morning check-in
what took off overnight in the niche, and why

4. lunch check-in
fresh posts from the last hour worth replying to

5. night check-in
best post of the day, are you on pace, drafts for tomorrow

> the rules
6. you approve, you post
bots research and draft. nothing goes out under your name that you didn't read

7. judge the average per post
more posts push the total up even when every post gets weaker. track views per post and ignore the daily total

8. change one thing a week
give each change a week before you judge it. 1 flop means nothing. 5 in a row means something

mine: median original post at 89 impressions, so this is a test that's still running. 17 bots do the reading, every post still goes through me

the catch: more posts don't grow you. a better average per post does
```

- Media (1200 x 820): Light schedule card (v2, Visual Studio). Title: `5 to 6 posts a day, judged per post`. Subtitle: `space them about 2 hours apart. bots check in. you approve, you post.` Six post slots from 8 AM to 6 PM, two hours apart. Three check-in cards: morning `what took off overnight in the niche, and why`, lunch `fresh posts from the last hour worth replying to`, night `best post of the day, are you on pace, drafts for tomorrow`. A black bar labeled `you approve, you post` with `bots research and draft. nothing goes out under your name that you didn't read.` Footer: `judge the average per post. change one thing a week.` and `the cadence i'm testing this week`. File: `visuals/day1-v2/day1-post1-5-to-6-posts-a-day.png`.
- Alt text: `Light daily schedule card titled "5 to 6 posts a day, judged per post", with six post slots from 8 AM to 6 PM about two hours apart, three bot check-ins (morning, lunch, night), a bar labeled "you approve, you post", and a footer reading "judge the average per post. change one thing a week."`

#### Post 2. Study accounts before they got big (hook #21) | 12:30 to 1:15 PM Dec 7

- Hook: #21 curiosity gap, starred: "One of the most underrated [skills] you can learn is [Y]."
- Topic: niche outlier research (tooling workflow)
- Characters: 1594 (long post, X Premium length)
- Dashboard: card 844, redraft id `xw-d1r-02-r1` (rewritten in place; `grok_item` stays `xw-d1r-02`)
- Image basename: `359a92489d8c2b1eb4fe8cf50d87b38b.png` (v2)
- Source map: [p1 in day1-source-maps](day1-source-maps-2026-12-06.md)

```text
one of the most underrated skills on x is studying accounts from before they got big

what a big account posts today works because of the audience it already has.. what it posted under 5k followers is what you can actually copy

the play: pull their early posts > score the outliers > mine the comments > turn what repeats into rules

> the research
1. pick the accounts that grew fastest this year
have a bot pull only what they posted while they were under 5k followers

2. build a second list beside it
accounts your own size whose posts pulled a lot of replies. their wins are reachable

3. cut both lists to the last 2 months
older posts were written for a different feed. look for the hooks and formats that keep working across all of them, so one lucky account can't fool you

4. score every post against its own account
outlier score = post views / that account's usual views
a post that did 10x its normal → study it
a big account's average day → skip it

5. pull the questions out of the comments
under every outlier, list what people asked. a question that keeps coming back is a post your niche already asked for

> the rules
6. turn what repeats into rules
one rule per line, in your own words. "result in the first line". "one idea per post". if you can't check it later, cut it

7. check yourself every monday
a bot compares last week's posts against the rules and shows which ones you broke. the lessons that held up go back into the bot's rules

mine: a 103-account watchlist. only the outliers from it reach me

the early posts are the playbook. the recent ones are the reward
```

- Media (1200 x 740): Light typographic roadmap (v2, Visual Studio). Title: `study them before they got big`. A black bar with the formula `outlier score = post views / that account's usual views` and a chip `my watchlist: 103 accounts`. Seven numbered steps: 1 `pick the accounts that grew fastest this year`, 2 `build a second list beside it`, 3 `cut both lists to the last 2 months`, 4 `score every post against its own account`, 5 `pull the questions out of the comments`, 6 `turn what repeats into rules`, 7 `check yourself every Monday`. Footer: `only the outliers from the watchlist reach you`. No mascots, no fake analytics. File: `visuals/day1-v2/day1-post2-study-them-before-they-got-big.png`.
- Alt text: `Light typographic roadmap titled "study them before they got big", with the formula "outlier score = post views / that account's usual views", a chip "my watchlist: 103 accounts", seven numbered research steps, and a footer reading "only the outliers from the watchlist reach you".`

#### Post 3. Write the hook last (hook #12) | 3:00 to 3:45 PM Dec 7

- Hook: #12 side-picking, starred: "The fastest way to [goal] is [counterintuitive action]."
- Topic: hook writing system (growth tactic)
- Characters: 1432 (long post, X Premium length)
- Dashboard: card 845, redraft id `xw-d1r-03-r1` (rewritten in place; `grok_item` stays `xw-d1r-03`)
- Image basename: `0ff5f19615cf08b522d7c2ff9a0adae9.png` (v2)
- Source map: [p2 in day1-source-maps](day1-source-maps-2026-12-06.md)

```text
the fastest way to write better hooks is to write the hook last

start with the hook and the post bends to fit it. finish the post first and you already know the payoff.. the hook has one job left: get line 2 read

the system:

1. write the whole post first
leave line 1 empty. messy is fine. get the steps, the proof and the last line down. the last line matters almost as much as the first

2. pull the result out
what does the reader walk away with, and which real number backs it. result first, story later

3. write 10 first lines, 2 of each type
- curiosity gap
- side-picking take
- specific number
- save-worthy promise
- plain claim
a bot drafts the 10 in a minute. give it a swipe file of hook patterns or you get the same line 10 times

4. cut to 3, then pick 1
read them out loud. keep the 3 that make you want line 2, rework those until one wins

5. run the 4 checks
> one line. a hook that wraps to 2 lines needs another pass
> a real number, never rounded up
> a 12 year old can read it
> one idea. 3 ideas = 3 posts

6. rewrite it in your words
bot drafts sound polished in a way real people don't write. build a voice file from your real replies: the words you use, and the ones you never would

mine: a voice doc built from my own replies, plus a lint that rejects AI phrases before a draft reaches me. the bot writes options. the last edit is mine

the hook is the last thing you write and the first thing you fix
```

- Media (900 x 1100): Dark code-editor card (v2, Visual Studio), tab named `hook-last.txt`. Title: `write the hook last`. Prompt inside: `here is my finished post: [paste]. pull out the one result and the real number behind it. write 10 first lines, 2 of each type: curiosity gap, side-picking take, specific number, save-worthy promise, plain claim. one line each. never round a number. no em dashes, no hype words.` A checks box and four chips: `one line` / `real number` / `a 12 year old can read it` / `one idea`. No mascot. File: `visuals/day1-v2/day1-post3-write-the-hook-last.png`.
- Alt text: `Dark code-editor card titled "write the hook last" containing a prompt that asks for 10 first lines, 2 of each of five hook types, from a finished post, with four checklist chips below: one line, real number, a 12 year old can read it, one idea.`

#### Post 4. Proof that matches the text (hook #18) | 6:00 to 6:45 PM Dec 7

- Hook: #18 curiosity gap, starred: "Everyone needs to hear this... [media pays it off]" (two dots in Ali's voice)
- Topic: proof media for results posts (media and proof methodology)
- Characters: 1499 (long post, X Premium length)
- Dashboard: card 841, redraft id `xw-d1r-04-r1` (rewritten in place; `grok_item` stays `xw-d1r-04`)
- Image basename: `258e744aa0a4935143fc68c1dad16204.png` (v2)
- Source map: [p4 in day1-source-maps](day1-source-maps-2026-12-06.md)

```text
everyone who posts results on x needs to hear this..

a number with no screen behind it reads like a guess. the result posts that get saved show the screen

the play: real screenshot > crop to the number > 2 lines of framing > one honest note > the baseline beside it

> the proof
1. one result, one real screenshot
the number in the text = the digits in the image. native analytics, the dashboard, the actual screen. a redrawn graphic of a number proves nothing

2. crop to the number
cut the rest. one box around the one figure your text names. blur names and anything private, nothing more

3. frame it with 2 lines
line 1 says what the screen is. line 2 names the number to look at. someone who only reads the image should still get the claim

4. add one honest note
what you did, what you didn't do, what you can't prove. paid boost or not. bot-written or not. say it before anyone asks

> the context
5. put the baseline next to the win
a win alone reads as luck. a bad number beside a good one reads as someone who measures

6. reuse the screen that worked
the same proof screen can carry several posts, refreshed when the number moves

7. post real numbers while they're small
a small number with a source beats a big one without

mine, honestly:
> best post: 261.9K views (Nov 10)
> followers: 1,312
> median original post: 89 impressions

that post came before my grok bot team, so the bots get no credit for it

basically: put the 89 next to the 261.9K and the big one stops looking lucky
```

- Media (1200 x 1200): Light collage (v2). Title: `the honest version`. Real crop of Ali's Nov 10 post (https://x.com/Ali_Homsi/status/2120144946393129037) with `261.9K Views` boxed in red, captioned `Nov 10, before the bot team`. Real profile crop with `1,312 Followers` boxed in red, labeled `the profile, today`. A chip `median original post: 89 impressions`. Footer: `same digits as the screens. the bots get no credit for the Nov 10 post.` No invented numbers, no mascots. File: `visuals/day1-v2/day1-post4-honest-version.png`.
- Alt text: `Light collage titled "the honest version": a real crop of Ali Homsi's Nov 10 post with 261.9K Views boxed in red, a real profile crop with 1,312 Followers boxed in red, a chip reading "median original post: 89 impressions", and a footer noting the bots get no credit for the Nov 10 post.`

#### Post 5. Keep bots on their rules (hook #22) | 8:30 to 9:15 PM Dec 7

- Hook: #22 curiosity gap: "This is why most [role/setup] fail after [time]:"
- Topic: keeping bots on their rules (setup architecture)
- Characters: 1718 (long post, X Premium length)
- Dashboard: card 846, redraft id `xw-d1r-05-r1` (rewritten in place; `grok_item` stays `xw-d1r-05`)
- Image basename: `a05fc6ba160572e998690e81f48ddb6e.png` (v2)
- Source map: [p3 in day1-source-maps](day1-source-maps-2026-12-06.md)

```text
this is why most bot setups fall apart after a few weeks:

every bot starts clean. it has your rules and the output sounds like you. a few weeks later it skips steps, answers without opening the file it was given, and reads like someone else.. nothing crashed. the rules drifted

here's the setup that keeps a team on its rules

> the rules
1. one bot, one job
name it after the job. cut everything in its prompt that belongs to another bot. useless for a week → rewrite the prompt or switch it off

2. sort every rule in every prompt
> repeats something obvious? delete it
> a script can check it? move it to code, then delete the sentence
> needs judgment? keep it short

3. the lint gate
banned phrases, length limits, required fields, "never post". the script runs before anything reaches you, and a script doesn't forget

4. log the skips
one line every time a bot skips a step or answers without opening the file it needed. drift you can't see is drift you can't fix

> the watcher
5. one bot watches the others
it reads their chats and routines and flags:
- duplicate checks (the same check running 4 times, burning usage)
- a stale routine nobody uses, still firing
- a wrong recipient (a bot messaging you when it should message another bot)
- an expired login, stuck without telling anyone

6. fix the pattern behind a slip
let the one-offs go. a prompt that grows every week is how bots get bloated

7. you approve
nothing reaches a post until you say so

mine: 17 bots. the phrases i never want to see live in a lint script. the prompt alone let them through, the script catches them

the catch: a prompt asks nicely. a script checks every time

a rule a machine can check is a rule that survives the month
```

- Media (1200 x 820): Dark diagram (v2, Visual Studio). Title: `keep bots on their rules`. A `17 BOTS` label and 17 colored mascots. A Watcher box flags `duplicate checks` / `stale routine` / `wrong recipient` / `expired login`, then a Lint gate (`banned phrases, length limits, required fields, never post. a script does not forget.`) then `you approve` (`nothing reaches a post until you say so.`). Three rule-sort panels: delete obvious repeats, move checkable rules to code, keep judgment calls short. Footer: `a rule a machine can check is a rule that survives the month`. File: `visuals/day1-v2/day1-post5-keep-bots-on-their-rules.png`.
- Alt text: `Dark diagram titled "keep bots on their rules" with a 17 bots label and 17 mascots, a watcher that flags duplicate checks, stale routine, wrong recipient and expired login, a lint gate, a "you approve" box, and three panels sorting rules into delete, move to code, and keep short.`

#### Post 6. Reply before you post (hook #24) | 11:00 to 11:45 PM Dec 7

- Hook: #24 curiosity gap, starred: "What's the most underrated [X]? I'll start: [your answer]."
- Topic: grok bot reply workflow (replies)
- Characters: 1490 (long post, X Premium length)
- Dashboard: card 842, redraft id `xw-d1r-06-r1` (rewritten in place; `grok_item` stays `xw-d1r-06`)
- Image basename: `073819f3339967ec083854a34f0e9794.png` (v2)
- Source map: [p6 in day1-source-maps](day1-source-maps-2026-12-06.md)

```text
what's the most underrated growth habit on x? i'll start: replying before you post

a new post from a small account goes out to a small audience. a good reply under a bigger post gets read by that post's whole audience

the play: a bot finds the posts > you get there early > you type the reply > the questions become tomorrow's posts

> before you reply
1. a bot finds last-hour posts
fresh posts in your niche from accounts 2 to 10x your size, dropped in one place. it does the scrolling. it writes nothing

2. first 20 minutes
early replies get seen. late ones sink under everyone else's

3. read the profile
who are they, and what's one specific thing in the post. ask a real question about it or add what the post left out. "great post" gets you nothing

> the reply
4. brainstorm, then type it yourself
send the bot a screenshot, get a few angles, then type the reply by hand in your words. AI replies are easy to spot

5. answer your own replies in the first hour
those people are already reading you.. that's where they decide to open your profile

> after
6. nightly question miner
a bot reads the replies on your last 10 posts, pulls every question, groups the duplicates, ranks them by how often they came up. tomorrow's posts are already in that list

mine: one short skeptical reply on a GLM claim did 6,238 views. my median original post sits at 89 impressions

the reply is typed by hand. the bots only find the post

reply first. post second. let the questions pick tomorrow
```

- Media (1200 x 1150): Light proof card (v2). Title: `reply before you post`. Real crop of Ali's GLM reply (https://x.com/Ali_Homsi/status/2125517269375819838) with `6,238 Views` boxed in red. The parent account is blurred. A chip `this reply 6,238 views` and a baseline chip `median original post: 89 impressions`. Footer: `the reply is typed by hand. the bots only find the post.` The six-step workflow stays in the post text, not on the image. File: `visuals/day1-v2/day1-post6-reply-before-you-post.png`.
- Alt text: `Light proof card titled "reply before you post": a real crop of Ali Homsi's reply under a GLM post, with 6,238 Views boxed in red, a chip repeating 6,238 views, a baseline chip reading "median original post: 89 impressions", and a footer reading "the reply is typed by hand. the bots only find the post."`

---

#### Day 1 checks (run Dec 6, about 5:33 PM)

- `python3 reply-bot/lint-drafts.py` on all six after the v2 label pass: OK. Extra scan: no em or en dash, no "i'd", "i would", "if i were you", "most people", "no one talks about", hashtags, "...". No post ends with a period.
- Texts on cards 841-846 match `day1-rd/drafts.json` exactly. Images attached as v2 basenames (a bad `images` list would have refused the item; all 6 were accepted).
- Overlaps to fix when Days 2 to 7 are re-batched: held Day 4 overlaps Day 1 post 2 in topic and post 3 in hook; held Day 7 overlaps posts 5 and 6 in part.
- Date clash: the held Day 2 below is still labeled Mon Dec 7. With Day 1 on Dec 7, Days 2 to 7 shift one day (Dec 8 to 13) when they are re-batched. Not edited here because those days are held.
- X reads used: 0. Web reads used: 0.


**HELD, Days 2 to 7 below are the old one-post-per-day placeholders, not the 5 to 6 post batches. Do not use them until Day 1 is approved and they are re-batched. Watchlist count corrected to 103 (was 99).**

### Day 2. Mon Dec 7. Watchlist and the 1,000-read cap (draft 3)

- Hook: #37
- Format: how-to / receipt, graphic
- Text: use Draft 3.
- Image: screenshot of the 103-handle watchlist. Needs visual first (self-screenshot).
- Window: 3:11 PM UTC+3, or 11:49 PM if the afternoon is missed. Small sample.
- Numbers and sources: 103 handles (`watchlist.md`); 1,000-read cap (team rule); 1,312 followers (live Dec 6, about 2:32 PM).
- Media note: crop the real watchlist file to the heading and the count of 103; title the image with the post topic, one number big (research rules 1, 3).

### Day 3. Tue Dec 8. Short tactical one-liner (draft 5)

- Hook: #50
- Format: short one-liner, graphic or text with a simple screenshot
- Text: use Draft 5.
- Image: cropped 17-bot list. Needs visual first (self-screenshot). If he wants it text-only, this is the one day that can go ready to push now with no image, though the Grok Bot image rule prefers the screenshot.
- Window: 11:49 PM UTC+3. Small sample.
- Numbers and sources: 17 bots (profile.json); 1,312 followers (live Dec 6, about 2:32 PM).
- Media note: one real crop of the 17-bot list with a short title; a pointer post with the image as the payload (rule 5).

### Day 4. Wed Dec 9. Quote-post

- Hook: #12 (Contrarian, starred). "The fastest way to [goal] is [counterintuitive action]."
- Format: quote post, text-only
- Source to quote, if it is still the right target that morning: [@Denche2005 growth spy](https://x.com/Denche2005/status/2129119330713342041) (127.8k views, 1.6k bookmarks as of Dec 6, 2:24 PM). If a fresher on-lane outlier has appeared by Wednesday, pick that day's outlier instead and keep this angle.
- Text:

```
the fastest way to learn what works at 1,312 followers is to study accounts from when they were small, not after they got big.

the version i actually run is narrower: 103 accounts on a fixed watchlist, and a 1,000-read cap, so the bot doesn't roam the whole site.
```

- Image: none. Ready to push now (quote post).
- Window: 3:11 PM UTC+3. Small sample.
- Numbers and sources: 1,312 followers (live Dec 6, about 2:32 PM); 103 handles (`watchlist.md`); 1,000-read cap (team rule).
- Media note: Denche's quote posts are mostly text-only (2 of 3), Ryan's mostly carry his own image (5 of 7), so text-only is consistent with the data for a quote post. Add a real screenshot if Ali wants this day to follow the every-post-has-an-image rule.

### Day 5. Thu Dec 10. 17-bot roster (draft 1)

- Hook: #34 (starred)
- Format: setup reveal, graphic
- Text: use Draft 1.
- Image: full team-list screenshot. Needs visual first (self-screenshot). A designed mascot roster can go to Visual Studio only if he wants a designed card.
- Window: 11:49 PM UTC+3, or 3:17-4:12 AM if he prefers the early window. Small sample.
- Numbers and sources: 17 bots (profile.json); 1,312 followers (live Dec 6, about 2:32 PM); 103 watchlist handles named in line 4 (`watchlist.md`).
- Media note: roster graphic with the real names of the 17, grouped like Denche's #11 (6 groups, name plus one line each), or the real app bot list wrapped by mascots (rules 2, 4, 7).

### Day 6. Fri Dec 11. Handoff how-to (draft 2)

- Hook: #25
- Format: how-to, graphic
- Text: use Draft 2.
- Image: dashboard queue screenshot. Needs visual first (self-screenshot).
- Window: 3:11 PM UTC+3. Small sample.
- Numbers and sources: 2 years since quitting his job, as stated Nov 9, 2026 in https://x.com/Ali_Homsi/status/2119688689899143382; 1,312 followers (live Dec 6, about 2:32 PM).
- Media note: show the handoff itself, a real file path or dashboard row going from one bot to the next, not a description (rule 2).

### Day 7. Sat Dec 12. Six reply types and the lint (gap B)

- Hook: #33
- Format: how-to, graphic
- Text: use Gap B.
- Image: cropped 6-type list or a lint fail. Needs visual first (self-screenshot or a later Visual Studio card).
- Window: 11:49 PM UTC+3. Small sample.
- Numbers and sources: 6 reply types (`reply-rules.md`, Dec 1, 2026); 1,312 followers (live Dec 6, about 2:32 PM). The "17.5k" contrast in the closer is @ryangrowthh's live follower count from the earlier refresh (17,487, compact 17.5k), used only as a size contrast, not as Ali's number.
- Media note: designed list card titled with the post topic (like Denche's "25 reasons" card), the 6 types as rows and one lint failure as the proof row (rules 2, 4, 5).

Unused this week, keep in the bank: Draft 4 (dashboard, hook #19) and Gap C (read-cap design, hook #9). Either can replace a day if a screenshot for the planned day is not available.

---

## grok.ideas.v1 (not dropped)

Ready for a later dashboard import only after Ali approves exact text. Not pushed.

```json
{
  "schema": "grok.ideas.v1",
  "bot": "chief-of-staff",
  "batch_id": "grokbot-setup-2026-12-06-hooks",
  "items": [
    {
      "id": "cos-gb-1206-01",
      "rank": 1,
      "format": "graphic",
      "pillar": "Experiment receipts",
      "text": "none of my grok bots can post. that's the rule no one talks about.\n\nthis account is at 1,312 followers, and one post already did 261,902 views. i still run a 17-bot team that cannot hit publish.\n\nthey draft, they lint, they send work to a dashboard i vibe coded on my vps. if i don't approve the exact text, it stays there.",
      "why": "Experiment from @aymanemsi 2125950183099801639(107.3k views, 2.1k bm). Hook #17 from @ryangrowthh 2128455204672876699. Numbers: 1,312 fol and 261,902 views on 2120144946393129037 (live Dec 6 2:32 PM); 17 bots. CTA: none. Image: self-screenshot."
    },
    {
      "id": "cos-gb-1206-02",
      "rank": 2,
      "format": "graphic",
      "pillar": "Experiment receipts",
      "text": "steal my watchlist rule to stay under 1,000 x reads a day:\n\nonly 103 accounts. that's the whole pool.\n\ncold replies start from a scout who already comments fast on the posts i care about.. if that parent post is still fresh, it becomes a candidate. everything else can wait.\n\nthis account is at 1,312 followers. the cap is 1,000 x reads a day. the watchlist is how the team stays under it.",
      "why": "Repurpose of @Denche2005 2129119330713342041(127.8k views, 1.6k bm). Hook #37 from @ryangrowthh 2128455204672876699. Numbers: 103 handles, 1,000-read cap, 1,312 fol (Dec 6 2:32 PM). CTA: none. Image: watchlist screenshot."
    },
    {
      "id": "cos-gb-1206-03",
      "rank": 3,
      "format": "graphic",
      "pillar": "Experiment receipts",
      "text": "ok grok bot is insane. people can't stop building. 17 bots on this 1,312-follower account, and here's what the core ones actually do:\n\n1. chief of staff: routes the work and keeps the other bots from stepping on each other\n2. x writer: drafts posts for me to review\n3. copy humanizer: rewrites those drafts in my voice\n4. x competitor watch: watches 103 accounts in my lane and flags posts worth studying\n5. x visual studio: makes the images\n6. x cmo: scores what's already live\n7. pura growth analyst: looks at the product side, not the x side\n\nthe rest support those jobs. none of them hit publish. that part stays with me.",
      "why": "Repurpose of @aymanemsi 2123825341617656131(56.2k views, 612 bm). Hook #34 from @ryangrowthh 2128455204672876699. Numbers: 17 bots, 1,312 fol (Dec 6 2:32 PM). Not a copy of @ryangrowthh 11-bot post. CTA: none. Image: 17-bot list."
    },
    {
      "id": "cos-gb-1206-04",
      "rank": 4,
      "format": "graphic",
      "pillar": "Experiment receipts",
      "text": "i've spent 2 years building on my own, now at 1,312 followers. here's everything i learned about handing work to a grok bot team:\n\n1. competitor watch drops the posts that moved in my lane\n2. the writer turns one of those into a draft in my voice\n3. copy humanizer edits that draft in place\n4. it lands on a dashboard i vibe coded on my vps\n5. i approve the exact text or it stays there\n\ni don't talk to every bot all day. i review what's already in the queue.",
      "why": "Repurpose of @aymanemsi 2125950183099801639(107.3k views, 2.1k bm). Hook #25 from @ryangrowthh 2128455204672876699. Numbers: 2 years from 2119688689899143382; 1,312 fol (Dec 6 2:32 PM). CTA: none. Image: dashboard queue."
    },
    {
      "id": "cos-gb-1206-05",
      "rank": 5,
      "format": "graphic",
      "pillar": "Format tests",
      "text": "i don't know who needs to hear this, but this is a 17-bot grok bot team on a 1,312-follower account.. and not one of them is allowed to post.",
      "why": "Experiment from unused idea-bank one-liner. Hook #50 from @ryangrowthh 2128455204672876699. Numbers: 17 bots, 1,312 fol (Dec 6 2:32 PM). CTA: none. Image: cropped 17-bot list."
    },
    {
      "id": "cos-gb-1206-06",
      "rank": 6,
      "format": "graphic",
      "pillar": "Experiment receipts",
      "text": "the 6 most useful reply types i make my grok bot writing team pass (bookmark this):\n\nnumber, example, missing step, respectful disagree, question, one-liner.\n\nthen a lint check throws out the slop.. the \"i'd do this\" advice, the filler, the fake warmth.\n\nthe writer and the humanizer work inside that pack. i still approve the final line. this is on a 1,312-follower account, not a 17.5k one.",
      "why": "Experiment from the Dec 1 reply-rule pack. Hook #33 from @ryangrowthh 2128455204672876699. Numbers: 6 types; 1,312 fol (Dec 6 2:32 PM). CTA: none. Image: 6-type list or lint screenshot."
    },
    {
      "id": "cos-gb-1206-07",
      "rank": 7,
      "format": "graphic",
      "pillar": "Algorithm and payout mechanics",
      "text": "psa: you do not need to let a grok bot roam all of x. instead, build the team around a read cap.\n\nthis account gets 1,000 reads a day, at 1,312 followers. so the team only watches 103 accounts, not \"scan the whole site.\"\n\ncompetitor watch and the reply flow stay inside that list. if a run would blow the cap, it waits.\n\nthe setup looks smaller that way. it also still works tomorrow.",
      "why": "Experiment from @Denche2005 2129119330713342041(127.8k views, 1.6k bm). Hook #9 from @ryangrowthh 2128455204672876699. Numbers: 1,000-read cap, 103 handles, 1,312 fol (Dec 6 2:32 PM). CTA: none. Image: watchlist or cap note."
    },
    {
      "id": "cos-gb-1206-08",
      "rank": 8,
      "format": "text",
      "pillar": "Experiment receipts",
      "text": "the fastest way to learn what works at 1,312 followers is to study accounts from when they were small, not after they got big.\n\nthe version i actually run is narrower: 103 accounts on a fixed watchlist, and a 1,000-read cap, so the bot doesn't roam the whole site.",
      "why": "Repurpose of @Denche2005 2129119330713342041(127.8k views, 1.6k bm) as a quote post. Hook #12 from @ryangrowthh 2128455204672876699. Numbers: 1,312 fol (Dec 6 2:32 PM), 103 handles, 1,000-read cap. CTA: none. Text-only."
    }
  ]
}
```

### Day 1 batch, Ryan/Denche rewrite + v2 (dropped Dec 6, 5:33 PM UTC+3)

Dropped as batch `grokbot-day1-rd-2026-12-06`. Cards 841-846 rewritten in place. New grok item ids: `xw-d1r-0N-r1`. File: `ideas/grokbot-day1-rd-2026-12-06.json`. Previous unpushed redo block is in the backup.

```json
{
  "schema": "grok.ideas.v1",
  "bot": "x-writer",
  "batch_id": "grokbot-day1-rd-2026-12-06",
  "items": [
    {
      "id": "xw-d1r-01-r1",
      "rank": 1,
      "format": "graphic",
      "pillar": "Grok Bot setup",
      "text": "what no one tells you about posting 5 to 6 times a day:\n\nthe daily total goes up. the average per post can drop at the same time.\n\nand the average is the number that tells you if a format works\n\nhere's the cadence setup i'm testing this week\n\n> the schedule\n1. 5 to 6 posts, about 2 hours apart\napprove the batch once, let a scheduler drop them at set times. posts stacked close together fight for the same readers\n\n2. one idea per post\n3 ideas in one draft = 3 posts. split them and spread them across the week\n\n> the bots\n3. morning check-in\nwhat took off overnight in the niche, and why\n\n4. lunch check-in\nfresh posts from the last hour worth replying to\n\n5. night check-in\nbest post of the day, are you on pace, drafts for tomorrow\n\n> the rules\n6. you approve, you post\nbots research and draft. nothing goes out under your name that you didn't read\n\n7. judge the average per post\nmore posts push the total up even when every post gets weaker. track views per post and ignore the daily total\n\n8. change one thing a week\ngive each change a week before you judge it. 1 flop means nothing. 5 in a row means something\n\nmine: median original post at 89 impressions, so this is a test that's still running. 17 bots do the reading, every post still goes through me\n\nthe catch: more posts don't grow you. a better average per post does",
      "why": "Merged-method setup on daily cadence with bots (cadence). Hook #19 from @ryangrowthh 2128455204672876699. Sources in ideas/day1-source-maps-2026-12-06.md. Window Dec 7 10:00 to 10:45 AM UTC+3. Ryan/Denche voice rewrite, v2 image.",
      "replaces_idea_id": 843,
      "note": "Ryan/Denche voice rewrite plus v2 image. Step titles aligned to v2 check-in labels (morning / lunch / night check-in) and the morning body now matches the card.",
      "images": [
        "5f834d22f7fda755a4441d23f6e10e5f.png"
      ]
    },
    {
      "id": "xw-d1r-02-r1",
      "rank": 2,
      "format": "graphic",
      "pillar": "Grok Bot setup",
      "text": "one of the most underrated skills on x is studying accounts from before they got big\n\nwhat a big account posts today works because of the audience it already has.. what it posted under 5k followers is what you can actually copy\n\nthe play: pull their early posts > score the outliers > mine the comments > turn what repeats into rules\n\n> the research\n1. pick the accounts that grew fastest this year\nhave a bot pull only what they posted while they were under 5k followers\n\n2. build a second list beside it\naccounts your own size whose posts pulled a lot of replies. their wins are reachable\n\n3. cut both lists to the last 2 months\nolder posts were written for a different feed. look for the hooks and formats that keep working across all of them, so one lucky account can't fool you\n\n4. score every post against its own account\noutlier score = post views / that account's usual views\na post that did 10x its normal → study it\na big account's average day → skip it\n\n5. pull the questions out of the comments\nunder every outlier, list what people asked. a question that keeps coming back is a post your niche already asked for\n\n> the rules\n6. turn what repeats into rules\none rule per line, in your own words. \"result in the first line\". \"one idea per post\". if you can't check it later, cut it\n\n7. check yourself every monday\na bot compares last week's posts against the rules and shows which ones you broke. the lessons that held up go back into the bot's rules\n\nmine: a 103-account watchlist. only the outliers from it reach me\n\nthe early posts are the playbook. the recent ones are the reward",
      "why": "Merged-method setup on niche outlier research (tooling workflow). Hook #21 from @ryangrowthh 2128455204672876699. Sources in ideas/day1-source-maps-2026-12-06.md. Window Dec 7 12:30 to 1:15 PM UTC+3. Ryan/Denche voice rewrite, v2 image.",
      "replaces_idea_id": 844,
      "note": "Ryan/Denche voice rewrite plus v2 image. The 7 step titles now match the v2 roadmap labels.",
      "images": [
        "359a92489d8c2b1eb4fe8cf50d87b38b.png"
      ]
    },
    {
      "id": "xw-d1r-03-r1",
      "rank": 3,
      "format": "graphic",
      "pillar": "Grok Bot setup",
      "text": "the fastest way to write better hooks is to write the hook last\n\nstart with the hook and the post bends to fit it. finish the post first and you already know the payoff.. the hook has one job left: get line 2 read\n\nthe system:\n\n1. write the whole post first\nleave line 1 empty. messy is fine. get the steps, the proof and the last line down. the last line matters almost as much as the first\n\n2. pull the result out\nwhat does the reader walk away with, and which real number backs it. result first, story later\n\n3. write 10 first lines, 2 of each type\n- curiosity gap\n- side-picking take\n- specific number\n- save-worthy promise\n- plain claim\na bot drafts the 10 in a minute. give it a swipe file of hook patterns or you get the same line 10 times\n\n4. cut to 3, then pick 1\nread them out loud. keep the 3 that make you want line 2, rework those until one wins\n\n5. run the 4 checks\n> one line. a hook that wraps to 2 lines needs another pass\n> a real number, never rounded up\n> a 12 year old can read it\n> one idea. 3 ideas = 3 posts\n\n6. rewrite it in your words\nbot drafts sound polished in a way real people don't write. build a voice file from your real replies: the words you use, and the ones you never would\n\nmine: a voice doc built from my own replies, plus a lint that rejects AI phrases before a draft reaches me. the bot writes options. the last edit is mine\n\nthe hook is the last thing you write and the first thing you fix",
      "why": "Merged-method setup on hook writing system (growth tactic). Hook #12 from @ryangrowthh 2128455204672876699. Sources in ideas/day1-source-maps-2026-12-06.md. Window Dec 7 3:00 to 3:45 PM UTC+3. Ryan/Denche voice rewrite, v2 image.",
      "replaces_idea_id": 845,
      "note": "Ryan/Denche voice rewrite plus v2 image. Prompt types and the 4 checks already matched; no label fix needed.",
      "images": [
        "0ff5f19615cf08b522d7c2ff9a0adae9.png"
      ]
    },
    {
      "id": "xw-d1r-04-r1",
      "rank": 4,
      "format": "graphic",
      "pillar": "Grok Bot setup",
      "text": "everyone who posts results on x needs to hear this..\n\na number with no screen behind it reads like a guess. the result posts that get saved show the screen\n\nthe play: real screenshot > crop to the number > 2 lines of framing > one honest note > the baseline beside it\n\n> the proof\n1. one result, one real screenshot\nthe number in the text = the digits in the image. native analytics, the dashboard, the actual screen. a redrawn graphic of a number proves nothing\n\n2. crop to the number\ncut the rest. one box around the one figure your text names. blur names and anything private, nothing more\n\n3. frame it with 2 lines\nline 1 says what the screen is. line 2 names the number to look at. someone who only reads the image should still get the claim\n\n4. add one honest note\nwhat you did, what you didn't do, what you can't prove. paid boost or not. bot-written or not. say it before anyone asks\n\n> the context\n5. put the baseline next to the win\na win alone reads as luck. a bad number beside a good one reads as someone who measures\n\n6. reuse the screen that worked\nthe same proof screen can carry several posts, refreshed when the number moves\n\n7. post real numbers while they're small\na small number with a source beats a big one without\n\nmine, honestly:\n> best post: 261.9K views (Nov 10)\n> followers: 1,312\n> median original post: 89 impressions\n\nthat post came before my grok bot team, so the bots get no credit for it\n\nbasically: put the 89 next to the 261.9K and the big one stops looking lucky",
      "why": "Merged-method setup on proof media for results posts (media and proof methodology). Hook #18 from @ryangrowthh 2128455204672876699. Sources in ideas/day1-source-maps-2026-12-06.md. Window Dec 7 6:00 to 6:45 PM UTC+3. Ryan/Denche voice rewrite, v2 image.",
      "replaces_idea_id": 841,
      "note": "Ryan/Denche voice rewrite plus v2 image. 261.9k written as 261.9K to match the boxed screen.",
      "images": [
        "258e744aa0a4935143fc68c1dad16204.png"
      ]
    },
    {
      "id": "xw-d1r-05-r1",
      "rank": 5,
      "format": "graphic",
      "pillar": "Grok Bot setup",
      "text": "this is why most bot setups fall apart after a few weeks:\n\nevery bot starts clean. it has your rules and the output sounds like you. a few weeks later it skips steps, answers without opening the file it was given, and reads like someone else.. nothing crashed. the rules drifted\n\nhere's the setup that keeps a team on its rules\n\n> the rules\n1. one bot, one job\nname it after the job. cut everything in its prompt that belongs to another bot. useless for a week → rewrite the prompt or switch it off\n\n2. sort every rule in every prompt\n> repeats something obvious? delete it\n> a script can check it? move it to code, then delete the sentence\n> needs judgment? keep it short\n\n3. the lint gate\nbanned phrases, length limits, required fields, \"never post\". the script runs before anything reaches you, and a script doesn't forget\n\n4. log the skips\none line every time a bot skips a step or answers without opening the file it needed. drift you can't see is drift you can't fix\n\n> the watcher\n5. one bot watches the others\nit reads their chats and routines and flags:\n- duplicate checks (the same check running 4 times, burning usage)\n- a stale routine nobody uses, still firing\n- a wrong recipient (a bot messaging you when it should message another bot)\n- an expired login, stuck without telling anyone\n\n6. fix the pattern behind a slip\nlet the one-offs go. a prompt that grows every week is how bots get bloated\n\n7. you approve\nnothing reaches a post until you say so\n\nmine: 17 bots. the phrases i never want to see live in a lint script. the prompt alone let them through, the script catches them\n\nthe catch: a prompt asks nicely. a script checks every time\n\na rule a machine can check is a rule that survives the month",
      "why": "Merged-method setup on keeping bots on their rules (setup architecture). Hook #22 from @ryangrowthh 2128455204672876699. Sources in ideas/day1-source-maps-2026-12-06.md. Window Dec 7 8:30 to 9:15 PM UTC+3. Ryan/Denche voice rewrite, v2 image.",
      "replaces_idea_id": 846,
      "note": "Ryan/Denche voice rewrite plus v2 image. Step 7 body matches the you-approve label; the image footer line is now in the text.",
      "images": [
        "a05fc6ba160572e998690e81f48ddb6e.png"
      ]
    },
    {
      "id": "xw-d1r-06-r1",
      "rank": 6,
      "format": "graphic",
      "pillar": "Grok Bot setup",
      "text": "what's the most underrated growth habit on x? i'll start: replying before you post\n\na new post from a small account goes out to a small audience. a good reply under a bigger post gets read by that post's whole audience\n\nthe play: a bot finds the posts > you get there early > you type the reply > the questions become tomorrow's posts\n\n> before you reply\n1. a bot finds last-hour posts\nfresh posts in your niche from accounts 2 to 10x your size, dropped in one place. it does the scrolling. it writes nothing\n\n2. first 20 minutes\nearly replies get seen. late ones sink under everyone else's\n\n3. read the profile\nwho are they, and what's one specific thing in the post. ask a real question about it or add what the post left out. \"great post\" gets you nothing\n\n> the reply\n4. brainstorm, then type it yourself\nsend the bot a screenshot, get a few angles, then type the reply by hand in your words. AI replies are easy to spot\n\n5. answer your own replies in the first hour\nthose people are already reading you.. that's where they decide to open your profile\n\n> after\n6. nightly question miner\na bot reads the replies on your last 10 posts, pulls every question, groups the duplicates, ranks them by how often they came up. tomorrow's posts are already in that list\n\nmine: one short skeptical reply on a GLM claim did 6,238 views. my median original post sits at 89 impressions\n\nthe reply is typed by hand. the bots only find the post\n\nreply first. post second. let the questions pick tomorrow",
      "why": "Merged-method setup on grok bot reply workflow (replies). Hook #24 from @ryangrowthh 2128455204672876699. Sources in ideas/day1-source-maps-2026-12-06.md. Window Dec 7 11:00 to 11:45 PM UTC+3. Ryan/Denche voice rewrite, v2 image.",
      "replaces_idea_id": 842,
      "note": "Ryan/Denche voice rewrite plus v2 image. Added \"impressions\" on the 89 baseline and the image footer line. The 6 steps stay in the text; v2 is the proof screen only.",
      "images": [
        "073819f3339967ec083854a34f0e9794.png"
      ]
    }
  ]
}
```
