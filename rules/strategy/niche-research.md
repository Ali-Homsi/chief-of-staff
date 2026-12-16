# Niche research (Ryan Step 4)

X growth and creator-monetization accounts, scanned on Wednesday, Nov 25, 2026, about 2:29 to 2:35 PM Asia/Damascus (UTC+3), with Grok Bot's built-in public X reads only. The `user-X` plugin was not used. Read-only: no posts, replies, likes, follows, or DMs.

Ryan's prompt: find the top 20 accounts in the niche; for each, what they post, their best-performing formats, and what is missing; then list the 5 biggest gaps Ali could own.

## Method and limits

- Discovery: `search_posts_all` on payout receipts, "grew my account," "X growth" / algorithm / monetization language, and mentions of @ryangrowthh, @manxlab, or @Denche2005; plus quote-posts of Ryan's Growth Manual ([status/2124885547642708054](https://x.com/ryangrowthh/status/2124885547642708054)).
- Profiles: one `get_users_by_usernames` batch about 2:33 PM Asia/Damascus (UTC+3). Follower counts below are from that lookup unless noted.
- Recent originals: `get_users_posts` with replies and retweets excluded, up to 25 posts per account, for the accounts in the main roster except @ryangrowthh, @manxlab, and @Denche2005, whose deeper outlier samples already live in `/workspace/x-growth/research.md` (retrieved about 2:00 to 2:04 PM Asia/Damascus (UTC+3) the same day). Those three profiles were refreshed in the batch lookup.
- Metrics are snapshots and can change. `min_likes` is not available in this search API, so this is not a complete all-time ranking. Relevancy search also returned a lot of spam, crypto, and copy-paste "I grew to 10,000+ followers in 35 days" threads. Those were not treated as top accounts.
- "Best formats" means the strongest posts in the retrieved sample, not a guaranteed all-time best.
- A recent 25-post window can miss an account's older teaching posts. Where that happened, it is marked.

This is not a clean "20 dedicated X growth professors" list. The niche, as retrieved, is a mix of real teachers, payout-screenshot accounts, engagement farmers, and adjacent creators. Accounts are grouped so Ali can see the difference.

## Core X growth / monetization accounts

### 1. @ryangrowthh (Ryan) -- 14,475 followers

Bio: "marketing guy who builds big brands | growth @milesdeutscher & @aiedge_ posting about my learnings." Seattle. Account created May 2026. Following 360. Listed 98. Pinned: Growth Manual thread.

What he posts: packaged X growth teaching. Proof-first hooks with a tight number and time window, X Articles, numbered-law threads, carousels, talking-head or clipped video, lead-gen CTAs (follow + DM for a PDF; comment a keyword).

