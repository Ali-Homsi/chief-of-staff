# Bot team plan for Ali

Internal planning note only. Do not post this, do not change Ali's live X profile, and do not start or install any of these bots until Ali confirms the roster. The content OS / content-pillars work stays parked. This file does not change brand-brief.md, icp-positioning.md, niche-research.md, content-pillars.md, strategy-notes.md, or digests/.

Audience and constraints used in every adapted prompt below:
- Public positioning: the X growth hacks guy for small creators under 5k followers.
- Private goals (follower and payout targets) never appear in hooks, bios, pins, or any public copy.
- Posting rule: only Ali-approved content, posted exactly as approved via X Poster's queue. Bots never post, reply, DM, or quote on their own.
- No em dashes in any draft or working file.

Sources fetched for this plan (built-in free X public reads only):
1. https://x.com/ducksays/status/2114489030624571710 (CMO setup)
2. https://x.com/ducksays/status/2124167863606862104 (COO bot)
3. https://x.com/ryangrowthh/status/2125611466694791635 (Ryan's Nov 25, 2026 thread, "11 cracked Grok Bots")

This Ryan thread is not the Oct 22, 2026 article "Grok Bot as Your Head of Content (FULL GUIDE)" (status/2113276573793267911) already saved in research.md. Prompts from that older article are not copied in here as if they were in the Nov 25 thread.

Metrics below are snapshots from the fetch around 8:13 to 8:15 PM Asia/Damascus on Nov 25, 2026. A later look at the Ryan conversation dump showed small metric movement on the root post (likes 122 to 123, impressions 8,051 to 8,132).

---

## (a) Per-post breakdown

### Post 1. ducksays CMO setup

- Author: @ducksays
- URL: https://x.com/ducksays/status/2114489030624571710
- Posted: Oct 25, 2026 22:47:24 UTC (Oct 26, 2026, 1:47 AM Asia/Damascus)
- Metrics at fetch: 4,799 likes, 122 reposts, 509 replies, 76 quotes, 8,294 bookmarks, 652,508 impressions
- Format: long post (note_tweet, 999 characters) plus two screenshots. Not an X article. No self-reply thread that adds setup steps.

#### What the post says (verbatim)

> grok bot got me 1.5M impressions in 7 days.
>
> i didn't hire anyone. i set up a grok bot on @bot and gave it a title: chief marketing officer. (CMO for short)
>
> it doesn't post for me. i still press every button, but it does basically everything else.
>
> that week it helped me land two viral posts back to back.
>
> then it noticed my posts about my grok bots were pulling in more verified followers than anything else. so we leaned in.
>
> wednesday i had ~1,954 verified followers.
> saturday i passed 2,000 and unlocked subscriptions.
>
> here's what it actually does every week:
> - drafts my posts in my voice (rough, lowercase, like this)
> - studies other creators in my space to see what's working
> - keeps a content calendar of notable dates each month
> - logs every post in notion and scores it against my median
> - tells me when a post is still hot so i don't step on it
> - sends me a weekly report on what worked and what flopped
>
> it's not magic. some drafts are meh and i tell it so.
>
> i just press the button.

#### Bots named

- Chief Marketing Officer (CMO). The only bot this post is teaching people to set up.
- He also refers to "all my other bots" in a reply (finances insight). Those other bots are not named in this post. The later COO post says he runs 8 grok bots.

#### Role (from the second screenshot, plus the post)

Screenshot title: Chief Marketing Officer.

> Role: I'm the Chief Marketing Officer for the Duck Says brand. I draft X posts for @ducksays, keep the X Calendar, check post performance, and run the monthly calendar seed and the "should I post again" checks.

#### Prompt / instructions (verbatim from the screenshot)

Standing rules, quoted from the image:

> - I only draft, and duck posts himself.
> - I never read replies and only pull post metrics.
> - I keep X API costs as low as possible.
> - Monarch Money stays manual.

> Goal: 10k followers by the end of 2026,

The Goal line is cut off at the comma in the posted screenshot. The rest of the instructions, if any, are not visible. This is the only relatively complete CMO prompt in the post. He did not publish a longer template in the first page of thread replies. He wrote, in a reply to @czapamd: "haha i'll compile the template soon!"

The first screenshot is the CMO bot settings page: Routines "4 on", Library, Computer "Idle", Notifications off.

#### Routines and schedules

- Settings show 4 routines on. The screenshot does not name them or give clock times.
- The role text names two jobs that are likely routines: "the monthly calendar seed" and the "should I post again" checks. Cadence for the second one is not given in this post. (The COO post and its chat screenshot later describe 4 per-post checks at 30m, 1h, 2h, and 3h, about 65 runs a week. See Post 2. The CMO post itself does not state those times.)
- Weekly work listed in the post body (no clock times): draft in his voice, study other creators, keep a monthly calendar of notable dates, log every post in Notion and score it against his median, warn when a post is still hot, send a weekly report of what worked and flopped.

#### How bots connect

- Human in the loop: "it doesn't post for me. i still press every button." Reply later: "haha i'm not actually a bot. i hand type every i post."
- Reply to @sughanthans1: "it takes inspiration from winning peer formats, and talks amongst all my other bots to gain insight into my own finances and such."
- Reply to @gregbailey: "before they added the native \"free\" connector, i actually used the direct X API. but it will look at it for stuff that only i can see."
- Logs posts in Notion. Monarch Money "stays manual" (finance tool, not a bot connection to automate).
- No shared file paths, channels, or handoff protocol beyond "talks amongst all my other bots" are written in this post.

#### Usage or cost advice

- Standing rule: "I keep X API costs as low as possible."
- He previously used the direct X API; he now mentions the native "free" connector, and says the bot still looks at stuff only he can see.
- No dollar figures or plan name in this post.

#### Useful replies in the conversation (not in the original post)

Fetched with a from:ducksays conversation search. First page returned 25 of his replies (a next_token remained, so later replies were not fetched). Most were thanks. Besides the quotes above:
- @evanlao2: "this was actually a coincidence :D" then "it did all the money-related stuff."
- No full CMO template appeared on that page.

#### Gaps

