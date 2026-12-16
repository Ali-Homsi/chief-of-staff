# Ryan and Denche: how they pair media with post text

Researched Sunday, Dec 6, 2026, about 2:50 to 3:00 PM Asia/Damascus (UTC+3). Read-only. Nothing was posted, liked, replied to or DMed on X.

Accounts: @ryangrowthh (Ryan, 17.5k followers, X id 2052506321782734848) and @Denche2005 (Denys, 10.2k followers, X id 1496737000384344069).
X reads used: 6 (`get_users_by_usernames` x1, `get_users_posts` x5). 920 of 1,000 left today after them (the counter read 925 before the first timeline call). Raw JSON and the 36 downloaded images are in `/workspace/x-growth/research/ryan-denche-raw/` (images in `img/`, contact sheets `sheet1-6.jpg`).

## Method and caveats

- Sample: the newest 30 originals per creator from `get_users_posts` with replies excluded and media expansions. Quote posts are counted as originals and flagged `quote` (Ryan 7, Denche 3). Self-thread continuation posts, which the API still returns, are kept out of the 30: Ryan 22 (13 with media, including the Dec 1 thread), Denche 9 (6 with media, the Dec 5 thread under #10). Retweets are kept out too: Ryan 4, Denche 5.
- Window: Ryan Nov 30 to Dec 6 (7 days, about 4 originals a day). Denche only Dec 4 to Dec 6 (about 2 days, 14 a day). Denche's sample is a short, very high frequency stretch.
- Images: all 36 downloadable images were opened and looked at (contact sheets, then closer reads). For the 3 videos only the preview frame was seen. Ryan's article (#10) cover is not exposed by the API, so it is unseen.
- Views are X `impression_count`. "bm" is bookmarks. Compact numbers throughout. "Matured" below means older than 24 hours at read time (Ryan 25 posts, Denche 19), because the newest posts are still climbing.
- Small n. These are patterns across 60 posts, not causal proof. Where a result rests on 2 to 6 posts it says so.

## Headline numbers

| | @ryangrowthh | @Denche2005 |
|---|---|---|
| Posts with media | 14 of 30 (47%), plus an X Article with no media field | 18 of 30 (60%) |
| Quote posts with media | 5 of 7 | 1 of 3 |
| Non-quote originals with media | 9 of 23 (39%) | 17 of 27 (63%) |
| Images per post | 12 single image, 1 carousel of 15, 1 pair of notes shots, 2 videos | 17 single image, 1 video |
| Alt text on any media item | 0 of 29 items | 0 of 18 items |
| Median chars, media vs text-only | 238 vs 285 | 246 vs 208 |

Media type breakdown (counted per post):

| Type | Ryan | Denche |
|---|---|---|
| Real UI or dashboard screenshot (app UI, analytics, payouts) | 2 (Grok Bot app chat, annotated profile and analytics collage) | 6 (3 analytics, 3 payout screens) |
| Real screenshot wrapped by mascots (composite) | 0 | 2 |
| Designed graphic: list, roadmap, schedule, ranked table | 2 | 7 |
| Designed chart (2x2 or bar or scatter) | 3 | 1 |
| Text image: prompt card, carousel, notes shots, dense list | 5 | 0 |
| Mockup (mascot plus notification card) | 0 | 1 |
| Video or screen recording | 2 | 1 |
| Meme or photo of a person | 0 | 0 |

Media vs text-only, matured posts only (median views / likes / bookmarks):

| | Media | Text-only |
|---|---|---|
| Ryan (11 vs 14) | 11.9k / 171 / 209 | 7.2k / 158 / 91 |
| Denche (10 vs 9) | 11.1k / 140 / 107 | 6.5k / 62 / 7 |

Read: media posts get about 1.7x the views of text-only posts for both creators, and the gap is widest on saves. Denche's median media post has about 15x the bookmarks of his text-only post (bookmark rate 0.87% vs 0.16%), Ryan's about 2.3x (1.5% vs 0.73%). Likes barely move for Ryan (171 vs 158). It is a bookmark and reach effect, not a like effect.

Top 5 by views: Ryan 624k (quote with chart), 617k (X Article, no media), 109k (50 hooks image), 55k (text-only greentext), 44k (thread opener with an image). That is 3 media, 2 text. The 624k chart quote and the 617k article are the same piece of content shown two ways, so treat them as one hit. Denche 128k (text-only), 111k, 47k, 35k, 33k, the last four all screenshots or composites.

Pairing patterns that show up:
1. Result claim plus the screen that shows the result (Denche payout and analytics screens, Ryan's annotated follower collage).
2. Setup claim plus the setup itself (Grok Bot directory recording, the bot chat UI, the actual prompt as an image, an 8-bot schedule card).
3. "Here is the list" with a one-line text and the list in the image (50 hooks, top X tools, 25 reasons, ranked ways to make money). Text is short, the image is the payload.
4. Data visualization of someone else's numbers (Ryan's three charts).
5. Opinion, rule, question: no media.

## Rules the data supports

1. **A result number in the text gets the screen that shows that number, with the same digits.** Denche: 12 of 12 posts stating his own result (money, followers, impressions) carry an image, and 8 of them are a real screenshot or a composite built on one. Same payout screen ($7,910.64) appears in 4 posts in about 2 days. Ryan: 2 of 3 own-result posts have proof media ($10k/mo video, 1.5M+ followers collage). The miss, #16 (pizza job, $1,200/mo story), got 3.2k views and 7 bookmarks against 91 for his median text-only post. Screenshot posts out-reach designed list graphics: Denche's 6 pure real screenshots have a median 22.5k views vs 6.9k for his 7 list or roadmap graphics (small n, pulled up by the 111k payout post). Bookmark rates are similar (1.05% vs 1.07%).
2. **Show the setup, do not only describe it.** Ryan: 4 of 5 Grok Bot posts have media (miss: an Anthropic news post), and the media is the thing itself: directory recording, bot chat UI, the prompt (#14, #24). Denche: all 4 roster or schedule posts (#6, #11, #21, #28) have a graphic of the team. Ryan's #24 (prompt as an image) did 15.9k views and 308 bookmarks (1.9%).
3. **Put the numbers in the image, not only the text, and crop to the one the text names.** Denche's payout and dashboard images are large single-number crops. Ryan #25 puts red boxes on the three follower numbers the text cites (24,912 / 163,961 / 35,519). Ryan's three charts visualize the data the text names (hundreds of labeled dots, bars with logos).
4. **One image per post, with a headline that restates the topic.** Denche: 18 of 18 media posts carry exactly one item, and all 8 designed graphics (#1, 2, 4, 6, 11, 16, 19, 23) lead with a big title that repeats the post's first line or topic ("Every way to make money on X, ranked", "25 reasons your X posts get no views"). Ryan: 12 of 14 single, the 2 exceptions are a 15-slide carousel and a pair of notes screenshots, both content-itself posts.
5. **When the image is the payload, keep the text short and let the post be a pointer.** Posts of 140 characters or fewer with media: Ryan 5, Denche 5. Ryan's three swipe-file posts (#6 tools, #15 50 hooks, #21 roadmap) run a 1.9 to 2.2% bookmark rate against his 0.73% text-only median. Denche's list graphics run about 1%.
6. **Reuse the proof that worked.** Denche reuses the same payout screen across #8, #13, #21 and #22 and the same Account overview screen, refreshed with new numbers, across #3, #10, #28 and #30. Ryan quote-posts his own pieces with the same image (#5, #7, #9, #21, #24 are quotes with their own media).
7. **Mascots wrap a real screenshot, they do not replace it.** Denche's two composites (#21 33k views, #28 11k) center a real screenshot with blob mascots (flat saturated rounded shapes, two dark slanted pill eyes, dark background) around it. The mascot-only mockup (#20, notification card) did 9.7k and no roster is mascots only.
8. **Ship a still before a recording.** Ryan's two videos did 1.2k (still climbing, about 1.5 hours old) and 6.8k against his 8.4k median for media posts. Denche's one video did 5.4k vs his 11.1k media median. Recordings in this sample are short (10 to 17 seconds) except Ryan's 11-minute lesson. Use one only when the claim is "watch it run".

## Where the data contradicts a rule

- **"Every post needs an image" is not supported as a hard law.** Denche's biggest post is text-only (#14, 128k views, 1.6k bookmarks, the "growth spy" prompt written as bullets). Ryan's greentext (#8) did 55k with no media and his article 617k. Text-only medians are lower (6.1k and 6.9k overall) but not zero. Opinions, rules, questions and bullet recipes work without media for both creators. Ali's own rule (every Grok Bot post gets an image) stays, and the same-recipe sibling evidence backs it: Denche's "comment miner" text-only twin did 4.4k (#5) while the mockup version (#20) did 9.7k, though #14 shows an image is not the cause of a hit.
- **Videos did not beat stills.** See rule 8. Do not read recordings as a reach tactic from this data.
- **Ryan's numeric posts mostly have no image.** Only 2 of his 7 posts with a $ or K or M figure carry media, because 5 are opinions or hypotheticals ("scale to $15,000/mo in 60 days"). The rule holds for results, not for every number.
- **Alt text** is not a pattern at all: 0 of 47 items (29 + 18). No performance claim can be made either way.

## Application to Ali's drafts

Applied in `ideas/grokbot-setup-template-2026-12-06.md` (Day 1) and `articles/grokbot-guide-2026-12-06.md` (media plan).

## Catalog: @ryangrowthh, newest 30 originals

Chars include t.co link text. Date is Asia/Damascus (UTC+3). Posts newer than 24 hours (#1 to #5) are still climbing.

| # | date (UTC+3) | post | kind | chars | hook line | media | what it shows | relation to text | views / likes / bm |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Dec 06 13:32 | [2129524249169932373](https://x.com/ryangrowthh/status/2129524249169932373) | orig | 953 | SpaceX just launched a brand new Grok Bot directory. | video (screen recording, 10s) | Grok Bot directory page "Find a [bot] for every job": cursor on Submit a bot, Marketing tab, trending bots list | setup shown (the directory the text lists) | 1.2k / 35 / 20 |
| 2 | Dec 06 09:35 | [2129464606326469052](https://x.com/ryangrowthh/status/2129464606326469052) | orig | 1293 | We should all give ourselves more time to think, be creative, and generate origi | none | - | - | 1.6k / 50 / 11 |
| 3 | Dec 06 04:02 | [2129380803994083600](https://x.com/ryangrowthh/status/2129380803994083600) | orig | 379 | I make $10,000/mo+ from 𝕏 payouts. | video (11m37s long-form) | face cam over a slide "$~10K a month from X payouts" with payout, impressions and follower panels, $16,266 total (thumbnail only) | proof of claim ($10k/mo) + the lesson itself | 6.8k / 146 / 184 |
| 4 | Dec 06 01:04 | [2129336201933135981](https://x.com/ryangrowthh/status/2129336201933135981) | orig | 249 | I wish more creators realized the almost illegal power of being original. | none | - | - | 3k / 101 / 18 |
| 5 | Dec 05 21:47 | [2129286596247920726](https://x.com/ryangrowthh/status/2129286596247920726) | quote | 115 | Science-backed habits that lower your risk of early death the most: | chart | scatter: % of studies finding a benefit per habit, by number of studies, every habit labeled | visualization of numbers | 6k / 97 / 75 |
| 6 | Dec 05 14:16 | [2129172933985869828](https://x.com/ryangrowthh/status/2129172933985869828) | orig | 107 | 𝕏 creators, thank me later: | designed graphic (list) | "Top X tools": 25 app logos in a 5x5 grid, 2-word description each | payload: the list the text promises | 19k / 381 / 372 |
| 7 | Dec 05 09:17 | [2129097888064241861](https://x.com/ryangrowthh/status/2129097888064241861) | quote | 236 | Intelligence is being able to get what you want out of life. | text image (15-slide carousel) x15 | hand-font slides, "How to change your life", parts and numbered tips on white cards | payload: the content itself | 7.1k / 123 / 104 |
| 8 | Dec 05 04:17 | [2129022190666518771](https://x.com/ryangrowthh/status/2129022190666518771) | orig | 113 | > dropout of college | none | - | - | 55k / 821 / 205 |
| 9 | Dec 04 21:57 | [2128926560379982040](https://x.com/ryangrowthh/status/2128926560379982040) | quote | 93 | The most life-changing habits, statistically: | chart | scatter: Reddit mentions vs "life-changing" rating per habit, labeled dots | visualization of numbers | 624k / 4.9k / 9.1k |
| 10 | Dec 04 18:52 | [2128880064855204219](https://x.com/ryangrowthh/status/2128880064855204219) | orig | 23 | (link only) | none returned (X Article) | article cover not exposed by the API, not viewed | link to long-form; 617.5k views | 618k / 718 / 2.4k |
| 11 | Dec 04 12:03 | [2128777076471910769](https://x.com/ryangrowthh/status/2128777076471910769) | orig | 511 | How to land your dream marketing job (boring but has an insane hit rate): | none | - | - | 7.1k / 170 / 103 |
| 12 | Dec 04 08:04 | [2128716929586397192](https://x.com/ryangrowthh/status/2128716929586397192) | orig | 289 | Never be just a "content creator." | none | - | - | 7.2k / 198 / 51 |
| 13 | Dec 04 02:19 | [2128630107199934905](https://x.com/ryangrowthh/status/2128630107199934905) | orig | 255 | I want to create a mega thread of genuinely life-changing advice. | text image (2 Notes screenshots) x2 | dark Notes app, "Life-changing advice", items 1-20 | payload + proof it is his own list | 3.9k / 72 / 38 |
| 14 | Dec 03 21:07 | [2128551589627433035](https://x.com/ryangrowthh/status/2128551589627433035) | orig | 295 | Pretty cool Grok Bot use case that makes your Bots 10x better at literally anyth | text image (prompt card) | "Auto-learning specialist agent": the full prompt in a styled window | setup shown (the actual prompt) | 5.9k / 76 / 88 |
| 15 | Dec 03 14:44 | [2128455204672876699](https://x.com/ryangrowthh/status/2128455204672876699) | orig | 71 | 50 𝕏 hooks that never fail to go viral (steal): | text image (dense list) | "50 X hooks that never fail to go viral", 2 columns, 8 headed groups | payload: the swipe file itself | 109k / 1k / 2.4k |
| 16 | Dec 03 10:58 | [2128398329847423077](https://x.com/ryangrowthh/status/2128398329847423077) | orig | 671 | People massively underestimate the power of investing in yourself. | none | - | - | 3.2k / 74 / 7 |
| 17 | Dec 03 07:58 | [2128353031422935354](https://x.com/ryangrowthh/status/2128353031422935354) | orig | 968 | If you're a marketer, Anthropic just shipped a f*ck ton of new features you shou | none | - | - | 6.6k / 98 / 83 |
| 18 | Dec 03 04:28 | [2128300334196113774](https://x.com/ryangrowthh/status/2128300334196113774) | orig | 312 | In 2027, "learn AI" will be as basic as "learn email" in 2000. | none | - | - | 2.8k / 68 / 11 |
| 19 | Dec 02 23:39 | [2128227453776564400](https://x.com/ryangrowthh/status/2128227453776564400) | quote | 175 | The marketing advice Stanley gives away for free is insane... | none | - | - | 13k / 113 / 98 |
| 20 | Dec 02 20:54 | [2128185931123532235](https://x.com/ryangrowthh/status/2128185931123532235) | orig | 1730 | 28 tips to become an elite 𝕏 copywriter: | none | - | - | 6.3k / 145 / 181 |
| 21 | Dec 02 13:25 | [2128072935856279687](https://x.com/ryangrowthh/status/2128072935856279687) | quote | 96 | how to go viral without getting lucky (roadmap): | designed graphic (roadmap) | "How to go viral without getting lucky": 5-step track with principles under each step | visualization of the method | 9.7k / 192 / 209 |
| 22 | Dec 02 08:46 | [2128002726479163772](https://x.com/ryangrowthh/status/2128002726479163772) | orig | 279 | A new wave of marketing opportunities is opening up right now. | none | - | - | 9.3k / 245 / 182 |
| 23 | Dec 02 04:03 | [2127931504491733030](https://x.com/ryangrowthh/status/2127931504491733030) | orig | 303 | Let me help you make some extra cash with Grok Bot... | app UI screenshot | Grok Bot app: Sponsorship Hunter chat with a 4-option question, bot profile panel on the right | setup shown, not described | 12k / 171 / 178 |
| 24 | Dec 01 22:07 | [2127841913395180027](https://x.com/ryangrowthh/status/2127841913395180027) | quote | 271 | How to go viral on ANY social platform (without getting lucky): | text image (prompt, code style) | dark editor-style card with the XML-tagged Grok Bot prompt | setup shown (the actual prompt) | 16k / 156 / 308 |
| 25 | Dec 01 18:44 | [2127790826881491124](https://x.com/ryangrowthh/status/2127790826881491124) | orig | 239 | I run content for an AI company with 1.5M+ organic followers across YouTube, 𝕏,  | analytics/profile collage, annotated | "AI Edge Ecosystem": YouTube, Instagram, X, newsletter panels, red boxes on 24,912 / 163,961 / 35,519 | proof of the 1.5M+ claim | 44k / 262 / 523 |
| 26 | Dec 01 13:26 | [2127710799770861996](https://x.com/ryangrowthh/status/2127710799770861996) | orig | 279 | Where the big money is in marketing right now: | none | - | - | 17k / 363 / 336 |
| 27 | Dec 01 09:10 | [2127646374988849292](https://x.com/ryangrowthh/status/2127646374988849292) | orig | 262 | We're entering an era of content where doxxed, raw, REAL humans will win. | none | - | - | 4.9k / 114 / 11 |
| 28 | Dec 01 05:35 | [2127592355524231502](https://x.com/ryangrowthh/status/2127592355524231502) | orig | 280 | Unpopular opinion: everyone wants to be a "solopreneur," and it's one of the wor | none | - | - | 11k / 202 / 53 |
| 29 | Dec 01 01:19 | [2127527844016459941](https://x.com/ryangrowthh/status/2127527844016459941) | orig | 178 | Top 50 EGC (employee-generated content) programs on 𝕏. | chart | horizontal bars "Top 50 employee-generated content programs on X" with logos | visualization of numbers | 4.3k / 60 / 29 |
| 30 | Nov 30 19:53 | [2127445985907605745](https://x.com/ryangrowthh/status/2127445985907605745) | quote | 303 | If I went broke and needed to scale to $15,000/mo in 60 days, I would master one | none | - | - | 5.4k / 100 / 84 |

## Catalog: @Denche2005, newest 30 originals

| # | date (UTC+3) | post | kind | chars | hook line | media | what it shows | relation to text | views / likes / bm |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Dec 06 14:47 | [2129543123126616407](https://x.com/Denche2005/status/2129543123126616407) | orig | 256 | 10K. | designed graphic (data art) | "10K" with a 100x100 dot grid, one dot per person | visualization of the number | 107 / 4 / 0 |
| 2 | Dec 06 13:17 | [2129520714881601616](https://x.com/Denche2005/status/2129520714881601616) | orig | 133 | how to go from 0 to 10K followers and $13,290 on 𝕏 in 70 days, next to a 9-5 | designed graphic (roadmap) | "The 0 -> 10K road on X": 4 stages, steps under each, skip list | visualization of the method | 1.3k / 40 / 14 |
| 3 | Dec 06 10:40 | [2129480964267008098](https://x.com/Denche2005/status/2129480964267008098) | orig | 310 | how to write a viral post on X | analytics screenshot | X Account overview (3M): impressions chart, 29.8M impressions, 79.4K profile visits, 48.7K replies | proof of claim (30M impressions) | 3.6k / 63 / 48 |
| 4 | Dec 06 08:28 | [2129447744674894060](https://x.com/Denche2005/status/2129447744674894060) | orig | 120 | every way to make money on X, ranked | designed graphic (ranked list) | "Every way to make money on X, ranked": Start here / Come in next, speed tags | payload: the ranked list | 2.2k / 37 / 23 |
| 5 | Dec 06 06:15 | [2129414275877761227](https://x.com/Denche2005/status/2129414275877761227) | orig | 276 | if you post on X and don't use Grok Bot like this, you're wasting ideas | none | - | - | 4.4k / 73 / 34 |
| 6 | Dec 06 04:15 | [2129384075379277896](https://x.com/Denche2005/status/2129384075379277896) | orig | 189 | my X account runs on a schedule now. | designed graphic (schedule) | "My X account runs on a schedule": 8 bot cards with time of day and what each sends | setup shown, not described | 20k / 212 / 225 |
| 7 | Dec 06 01:48 | [2129347082284609875](https://x.com/Denche2005/status/2129347082284609875) | orig | 220 | the golden rule of X: | none | - | - | 2.3k / 54 / 12 |
| 8 | Dec 05 23:30 | [2129312353443520756](https://x.com/Denche2005/status/2129312353443520756) | orig | 307 | how to increase your X payout | payout screenshot | X Original Content Rewards: $7,910.64 total, payouts $2,572.33 / $2,698.47 / $2,639.84 | proof of claim (payout numbers) | 8.9k / 129 / 94 |
| 9 | Dec 05 21:21 | [2129279888767029563](https://x.com/Denche2005/status/2129279888767029563) | orig | 278 | where the big money on X is right now: | none | - | - | 8.3k / 143 / 67 |
| 10 | Dec 05 19:00 | [2129244408306372752](https://x.com/Denche2005/status/2129244408306372752) | orig | 235 | I grew my 𝕏 account from 0 to 9.5K followers and 29M impressions in 69 days. wit | analytics screenshot (dark) | Account overview: 29.6M impressions, 298.7K engagements, 77.2K profile visits | proof of claim (29M impressions) | 47k / 424 / 500 |
| 11 | Dec 05 16:45 | [2129210432019972549](https://x.com/Denche2005/status/2129210432019972549) | orig | 72 | every job on a growing X account, as a Grok Bot: | designed graphic (list) | "30 Grok Bots to grow your X account": 6 groups (post, grow, profile, write, learn, make money), name + one line each | setup shown (the roster) | 6.9k / 81 / 78 |
| 12 | Dec 05 14:22 | [2129174522716901465](https://x.com/Denche2005/status/2129174522716901465) | orig | 112 | anyone who builds with Grok, thank me later: | none (external link) | link only, no media attached | - | 6.7k / 80 / 25 |
| 13 | Dec 05 12:23 | [2129144496889999726](https://x.com/Denche2005/status/2129144496889999726) | orig | 313 | how to make f*ck you money on X | payout screenshot | Original Content Rewards: $7,910.64 total, 3 payouts | proof of claim ($13,290 / $7,910.64) | 35k / 441 / 433 |
| 14 | Dec 05 10:43 | [2129119330713342041](https://x.com/Denche2005/status/2129119330713342041) | orig | 276 | if you post on X and don't use Grok Bot like this, you're wasting hours | none | - | - | 128k / 936 / 1.6k |
| 15 | Dec 05 09:05 | [2129094668549779924](https://x.com/Denche2005/status/2129094668549779924) | orig | 60 | hey @grok, how many people on X actually make money from it? | none | - | - | 11k / 53 / 5 |
| 16 | Dec 05 07:40 | [2129073277360345407](https://x.com/Denche2005/status/2129073277360345407) | orig | 158 | 8 mistakes that were killing my reach on 𝕏. | designed graphic (list) | "8 mistakes that kill your reach": 8 numbered cards, fix on each, summary row | payload: the 8 mistakes | 11k / 134 / 121 |
| 17 | Dec 05 05:59 | [2129047859882315834](https://x.com/Denche2005/status/2129047859882315834) | orig | 291 | It's boring, but this is how you grow on X with a 9-5: | none | - | - | 5.7k / 89 / 50 |
| 18 | Dec 05 04:16 | [2129021939079418256](https://x.com/Denche2005/status/2129021939079418256) | orig | 45 | be honest: how many hours a day are you on 𝕏? | none | - | - | 4.5k / 48 / 7 |
| 19 | Dec 05 02:41 | [2128998031307731199](https://x.com/Denche2005/status/2128998031307731199) | orig | 63 | how do people actually make money on 𝕏? | designed chart (2x2) | "Fast money vs slow money": axes big/small, fast/slow, ~25 icons plotted | visualization of the answer | 6.7k / 81 / 43 |
| 20 | Dec 05 00:52 | [2128970600760979474](https://x.com/Denche2005/status/2128970600760979474) | orig | 303 | if you post on X and don't use Grok Bot like this, you're wasting hours | mockup (mascot + notification) | green blob mascot, "Sponsorship Hunter Bot: A new creator program just opened. your Monday list of who to DM is ready" | setup shown (what the bot sends) | 9.7k / 107 / 92 |
| 21 | Dec 04 22:53 | [2128940653417578722](https://x.com/Denche2005/status/2128940653417578722) | orig | 299 | 8 Grok Bots helped me make $7,910.64 on X in 68 days. | composite: mascots + real screenshot | "my setup": 8 Grok Bot mascots around a phone-style payout screenshot ($7,910.64) | proof + setup shown | 33k / 267 / 305 |
| 22 | Dec 04 21:06 | [2128913941921255595](https://x.com/Denche2005/status/2128913941921255595) | orig | 292 | My third X payout: $2,572.33. | payout screenshot | Original Content Rewards: $7,910.64, 3 payouts | proof of claim (third payout $2,572.33) | 111k / 840 / 335 |
| 23 | Dec 04 20:22 | [2128902653119783079](https://x.com/Denche2005/status/2128902653119783079) | orig | 73 | 25 reasons your 𝕏 posts get no views (save this): | designed graphic (list) | "25 reasons your X posts get no views": two columns, spam and automation vs content and reach killers | payload: the list | 12k / 145 / 124 |
| 24 | Dec 04 19:52 | [2128895145084965126](https://x.com/Denche2005/status/2128895145084965126) | quote | 196 | ukrainian, living in barcelona, speaking english all day. | none | - | - | 4.1k / 62 / 5 |
| 25 | Dec 04 18:59 | [2128881765443891257](https://x.com/Denche2005/status/2128881765443891257) | orig | 69 | unpopular opinion: your 9-5 is the safest place to build an audience. | none | - | - | 4k / 48 / 2 |
| 26 | Dec 04 17:32 | [2128860116648947808](https://x.com/Denche2005/status/2128860116648947808) | quote | 106 | best time to start with Grok Bots was a month ago. | none | - | - | 6.5k / 60 / 5 |
| 27 | Dec 04 17:01 | [2128852070254186577](https://x.com/Denche2005/status/2128852070254186577) | orig | 295 | I'm begging you: | none | - | - | 11k / 123 / 71 |
| 28 | Dec 04 15:32 | [2128829673022828978](https://x.com/Denche2005/status/2128829673022828978) | orig | 297 | I work a 9-5. my 𝕏 account doesn't stop when I do. | composite: mascots + real screenshot | "X bot": 4 mascots around a real Account overview (28.7M impressions) | proof + setup shown | 11k / 104 / 92 |
| 29 | Dec 04 14:09 | [2128809030634131599](https://x.com/Denche2005/status/2128809030634131599) | quote | 327 | used @treg_ai's/rea-seo skill to see where beehiiv's Google traffic actually com | video (screen recording, 17s) | Claude chat window with a Treg skill call running on beehiiv (thumbnail only) | setup shown (the workflow running) | 5.4k / 62 / 26 |
| 30 | Dec 04 13:24 | [2128797459908366412](https://x.com/Denche2005/status/2128797459908366412) | orig | 192 | my X payouts so far: | analytics screenshot (chart) | Account overview, 10/21 to 12/1: 3 period bars of impressions | visualization of numbers (periods compared) | 10k / 164 / 23 |
