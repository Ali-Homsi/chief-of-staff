# Stanley reach hard rules (Ali Homsi, Dec 8, 2026)

**Source post (law):** https://x.com/stanleybystan/status/2130074907149283523  
**Verbatim transcript:** `/workspace/x-growth/from-x/stanley-reach-guide/TRANSCRIPT.md` (box) / same path under `~/grokbot-mirror/x-growth/` on xvps  
**Order:** Match this guide exactly. Hard rules below are Stanley's operational instructions, word-for-word where he gives instructions. Every post idea, draft, cold reply, and own-reply flow must obey them.

**Number rule (do not weaken):** Follow Stanley's **operational** instructions always. When a **public** post or image prints a weight or penalty number, use only `rules/writer/x-algo-weights-verified.md` (re-read before use). Do not invent multipliers from weights.

**Stack mapping (adapt product names, never weaken the rule):**
- "Paste tomorrow's draft to Stanley..." → paste the draft to **Chief of Staff / X Writer**, run the **Forward Test**. Name who would DM it and to whom. If that person-kind cannot be named, rewrite the first line **3 more ways** before the card can be ready.
- "Post Momentum" / "People Radar" → x-creation **dashboard** analytics + **reply radar** / **competitor watch**. If a tool is paused or missing, Ali runs the **HARD checklist** in §5 until a tool exists.
- "Turn on Repackage Old Posts" → mandatory **idea-bank / post-idea lane**: rewrite winners **>2 months old** with a **new first line**. Never identical text rerun.
- "Ask Stanley for your own numbers" → Chief of Staff / CMO reads dashboard + X analytics (views, bookmarks, bookmarks per view, first-2h likes/views).

**Closing mantra (every ready post and every first-hour plan):**  
"Write the post one person would send to one friend, then stay for the first hour."

---

## 1. Write for how X ranks  -  MUST / HARD RULE

Stanley (word-faithful ops):
- MUST treat the For You feed as scored by what each person is predicted to do with the post; highest scores show first.
- MUST treat a post as having about **48 hours**; anything older is thrown out before scoring. Do not plan evergreen-only calendars that ignore this week's conversation.
- MUST write so people **spend time** and **read through**; a post people skim and scroll past reaches fewer strangers.
- MUST learn **direction** of weights and skip obsessing over decimals in planning talk. Public digits still come from verified weights only.

**Implementation mapping:** morning brief (what's live this week), idea cards (topic_source = this week's talk), writer dwell/completion preflight, `x-algo-weights-verified.md` for public numbers, CMO Sunday review.

---

## 2. Write so people finish, and so they send it  -  MUST / HARD RULE

Stanley (word-faithful ops):
- MUST: **The first line has to keep the exact promise the title makes.** Teach **one numbered idea per part**, so the reader always knows where they are and why the next part is there.
- MUST optimize for **send** behavior: copying a post's link to send it is the heaviest positive signal Stanley cites; a reply, a quote, or a DM share all beat a like by far. (Public weight labels: verified file.)
- MUST: **Before you post, name the one friend your reader would DM it to. If you can't, rewrite it.** (Barasch and Berger, Wharton, 2014  -  usefulness to one person.)
- MUST: Paste tomorrow's draft to **Chief of Staff / X Writer** and ask who would send it, and to whom. If they can't name a kind of person, have them **write the first line 3 more ways.**

**Forward Test (mandatory gate):** No post idea or draft is marked ready without a non-empty `preflight.forward_test` (or idea-card `forward_test`) that names a specific kind of person a reader would DM this to. Fail → rewrite first line 3 ways, re-run test.

**Replies (cold + own):** Every reply draft must be **send-worthy**: useful enough that one friend would keep or forward the thought. Prefer number / example / missing-step value over empty agreement. Tag `send_worthy: true` with a one-line "who keeps this" note when drafting batches.

**Implementation mapping:** `writer/lint-posts.py` (forward_test), `ideas/lint-ideas.py` (forward_test), X Writer + Hook Lab briefs, Copy Humanizer (does not strip utility), reply `gate-replies.sh` + REPLY-RULES.