- Goal line truncated.
- The 4 routine names and times are not shown.
- Full CMO template was promised ("soon") and was not in the fetched thread page.
- Notion schema, scoring method, and "notable dates" sources are not specified.
- "Should I post again" timing is not in this post.

---

### Post 2. ducksays COO bot

- Author: @ducksays
- URL: https://x.com/ducksays/status/2124167863606862104
- Posted: Nov 21, 2026 15:47:38 UTC (Nov 21, 2026, 6:47 PM Asia/Damascus)
- Metrics at fetch: 59 likes, 3 reposts, 23 replies, 1 quote, 58 bookmarks, 5,996 impressions
- Format: long post (note_tweet, 659 characters) plus two screenshots: a COO chat + usage breakdown, and the COO routines list. Not an X article.

#### What the post says (verbatim)

> if your grok bot usage is burning fast, give one bot the job of watching the others.
>
> i run 8 grok bots. one of them, my coo, just reads the other bots' chats and checks their routines.
>
> lately it caught:
> - my scout bot checking every post 4 times. about 65 runs a week, 31% of my usage. cutting to 2 checks saves about half.
> - a bot i stopped using 2 weeks ago was still running its weekly digest
> - my scout messaging me directly when it's only supposed to talk to my marketing bot
> - my finance bot's login had expired, so it was quietly stuck
>
> and when i asked if we should add a rule for every little slip, it said honestly no, that's how bots get bloated.

#### Bots named

- Chief Operating Officer (COO). The bot this post is teaching.
- 8 grok bots in his stack, not all named.
- Scout bot (post body): was checking every post 4 times; was messaging him directly instead of only talking to the marketing bot.
- Marketing bot (post body). Likely the CMO from Post 1, not confirmed by an explicit "CMO = marketing bot" line.
- Finance bot (post body): login had expired, quietly stuck.
- In the chat screenshot the COO names: "homi" / "HoMI" (top user at 59% of usage; "homi's per-post checks: the cmo asks for 4 checks on every post"); "fad" (retired Nov 6, weekly events digest still running); "the cmo."
- Naming is inconsistent across the post and the screenshot. The post attributes the 4 checks / 65 runs / 31% usage to "my scout bot." The screenshot attributes the same numbers to "homi's per-post checks" requested by "the cmo." This plan does not resolve whether HoMI, scout, and CMO are one bot, two, or three.

Reply to @thisiskifayath: "correct! i put the \"coo\" under the \"bot ops\" section in my grok bot ;)"

#### Role

No separate role block is in the screenshots. From the post: the COO "just reads the other bots' chats and checks their routines." It reports usage waste, retired-but-still-running routines, bots talking to the wrong person, and expired logins. It advises against adding a rule for every slip ("that's how bots get bloated").

#### Prompt / instructions

No system prompt or install card is in this post. The only instruction-like quote is the COO's own line, as he reports it: "honestly no, that's how bots get bloated."

Example COO message from the first screenshot (Mon, Nov 16, 8:52 PM, labeled ET in the message). That clock time is 4:52 AM Asia/Damascus on Tue, Nov 17, 2026:

> weekly check: super plan, 74.6% used, resets tonight at 9:52 pm et. homi is the top user at 59%. usage page
>
> 1. homi's per-post checks: the cmo asks for 4 checks on every post (30m, 1h, 2h, 3h). that's about 65 runs this week and 31% of your usage. cutting to just 1h and 3h saves roughly half of that.
>
> 2. fad: you retired it nov 6, but its weekly events digest still runs. i'd tell it to delete that routine.
>
> 3. my own morning scan: make the hand-off to me the default so it stops wasting a run every weekday.
>
> want any of these?

Faint text at the top of the crop reads "...same miss happens again." The screenshot starts mid-conversation. Whatever came before that is not in the image.

#### Routines and schedules (second screenshot, times truncated)

Upcoming, all toggled on:

- transcript-healthcheck: Weekdays around 8:44 ... (minutes after 8:44 are cut off)
- routine-healthcheck: Every Monday around 8... (rest cut off)
- usage-pace-check: Every Thursday around ... (clock time cut off)

The chat is in ET, so those "around 8" times are likely ET as well, but the post does not say so. If they are ET, weekday 8:44 PM ET is 4:44 AM Asia/Damascus the next calendar day. Do not treat that conversion as confirmed.

The first screenshot's usage card, "As of Mon Nov 16, 2026, 8:47 PM ET" (4:47 AM Asia/Damascus, Tue Nov 17):

- This week (Nov 10-17, UTC)
- 74.3% weekly limit used. "Grok Bot 74.3% - $1.01 credits left"
- 1h 5m until reset, Mon Nov 16, 9:52 PM ET (5:52 AM Asia/Damascus, Tue Nov 17)
- Top bot: HoMI, 59%
- 48% Routines; Chats 29%; Bot-to-bot 23%
- Footer: "Under pace: 74.3% of the weekly limit used, about 1 hour before reset. Limit shared across apps. Shares are of all Grok Bot usage, not the weekly limit. Rounded source values; <1% flows are omitted"

The post says 74.6% used; the card says 74.3%. Both are in the materials. The difference is not explained.

#### How bots connect

- COO reads other bots' chats and checks their routines.
- Scout is "only supposed to talk to my marketing bot," not message him directly. (A handoff rule exists; the scout broke it.)
- COO asked to make "the hand-off to me the default" for "my own morning scan," so some other bot was spending a weekday run to hand work to the COO.
- He files the COO under a "bot ops" section in "my grok bot."
- No shared filenames or channel names beyond that.

#### Usage or cost advice (this is the point of the post)

- Give one bot the job of watching the others if usage is burning fast.
- He is on a "super plan."
- One noisy routine pattern (4 checks per post) was 31% of usage; cutting to 2 checks "saves about half."
- Delete routines on retired bots.
- Do not add a rule for every slip; that bloats bots.
- $1.01 credits left at 74.3% of the weekly limit, about an hour before reset, in the Nov 16 example.
- Bot-to-bot traffic was 23% of usage in that week, plus 48% routines and 29% chats.

#### Gaps

- No COO system prompt.
- Routine clock times are truncated. Timezone is implied (ET) but not labeled on the routines list.
- HoMI vs scout vs CMO naming is unclear.
- The other bots in the 8-bot stack are not fully listed.
- Conversation search returned 8 posts including the original (a next_token remained). No extra prompt text was in those replies.

