# Viral long-form articles: what works, as testable rules

Research run Sunday Dec 6, 2026, about 14:50 to 15:40 (Asia/Damascus, UTC+3). For Ali Homsi (@Ali_Homsi). Nothing published to X.
Raw pulls: `research/viral-article-raw/` (bookmarks JSON, 12 X Article texts, 10 blog HTML pages, 39 downloaded article images, contact sheets).
Sibling research on Ryan and Denche posts (short posts, not articles): `research/ryan-denche-media-2026-12-06.md`.

## 0. How this was done, and its limits

- X Articles: read from Ali's own bookmarks with the user-X plugin (`get_users_bookmarks`, id 471053515). That call returns each Article's full text, title, engagement, and its media (photo, video, gif). I downloaded 39 of the article images and looked at them, so every chart and screenshot claim below about those images is verified by eye. Embedded-tweet blocks are not returned by the API, so tweet-embed rules lean on visible text and screenshots, and are marked lower confidence.
- Blogs and newsletters: fetched with curl and counted (images, figures, headings, words). Performance signal for blogs is Hacker News points from the public Algolia API (a proxy, not reach). Newsletter signal is likes and comments on the page.
- Engagement is one snapshot (Dec 6). X "impressions" are the post's impressions. No control group, so every rule is "this pattern shows up in articles that did well", not proof of cause.
- X reads used: 2 calls to `get_users_bookmarks` (96 posts each, 192 post objects). 0 calls through the `x` namespace. Well under the 60 budget.
- Confidence tags: **H** = 4 or more articles show it, **M** = 2 to 3, **L** = 1, or inferred from text only.

## 1. Article list (19 creators, 3 formats, plus 1 not re-analyzed)

Metrics read Dec 6, 2026. Compact numbers. "bm" = bookmarks.

### X Articles (11 creators, metrics from X, source: Ali's bookmarks read)