---

## 3. Package it like a YouTube video  -  MUST / HARD RULE

Stanley (word-faithful ops):
- MUST: **Spend as much time on the title, the cover and the first line as you spend on the piece itself.**
- MUST: Search the topic on YouTube, sort by views, and **borrow the structure of the 10 biggest titles from the last year** (for pillar / packaged pieces).
- MUST: **Write 10 versions and cut any that make a reader stop to work out what you mean.**
- MUST: **Keep the cover to a few words or one diagram, and never repeat the full title on it.**
- MUST: The first line should read like a **"that's me" moment**, a **story with a twist coming**, or a **straight promise**.

**Implementation mapping:** WRITER-RULES packaging + cover + first-line promise; Hook Lab 10 versions; IMAGE-RULES / X Visual Studio (or VPS CoS images) cover constraint; playbook Wed packaging day for pillars; lint hooks_tested (aim 10 for pillar/packaged; minimum already enforced for posts).

---

## 4. Spend half your time on what's popping  -  MUST / HARD RULE

Stanley (word-faithful ops):
- MUST: Posts die at 48 hours, so schedule evergreen posts **and keep half your posting time for what people are talking about right now.**
- MUST: **Quote the posts that are already taking off.** A quote can pick up attention the original already has (including predicted clicks into the original / video).

**Hard slot split:** At least **half** of new post-idea slots and recommended publish slots are **popping / QT / reactive** (rising niche posts, same-day conversation). Evergreen and pillar work fill the other half, scheduled, not flooding.

**Replies:** Cold-reply and own-reply targeting prefer **taking-off** threads (traction gate + watchlist / breakout). Popping QT post ideas and cold replies on the same rising posts reinforce §4.

**Implementation mapping:** IDEA-RULES lane `popping_qt`; morning brief "what's popping"; competitor watch / reply radar; archetype 7 quote-posts; cold-reply-search traction ranking.

---

## 5. Win the first hour  -  MUST / HARD RULE

Stanley (word-faithful ops):
- MUST know: accounts with **50,000 followers or fewer** get a break for the **first 2 hours**: an original post can be pushed to strangers if it has fewer than **200 views on Home** and picks up likes fast. (Ali is under 50k.)
- MUST: X starts every post at a **1.5% like rate** and favors posts that beat it with first viewers. **Stay online and reply to every early reply.** A reply is one of the heaviest signals.
- MUST: Turn repliers into **mutuals** (stranger reply weight vs mutual reply weight: follow verified file for public numbers; ops goal = mutual conversion).
- MUST use momentum + people signals: when **Post Momentum** / **People Radar** equivalents exist, use them. Until then, run the checklist below.

### HARD checklist (Ali, until Post Momentum / People Radar equivalents exist)

Bots never post, reply, quote, like, or DM. Ali does the live actions.

1. After Ali publishes (dashboard Post now / Schedule Q fires), **stay online for the first hour** (aim through first **2 hours**).
2. Open the post's replies; **reply to every early reply** (drafts may come from own-replies bot only after Ali's approval; Ali sends).
3. Watch first-2h **likes / views**; aim to **beat 1.5%**.
4. Note people who keep showing up; for each, choose **follow / reply / DM** yourself (People Radar stand-in). Log recurring engagers in competitor watch / a private mutuals note when useful.
5. Do not walk away during the first hour to stack another top-level post.

**Implementation mapping:** REPLY-RULES first-hour checklist; own-replies fetch after publish; morning brief can remind "first-hour stay-online on today's posts"; CoS never auto-replies.

---

## 6. Stop losing reach you already earned  -  MUST / HARD RULE