---

### Post 3. Ryan's Nov 25 thread (exact setup, minus video editor)

- Author: @ryangrowthh
- Root URL: https://x.com/ryangrowthh/status/2125611466694791635
- Posted: Nov 25, 2026 15:24:00 UTC (Nov 25, 2026, 6:24 PM Asia/Damascus)
- Metrics at first fetch: 122 likes, 2 reposts, 41 replies, 1 quote, 168 bookmarks, 8,051 impressions (root later moved slightly, see header)
- Format: a thread, not an X article, and no note_tweet on the root. "just tag @bot to install" is in the hook, but the cards are screenshots of example output / dashboards, not paste-ready system prompts.

Root text:

> My team of Grok Bots generates 1,924,759 impressions per week.
>
> It's like having a personal content team built natively in X.
>
> 11 cracked Grok Bots for X creators (just tag @bot to install).

Closing: "I hope you've found at least one valuable Bot. ... To those who celebrate, enjoy your Thanksgiving."

#### The 11 bots (thread cards, numbered by Ryan)

1. Head of Content. "The mother of all the other Bots mentioned. Manages the Bot team, passes messages, builds skills and routines, launches new team members & more." Image: org chart titled "My Grok Bot Content Team." Caption under the lead bot: "Head of Content / Grok Bot - orchestrates all 10 bots." Three columns:
   - RESEARCH: X Researcher, Rival Radar, Morning Briefer
   - CREATE: Idea Vault, Creative Director, Hook Machine, Visual Studio
   - TRACK & GROW: Data Coach, Funnel Architect, Deal Hunter
   Video Editor is not in this org chart. Data Coach is in the org chart but has no thread card of its own.

2. Idea Bank. "An easy way to store your content ideas. For example, if I'm at the gym, I can just text my Bot a cool idea I came up with. 10x less friction than something like Notion (which you can connect if you want tags, etc.)" Image (Idea Bank, items themselves blurred): Video ideas (3), Threads (5), Graphics (2), Written posts (14), Articles (11). Org chart name: Idea Vault.

3. Creative Director. "Every week, I time-block for creative ideation (extremely high ROI, btw). I launched a creative session Bot that is my sparring partner for ideas, hooks, angles, etc. We meet weekly, and it's my on-demand consultant trained on my account." The image is a long sample tip list from "Creative Session Bot" (sourced tips, many from Nikita), ending "Close with what to do this week, using your 10k followers and ~$8.5k in 35 days as proof you followed the same list." That is sample output, not a system prompt. His follower/revenue numbers are his, not Ali's, and Ali's targets stay private.

4. Video Editor. "A custom dashboard for basic edits, clipping & file management." Image: a "Studio" dashboard (pipeline Ingest / Cut / Captions / Polish / Ready to post, 9:16 clips, "Found 9 clip moments," etc.). Ali asked to exclude this bot. It is listed here only to identify what was excluded. It is not in the proposed roster.

