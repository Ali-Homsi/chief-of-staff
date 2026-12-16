# Post Ideation Playbook v2 (VPS-First + Constant Learning)

Updated Dec 15, 2026 Damascus after distilling 8 X growth and copywriting playbooks (`@ryangrowthh`, `@stanleybystan`, `@thedankoe`, `@Denche2005`, `@April_Wangtong`, `@tobiadonadon_`), auditing Ali's 3 benchmark posts, and locking all workflow decisions with Ali Homsi (`@Ali_Homsi`).

This is the single canonical playbook for daily morning post ideation (**08:30 Damascus**, 5 ready drafts), manual on-demand runs, Saturday morning performance reviews (**09:00 Damascus**), and dashboard redrafts. It pairs with `rules/ideas/IDEA-RULES.md`, `rules/ideas/learned-ideas.md`, `rules/ideas/active-focus.md`, `rules/images/sheet-design-spec.md`, and `rules/writer/voice-doc.md`.

Times are Asia/Damascus (UTC+3). Zero em dashes or en dashes anywhere. Never write `"I'd <verb>"`, `"i would"`, or `"if I were you"`. Bots never write on X.

---

## 1. Niche Scope & Anti-Slop Philosophy

- **Primary focus:** X growth for small builders (`<5k` followers) + copy-paste Grok Bot / AI agent workflows + multi-model / T3 Code developer setups Ali publicly talks about.
- **Secondary adjacent signal:** Breaking AI coding agents or model drops ONLY when there is a natural builder opinion or copyable workflow angle Ali can genuinely back.
- **Drop generic breaking-news sprints & zero-value recaps (HARD):** Do not pitch "Tool X just launched" recaps Ali has not tested, and **NEVER re-explain or summarize another creator's post when the original already explained it clearly** (especially `@ThePeterMick`'s X algorithm updates; algorithm-weight recaps are killed by default per `WRITER-RULES.md` §A2). Every post or quote must add genuinely NEW value (a copyable prompt/setup, a real opinion/counter-take, or a concrete missing angle).
- **Public-Shareable Filter (HARD):** Only include personal setups or facts that Ali has actually shared publicly in his posts or posted replies (or explicitly asked to post). NEVER expose internal Chief-of-Staff plumbing or workarounds (never post about using Grok Bot as a read-only X-data workaround / tier workaround, internal billing walls, public-account approval walls, or internal gate/lint rules).
- **Never force Ali's knowledge into a post:** Do NOT jam facts from `numbers-bank.md` or old replies into a post just to show his expertise. Only mention a personal experience when it flows naturally as direct proof for the post's core point.
- **Out-of-the-box utility over regurgitation:** Never copy another creator 1-to-1. Either solve a real follower pain with a concrete, directly copyable Grok Bot / AI agent prompt or setup (benchmarks: https://x.com/Denche2005/status/2132871304155947290, https://x.com/Ali_Homsi/status/2132048965675680165, https://x.com/Ali_Homsi/status/2132585913712828482), turn a primary-source engineer gem into a drop-in 1-sheet blueprint (benchmark: https://x.com/Ali_Homsi/status/2132798942110753258), or borrow a proven repeating format for a clear, self-contained builder angle (benchmark: https://x.com/Denche2005/status/2132441723599294722).
- **Anchor on Ali's real last 7 days:** Always inspect Ali's latest 7-day non-reply posts (`from:Ali_Homsi -is:reply -is:retweet` if `x.db`'s `own_tweets` is >24h stale) plus his recent posted replies from `grok_export.py export`, `rules/ideas/learned-ideas.md`, and `rules/ideas/active-focus.md`.

---

## 2. Four Inspiration Engines (VPS-First, Zero Grok LLM Steps)

Grok Bot is strictly a **raw X API pipe** internally (zero Grok LLM analysis, drafting, or ranking; never mention this internal plumbing in public posts). All mining, clustering, wave detection, drafting, judging, and visual rendering run on the VPS via `state/idea_hunt_helper.py` and `state/sheet_renderer.py`.

1. **Engine 1: Follower Pain & Unanswered Questions (0 extra Grok wakes)**
   - Mine direct replies and conversations already saved locally in `inbox/grok/` cold-hunt bundles plus questions under Ali's own posts (`grok_export.py export`).
   - Extract recurring questions, frustrations, and broken workflows Ali has demonstrated expertise to solve.
   - Package the fix as a concrete, directly copyable Grok Bot prompt, step-by-step setup, or 1-sheet blueprint.

2. **Engine 2: Trend Catcher Wave Detection (VPS-side deterministic detector)**
   - Adapted from `@Denche2005`'s Trend Catcher logic (https://x.com/Denche2005/status/2132871304155947290) without burning Grok LLM tokens.
   - Scans our first-mover roster (`rules/competitors/watchlist.md`, Breakout Builders list `2126784361575899343`, and primary builders like `@poteto`, `@bcherny`, `@karpathy`, `@0xMorlex`, `@Denche2005`, `@ryangrowthh`, `@stanleybystan`, `@tobiadonadon_`, `@April_Wangtong`) across local `inbox/grok/` bundles and the daily raw `grok-idea-bundle`.
   - Fires on 3 signals:
     - **Topic convergence:** `3+` first-mover accounts posting about the same topic/keyword cluster inside 24 to 48 hours.
     - **Reply-velocity spike:** posts drawing replies much faster than pool median (`replies / age_h` and `views / age_h` breakout).
     - **Fresh launch / update / audit / leak:** new primary-source drop from a tracked builder or engineer.
   - Outputs structured wave cards in `ideas-pool.json`: `what_happened` (2 lines from source text), `convergence_accounts` / velocity metrics, `2 unused angles` nobody in the cluster took yet, and `original_source_url`.
   - **Kill check on waves:** If the original source post already explained the topic completely (e.g., an X algorithm update breakdown), do NOT summarize it. Either build a genuinely new copyable tool/prompt from it, offer a sharp contrarian take, or skip the wave.
   - Tags every card built from a wave with `wave_caught: true` and `source_age_h` so the Saturday morning review measures how early-caught waves perform vs Ali's rolling median.

3. **Engine 3: Primary-Source Builder Gems -> Drop-In 1-Sheet Blueprint**
   - Watch engineers, researchers, and top practitioners sharing dense raw prompts, audits, or architectures (like Lauren Tan's skill audit).
   - Distill the core mechanism into a **directly copyable** 1-sheet graphic following `rules/images/sheet-design-spec.md`, paired with a crisp pointer post or high-value quote-post.

4. **Engine 4: Small-Account Repeating Format Outliers & Popping QTs**
   - Apply April Wangtong and Denche's format scanner (`<10k` followers, `bookmarks > likes`, strong `views / followers` ratio, and spotting the **same structural format repeating 3+ times** across recent 7-day winners).
   - Take the hook type and structural format; leave the source words and topic behind; swap in a clear, self-contained builder angle that needs zero insider context.
   - Keep a live lane for **Popping QTs** (Stanley rule: aim for at least 2 of 5 daily ideas to ride taking-off waves or popping QTs where genuine new value beats speed).

---

## 3. Data Collection, Grok Bot Budget, and Fallback Chain

1. **Local-first (0 Grok wakes):** Always ingest `grok_export.py export` (including recent posted replies to see what Ali shares publicly), recent `inbox/grok/` cold-hunt bundles, `rules/ideas/learned-ideas.md`, `rules/ideas/active-focus.md`, and `rules/competitors/watchlist.md` first. If `x.db`'s `own_tweets` is stale (`> 24h` behind), refresh Ali's last 7 days of non-reply posts (`from:Ali_Homsi -is:reply -is:retweet`) so recent topics and post voice are grounded in live reality.
2. **At most 1 raw-fetch Grok wake (`cosctl.py grok-idea-bundle`):** When 7-day small-account format outliers, primary-builder timelines, or Trend Catcher sweeps are stale (`> 12h`), send **one** batched raw `x_fetch` request (`kind: "x_fetch"`, `fetch: {"fetches": [...]}`) through `grok_bridge.py`. Never send multiple wakes per run. Never ask Grok teammates to draft or analyze.
3. **Automatic Loud Fallback (`RULES.md` §19 + Ali Dec 15):**
   - If Grok Bot's daily/hourly limit is reached, the bridge is down, or `grok-idea-bundle` returns an error or empty failure, fall back loudly to **Monid** (`cosctl.py x search|posts ... --source auto`).
   - If both Grok Bot and Monid fail (or Monid hits its wallet floor under `auto`), fall back to **burners** (`xread.py`, respecting the 12/10m cap, 15s gap, and `COS_BURNER_RESERVE=30`).
   - Report the exact source used (`grokbot-x-api`, `monid`, `burners-fallback`, or `local-cache`) and read counts.

---

## 4. Two-Phase Drafting & Copywriting Craft (Distilled From All Playbooks + Ryan Thread + `ryan-greg-context.md`)

Never mix writing and judging in the same pass (Dan Koe). Separate **Generative Mode** from **Evaluative Mode**. Before writing a single line, obey `rules/writer/ryan-greg-context.md` (Reader Context, Continuity, and Reusable Prompts).

### Phase A: Generative Drafting (Body First, Hook Last)
1. **Start from real input + Value-Add Kill Check:** Ground every idea in a specific follower pain, Trend Catcher wave, primary-source gem, or repeating small-account format. Name `point`, `audience`, and `topic_source`. Run the **Value-Add Kill Check**: does this draft give the reader something genuinely NEW that the source post did not already explain? If it is just a recap/re-explanation, kill it before drafting.
2. **Public-Shareable & No-Forced-Facts Check:** Only mention Ali's personal setup if (a) he already shared it publicly in posts or replies, AND (b) it directly supports this exact post. Never leak private CoS plumbing/workarounds and never bolt an unrelated `numbers-bank.md` fact onto a draft.
3. **Match the format to the job (Ryan Formatting 101):** Lists = quick clear value; Graphics = copyable prompt sheets / blueprints carrying the payload; Threads = "N" distinct items; Short posts = sharp direct takes; Long posts = deep dive without committing to an article; Quote posts = adding Ali's own clear angle to someone else's post (never summarizing it).
4. **Write the body/artifact first (Ryan Copywriting Masterclass + Greg Reusable Prompts):** Build the concrete steps, copy-paste prompt, or clear argument first. If the post or sheet is a tutorial, make it **100% general and directly copyable** so two readers in different projects can paste/follow it unchanged (never mix private CoS specifics like billing or public-account walls into a generic coding tutorial).
5. **Explore 3 to 5 distinct angles (Stanley):** Generate 3 to 5 genuinely different angles (at least 2 unusual) before locking the winner. Pick one clear angle per post (never cram 3 lessons into 1 post).
6. **Cold-Read Clarity, Complete Sentences & Post Voice (`ryan-greg-context.md`, HARD):**
   - **Read every sentence cold:** Imagine a reader who has NOT seen any planning chat, source thread, or private setup. Can they immediately understand every noun, term, and step? Cut or explain any insider shorthand (never write vague jargon like `"cloud pipe"` or unexplained references like `"the 8-post-up invited check"`).
   - **Complete, natural English sentences:** Every sentence must read cleanly and grammatically out loud. Do NOT force terse reply-fragment habits (`..` spam, broken incomplete clauses, over-compressed tweet-bro fragments) onto full posts. Match Ali's actual recent posts (Dec 9 to 15): casual, direct, clear spoken English with natural capitalization (`I`, `T3`, `Grok Bot`), short crisp paragraphs, and zero robotic jargon.
   - **Word-choice pass (Tobia + Ryan):** Strip throat-clearing intros, filler (`really`, `very`, `just`, `actually`), bloated words (`utilise -> use`), and tacked-on summary lessons. Keep paragraphs to **1 to 3 lines max** on mobile, with one clear thought per line.
7. **Pick the lever first, stack 2 to 3 levers, and write 5 to 10 hooks last (`rules/hooks/ryan-50-hooks.md` + Ryan Thread):**
   - Put 90% of packaging effort into line 1, while keeping line 1 100% plain and immediately understandable (never cryptic).
   - Match the psychological lever to the signal you want: Curiosity Gap + Utility (bookmarks), Pattern Interrupt (replies/quotes), Identity Callout + Exclusivity (DM shares / Forward Test), Proof & Specifics, Loss Aversion, or Vulnerability.
   - **You > I in the first 3 lines:** Put the reader's problem or payoff upfront.
   - **Optimize the fold line right before "Show more"** so it opens a clear loop without leaking the payoff.
   - **Show it or don't post it:** Concrete inputs, prompts, commands, steps, or real proof only. No vague benefit claims without a real sourced number.
8. **Clean closer (Tobia X Creator Rewards rule + Ryan Open/Close):** Never trail off and never tack on a generic AI moral lesson. Close with a plain fact, a crisp concrete takeaway, a real experience question, or a sheet cue (`"save the image and tag your Grok @Bot"` when a real copyable sheet is attached). Hard ban on `"bookmark this"`, `"repost to save"`, `"drop a comment below"`, `"like if you agree"`, `"follow for more"`.
9. **Forward Test (Stanley):** Name the exact kind of friend a reader would DM this post to. If nobody comes to mind, rewrite the angle or hook.
10. **No outbound `http(s)://` URLs in public post text:** Put source links in the sheet footer, `sources` metadata, or self-reply suggestion only.

### Phase B: Visual-First Packaging
- X rewards image posts. Attach a visual ONLY when it carries genuine copyable value (a drop-in prompt sheet, runnable checklist, workflow blueprint, or receipt). Never bolt on an abstract summary graphic that nobody can copy.
- Every custom sheet MUST be rendered deterministically via `state/sheet_renderer.py` following `rules/images/sheet-design-spec.md`.
- Never duplicate the post text inside the image. Post text frames the payoff; the sheet holds the full self-contained, copyable payload.
- Run `rules/images/lint-images.py` on every visual card before pushing.

### Phase C: Fresh-Context Blind Judge -> Redraft Loop (Tobia + Dec 16 Cold-Read Gate)
1. Pass **only the raw draft text + image text** (stripped of author notes, rationales, and hook labels) to a **fresh read-only Blind Judge** (`pi` DeepSeek or fresh read-only context).
2. The Blind Judge scores **0 to 20** across 5 dimensions (0 to 4 each):
   - **Cold-Read Clarity & Complete Sentences (/4, HARD KILL IF <= 2):** Can a builder reading this completely cold understand every single line on the first read? Penalize heavily for unexplained shorthand, made-up jargon (`"cloud pipe"`), incomplete/broken sentences, or mixing private specifics into a general tutorial.
   - **Genuinely New Value & Copyable Utility (/4, HARD KILL IF <= 2):** Does this give a real copy-pasteable prompt, actionable workflow, or sharp original take? Penalize heavily if it just re-explains someone else's post, gives abstract tutorial advice nobody can copy, or forces disconnected personal facts into the text.
   - **Natural Ali Post Voice & Zero AI Tells (/4):** Reads like a real human engineer writing clear, direct posts (like Ali's Dec 9 to 15 posts) instead of forced reply-fragment spam or AI slop (`not X, it's Y`, em dashes, tacked-on lessons, fake hype)?
   - **Scroll-Stop Hook & Mobile Readability (/4):** Clear, high-pull first line that makes sense immediately, 1 to 3 line paragraphs, strong fold line?
   - **Forward Test & Clean Closer (/4):** Would someone actually DM this to a builder friend? Ends cleanly with zero spammy engagement-solicitation?
3. The Blind Judge MUST quote the single **weakest line** (or vaguest phrase) and specify the exact fix.
4. **Redraft, never drop good ideas (unless the topic itself is a zero-value recap or private workaround leak, which MUST be killed and replaced):**
   - **Pass bar:** `score >= 17/20` AND Cold-Read Clarity >= 3 AND New Value >= 3.
   - **If `< 17/20` (or clarity/value fails):** Redraft to fix the exact vague/broken lines and re-judge (up to 3 rounds). If the underlying premise is a recap or private workaround, kill the premise and pick a better candidate from `ideas-pool.json`.

---

## 5. Delivery, Schedule, and Standing Auto-Push Approval

- **Daily Morning Run:** **08:30 Damascus** -> produces **5 ready-to-post idea cards** (target mix: 2 Follower-Pain / Primary-Source Sheet Blueprints, 2 Trend Catcher / Popping QTs, 1 Repeating Small-Account Format Outlier; aim for 3+ image-backed sheets where value fits). Keep **at least 50% (2 to 3 of 5 daily ideas) framed for wide top-of-funnel builder TAM** (Ryan Hack #2) so discovery reach compounds while deep setups build loyal saves.
- **Manual On-Demand Trigger:** Anytime Ali asks for `"post ideas"`, `"more ideas"`, or `"run ideation"`, run the exact same pipeline (reusing fresh local data or spending at most 1 batched fetch if stale).
- **Option B Standing Auto-Push (Ali, Dec 15, 2026 Damascus):** Every scheduled morning run and manual post-ideation request authorizes automatically pushing every card that passes `cosctl.py gate <D#>` (including `lint-ideas.py`, `lint-posts.py` / `lint-drafts.py`, `lint-images.py`, and Blind Judge `>= 17/20`) directly to the dashboard **Ideas** queue (`grok.ideas.v1`) via `cosctl.py push <D#>`, complete with uploaded media, without asking for a second confirmation (unless Ali explicitly asks to hold or preview locally). Strictly dashboard-only; zero X writes.

---

## 6. Constant Learning Loop

### Pre-Run Feedback Sync (Every Morning & Manual Run, 0 Grok Calls)
Run `python3 state/idea_learn_helper.py sync --apply` before mining new ideas:
1. Pulls `grok_export.py export`.
2. Diffs `ideas` (`status`, `text` vs `edited_text`, `posted_tweet_id`, `dismiss_reason`, `dismiss_note`) and `idea_redrafts` (`note`, `old_text`) since the last watermark (`state/idea-learn-cursor.json`).
3. Appends concise learned rules to `rules/ideas/learned-ideas.md`.
4. If any redraft note or chat edit mentions visual styling, updates `rules/images/sheet-design-spec.md` §4 (`Learned Visual Preferences`).
5. **Auto-expand reliable sources:** If Ali approved and posted an idea whose source handle is NOT yet in `rules/competitors/watchlist.md`, automatically appends the handle to `rules/competitors/watchlist.md` (with source URL and date) and logs it in `rules/ideas/learned-ideas.md` so Ali can add them to his Breakout Builders X list (`list_id: 2126784361575899343`).

### Weekly Analytics & Promotion Review (Saturday 09:00 Damascus)
Run `python3 state/idea_learn_helper.py weekly --apply` every Saturday morning:
1. Analyzes Ali's `own_posts` from `grok_export.py export` over the last 30 to 90 days.
2. Computes north-star metrics (April, Denche, Stanley):
   - **Bookmarks per 1k views** (primary save/value signal)
   - **Replies per 1k views** (conversation signal)
   - **3x median breakout rate** (distribution signal)
   - **Caught-wave lift:** performance of `wave_caught: true` posts vs Ali's rolling median (Trend Catcher feedback loop)
3. Updates `state/idea-metrics.json` and the `## Weekly Performance Weights` section of `rules/ideas/learned-ideas.md`.
4. Surfaces:
   - **Top 1 to 3 short posts** beating median bookmarks/1k to promote into next week's **Weekly Pillar X Article or video** (Stanley test-short-first rule).
   - **Winners `>= 60` days old** ready to repackage with a fresh first line (never identical text).
   - **1 concrete habit adjustment** for the coming week.