Best retrieved formats (from research.md): MrBeast "purple cow" video ([410,510 impressions, 4,362 likes, 4,743 bookmarks](https://x.com/ryangrowthh/status/2124459878408433851)); marketing skills tier-list image ([330,278 impressions](https://x.com/ryangrowthh/status/2123103469020270783)); "Distribution 101" X Article ([333,670 impressions, 6,588 bookmarks](https://x.com/ryangrowthh/status/2111080389565640897)); Grok Bot Head of Content article ([229,502 impressions, 2,983 bookmarks](https://x.com/ryangrowthh/status/2113276573793267911)); 13-laws / Growth Manual thread ([195,711 impressions, 2,203 bookmarks](https://x.com/ryangrowthh/status/2124885547642708054)). Saveable guides skew bookmarks far above reposts. Recent 25-item sample median was 18 likes and 3,723 impressions, pulled down by thread self-replies.

What's missing: almost no live "I am still small, here is today's flop." Teaching starts after the 10k-plus spike. Little of the messy under-5k path. Heavy packaging, which Ali should learn from, not copy blindly in a guru voice.

### 2. @manxlab (Chris) -- 5,016 followers

Bio: "6-figure Amazon Seller -> now building with AI Agents / monetized on X in 40 days / I share the real numbers: payouts, growth, what works." Website: manxlab.com. Account created July 2026. Following 3,244 (reply-heavy ratio).

What he posts: two lanes. Short "Hey @grok, be honest / be specific" questions on money, jobs, and AI, and payout / growth screenshots with a question ("Did yours go up or down?").

Best retrieved formats: @grok questions can do 500k to 1.6M impressions, far above his recent median (~29 likes, ~3,473 impressions). Example: comfortable US salary 2027 ([1,592,769 impressions](https://x.com/manxlab/status/2124504130630640069)); laptop + $100/mo AI to replace $60K ([680,826 impressions, 1,907 bookmarks](https://x.com/manxlab/status/2124911107936493704)). Payout screenshot posts win replies more than raw views (second payout: [9,101 impressions, 123 replies](https://x.com/manxlab/status/2123885185749971440)). His own claims of 1M+ impressions in a day were not independently audited.

What's missing: process behind the @grok hits (why this question, what failed); early pre-monetization logs from before the 40-day mark; tests that are not a money question or a payday screenshot. The @grok format is already crowded.

### 3. @Denche2005 (Denys Cherednychenko) -- 6,656 followers

Bio: data engineer, building in public, "$7K earned from X," grow-on-X playbook link, $10K MRR goal. He says he started posting on this account on Sept 27, 2026, and does 300+ replies a day by hand (his claim, not measured here). Following 2,630.

What he posts: the same @grok-question machine, blunt one-liners and "X is dead" lists, proof posts with exact dollar figures, occasional utility threads (hooks, AI-reply-spam checks).

Best retrieved formats: @grok view outliers up to [788,717 impressions](https://x.com/Denche2005/status/2119688438140006895) (he has claimed 1M-view posts; none at 1M+ were retrieved). Reply outliers from lists and hot takes, even when views are mid: "A 5K account on X is worth more than a college degree" ([193 likes, 123 replies, 9,233 impressions](https://x.com/Denche2005/status/2124300579740565720)); "linkedin is dead..." ([88 replies](https://x.com/Denche2005/status/2125201962769711136)). Recent 24-original median was about 28 likes and 2,287 impressions. High daily volume.

What's missing: a public breakdown of which of the 300 replies actually move the account; flop logs; and (in the retrieved set) less overlap with manxlab's @grok template. The playbook is a product, not an open lab notebook.

### 4. @omarvvvr (Omar) -- 6,044 followers

Bio: "20 | Founder / Grow on X ... ($1.073MRR) / get the playbook -> ... $290." Account created April 2025.

What he posts in the Nov 23-25, 2026 sample (25 originals): milestone/connect posts, either/or AI polls, general curiosity questions, and @grok prompts (8 of 25 had @grok; 22 of 25 had a question). Median 19 likes, 985 impressions, 12 replies. The $1.073 MRR and $290 playbook were not checked against a product page in this pass.

Best in that sample: 6,000-follower celebration / "let's connect" ([136 likes, 2,792 impressions, 110 replies](https://x.com/omarvvvr/status/2125028025867837688)); "You can only use one AI for the next 7 days" ([67 likes, 76 replies](https://x.com/omarvvvr/status/2125216631844425975)). Playbook teaching was not visible in this 2-day window (gap).

What's missing in the retrieved sample: receipts, experiment writeups, and the playbook ideas in public form. A lot of the recent reach is polls and connect posts.

### 5. @TTrimoreau (Thomas Trimoreau) -- 17,840 followers

Bio: 26, founder, product links, "DM for collabs." A retrieved search post said he wants to help people grow on X after going from 0 to 17k+ in under 10 months. That older thread was not fully re-fetched; recent posts were.

What he posts (25 originals, Nov 24-25): a high volume of short questions about X vs TikTok, payouts vs brand deals, engagement farming, and "let's connect" intros. 22 of 25 had a question. Median 22 likes, 1,226 impressions, 20 replies.

Best in sample: founder intro / connect ([155 likes, 4,015 impressions, 145 replies](https://x.com/TTrimoreau/status/2125232972492357711)); "6 months on X to 2K vs 3 TikToks to 100K, are we wasting our time?" ([66 likes, 4,567 impressions, 66 replies](https://x.com/TTrimoreau/status/2125071911143047181)); "X pays you... you spend the payout promoting... are we just paying X to pay us?" ([36 likes, 32 replies](https://x.com/TTrimoreau/status/2125153700662665464)); also a brand-deals-beyond-payouts post and "how many followers before brands reach out."

What's missing: personal receipts and a method. The questions are sharp, but they often stop at the prompt. Connect intros still do a lot of the reply work.

### 6. @Rakshaweb3 (Raksha Devi) -- 7,461 followers

Bio: "I help founders grow their personal brand on X and turn followers into inbound leads."

What she posts: founder-brand advice (problem-first, CTA, repeat the same ideas). The `get_users_posts` pull only returned 4 originals, all on Nov 25, 2026, so this sample is thin. Median in those 4: 20 likes, about 326 impressions, 7-8 replies. A wider search also found ["X Algorithm Update: Small Accounts, Pay Attention"](https://x.com/Rakshaweb3/status/2115801611067089310) (964 impressions, 50 likes) and a "Want to Grow Your X Account" post ([1,181 impressions, 51 likes](https://x.com/Rakshaweb3/status/2124164444918054970)).

What's missing: small-creator payout path (the bio is founder inbound, not X monetization for under-5k creators); experiment receipts; and a broader recent-originals sample than one morning of posts.

### 7. @lucas_b_x (Lucas) -- 806 followers

Bio: co-founder, "building X funnels that print | content engineer | 60M+ views, multi-6 figures generated for clients." Pinned note (Oct 18, 2026) claims $109.8k in confirmed client revenue in 60 days from X posts and 3M impressions (his claim on the post: 9 likes, 765 impressions at the profile lookup).

What he posts (25 originals, Nov 6-20): how-to systems for founder X accounts (research scrapers, scoring posts by views, why views do not book calls). Median 4 likes, 170 impressions, 1 reply. Highest in sample: 10 likes, 385 impressions.

Best format in sample: blunt operator threads about the unglamorous system behind an X account that books calls. Low public reach on his own profile.

What's missing: proof on his personal account that matches the client claims in the pin; a small-account version of the system; anything a 1k-follower creator can run without an agency stack. Useful to study, not to imitate as a reach model.

### 8. @x_research_kr (Nabdeuk Lab) -- 9,290 followers

Bio: "Proving X Growth with Data" / Korean-language X lab, toolkits, AI and semiconductor insights.

What he posts: the account is positioned as X growth with data. A retrieved quote of Ryan's Growth Manual argued the interesting part was the impression graph under the 13 laws, not the laws themselves ([24 likes, 814 impressions](https://x.com/x_research_kr/status/2125386736142594306)).

The Nov 25 `get_users_posts` sample was only 6 originals, all that morning, and they were Korean general/AI/news and image-prompt posts, not X growth analysis. Median 3 likes, about 90 impressions. Gap: the "growth with data" lane was not visible in that same-day original-post sample. Do not assume the whole feed looks like the Ryan quote.

What's missing for Ali's English-speaking under-5k audience: an English, small-account, test-by-test version of "prove growth with data."

### 9. @jbfinancebull -- 2,698 followers

Bio: finance / CPA first, plus "If you wanna grow on X click the link in bio." Account created Sept 2026.

What he posts (25 originals, Nov 24-25): mostly finance video and market takes, with a minority of X growth tips ("support others," "drop the ego about follower ratio"). Median 42 likes, 966 impressions, 15 replies, skewed by one huge finance video. 17 of 25 had media.

Best in sample: bank-forecast video ([1,447 likes, 520,096 impressions](https://x.com/jbfinancebull/status/2125345212201627795)); "The number one thing X has taught me... Support OTHERS" ([178 likes, 3,518 impressions, 74 replies](https://x.com/jbfinancebull/status/2125289376254963848)). Growth tips are secondary and softer than the finance outliers.

What's missing: he is not a dedicated growth account. The growth posts are generic encouragement, not receipts.

### 10. @shahriarhosaiin (Shahriar) -- 298 followers

Bio: founder-led content strategy for tech startup founders. Small account, but some recent posts already outperform his median (4 likes, 337 impressions).

What he posts (24 originals, Oct 25 to Nov 25): content-education videos and list posts ("10 X accounts to follow," including @ryangrowthh for X growth). He also wrote that he studied Ryan's run (a search hit, 242 impressions).

Best in sample: video/link posts with [168 likes, 7,272 impressions, 246 bookmarks](https://x.com/shahriarhosaiin/status/2124918225884631379) and the pinned [161 likes, 13,711 impressions, 297 bookmarks](https://x.com/shahriarhosaiin/status/2124601784761225534); the follow-list ([121 likes, 7,372 impressions, 206 bookmarks](https://x.com/shahriarhosaiin/status/2124108762772623639)).

What's missing: he is curating bigger teachers, not yet running a public small-account experiment log of his own growth (298 followers). Bookmark-heavy educational packaging is the usable lesson.

### 11. @chaosengineerr (Wahab Khan) -- 3,240 followers

Bio: "28 | 9-5 engineer. building 2 products after hours. figuring out X + AI in public so you don't have to."

What he posts (25 originals, Nov 23-25): short founder/X takes and questions, some @grok (3 of 25). Median 5 likes, 146 impressions, 4 replies. Close in spirit to Ali (engineer, posting the learning), much quieter than the payout accounts.

Best in sample: "kinda weird that every founder wants distribution and almost nobody wants to post" ([15 likes, 363 impressions, 16 replies](https://x.com/chaosengineerr/status/2125092045240885281)); "the engineer who learns to market will beat the marketer who learns to code" ([11 likes](https://x.com/chaosengineerr/status/2124820264219238459)).

What's missing: receipts and tests. The "figuring out X in public" promise is not yet backed by numbers in this sample.

### 12. @JohnJoseph11271 (John) -- 3,519 followers

Bio: brand strategist turned vibecoder, Cape Town, "testing ideas, shipping what works." Goal in his posts: 10k followers by mid-2027.

What he posts (25 originals, Nov 13-25): a mix. Connect / "human check" / "say hello" posts; bot complaints; milestone posts; and some actual teaching ("THE X GROWTH PLAYBOOK: PART 1/10," qualifying impressions vs raw views, 500k impressions bar). Median 11 likes, 421 impressions, 7 replies.

Best in sample were the connect posts, not the playbook: "I'd rather have 1,000 real connections than 10,000 empty followers" ([153 likes, 4,259 impressions, 122 replies](https://x.com/JohnJoseph11271/status/2124557847585505308)); "Drop a comment, say hello" ([150 likes, 159 replies](https://x.com/JohnJoseph11271/status/2123646317570486279)). The playbook part 1 only did [7 likes, 556 impressions](https://x.com/JohnJoseph11271/status/2122328198679519656). A monetization explainer ("200K views doesn't mean 200K qualifying impressions") did [5 likes, 293 impressions](https://x.com/JohnJoseph11271/status/2121339819943252287).

What's missing: the teaching underperforms the engagement farming, so the "playbook" is not what the timeline rewards him for. Also a gap Ali can learn from: do not let connect posts become the strategy.

## Practitioner accounts (receipts or reach, not mainly teachers)

### 13. @pcshipp (pc) -- 13,968 followers

Bio: software engineer building mobile and web apps. Similar background to Ali.

What he posts: a search sample had clear payout receipts: ["X paid me $310 for 340K verified impressions"](https://x.com/pcshipp/status/2083924772375916729) (5,803 impressions, 43 likes) and ["X paid me $410.14 for 290k verified impressions"](https://x.com/pcshipp/status/2088634466646593785) (3,201 impressions, 83 likes, 46 replies). Recent 25 originals (Nov 22-25) were mostly blunt founder one-liners, not payout posts. Median 25 likes, 2,740 impressions, 18 replies.

Best in the recent sample: "vibe coding is fun until you have to market it" ([370 likes, 18,349 impressions, 126 replies](https://x.com/pcshipp/status/2124665483102490836)); "I haven't seen a single person succeed with Google Ads" ([292 likes, 41,456 impressions, 182 replies](https://x.com/pcshipp/status/2125207313099461057)); Google Play 12-tester complaint ([145 likes, 51 replies](https://x.com/pcshipp/status/2125463240855740576)).

What's missing: he shares payout numbers and sharp takes, but not a repeatable "here is the test design" log. Still a useful proof-and-one-liner model.

### 14. @MtroX207 -- 18,380 followers

Bio: "Web3 guy | Content creator | NFT maxi."

A wider search showed a repeating payout format, "X paid me $X for Yk verified impressions / W or L?": [$134 for 279k](https://x.com/MtroX207/status/2088488992799162768) (4,144 impressions, 199 likes, 125 replies); [$92 for 219k](https://x.com/MtroX207/status/2093569640236810534) (1,732 impressions, 108 likes, 69 replies); [$80 for 245k](https://x.com/MtroX207/status/2124178195243237734); [$63 for 156k](https://x.com/MtroX207/status/2108791952816972228).

Recent 25 originals (Nov 23-25, 2026) were web3 "GM" and news reactions, not payout posts. Median 82 likes, 1,232 impressions, 42 replies. Top was a gig thank-you (216 likes) and "Happy Tuesday" (181 likes, 174 replies).

What's missing: teaching. The payout posts are engagement bait ("W or L?"). Recent sample is not a growth feed.

### 15. @vanshu (Vanshika) -- 10,103 followers

Bio: "I make things go viral | AI, tech, crypto." Listed 115.

Search sample: payout math comparing weeks, ["X paid me $154 this week for 3M total / 300k verified, whereas i got $502 for 1M total / 211k verified"](https://x.com/vanshu/status/2124046164970594578) (24,856 impressions, 290 likes, 120 replies). Useful as raw monetization curiosity.

Recent 25 originals (Nov 1-24) were dominated by a personal UK visa-rejection story, not growth teaching. Median 113 likes, 10,335 impressions, 37 replies. Best: visa story ([1,399 likes, 1,985,041 impressions, 896 replies](https://x.com/vanshu/status/2120811417624625188)); follow-up on the rejection reason ([449 likes, 116,765 impressions](https://x.com/vanshu/status/2120860131206558017)).

What's missing for this niche: she is a virality / personal-story account who sometimes posts payout math, not an X growth teacher.

## Adjacent accounts (looked up, not the core lane)

### 16. @tobiadonadon_ (Tobi) -- 14,349 followers

A search hit, ["i grew my X account to 14,236 followers in 55 days"](https://x.com/tobiadonadon_/status/2125292434779173356) (11,676 impressions, 144 likes), used packaging that resembles Ryan's growth threads. The recent 24 originals (Nov 22-24) were app UX, design taste, and conversion videos, not X growth teaching. Median 26.5 likes, 2,576 impressions. Strong media (18 of 24). Top posts in the 400-like / 20k-49k impression range were product/UX, not growth playbooks. Treat the growth thread as a possible one-off or format borrow, not the current account thesis. I did not re-fetch that older thread's full metrics in the posts pull.

### 17. @tonysimons (Tony Simons) -- 13,037 followers

Mentioned in an earlier search post as running X growth off Grok Bots. Current bio and the Nov 20-25 sample are about Hermes Agent setup, model polls, and community thanks. Median 15 likes, 1,471 impressions. Top: a Hermes model poll ([52 likes, 10,153 impressions, 71 replies](https://x.com/tonysimons/status/2124993455877206351)). Not a current X growth teacher in the retrieved sample. The Grok Bot growth system is a side signal only.

### 18. @Alex1here -- 3,794 followers

Search had ["Someone asked me how I grew my X account"](https://x.com/Alex1here/status/2100869714037850219) (3,773 impressions, 92 likes). Recent 25 originals were almost all tech images and takes (24 of 25 had media). Median 24 likes, 649 impressions, but a "WINDOWS 12 LEAKED" image did [10,948 likes, 77,969 impressions](https://x.com/Alex1here/status/2122203120499560574), and a job-market screenshot did [524 likes, 92,545 impressions, 114 replies](https://x.com/Alex1here/status/2124102004788346968). Not an X growth account. Useful only as a reminder that a single image can outrun a growth thread.

### 19. @Anas_founder (Anas) -- 2,410 followers

Search had a real payout receipt: ["Just got my X payout... X paid me : $42.82 for 55k impressions"](https://x.com/Anas_founder/status/2098729216388841514) (782 impressions, 21 likes at search time). The recent `get_users_posts` window was older (Oct 12-23) and was iOS-app build-in-public ($0 sales, free trials canceled, tool polls, "hey founders, let's connect"). Median 4 likes, 176 impressions. Closest retrieved twin of Ali's old lane, not of the new one.

## Looked up, not added to the roster as X growth teachers

These resolved in the profile batch, but I did not pull a 25-post growth sample, and the bios are not "X growth / payouts" as the main topic:

- @thedankoe (1,089,363 followers), @dickiebush (448,375), @Nicolascole77 (228,987): digital writing and personal brand at a much larger scale. Pinned posts were looked up; recent originals were not sampled. Adjacent writing teachers, not small-account X monetization.
- @milesdeutscher (680,177) and @aiedge_ (81,467): AI / media brands Ryan does growth for, not X-growth education accounts.
- @justinwelsh resolved to a 197-follower account whose bio is "I'm awesome." That is not the well-known Justin Welsh creator. Do not treat it as him.
- @SajidAli_AI (22,865) and similar search hits posted "let's support each other and grow" and hooks that echoed Ryan's "10,000+ followers in 35 days" language. Recent sample median was 5 likes. Treated as noise / engagement-pod, not a model.
- @PixelRainbowNFT (38,117) has Grok Bot templates in the bio. Recent posts were NFT / Hermes, median 1 like. Not a growth teacher in the sample.

## Cross-cutting picture

What is already crowded: packaged "laws" and masterclass assets (Ryan); @grok money/jobs questions (manxlab, Denche, and copycats); payout screenshot plus "W or L?"; connect intros and human checks; copy-paste "I grew to 10k in N days" threads; generic algorithm listicles.

What travels: for teachers, packaged proof and bookmarkable guides. For practitioners, uncomfortable questions, blunt one-liners, and personal stories with stakes. For small accounts in this set, connect posts often beat teaching posts on replies (see @JohnJoseph11271). That is a trap if Ali wants to be known for growth hacks, not for "let's connect."

## 5 gaps Ali could own

1. **Receipts from a still-small account.** The loud teachers in this scan report from after the spike (13k in 50 days, monetized in 40 days, $5k-$7k earned). Almost nobody is publishing the under-5k, pre-monetization stretch as a live lab notebook. Ali is at 1,276 today. That is the opening.

2. ** "I took their winning format, changed one thing, ran it at 1.2k, here's the number."** Everyone copies @grok questions and payout screenshots. Almost no retrieved account posts a clean before/after of someone else's format at a small size, including flops. That is already Ali's stated strategy.

3. **Engineer tests of the messy mechanics.** People talk about the algorithm. Few show tests: OCR vs impressions (Ali already has a 255k vs 50k example), posting through the API vs the app, a homemade dashboard, what actually counts toward monetization. @JohnJoseph11271 tried a qualifying-impressions explainer and it barely moved. The gap is not "mention OCR." It is "here is the test, here is the screenshot, here is what I still don't know."

4. **How to grow in public without leaking a product.** The default advice in this niche is share more. Ali left iOS building in public after seeing other builders get their apps and marketing copied. Small creators who also ship something have almost no serious voice on what to publish vs what to keep offline.

5. **Monetization math for small and non-US accounts.** Payout posts are usually "W or L?" bait, often with US-centric examples. There is room for plain breakdowns: verified vs total impressions, payout swings, and what a Germany-based small account actually sees, without turning it into engagement bait.

Do not try to out-package Ryan or out-volume Denche in month one. Own the lab notebook from a small account, with an engineer's measurements and a clear rule about what not to share.