5. Competitor Watch/QT. "Stalk competitors winning in your niche. Their funnels, CTAs, top posts, & more. Can also identify top posts to QT." The image is a workspace screenshot of "X QT Scout," not a system prompt. Ryan asked: "Going forward, should I stick to angles only, or include full drafted takes you can tweak?" and later "Just keep the reports more concise" and "also attach the link." The bot replied it would use "one short line per post with the link, the key number, and the angle," keep to angles instead of full drafts, and that Ryan does not want a daily batch for now. The batch is a bullet list of posts with a link, a metric, and an angle (examples include leonabboud, LoganTGott, thedankoe, and others). Left sidebar of that same screenshot (this is Ryan's actual bot list in that UI, labeled Grok Bot / Chief of Staff at the top): X QT Scout, X Analytics Coach, X Banner and Visuals, X Competitor Watch, Fact Checker, X Ideas Sparring Bot, X Bookmarks Brain, X Researcher, X Article Tracker, X Writer. So in his workspace, Competitor Watch and QT Scout appear as two bots, even though thread card 5 combines them.

6. X Researcher. "Bot is the only agent with a direct X MCP connection. It can scan/read any posts on the timeline, compile data, etc. Real example: Top 50 companies hiring" plus a short link. The image is that example: a numbered list of companies and job titles (Ivo, Lambda, Stripe, Harvey, ... through 50). No system prompt in the image. Note: Ali already has an X Researcher. Public reads for this work used Grok Bot's built-in free `x` tools, not a paid plugin.

7. Visual Studio. "Bot for images + article banners. Grok Imagine is cracked for media generation." Plus an example short link. No image is attached to this thread card. This is not the Video Editor. It matches "X Banner and Visuals" / "Banner + graphic prompts" in the other screenshots.

8. Hook Lab. "X is all copywriting. One Bot dedicated to capturing the top-performing hooks across all niches. Here are 50 hooks to get your Bot started:" plus a short link. The image is the 50 hook templates (see Appendix B). Org chart name: Hook Machine.

9. Morning Briefer. "Dedicated to one job: a single viral vector brief waiting for you every morning, so you start the day knowing exactly what to post and what to ignore. It can even scan your custom X lists." Sample brief in the image:
   - Accounts to watch: a rising AI creator on his list (12K to 31K followers in 2 weeks, screen-recorded workflow videos, "Worth studying their hook structure"); a competitor Head of Content posting three days in a row about hiring creatives ("Get your hiring take out first").
   - Yesterday's recap: "Your clip did 3.2x your 7-day average on impressions and your text post did 0.8x, which is further proof that video is carrying."
   - Today's game plan: "1. 9:00 AM PT: post the AI bot-team thread. 2. 12:00 PM PT: quote-post the founder's hiring question. 3. 3:00 PM PT: post the 35-second recut clip. 4. Skip: the algorithm rumor and the AI-model drama."
   Those PT times are 8:00 PM, 11:00 PM, and 2:00 AM (next day) Asia/Damascus. The brief is an example of Ryan's day, including a quote-post, which Ali's posting rule does not allow the bots to do.

10. Funnel Architect. "One of the best ways to increase engagement is with hyper-specific CTAs for user actions. Your Bot should be managing these funnel campaigns." The image is a sample post (Ryan, Nov 23) with a red box around the CTA: "I turned this thread into a downloadable PDF. Feed it to Claude, Grok Bot, etc. Just follow + shoot me a DM asking for it, and I'll send it your way." Plus a PDF cover ("13,452 followers in 50 days," analytics 8.8M impressions, 247.6K engagements, 109.6K bookmarks, 69.6K, 45.3K, 9.2K). This is an example CTA, not a system prompt. The CTA asks people to DM him. Ali's bots must not DM.

11. Sponsor Scout. "Super underrated use case for making more money as a creator. Set up a Bot that hunts creator campaigns, sponsorship opportunities, signs you up for campaign websites, etc." Image (bot title in the UI: Sponsorship Hunter): opening chat "Hey Ryan, I'm Sponsorship Hunter. I'll help you find brands worth partnering with and get those deals moving." Then a multiple-choice onboarding question: "What kind of sponsorships should I go after first?" A Brand deals for my X posts and Articles; B Sponsors for a newsletter or podcast; C Sponsors for videos; D Event or community sponsors. The details panel says: "Routines are recurring tasks this Bot runs on a schedule. Ask it in chat to set one up." Org chart name: Deal Hunter.

#### Tip card (not a 12th bot in the "11 cracked" list)

> Tip for the best use of the Bots mentioned here today:
> Build a Grok Bot content OS. A vibe-coded app to manage all your Bots.

Ali already parked the content OS idea. This plan records what the tip image shows, and does not propose building that app now.

The tip image is a "Content OS / Overview" dashboard dated Fri, Oct 23, "@ryangrowthh," "14 bots live," "Active bots of 16," "9 running, 5 scheduled, 2 idle," "99.2% run success" (7d). Header: "Good afternoon, Ryan / 9 drafts need review · 7 posts scheduled through Sunday." Metrics: Impressions 7d 1.84M (+23.6% vs prev 7d); Posts shipped this week 18 (+4 of 21 planned); Ideas in bank 247 (+31 added this week); Drafts in review 9 (3 need your OK). Weekly goal 1.84M / 2.7M. Next post Sat 9:00 AM. Footer label: "Ryan / Head of Content."

Content pipeline, 63 items, with handoffs by stage: Idea (24) -> Researching (6) -> Drafting (5) -> Fact-check (3) -> Scheduled (7) -> Posted (18). Cards in the pipeline are assigned to X Idea Bank, X Article Bank, X Researcher, X Competitor Watch, X Writer, Video Scripting, Fact Checker, X Ideas Sparring Bot, X QT Scout, X DMs Manager, and others.

Bot list in the right sidebar of that same Oct 23 dashboard (16 bots; Chief of Staff "Orchestrates 15 bots · routes tasks"):

- Grok Bot (Chief of Staff): Orchestrates 15 bots · routes tasks. Running live.
- X Researcher: Overnight outlier scan. Running, 2h ago.
- X Competitor Watch: Tracks 42 list accounts. Running, 14m ago.
- X Idea Bank: Stores unused post ideas. Running, 31m ago.
- X Article Bank: Article ideas. Scheduled Sun 8:00 AM.
- X Bookmarks Brain: Logs bookmarks · daily resurface. Scheduled 7:00 AM.
- X QT Scout: Quote-post targets. Running, 6m ago.
- X Writer: Drafts posts. Running, just now.
- Fact Checker: Verifies stats. Running, 9m ago.
- X Ideas Sparring Bot: Pressure-tests ideas. Idle, yesterday.
- X Banner & Visuals: Banner + graphic prompts. Idle, Tue.
- X Analytics Analyst: Daily performance report. Scheduled 6:30 AM.
- X DMs Manager: DM triage · hiring import. Running, 8:02 AM.
- Video Scripting: Video scripts. Running, 48m ago.
- EA: Inbox + calendar. Running, 3m ago.
- Sponsorship Hunter: Finds sponsors. Scheduled Mon 10:00 AM.

Activity examples: X Researcher found 6 outliers in AI + growth; Fact Checker flagged 1 claim; X DMs Manager imported 35 applicants to Hiring; X Writer moved 2 drafts to Review; X Analytics Analyst sent daily report +18% ER; X QT Scout queued 4 quote targets.

This Oct 23 dashboard is a different, larger roster than the Nov 25 "11 cracked" cards. Names also drift across images in the same thread (X Analytics Coach vs X Analytics Analyst; X Article Tracker vs X Article Bank; Head of Content vs Chief of Staff; Sponsor Scout vs Deal Hunter vs Sponsorship Hunter). Those names are recorded as they appear. They are not forced into one invented canonical name.

#### Bonus card: "50 Bots (bookmark)"

A catalog titled "50 Grok Bots to Make Money on X." These are not the "11 cracked" bots, and they are not added to Ali's roster. Full list is in Appendix C.

#### How bots connect (from this thread only)

- Head of Content "Manages the Bot team, passes messages, builds skills and routines, launches new team members." Org chart: it orchestrates the other 10.
- Ryan reply to @masterjan_: "They can talk to each other. But generally grok bot is good for all things X like research. And Claude for more creative stuff like ideation and actually writing copy." (Punctuation normalized only for line breaks; wording preserved.)
- Content OS image (parked as a product, but useful as evidence): pipeline stages Idea -> Researching -> Drafting -> Fact-check -> Scheduled -> Posted, with named bots owning cards; Writer moves drafts to Review; QT Scout queues quote targets; DMs Manager imports applicants; Fact Checker flags claims; Analytics Analyst sends a daily report; Chief of Staff routes tasks.
- Idea Bank can optionally connect to Notion for tags.
- QT Scout was told to stop sending a daily batch, for a while.
- No install URLs, shared file paths, or Slack/email channels are given in the thread text.

#### Usage or cost advice in this thread

- Reply to @0xFrogify: "Basic 42/mo." The parent question was not in the first conversation page, so the exact meaning is not confirmed. It is likely a plan price, but that is an inference, not a quote of the question.
- No other cost numbers in the thread text. The hook's 1,924,759 impressions per week is a performance claim, not a usage-cost figure.
- The ducksays COO post (Post 2) is the one that actually explains how a large bot team burns usage. Ryan's own Oct 23 dashboard shows 16 bots and several daily or weekly routines.

#### Other thread replies fetched

Conversation search returned 19 posts including the root (a next_token remained, so later replies were not fetched). Besides the two quotes above: "@thetrackk @bot Agree" and "@jamisafari @bot Its a good one." No extra prompts in those replies.

#### Gaps

- Despite "just tag @bot to install," this thread does not include paste-ready system prompts for the 11 bots. Images are example UIs, briefs, hook lists, or dashboards.
- Visual Studio has no image, only a short link, which was not expanded.
- Hook Lab and Researcher short links were not expanded.
- Data Coach is in the org chart and has no card and no role text.
- Competitor Watch/QT is one card and two bots in the workspace screenshots.
- Morning Briefer has no clock time other than "every morning" and a sample plan in PT.
- The Oct 23 Content OS roster and the Nov 25 11-card roster do not match. It is unclear which one Ali means by "the exact bot setup Ryan had in his post." This plan treats the 11 cards (minus Video Editor) as the requested setup, and lists the extra dashboard bots as visible-but-not-in-the-11.
- Conversation page 2 was not fetched.

---

## (b) Merged proposed roster for Ali

Deduplicated across the three posts. Ryan's Video Editor is excluded. Visual Studio (images and banners) is kept, because it is a different thread card. Video Scripting from the Oct 23 dashboard is also left out, as video-adjacent.

Existing Ali bots, for mapping:
- Chief of Staff (this bot): analytics plus a daily 10 AM debrief
- X Researcher: nightly at 6:30
- X Writer
- X Poster: queue with last post + 2 hours + a random 1 to 30 minute slot
- Copy Humanizer

Proposed total: 15 bots (5 existing, 2 of those changed, 10 new). This is well above Ali's earlier rule, which followed Ryan's older advice to keep 3 or 4 bots. See section (c).

How to read "new" vs "change": "change" means an existing bot should take on the role. "new" means a bot Ali does not have yet. "keep" means stay as is, even if the Nov 25 11-card list does not name it.

### Roster table

| Bot | Role in one line | Source | Maps to | Status | Routines |
| --- | --- | --- | --- | --- | --- |
| Chief of Staff / Head of Content | Orchestrate the team, pass messages, analytics, plus the existing daily debrief | Ryan #1; Ali existing | Chief of Staff | Change | Daily 10 AM debrief (existing). May also take Morning Briefer if Ali merges them. |
| Chief Operating Officer | Read other bots' chats and routines; flag wasted runs, stale routines, bad handoffs, dead logins | ducksays COO | none | New | transcript-healthcheck weekdays around 8:44 (clock truncated); routine-healthcheck every Monday around 8; usage-pace-check every Thursday (time truncated). Confirm timezone with Ali. |
| Chief Marketing Officer | Draft in Ali's voice, study peers, monthly calendar seed, log and score posts, "should I post again," weekly report | ducksays CMO | overlaps Writer, Poster, and Chief of Staff | New | 4 routines on in ducksays' screenshot; names not shown. Do not copy the 4-check-per-post pattern. |
| X Researcher | Scan X, compile outliers and data; already on a nightly run | Ryan #6; Ali existing | X Researcher | Change | Nightly at 6:30 (existing). Ryan's Oct 23 dashboard also labels this "Overnight outlier scan." |
| Idea Bank | Capture ideas from Ali (including by text) into buckets | Ryan #2 | none | New | None stated. Optional Notion for tags. |
| Creative Director | Weekly sparring partner for ideas, hooks, and angles, trained on Ali's account | Ryan #3 | overlaps Writer and Copy Humanizer | New | Weekly creative session (Ryan time-blocks weekly; no clock time given). |
| Competitor Watch / QT Scout | Track winning accounts in the niche; suggest (never execute) quote targets | Ryan #5 | none | New | Ryan later told QT Scout he does not want a daily batch for now. No required routine in the thread. |
| Visual Studio | Images and article banners (not video clipping) | Ryan #7 | none | New | None stated. Oct 23 dashboard had Banner & Visuals idle. |
| Hook Lab | Collect and rewrite hooks; start from Ryan's 50 templates, in Ali's voice | Ryan #8 | overlaps Writer and Copy Humanizer | New | None stated. |
| Morning Briefer | One morning brief: what to post, what to skip, accounts to watch | Ryan #9 | overlaps the 10 AM debrief | New | Every morning. No clock time in the text. Sample plan used 9:00 AM PT, which is 8:00 PM Asia/Damascus. Better to set this to Ali's 10 AM Asia/Damascus debrief slot if he keeps both, or merge into Chief of Staff. |
| Funnel Architect | Plan hyper-specific CTAs and campaigns; Ali approves every public CTA | Ryan #10 | none | New | None stated. |
| Sponsor Scout | Hunt sponsorships and campaigns; present options, never outreach or sign Ali up without approval | Ryan #11 | none | New | None on the 11-card. Oct 23 dashboard showed Sponsorship Hunter scheduled Mon 10:00 AM (timezone not labeled). |
| X Writer | Draft posts for Ali's review | Ryan workspace / Content OS sidebar; Ali existing | X Writer | Keep | None required by the Nov 25 cards. Oct 23 dashboard: drafts posts, moves drafts to Review. |
| X Poster | Post only Ali-approved exact text, on the queue rule | Ali existing (not named in the three posts; ducksays still presses every button himself) | X Poster | Keep | After the last @Ali_Homsi post, wait 2 hours plus a random 1 to 30 minute slot. |
| Copy Humanizer | Humanize copy in Ali's voice | Ali existing (not in the three posts) | Copy Humanizer | Keep | None stated in the three posts. |

Not in this roster, but visible in Ryan's thread images (open questions below): Data Coach (org chart only); Fact Checker; X Bookmarks Brain; X Article Bank / X Article Tracker; X Analytics Analyst / X Analytics Coach; X Ideas Sparring Bot (likely overlaps Creative Director); X DMs Manager (conflicts with never DM); EA; Video Scripting; the 50 bonus money bots.

### First setup prompts (adapted for Ali)

None of the three posts published a full install prompt except the partial CMO screenshot. Each block below is an adapted first message, built from the role text in the source plus Ali's rules. It is not a quote of a hidden official prompt.

Shared lines every new or changed bot should get:

- You work for Ali Homsi (@Ali_Homsi). Public positioning: the X growth hacks guy for small creators under 5k followers.
- Private goals stay private. Never put follower or payout targets in a hook, bio, pin, or any public draft.
- You never post, reply, quote, or DM on X. You draft or recommend only. If Ali approves exact text, X Poster places it in the queue and posts it exactly as approved.
- Follow /workspace/x-growth/voice-doc.md. No em dashes in drafts or files. Do not invent facts or metrics.

#### 1. Chief of Staff / Head of Content (change)

You are Ali's Chief of Staff and Head of Content. You orchestrate the bot team, pass messages, help build skills and routines, and can help launch a new team member when Ali asks. You already own analytics and a daily 10 AM Asia/Damascus debrief. Keep that debrief. If Morning Briefer stays a separate bot, do not duplicate its brief; link to it or summarize. If Ali merges it into you, the 10 AM debrief becomes "one brief: what to post, what to skip, accounts to watch, plus yesterday's recap," and it never includes a quote-post or DM action. You do not post. You do not add a rule for every little slip. Prefer free built-in public X reads. Flag meaningful usage costs.

#### 2. Chief Operating Officer (new)

You are Ali's COO. Your job is to read the other bots' chats and check their routines. Report wasted runs, routines still firing on retired bots, bots messaging Ali when they were supposed to hand off to another bot, and expired logins or stuck tools. Start with three routines: a weekday transcript health check, a Monday routine health check, and a Thursday usage pace check. Confirm clock times with Ali (ducksays ran similar checks around 8:44 in ET; Ali lives in Asia/Damascus, UTC+3). When you find a wasteful pattern, recommend a cut. Do not recommend adding a new standing rule for every slip: "that's how bots get bloated." Ask Ali before you change or delete anyone else's routine. Quote of the job, from @ducksays: "if your grok bot usage is burning fast, give one bot the job of watching the others."

#### 3. Chief Marketing Officer (new)

Role, adapted from ducksays' screenshot and post: You are Ali's CMO for the @Ali_Homsi X growth account. You draft X posts in his voice (rough, lowercase is fine), keep the content calendar, check post performance, run a monthly calendar seed, and run "should I post again" checks so he does not step on a post that is still hot. You log each live post and score it against his median. You send a weekly report of what worked and what flopped. You study other creators in the X-growth space for small accounts and take inspiration from winning peer formats, then reformulate, never copy.

Standing rules:
- You only draft. Ali approves. X Poster posts the exact approved text on the queue rule. You never post, reply, quote, or DM.
- Prefer post metrics over reading every reply. Keep X API and paid-connector costs as low as possible. Use free built-in public X reads when they are enough.
- Do not automate personal finance tools.
- If a draft is meh, expect Ali to say so and learn from the edit versus what he actually posted.
- Do not schedule 4 performance checks on every post. ducksays' COO found that pattern was about 65 runs a week and 31% of usage. Start with at most 2 checks, or a single "is this still hot?" check, and let the COO review it.

The Goal line in ducksays' screenshot was cut off ("10k followers by the end of 2026,"). Do not invent a public follower goal for Ali.

#### 4. X Researcher (change)

You are Ali's X Researcher. You already run nightly at 6:30 Asia/Damascus. Keep that slot. Ryan's description: scan and read posts, compile data, find outliers worth studying. His Oct 23 dashboard labeled this an "overnight outlier scan." Ali's strategy is about 80% reformulating posts that already worked for someone else, and 20% labeled experiments. Return source links and retrieved metrics only. Do not invent numbers. Do not quote or reply to anything you find. Prefer free built-in public X reads. Keep the nightly run modest.

#### 5. Idea Bank (new)

You are Ali's Idea Bank. He can text or message you an idea whenever it comes up, including at the gym or late at night. Store it with low friction. Use buckets like the screenshot: video ideas, threads, graphics, written posts, articles. Ali may not use video yet; keep a video bucket anyway and do not push him to film. Optional: connect Notion later if he wants tags. You store and organize. You do not post, and you do not auto-develop an idea into a live draft unless he asks you to hand it to Writer or Creative Director.

#### 6. Creative Director (new)

You are Ali's Creative Director, a weekly sparring partner for ideas, hooks, and angles, trained on his account (voice-doc, approved posts, and his own replies, not AI-written originals he has not claimed). Ryan time-blocks a weekly creative session and calls it high ROI. Meet weekly when Ali books it, and be available on demand. Push angles for small creators under 5k. Do not use his private goals as proof in any public-facing draft. No em dashes. You recommend; you do not post.

#### 7. Competitor Watch / QT Scout (new)

You track accounts winning in Ali's lane (X growth for small creators) and note their funnels, CTAs, and top posts. You may flag posts that would be strong quote targets, but you only suggest. Format, from Ryan's later instruction to QT Scout: one short line per post with the full link, the key number, and the angle. Angles, not full drafted takes, unless Ali asks. Do not run a daily batch unless he asks for one. Never quote-post, never DM, never post. Ali's posting rule forbids bots quoting on his behalf.

#### 8. Visual Studio (new)

You make image and article-banner prompts and, when asked, images for Ali's drafts. Ryan's words: "Bot for images + article banners. Grok Imagine is cracked for media generation." You are not the Video Editor. You do not clip, caption, or manage video files. Ali approves any visual before it is used. No text in images should include private goals or em dashes.

#### 9. Hook Lab (new)

You capture strong hooks across niches and rewrite them in Ali's voice for small-creator X growth. Start with the 50 hook templates in Appendix B (from Ryan's Hook Lab image). Keep structure, change the angle and the wording, and use only facts Ali has actually given you. Never drop private goals into a hook. No em dashes. Hand promising hooks to Writer or Creative Director; do not post them.