| # | Creator (followers) | Article, link | Performance signal | Words / body visuals |
| --- | --- | --- | --- | --- |
| 1 | @miguelrodrov (2.6k) | [How I got to 1,000 followers on X in 5 days using Grok Bot](https://x.com/miguelrodrov/status/2125204409827184704) | 421.5k impressions, 4.1k bm, 1.9k likes, 296 replies, 90 reposts (bm rate 0.98%) | 1.4k / 0 (banner only) |
| 2 | @miguelrodrov | [How to write viral Articles on X using Grok Bot](https://x.com/miguelrodrov/status/2129228914845266096) (Ali's saved post, section 5) | 218.3k impressions, 3.2k bm, 1.3k likes, 238 replies, 58 reposts, 42 quotes (bm rate 1.46%), 21 hours old | 1.0k / 0 (banner only) |
| 3 | @TonyChanBuilds (5.3k) | [How I got 2,800 followers on X in 4 weeks using Grok Bot](https://x.com/TonyChanBuilds/status/2125760008654667928) | 159k impressions, 1.1k bm, 625 likes, 149 replies | 1.3k / 0 (banner only) |
| 4 | @gregisenberg (786k) | [How to get dangerously good with AI agents](https://x.com/gregisenberg/status/2128546860163879229) | 4.85M impressions, 66.1k bm, 19.2k likes, 2.3k reposts (bm rate 1.36%) | 6.1k / 4 diagrams |
| 5 | @0xarcos (1.4k) | [Skill Engineering + Hooks: Why Claude Ignores Your CLAUDE.md](https://x.com/0xarcos/status/2126356728316895387) | 2.08M impressions, 953 bm, 334 likes (bm rate 0.05%) | 3.7k / 10 slides and charts |
| 6 | @PaulSolt (24.8k) | [$250 to $5K MRR: 5 App Store Packaging Rules](https://x.com/PaulSolt/status/2045580498232373433) | 454.7k impressions, 3.7k bm, 911 likes (bm rate 0.82%) | 1.3k / 9 (2 videos) |
| 7 | @eglitisX (4.9k) | [How I got 3x in MRR with just 3.7M views using only Trial Reels (FULL TUTORIAL)](https://x.com/eglitisX/status/2125937729200685569) | 219k impressions, 1.7k bm, 435 likes (bm rate 0.75%) | 2.8k / 15 |
| 8 | @iancccho (2.2k) | [The Exact Phone Setup I Use to Get 10M US Views From Argentina](https://x.com/iancccho/status/2126008590078980267) | 55.1k impressions, 1.5k bm, 505 likes (bm rate 2.77%) | 1.2k / 6 |
| 9 | @PerezHatesAI (2.3k) | [I Built an AI Team With Grok Bot 1.0 That Generated 3.5M+ Views in 48 Hours (Full Workflow)](https://x.com/PerezHatesAI/status/2127749758932398582) | 132k impressions, 581 bm, 228 likes | 5.9k / 20 |
| 10 | @gianmauric (1.5k) | [The Complete System for Growing With TikTok Slideshows in 2026](https://x.com/gianmauric/status/2127134419232366595) | 56.5k impressions, 317 bm, 89 likes | 1.2k / 2 plus a gif |
| 11 | @paco_roadto10 (857) | [7 TikTok slideshow formats to test for your app](https://x.com/paco_roadto10/status/2126013124264542408) | 20.1k impressions, 231 bm, 67 likes (bm rate 1.15%) | 1.7k / 7 (6 videos) |
| 12 | @reezus (357) | [how we recovered 80% of our shadowbanned TikTok accounts](https://x.com/reezus/status/2129380232662552748) | 6.2k impressions, 282 bm, 104 likes (published today, still young; bm rate 4.5%) | 1.8k / 5 |

Also on the list, from earlier research today (not re-analyzed here): @0xCloudvex X Article "Set Up a Chief of Staff That Runs Your Week", 199k views, 158 bm, 78 likes ([post](https://x.com/0xcloudvex/status/2126664781998219305), source `articles/sources-gaps.md`).

### Blogs and newsletters (7 creators plus 1 org, metrics from Hacker News and the pages)

| # | Creator | Piece, link | Performance signal | Words / visuals |
| --- | --- | --- | --- | --- |
| 13 | Andrej Karpathy (blog) | [A Recipe for Training Neural Networks](https://karpathy.github.io/2019/04/25/recipe/) | HN 413 points, 32 comments ([item](https://news.ycombinator.com/item?id=19749699)) | 3.9k / 0 images |
| 14 | Eugene Yan (blog) | [Patterns for Building LLM-based Systems & Products](https://eugeneyan.com/writing/llm-patterns/) | HN 436 points, 55 comments ([item](https://news.ycombinator.com/item?id=36965993)) | 13.6k / 30 images, table of contents |
| 15 | Chip Huyen (blog) | [Building LLM applications for production](https://huyenchip.com/2023/04/11/llm-engineering.html) | HN 249 points, 96 comments ([item](https://news.ycombinator.com/item?id=35565212)) | 5.7k / 13 images, 1 table |
| 16 | Gergely Orosz (Pragmatic Engineer newsletter and blog) | [The Product-Minded Software Engineer](https://blog.pragmaticengineer.com/the-product-minded-engineer/) | HN 616 points, 142 comments ([item](https://news.ycombinator.com/item?id=21732027)) | 1.9k / 0 images |
| 17 | Patrick McKenzie (blog) | [Salary Negotiation: Make More Money, Be More Valued](https://www.kalzumeus.com/2012/01/23/salary-negotiation/) | HN 596 points, 193 comments ([item](https://news.ycombinator.com/item?id=3501366)) | 7.0k / 1 image |
| 18 | Mitchell Hashimoto (blog) | [My Approach to Building Large Technical Projects](https://mitchellh.com/writing/building-large-technical-projects) | HN 384 points, 52 comments ([item](https://news.ycombinator.com/item?id=45535202)) | 2.1k / 0 images |
| 19 | Jorge Mazal, guest post in Lenny's Newsletter | [How Duolingo reignited user growth](https://www.lennysnewsletter.com/p/how-duolingo-reignited-user-growth) | about 1K likes, 77 comments on the page (994 likes per [newsletterinsights.io](https://newsletterinsights.io/newsletter/lenny)); a top-2 post by engagement on that list | 4.6k / about 11 images plus 5 captioned figures |
| 20 | Anthropic (org blog, not an individual) | [Building effective agents](https://www.anthropic.com/research/building-effective-agents) | HN 763 points, 121 comments ([item](https://news.ycombinator.com/item?id=42470541)) | 2.7k / 8 captioned figures |

Supporting source, not counted: Justin Welsh, ["The content nobody likes (but everyone remembers)"](https://www.justinwelsh.me/newsletter/the-content-nobody-likes-but-everyone-remembers). Self-reported in the essay: his most viral post (about 11M views) produced under 10 customers, while a personal-story article reached 130k people and he tracks 47 sales from it. No article-level public metric, so it is used only for the "story over virality" point.

Metrics-only candidates seen but not analyzed: @tobiadonadon_ "How to Stop Making your Apps Look Like AI Slop" (820.6k impressions, 3.7k bm, per `ideas/bookmark-library-2026-11-30.md`).

## 2. What each article does (compact notes)

Format per line: proof | visuals and charts | embedded or quoted posts | structure.

- **#1 Miguel, 1,000 followers.** Proof: dated before/after in the first 2 lines (67 followers on 17 Nov, 1,000 on 21 Nov), then a day-by-day ledger (18 Nov: 189 replies, 223 new followers; 19 Nov: 163 and 193; 21 Nov: 272 and 267), a baseline failure (GitHub launch post: 663,478 impressions, 36 likes, 6 replies), "No giveaway. Nothing posted for me." | banner only, black, result in white, "using Grok Bot" in grey, mascot on the right (viewed) | quotes his own posts in text with their reply counts ("716 new followers in 4 days" got 126 replies), no visible embeds | 1.4k words, no TL;DR, 11 sections, a 9-step copyable list, ends with one link plus one question with 👇. Share post: 3 short lines.
- **#2 Miguel, how to write viral Articles (Ali's saved post).** See section 5.
- **#3 Tony Chan.** Proof: dated ledger (Oct 28: 50 followers, next morning 226; Nov 4: 726; Nov 9: 1,000; Nov 14: 1,559; Nov 18: 2,000; Nov 24: 2,582), a timestamped event (posted 4:44 AM, repost at 8:31 AM, 347k impressions that afternoon), an A/B (11 posts a day to 6, average views 750 to 980), a follower audit (2,083 scanned, 98% real, 27 bots), "One honest note: I pay for X Premium" | banner only (viewed) | quotes the three-line intro post and its numbers (243 replies, 13.2k views) | 1.3k words, same skeleton as #1, ends with a free-guide link plus "which part would you hand to Grok Bot first? 👇".
- **#4 Greg Isenberg.** Proof: process, not numbers. Promise plus "seven parts, each with prompts and files you can copy" | 4 box-and-arrow diagrams on white, each with a sentence title ("The edge is the setup around the model", "The agent keeps a change only when the pass rate goes up"), one yellow accent on the key node, 5 boxes or fewer; first diagram at about 2% of the article (viewed) | none visible | 6.1k words, numbered parts, copy-paste prompt blocks throughout, sign-off links. Share post is link-only.
- **#5 @0xarcos.** Proof: his own failure log, "422 skipped steps in 21 days, 168 times it answered without opening the file", shown as a ranked bar table titled "6 ways Claude skips a skill." | 10 slides, all one template (off-white, monospace labels, orange accent), each with a sentence title (viewed). The key chart is horizontal bars with value labels, top 2 bars orange, subtitle "422 skipped steps in 21 days, from my Stop hook's log. every one was written in the skill.", footer "top two: 274 of 422" | none visible | lead-in sentence, chart, then a readout ("Look at the top two rows. 274 of 422."). "00. The 30-second version" at about 8%, sections numbered 00 to 0X, ends with 3 arrow CTAs (bookmark, follow, reply with the rule). Share post: number, number, what's inside, ↓.
- **#6 Paul Solt.** Proof: a case study with real app store screenshots, an MRR line chart with one value marker ($5,031), icon mood boards | 9 visuals incl. 2 videos | credits the source creator by name and links his post and video | 1.3k words, 5 numbered rules, ends with P.S. and P.P.S. downloads.
- **#7 Eglitis.** Proof: an "authority check" block in the first 4% (last 30 days: +3.7M views = +7.5K followers = about 30K attributed downloads), "you can go and fact check me in real time", an MRR chart annotated "start of trial reels" | 15 visuals: dashboards, screenshots, and a screenshot of reader replies reading "drop the article", "waiting for the playbook" (demand proof, viewed) | screenshot of replies as embedded social proof | 2.8k words, table of contents plus Summary at 5 to 9%, chapters.
- **#8 Ian.** Proof: 10M views in 30 days in the first 2 lines, a phone screenshot with a red circle around "9.3M views in the last 30 days" and the identity blurred (viewed) | 6 phone screenshots, each tied to one numbered step | none | 1.2k words, steps, ends with a bio line of real numbers and "Follow me for the rest of the playbook".
- **#9 Perez.** Proof: "The result first" is section 1, native analytics screenshots with blurred thumbnails, then a screen recording "in case anyone thinks these screenshots are fake" | 20 visuals: analytics, bot-chat screenshots, an org chart, a calendar | none visible | 5.9k words, "This is the exact prompt I give my Researcher" blocks, ends with a consulting plus tool pitch.
- **#10 Gian, #11 Paco.** System and format catalogs. 1.2k and 1.7k words, 2 and 7 media (Paco's are mostly videos of example slideshows), prompt blocks labeled "prompt :", short closing line.
- **#12 Reezus.** Proof: "80% recovery over the last 90 days. 100% in the last 30." in line 1, dated comparisons, 5 screenshots with labels like "SEPARATE ACCOUNT" and "intervening text omitted" (viewed), "if analytics aren't available, write that" | cover banner carries the number (0 to 18K views) | none | 1.8k words, copy-paste message templates in blocks, ends with a GitHub skill link.
- **#13 Karpathy.** Born from a tweet that "got quite a bit more engagement than I anticipated", expanded to long form. No images, 2 headings, a numbered recipe. Ends with the outcome checklist.
- **#14 Eugene Yan.** Opens with a quote, table of contents, 30 images with descriptive alt text (for example "BERTScore (left) vs. MoverScore (right)"), each pattern uses one skeleton: "X: To <purpose>", Why, More about, How to apply. Cites practitioner tweets as sources. Ends with a subscribe line (13.2k readers).
- **#15 Chip Huyen.** Header links its HN, LinkedIn and Twitter discussions. Parts I to 3, 13 images, 1 table, cites tweets as use-case evidence, ends with practitioner quotes.
- **#16 Gergely.** Text only, 9 numbered traits, each header an outcome ("Offering product/engineering tradeoffs upfront"), then tips. 
- **#17 McKenzie.** 7k words, 1 image, 13 sentence-length rule headers ("Never Give A Number First"), editor's note up top: "At nearly 7,000 words ... Bookmark it and come back later."
- **#18 Hashimoto.** Narrative arc headers (The Starting Line, Early Results, Sprint to Demos, Build for Yourself, Packaging it Up), text only, links his own tweet.
- **#19 Lenny / Mazal, Duolingo.** Three-phase story. 5 figures, every caption is a full sentence with the takeaway ("The first attempt to reignite growth through more gamification resulted in a dumpster fire."). A viral meme is used as evidence. Sections end with "Overall results" and "Parting thoughts".
- **#20 Anthropic.** 8 captioned figures in 2.7k words (2.9 per 1k), Summary plus appendices, each pattern gets a "Workflow:" header and one diagram.

Density, measured: blog set 2.2 to 2.9 visuals per 1k words where visuals are used (Eugene 2.2, Chip 2.3, Anthropic 2.9, Lenny about 2.4 to 3.4); X Articles with body media: median 3.4 per 1k words, range 0.7 (Greg) to 7.0 (Paul Solt). Text-only winners: #1, #2, #3 (banner only), #13, #16, #18.

## 3. Best practices (30 rules, plus 6 from the saved post in section 5)

Each rule has a pass/fail test, the articles that show it, and a confidence tag.

### A. Proof display

1. **Open with proof, not the topic.** Lines 1 to 3 hold a result plus a time window or two dated numbers. Test: the first 150 words contain at least 2 real numbers, at least 1 with a date or period. Shown by #1, #3, #5, #7, #8, #12, #2. **H**
2. **First proof inside the first 10%.** Either a visual (screenshot, chart, diagram) or 3 or more dated numbers. Test: scroll to 10% of the article, a reader has seen real evidence. Visual route: #4 (diagram at 2%), #7 (stat block at 3%), #8 (screenshot at 1 to 2%), #9 (analytics at 4%). Number route: #1 and #3, which are banner-only and still did 421k and 159k. **H**
3. **One proof visual per claim, framed by two sentences.** A lead-in sentence says what the image shows, then the image, then a readout sentence that names the one number to look at. Test: every proof image has a lead-in and a readout within 2 paragraphs. #5 ("sorted. Every row was a step written in the skill." then the chart, then "Look at the top two rows. 274 of 422."), #12, #19. **M**
4. **Show the raw source, hide only identity.** Native analytics screenshot, screen recording, or live link, with names blurred and a circle on the one number. Test: each headline number has a source screenshot or link within 3 paragraphs. #9 ("just in case anyone thinks these screenshots are fake" plus a recording), #8 (red circle on 9.3M), #7 ("fact check me in real time"), #12 ("intervening text omitted"). **H**
5. **Put an honest note in the first 10%.** What you did, what you did not do, and what you cannot prove. Test: one sentence by 10% that limits the claim. #1 ("No giveaway. Nothing posted for me."), #3 ("One honest note: I pay for X Premium"), #12 ("unavailable doesn't mean 0%"), #2 ("I don't know how X decides who sees an Article"). **H**
6. **Ledger section with dated numbers.** A day-by-day or week-by-week run of at least 5 dated data points in one section. #1, #3, #12. **M**
7. **Show the baseline or the failure.** One honest bad number before the win. #1 (663,478 impressions, 36 likes), #3 (4 YouTube channels, little talk-back), #19 (the "dumpster fire" attempt), #5 (422 skipped steps). **H**
8. **Every number traces to a source file or a bot read, never memory.** Test: a number ledger exists and covers 100% of the figures. #2 step 2 ("Ask Grok Bot to pull the numbers from X. Don't type them from memory"), #4 ("Every number matches the CSV" inside a prompt). **M**
9. **Ship a copyable artifact as proof of method.** Prompt blocks, templates, files, or a repo. Test: one copy-paste block in every section that teaches a step. #4, #9, #12 (GitHub skill), #6 (downloads), #11. **H**
10. **Small account is the hook, say it.** State follower count next to the result. #1 (67 followers), #3 (39), #8 (2.2k followers, 10M views), #5 (1.4k followers, 2.08M impressions). **M**

### B. Graph and chart standards

11. **The chart title is the takeaway sentence.** Not "Impressions by post". Test: read only the titles, you get the argument. #5 ("6 ways Claude skips a skill."), #4 (sentence titles on all 4 diagrams), #19 (sentence captions on all 5 figures), #20 (captioned figures). **H**
12. **One accent color on the one thing the text discusses.** Everything else neutral. Test: only the discussed bar, node or number is colored. #5 (top 2 bars orange, rest black), #4 (one yellow node per diagram), #8 (red circle). **H**
13. **Direct labels, plus scale, period, and source in a one-line subtitle.** Value on each mark, no legend hunt, "n = , date range, where it came from". #5 (value labels, "422 skipped steps in 21 days, from my Stop hook's log"). **M**
14. **Annotate every jump with the event that caused it, but only events the log confirms.** #7 (MRR line with "start of trial reels"), #6 (value marker on the MRR line), #19 (caption names the cause). **M**
15. **Pick the chart by the claim.** Compare values: horizontal bars. Change over time: line with event markers. Process: boxes and arrows, 5 nodes or fewer, one loop. Ranked list: a table-style bar. No pies. #5, #4, #6, #7. **M**
16. **Density: about 3 visuals per 1k words in how-to sections.** Range 2 to 5. Test: no stretch of more than 400 words of how-to text without an image, diagram, or code block. Blog set 2.2 to 2.9, X Articles median 3.4. A 3.8k word guide lands at 8 to 13. **H**
17. **One wide template for all charts.** 2:1 to 2.5:1 landscape, same fonts and colors across the article so images read as one set. #5 (all 10 at 2.5:1), #4, #1 and #3 banners (2.5:1). **M**
18. **When values span orders of magnitude, use a log axis or a "x followers" label and say so in the subtitle.** No source article (a design rule added for Ali's 89 versus 261,902 impressions). **L, own rule**

### C. Tweet and post embedding

19. **Embed the post that proved demand, near the top, as the origin story.** Then expand it into the long form. #13 (the article exists because a tweet overperformed), #15 (header links the Twitter thread and discussions). **M**
20. **Beside every embed: timestamp, author, and the number in text.** The embed shows the post, the text gives the metric and why it is here. #3 ("posted one line at 4:44 AM ... 347,000 impressions"), #1 (quotes the post and "got 126 replies"). **M** (text-level evidence, embed blocks not visible via API)
21. **Third-party posts are cited evidence, one per claim, with handle and date.** Screenshot or embed reader reactions at the claim, not at the end. #7 ("drop the article" replies), #14 and #15 (cite practitioner tweets as sources), #19 (a viral meme as proof). **M**
22. **Never stack two embeds.** Put at least 60 words of your own text between any two. Inferred from the layouts above, no counter-example found. **L**

### D. Layout and structure

23. **Title = result, time, tool, or promise plus proof.** "How I got [result] on X in [time] using Grok Bot" (#1, #3). For guides: "... (Full Workflow)", "(Step by Step)", "(FULL TUTORIAL)" (#9, #8, #7). Test: the title holds a number or a named outcome. **H**
24. **Banner carries the number, readable at thumbnail size.** Black background, result in large white text on the left, tool in small grey beneath, mascot or logo on the right (#1, #3, #2); or the number inside the banner (#12: "80% SHADOWBAN RECOVERY ... 0 to 18K views"). Test: the number is legible at 300 px wide. **M**
25. **Share post is 3 short lines.** Result (with 🎉 or a number), what is inside ("day by day, with my real numbers"), invitation with 👇 or ↓. #1, #3, #2, #5, #8, #12. Link-only share posts also worked for big accounts (#4, #6, #9). **M**
26. **Past 2.5k words, a 30-second version or contents list sits within the first 10%.** #5 ("00. The 30-second version" at about 8%), #7 (contents plus Summary at 5 to 9%), #14 (table of contents), #4 (7-part overview plus diagram at 2%), #17 (editor's note "Bookmark it"). **H**
27. **Same skeleton in every section.** Repeat the same 3 to 4 beats. #14 (X: To <purpose> / Why / More about / How to apply), #5 (00 to 0X), #2 (the same 11 section names in 3 articles). **M**
28. **Headers state the outcome or the rule, not the topic.** #16, #17 ("Never Give A Number First"), #18. **M**
29. **Close a story section with one short line.** "Two lines and a real conversation. That's it." (#1), "Three short lines and a lot of real replies." (#3). **M**
30. **End with one link and one question, or at most 3 arrow CTAs.** Test: the last 5 lines hold 1 link plus 1 reply prompt, no pitch wall. #1 and #3 (link plus a question with 👇), #5 (bookmark, follow, reply with the rule), #8, #12. Counter-signal: #9 ends with a consulting and tool pitch and has the lowest bookmark rate among the full-workflow guides (0.44%), a single data point. **M**

Groups: A proof display 10, B graph standards 8, C tweet embedding 4, D layout 8. The top 12 by confidence and fit are in section 6.

## 4. Where the evidence is thin

- True data charts are rare in X Articles. Most "number visuals" are native screenshots, tables, or diagrams. Real charts with annotations appear in #5, #6, #7, #19. Rules 11 to 15 lean on those four and on diagram articles (#4, #20).
- Text-only structure wins on X for story articles (#1, #2, #3: 421k, 218k, 159k views with a banner and no body images). The strongest bookmark rates among 50k+ view articles are #8 (2.77%, 6 screenshots in 1.2k words) and #2 (1.46%).
- #5 has 2.08M impressions but a 0.05% bookmark rate, so its reach likely came from outside the usual reader pool. Treat its chart style as a design reference, not a reach reference.
- Embedded tweet blocks cannot be counted from the API. Rules 19 to 22 are the lowest-confidence group.

## 5. Ali's saved article-writing post

**Found.** The only bookmark that explains how to write articles is:

- Post: https://x.com/miguelrodrov/status/2129228914845266096
- Author: Miguel Rovira, @miguelrodrov (2,555 followers). X Article title: "How to write viral Articles on X using Grok Bot". Posted Dec 5, 2026 17:58 (Damascus time, UTC+3), found at position 4 of Ali's 96 bookmarks.
- Share post text: "Another builder used my Article format and got 340K+ views 🤯 / Mine got 420K. Same structure, 760K+ views together. / Here's the format, section by section 👇"
- Metrics read Dec 6: 218,310 impressions, 3,198 bookmarks, 1,314 likes, 238 replies, 58 reposts, 42 quotes.
- Full text saved at `research/viral-article-raw/miguel-format-article.txt` (1,032 words, no body images, banner only).
- No note in `/workspace/x-growth` mentions this post. `ideas/bookmark-library-2026-11-30.md` references Miguel's earlier 1,000-followers article (Nov 24), not this one.
- Other bookmarks checked and ruled out as "how to write articles" posts: @gregisenberg, @0xarcos, @PaulSolt, @eglitisX and 7 more X Articles (all on other topics), and a long text post by @carlmonkft (a $10k MRR post, read by title and opening only). Closest alternates if Ali meant a different one: https://x.com/miguelrodrov/status/2125204409827184704 (Miguel's original article), https://x.com/TonyChanBuilds/status/2125760008654667928.

**Its advice, summarized.** One structure that three Articles by two creators used (the post says 421k, 159k and 185k views; I confirmed 421.5k for Miguel's and 159k for Tony's, the third builder's pair is not verified):

1. Title: "How I got [result] on X in [time] using Grok Bot."
2. Banner: black background, result in big white text on the left, "using Grok Bot" in grey underneath, a Grok Bot on the right.
3. Share post: 3 short lines (result with 🎉, what is inside, invitation with 👇).
4. Opening: dated before and after ("On the morning of 17 Nov I had 67 followers... Late on 21 Nov I passed 1,000").
5. An honest note at the start, plus a later line starting "One honest note:".
6. "Where I started": show what was not working, with numbers.
7. "The morning I asked for help: Grok Bot kicks in": what you told it first, the first post it gave you, what that got.
8. Day by day with real numbers, then one short closing line.
9. "What Grok Bot does for me today": plain words, no hype.
10. "How you can use Grok Bot to get your first [result]": one opening line, 9 to 11 copyable bullets, last bullet "make it sound like you", one line after.
11. Ending: one link plus one question with 👇.
12. Writing steps: pick one provable result, have Grok Bot pull the numbers from X, then follow the 11 parts, and tell Grok Bot to stop polishing if the draft is too perfect.

**Where it agrees with this research.** Dated before and after (rule 1), honest note (5), baseline failure (7), dated ledger (6), numbers pulled by the bot (8), copyable list (9), 3-line share post (25), banner (24), one-link-plus-question ending (30), title formula (23), short closing line per story (29), same section names across posts (27).

**New rules it adds (folded into the list above as 23, 24, 25, 27, 29 and the items below).**

- S1. **Reuse the same named sections across your own articles** (Where I started, The morning I asked for help, What X does for me today, How you can use X to get your first [result]) so a reader who saw one recognizes the next. Test: 4 or more section names repeat across 2 of your own articles.
- S2. **A "morning I asked for help" beat.** The exact first instruction given to the tool, then the first output, then what it earned. For Ali's guide the equivalent is the chief of staff's first message (section 2 of the guide already shows it).
- S3. **A later "One honest note:" line, not only the opening one.** Test: 2 honest-note lines in an article, one by 10% and one mid-story.
- S4. **A "what it does for me today" section in plain words with no hype.**
- S5. **End the copyable list with "make it sound like you."** This matches Ali's voice rules.
- S6. **Count the list: 9 to 11 bullets.** The three Articles used 9, 9 and 11. Test: the steps list has 9 to 11 items.

**Where it does not fit Ali's guide, so it was not copied.** The formula assumes a follower-sprint result. Ali's guide is a setup guide, not a "followers in 5 days" story, so the title formula and the "morning I asked for help" story are not forced onto it. The proof section uses the saved post's rules for dated numbers, honest note and baseline, and the other articles' rules for charts and screenshots. The post's own evidence is text-only (banner, no body images), so it argues for dated numbers but not for charts; the chart rules come from #4 to #8 and #19, #20.

## 6. Top 12 rules to apply first (ranked by confidence, then fit to a how-to guide)

1. Proof in the first 10% (rule 2) and numbers in the first 150 words (1).
2. One proof visual per claim with lead-in and readout (3).
3. Raw source on screen, identity hidden, circle on the number (4).
4. Honest note early, and again mid-story (5, S3).
5. Baseline before win (7).
6. Takeaway-sentence chart titles (11).
7. One accent color (12).
8. Direct labels plus a one-line scale, period and source subtitle (13).
9. About 3 visuals per 1k words, never 400 words without one (16).
10. Embed only the post that proved demand, with text metric beside it (19, 20).
11. 30-second version within 10%, same skeleton per section (26, 27).
12. One link plus one question ending (30).

## 7. How the top rules were applied to `articles/grokbot-guide-2026-12-06.md`

Changelog line is at the top of that file. Summary of the proof and graph edits (targeted, nothing else touched, backup at `research/viral-article-raw/guide-before-proof-graph-edit.md`):

- Proof section: added a baseline line (median 89 impressions, 1 like), an honest note (the vibe coding post is dated Nov 10, 16 days before the first of the 98 draft batches), dates on bullets 1 and 3, a readout sentence under the M2 and M3 markers, and two embed markers: E1 (the vibe coding post, after bullet 1) and E2 (the GLM reply, after bullet 3). Both are Ali's own posts. The pinned intro is a link, not an embed.
- M3 reach chart respecified: 4 log-scale bars, multiples of 1,312 followers on each bar (0.07x, 4.8x, 8.4x, 200x), one accent on the vibe coding bar, sentence title "one post reached 200x my followers", the 0.085% versus 0.81% pair moved to a big-number card.
- M13 replaced: a cumulative reads line chart for Dec 1 built from 53 real run-log points (`articles/_research/reads-dec1-series.csv`), two log-confirmed annotations, so the "532 of 1,000 by 21:32" line is shown instead of four bars with mixed units.
- M4 (@aymanemsi) changed from an embed to a link card, since embeds are reserved for Ali's own posts.
- New section "proof and graph specs" with the E1 and E2 specs, cut order and a density check. The 7 `[fill: ...]` placeholders are unchanged.