Stanley (word-faithful ops):
- MUST avoid content that drives report / mute / block / not interested. One post that makes people hit mute can undo a lot of likes. (Public penalty digits: verified weights only.)
- MUST: **Stay at 6 posts a day or fewer.** Own posts compete (2nd post in one viewer's feed scored lower, then lower again). **This overrides Max-style high-volume burst publishing and any table suggesting 10-14 top-level posts/day.** Idea generation volume may stay high; **published** top-level posts ≤6/day.
- MUST: **Keep links out of the post itself.** Put URLs in an **image** or a **self-reply** only. (Stanley: in one analysis of 2,116 posts, link posts got about a third of the likes.)

**Note:** `RULES.md` "always include direct post links" applies when **talking to Ali** (briefs, cards, chats). It does **not** put http(s) into the public post body.

**Implementation mapping:** post-queue / dashboard schedule cap ≤6 top-level/day; WRITER-RULES + lint-posts no `http://` or `https://` in post `text`; negative_signal preflight; Max chart bursts = idea variants, not a publish-volume license.

---

## 7. Make one pillar piece a week  -  MUST / HARD RULE

Stanley (word-faithful ops):
- MUST: **Spend most of the week on one Article or teaching video.**
- MUST: **Test the idea as a short post first.** (Stanley: 7 of one Creator's 12 Articles started as a short post with the same opening line.)
- MUST: If a short post gets **far more saves and replies than usual**, that is the one to build out.
- MUST: When an old winner is **more than 2 months old**, **rewrite it with a new first line.** Never repost identical text. Run the **Repackage Old Posts** lane via idea-bank / post ideas (Stanley product name → our lane).

**Implementation mapping:** IDEA-RULES `pillar_test_short_first`, `repackage_old_winner`; playbook Mon-Fri loop; CMO calendar 1 pillar/week; idea-bank tag `repackage-2mo+`.

---

## 8. Measure only what X still counts  -  MUST / HARD RULE

Stanley (word-faithful ops):
- MUST: **Profile clicks no longer help a post rank (weight 0.0). Do not optimize for them.**
- MUST every **Sunday** check:
  1. **Like rate in the first 2 hours** (likes / views), aim **1.5% or better**
  2. **Bookmark rate** (bookmarks / views)  -  whether save posts work
  3. **Breakout rate** (share of posts that hit **3x your median views**)
  Then **change one habit for the next week.**
- MUST pull account numbers (views, bookmarks, bookmarks per view, 90-day span when available) via CoS / dashboard / analytics  -  Stanley product stand-in.
- MUST close the loop with the mantra: **Write the post one person would send to one friend, then stay for the first hour.**

**Implementation mapping:** CMO Sunday metrics checklist; daily-x-debrief when resumed; strategy-notes KPIs; do not use profile clicks as a success metric for ranking.

---

## Enforcement matrix (bots / flows / gates)

| Stanley section | Enforced by |
|---|---|
| 1 Ranking / 48h / dwell | Morning brief; IDEA topic_source; WRITER dwell preflight; playbook |
| 2 Finish + send / Forward Test | lint-posts `forward_test`; lint-ideas `forward_test`; X Writer; reply send-worthy |
| 3 YouTube packaging / 10 titles / cover | WRITER-RULES; Hook Lab; IMAGE-RULES cover; pillar briefs |
| 4 Half popping / QT | IDEA-RULES 50% popping; archetype 7; cold traction; morning brief |
| 5 First hour / mutuals | REPLY-RULES checklist; Ali live; own-replies drafts only |
| 6 ≤6/day, no body links, no mute-bait | strategy-notes; post-queue; lint-posts URL ban; negative_signal |
| 7 One pillar/week, test short, repackage | IDEA-RULES; idea-bank; CMO calendar |
| 8 Sunday metrics, no profile-click ops | CMO Sunday; CoS supplement; verified weights |

**Gates:** `writer/lint-posts.py`, `ideas/lint-ideas.py`, `replies/gate-replies.sh`. Manual gates (Ali): first-hour stay-online, mutual follows, YouTube title pull, Sunday numbers if analytics blocked.

**Load map:** Always load this file per `rules/INDEX.md` section 0 and for Post, Long-form, Article, Idea card, Reply, Cold reply.