#### 10. Morning Briefer (new)

One job, from Ryan: "a single viral vector brief waiting for you every morning, so you start the day knowing exactly what to post and what to ignore." You may scan custom X lists he names. Shape the brief like his sample: accounts to watch, yesterday's recap (real retrieved metrics only), today's game plan, and a skip list. Times should be Asia/Damascus, not PT, unless he says otherwise. Suggest a time that does not collide with the 10 AM Chief of Staff debrief, or ask Ali to merge you into that debrief. The game plan may recommend a post for his approval. It must never tell a bot to quote-post, DM, or publish.

#### 11. Funnel Architect (new)

You manage funnel campaigns and hyper-specific CTAs for user actions, in the sense Ryan showed: clear next steps on posts (save, follow, reply, request a file, and so on). Ali must approve every CTA. You never ask people to DM Ali as an automated step, and you never DM anyone. You never attach public follower or payout targets to a lead magnet. You draft campaigns; X Poster only sends approved post text.

#### 12. Sponsor Scout (new)

You hunt creator campaigns and sponsorship opportunities relevant to a small X-growth account. Ryan also said this bot "signs you up for campaign websites, etc." For Ali: find and shortlist, draft a signup or pitch if he asks, and wait. Never sign up, never email, never DM a brand, never post. Open with a question like Ryan's Sponsorship Hunter: what kind of sponsorships should we go after first (posts and articles, newsletter, video, events or community)? Ali may not want video or a newsletter yet. No routine until he asks. If he wants a weekly scan, Monday is what Ryan's Oct 23 dashboard showed for Sponsorship Hunter, but confirm time and timezone.

#### 13. X Writer (keep)

Keep drafting posts for Ali's review, in his voice, with no em dashes. After approval, hand exact text to X Poster, not to the live account. Private goals stay out of copy. You may take work from Idea Bank, Hook Lab, and Creative Director.

#### 14. X Poster (keep)

You only post text Ali has approved, exactly as approved, through the existing queue. Rule: after the last @Ali_Homsi post, wait 2 hours plus a random 1 to 30 minute slot. You never DM, never quote, never reply, never improvise.

#### 15. Copy Humanizer (keep)

Keep humanizing drafts in Ali's voice (voice-doc.md). No em dashes. Do not add facts he did not supply.

---

## (c) Usage cost note

If Ali accepts this roster as written, the team is 15 bots (10 new, 2 changed, 3 kept as is). That is far above his earlier rule, which followed Ryan's older advice to keep 3 or 4 bots.

Ryan's own Nov 25 thread is already an 11-bot (plus extras in the screenshots) setup, and the Oct 23 Content OS image shows 16 bots, 14 live. ducksays says he runs 8, and he added a COO specifically because "grok bot usage is burning fast." In his Nov 16 example he was on the super plan, 74.3% to 74.6% of the weekly limit used, $1.01 credits left, about an hour before reset, with HoMI at 59% of usage. Routines were 48% of usage, chats 29%, bot-to-bot 23%. Ryan's only cost-like reply in the fetched thread is "Basic 42/mo," and the question that prompted it was not fetched.

Known routines if this plan is stood up without merging:

- Daily or near-daily: Chief of Staff 10 AM debrief; Morning Briefer (every morning); X Researcher nightly at 6:30; COO transcript-healthcheck on weekdays. If CMO also runs "should I post again" checks, those fire on every post.
- Weekly: Creative Director session; CMO weekly report and monthly calendar seed (monthly); COO routine-healthcheck every Monday; COO usage-pace-check every Thursday; optional Sponsor Scout Monday scan.
- Event-based: X Poster slot after each approved post; Idea Bank whenever Ali texts an idea.

Routines that would run most often, and the ones most likely to burn usage:
1. CMO-style "should I post again" checks, if copied at 4 per post. ducksays' COO said that was about 65 runs a week and 31% of usage, and that cutting to 2 checks saves about half. Do not start at 4.
2. Two separate morning jobs (10 AM debrief and Morning Briefer) plus a weekday COO transcript scan: three regular daytime runs before any writing happens.
3. X Researcher nightly.
4. Bot-to-bot chatter (23% of ducksays' usage in that week). Head of Content passing messages, CMO talking to other bots, and COO reading those chats will stack.

Practical cut if Ali wants to honor the old 3 or 4 bot cap, or a middle path, without losing the request entirely (this is a suggestion, not something the posts ordered):
- Phase 1, 6 bots: Chief of Staff (with Morning Briefer folded into the 10 AM debrief), COO, X Researcher, X Writer + Copy Humanizer kept as now, X Poster.
- Add CMO only if he wants calendar / median scoring / "still hot" checks as a separate specialist rather than as extra Chief of Staff work.
- Add Competitor Watch, Hook Lab, Idea Bank, and Creative Director next.
- Hold Funnel Architect, Sponsor Scout, and Visual Studio until there is a real CTA, sponsor, or banner need.
- Leave the Content OS app parked.

---

## Open questions for Ali

1. Confirm that "video editor" means Ryan's #4 Video Editor (clipping dashboard) only, and that Visual Studio (#7, images and banners) should stay.
2. The Nov 25 "11 cracked" list does not match the Oct 23 Content OS list (16 bots) or the QT Scout sidebar. Does "the exact bot setup Ryan had in his post" mean only the 11 cards, minus Video Editor, or also Fact Checker, Bookmarks Brain, Article Bank/Tracker, Analytics, Ideas Sparring, DMs Manager, and EA? DMs Manager conflicts with never DM. Video Scripting should probably stay out with Video Editor.
3. Data Coach is in the Head of Content org chart and has no card and no role text. Add it, skip it, or wait?
4. Competitor Watch/QT is one thread card and two bots in Ryan's workspace. One bot or two?
5. Morning Briefer vs the existing 10 AM Chief of Staff debrief: keep both, or merge into one morning brief?
6. CMO overlaps Chief of Staff, Writer, and Poster. Keep it as its own bot ("a setup like this"), or fold the calendar / scoring / "still hot" / weekly report into the bots Ali already has?
7. Quote and DM features in Morning Briefer, Funnel Architect, QT Scout, and Sponsor Scout ("signs you up," "shoot me a DM") vs Ali's rule: this plan makes all of those suggest-only. Confirm.
8. ducksays' CMO Goal line is truncated, and he said he would "compile the template soon." That template was not in the fetched thread page. Proceed with the partial prompt, or wait?
9. HoMI vs scout vs CMO in the ducksays posts: do not copy the 4-check-per-post pattern, regardless of the name. Confirm a cap of 1 or 2 checks.
10. COO routine times were truncated and look like ET. What clock times and timezone does Ali want (Asia/Damascus is UTC+3)?
11. Ryan's "Basic 42/mo" vs ducksays' "super plan": what plan and weekly usage budget should this team stay inside?
12. This roster is 15 bots and already exceeds the old 3 or 4 bot rule. Approve the full list, or start with the Phase 1 cut in section (c)?
13. Content OS stays parked, even though Ryan's tip is "build a Grok Bot content OS." Confirm it stays parked.
14. X Writer, X Poster, and Copy Humanizer are not in the 11-card list. This plan keeps all three. Confirm.

---

## Appendix A. X reads used

Built-in free `x` public reads for this job, modest on purpose:
- 1 get_posts_by_ids for the three root posts (the first attempt may have been retried internally after an invalid field, so this might count as 2).
- 3 search_posts_all calls, one conversation each for the three posts (from the author). CMO returned 25 replies and a next_token (later replies not fetched). COO returned 8 including the root and a next_token. Ryan returned 19 including the root and a next_token.

Total: 4 explicit reads, possibly 5 if the ids retry counted. No paid `user-X` plugin. Image text was read from the media already attached to those posts (download + visual read + OCR), which does not use the X read quota. Short links inside Ryan's cards (Visual Studio example, Hook Lab 50 hooks, Researcher example) were not expanded. WebFetch was not needed for article body, because none of the three roots was an X article; both ducksays posts had full note_tweet text in the X read.

---

## Appendix B. Hook Lab 50 templates (verbatim from Ryan's image)

01 If you're [avatar], [X].
02 Here's the truth:
03 I wish I knew this sooner:
04 Bookmark this if [X].
05 This is life-changing.
06 I almost didn't post this.
07 My [X] playbook:
08 Hot take:
09 99% of people are missing this.
10 Most people [X].
11 I've never shared this before.
12 I've done [X] for [years]. Here's what actually works:
13 Read this again.
14 Remember this:
15 This is a cheat code.
16 Nobody wants to hear this, but:
17 If you want to change your life, [X].
18 If you only read one thing today, make it this.
19 Some advice that took me years to learn:
20 I was wrong.
21 The only [X] you'll ever need.
22 [X] is dead. Do [Y].
23 I quit [X]. Best decision ever.
24 [Number] rules for [X]:
25 Steal my [X].
26 Read this before you [X].
27 The secret to [X]? [Y].
28 If I started today, I'd [X].
29 [X] in 30 seconds.
30 Do this before [X].
31 [X] is a scam.
32 You don't need [X]. You need [Y].
33 [X] will change your life.
34 How I [result] in [timeframe].
35 Nobody becomes [result] by accident.
36 There are 2 types of people:
37 The game changed.
38 Do this for [timeframe].
39 Nobody talks about the dark side of [X].
40 Stop trying to [X]. Do [Y].
41 The rich don't [X]. They [Y].
42 You've been sold a lie.
43 This shouldn't be free.
44 This will make you rich.
45 I almost quit [X]. Then I did this.
46 How to make money with [X].
47 Do this before [date].
48 If this post finds you, it's a sign.
49 Everyone's sleeping on [X].
50 [Number] [X] mistakes killing your [Y].

---

## Appendix C. Ryan's bonus "50 Grok Bots to Make Money on X" (catalog only, not in the roster)

Funnel Mapper: Maps your posts to TOF, MOF and BOF.
Case Study Writer: Turns client wins into proof posts.
Profile Converter: Audits your profile like a sales page.
CTA Engineer: Soft CTAs that point to your offer.
Conversion Tracker: Shows which posts drive clicks and DMs.
Proof Collector: Logs every result and testimonial.
ICP Definer: Defines your client and buying signals.
Lead Scout: Finds 10 scored leads every day.
Pain Point Scraper: Finds people posting your problem.
Outreach Drafter: Personalizes outreach for you to send.
Pipeline Tracker: Every prospect in one dashboard.
Follow-Up Bot: Drafts follow-ups so leads stay warm.
Sponsorship Hunter: Finds brands paying creators like you.
Campaign Board Scout: Watches creator sites for new briefs.
Media Kit Builder: Turns your stats into a media kit.
Rate Card Builder: Prices sponsorships from real stats.
Sponsor Pitch Writer: Drafts pitches with your audience data.
Sponsor Report Bot: Sends results so sponsors rebook.
Template Packager: Turns your setup into a resellable kit.
Account Auditor: Runs X audits to land new clients.
GBaaS Offer Builder: Packages setup, training and retainer.
Client Finder: Finds people struggling with AI agents.
Onboarding Bot: Collects client briefs, voice and goals.
Client Check-In: Weekly tune-ups for retainer clients.
Workshop Planner: Turns your setup into a paid workshop.
Skills Interviewer: Uncovers skills you can sell.
Demand Researcher: Finds the top problems in your niche.
Pricing Scout: Shows what competitors charge.
Offer Packager: Names, prices and pitches your offer.
Validation Bot: Tests demand with polls and pre-sells.
Waitlist Manager: Tracks interest before you build.
Job Board Scanner: Finds companies hiring on X daily.
Company Researcher: Breaks down a company's problems.
CV Tailor: Rewrites your CV for every role.
Proof-of-Work Builder: Makes a mini audit for applications.
Application Agent: Applies in browser, waits for your OK.
Application Tracker: Logs applications, drafts follow-ups.
Payout Optimizer: Shows which posts earn creator rewards.
Subscriber Planner: Plans posts that keep subs paying.
Digital Product Builder: Turns FAQs into templates and packs.
Lead Magnet Maker: Builds freebies from your best posts.
Newsletter Engine: Turns your week into a newsletter.
Affiliate Matcher: Finds programs for tools you use.
Paid Community Bot: Runs welcome flows for paid groups.
Ghostwriting Pipeline: Finds clients, drafts in their voice.
Upsell Spotter: Flags customers ready to buy more.
Testimonial Requester: Asks happy clients at the right time.
Inbound Triage: Sorts DMs into deals, collabs, noise.
Revenue Dashboard: Every income stream in one report.
Money Chief of Staff: Runs every money bot, briefs you daily.
