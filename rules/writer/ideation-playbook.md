# Post Ideation Playbook v2 (VPS-First + Constant Learning)

Updated Dec 15, 2026 Damascus after distilling 8 X growth and copywriting playbooks (`@ryangrowthh`, `@stanleybystan`, `@thedankoe`, `@Denche2005`, `@April_Wangtong`, `@tobiadonadon_`), auditing Ali's 3 benchmark posts, and locking all workflow decisions with Ali Homsi (`@Ali_Homsi`).

This is the single canonical playbook for daily morning post ideation (**08:30 Damascus**, 5 ready drafts), manual on-demand runs, Saturday morning performance reviews (**09:00 Damascus**), and dashboard redrafts. It pairs with `rules/ideas/IDEA-RULES.md`, `rules/ideas/learned-ideas.md`, `rules/ideas/active-focus.md`, `rules/images/sheet-design-spec.md`, and `rules/writer/voice-doc.md`.

Times are Asia/Damascus (UTC+3). Zero em dashes or en dashes anywhere. Never write `"I'd <verb>"`, `"i would"`, or `"if I were you"`. Bots never write on X.

---

## 1. Niche Scope & Anti-Slop Philosophy

- **Primary focus:** X growth for small builders (`<5k` followers) + Grok Bot / AI agent workflows.
- **Secondary adjacent signal:** Breaking AI coding agents or model drops ONLY when there is a natural builder workflow angle Ali can genuinely back.
- **Drop generic breaking-news sprints:** Do not pitch "Tool X just launched" recaps Ali has not tested.
- **Out-of-the-box utility over regurgitation:** Never copy another creator 1-to-1. Either solve a real follower pain with a concrete Grok Bot / workflow setup people immediately bookmark (benchmark: https://x.com/Denche2005/status/2132871304155947290), turn a primary-source engineer gem into a drop-in 1-sheet blueprint (benchmark: https://x.com/Ali_Homsi/status/2132798942110753258), or borrow a proven repeating format for Ali's own real angle (benchmark: https://x.com/Denche2005/status/2132441723599294722).
- **Reuse Ali's demonstrated expertise:** Always mine `grok_export.py export` (`own_posts` and recent replies) plus `rules/writer/story-bible.md` and `rules/ideas/active-focus.md` so ideas match what Ali actually builds and explains well.

---

## 2. Four Inspiration Engines (VPS-First, Zero Grok LLM Steps)

Grok Bot is strictly a **raw X API pipe** (zero Grok LLM analysis, drafting, or ranking). All mining, clustering, wave detection, drafting, judging, and visual rendering run on the VPS via `state/idea_hunt_helper.py` and `state/sheet_renderer.py`.

1. **Engine 1: Follower Pain & Unanswered Questions (0 extra Grok wakes)**
   - Mine direct replies and conversations already saved locally in `inbox/grok/` cold-hunt bundles plus questions under Ali's own posts (`grok_export.py export`).
   - Extract recurring questions, frustrations, and broken workflows Ali has demonstrated expertise to solve.
   - Package the fix as a concrete, out-of-the-box Grok Bot prompt, 5-step routine, or 1-sheet blueprint.

2. **Engine 2: Trend Catcher Wave Detection (VPS-side deterministic detector)**
   - Adapted from `@Denche2005`'s Trend Catcher logic (https://x.com/Denche2005/status/2132871304155947290) without burning Grok LLM tokens.
   - Scans our first-mover roster (`rules/competitors/watchlist.md`, Breakout Builders list `2126784361575899343`, and primary builders like `@poteto`, `@bcherny`, `@karpathy`, `@0xMorlex`, `@Denche2005`, `@ryangrowthh`, `@stanleybystan`, `@tobiadonadon_`, `@April_Wangtong`) across local `inbox/grok/` bundles and the daily raw `grok-idea-bundle`.
   - Fires on 3 signals:
     - **Topic convergence:** `3+` first-mover accounts posting about the same topic/keyword cluster inside 24 to 48 hours.
     - **Reply-velocity spike:** posts drawing replies much faster than pool median (`replies / age_h` and `views / age_h` breakout).
     - **Fresh launch / update / audit / leak:** new primary-source drop from a tracked builder or engineer.
   - Outputs structured wave cards in `ideas-pool.json`: `what_happened` (2 lines from source text), `convergence_accounts` / velocity metrics, `2 unused angles` nobody in the cluster took yet, and `original_source_url`.
   - Tags every card built from a wave with `wave_caught: true` and `source_age_h` so the Saturday morning review measures how early-caught waves perform vs Ali's rolling median.

3. **Engine 3: Primary-Source Builder Gems -> Drop-In 1-Sheet Blueprint**
   - Watch engineers, researchers, and top practitioners sharing dense raw prompts, audits, or architectures (like Lauren Tan's skill audit).
   - Distill the core mechanism into a copyable 1-sheet graphic following `rules/images/sheet-design-spec.md`, paired with a crisp pointer post or high-value quote-post.

4. **Engine 4: Small-Account Repeating Format Outliers & Popping QTs**
   - Apply April Wangtong and Denche's format scanner (`<10k` followers, `bookmarks > likes`, strong `views / followers` ratio, and spotting the **same structural format repeating 3+ times** across recent 7-day winners).
   - Take the hook type and structural format; leave the source words and topic behind; swap in Ali's real workflow or niche angle.
   - Keep a live lane for **Popping QTs** (Stanley rule: aim for at least 2 of 5 daily ideas to ride taking-off waves or popping QTs where value beats speed).

---

## 3. Data Collection, Grok Bot Budget, and Fallback Chain

1. **Local-first (0 Grok wakes):** Always ingest `grok_export.py export`, recent `inbox/grok/` cold-hunt bundles, `rules/ideas/learned-ideas.md`, `rules/ideas/active-focus.md`, and `rules/competitors/watchlist.md` first.
2. **At most 1 raw-fetch Grok wake (`cosctl.py grok-idea-bundle`):** When 7-day small-account format outliers, primary-builder timelines, or Trend Catcher sweeps are stale (`> 12h`), send **one** batched raw `x_fetch` request (`kind: "x_fetch"`, `fetch: {"fetches": [...]}`) through `grok_bridge.py`. Never send multiple wakes per run. Never ask Grok teammates to draft or analyze.
3. **Automatic Loud Fallback (`RULES.md` §19 + Ali Dec 15):**
   - If Grok Bot's daily/hourly limit is reached, the bridge is down, or `grok-idea-bundle` returns an error or empty failure, fall back loudly to **Monid** (`cosctl.py x search|posts ... --source auto`).
   - If both Grok Bot and Monid fail (or Monid hits its wallet floor under `auto`), fall back to **burners** (`xread.py`, respecting the 12/10m cap, 15s gap, and `COS_BURNER_RESERVE=30`).
   - Report the exact source used (`grokbot-x-api`, `monid`, `burners-fallback`, or `local-cache`) and read counts.

---

## 4. Two-Phase Drafting & Copywriting Craft (Distilled From All Playbooks + Ryan Thread 2132853187866730695)

Never mix writing and judging in the same pass (Dan Koe). Separate **Generative Mode** from **Evaluative Mode**.

### Phase A: Generative Drafting (Body First, Hook Last)
1. **Start from real input, never a bare topic:** Ground every idea in a specific follower pain, Trend Catcher wave, primary-source gem, or repeating small-account format. Name `point`, `audience`, and `topic_source`. Respect **3-week topic decay** (Ryan): what worked 3 weeks ago likely flops now, so chase fresh 24 to 48h waves and outlier topics.
2. **Match the format to the job (Ryan Formatting 101):** Lists = quick value; Graphics = examples and carrying the payload; Threads = "N" distinct items; Short posts = quick sharp thoughts; Long posts = deep dive without committing to an article; Articles = full deep dives; Quote posts = adding Ali's own angle to someone else's post.
3. **Write the body/artifact first (Ryan Copywriting Masterclass):** Build the concrete steps, prompt sheet, or insight first so the post delivers real utility before packaging.
4. **Explore 3 to 5 distinct angles (Stanley):** Generate 3 to 5 genuinely different angles (at least 2 unusual) before locking the winner. Pick one clear angle per post (never cram 3 lessons into 1 post).
5. **Cut-in-half & word-choice pass (Tobia + Ryan):** Strip filler sentences, throat-clearing intros, and tacked-on summary lessons. Run the word-choice kill list: delete `really`, `very`, `just`, `actually`; swap bloated words (`utilise -> use`, `facilitate -> help`); use strong active verbs; delete any word whose removal keeps the meaning intact.
6. **Mobile rhythm & readability pass (Ryan):**
   - Keep every paragraph to **1 to 3 lines max** (4 lines looks like an essay on mobile).
   - **One thought per line:** if a sentence has two `"and"`s and a comma, split it into two sentences.
   - Vary sentence length (short punchy lines mixed with slightly longer detail lines) and use short downward connector lines that pull the reader to the next beat.
   - Plain spoken English (12-year-old readability) in Ali's lowercase rhythm and `..` pauses from `rules/writer/voice-doc.md`.
7. **Pick the lever first, stack 2 to 3 levers, and write 5 to 10 hooks last (`rules/hooks/ryan-50-hooks.md` + Ryan Thread):**
   - Put 90% of packaging effort into line 1. Match the psychological lever to the X algorithm signal you want:
     - **Curiosity Gap + Utility** -> **dwell time & bookmarks** (best for 1-sheet blueprints and Grok Bot setups)
     - **Pattern Interrupt** -> **replies & quotes (5x)** (best for Trend Catcher waves and popping QTs)
     - **Identity Callout + Exclusivity** -> **DM shares to friends (top signal)** (pairs with Stanley's Forward Test)
     - Also use **Proof & Specifics**, **Loss Aversion**, and **Vulnerability** (`"I was wrong"`, `"I almost quit X, then I did this"`). Stack **2 to 3 levers** per hook.
   - **4-beat hook stacking for long posts, threads, and articles (Ryan):**
     1. Simple high-TAM payoff line (line 1)
     2. Problem / pain point right below it
     3. The concrete solution / mechanism
     4. Real credibility or verified proof ASAP (never bury proof at the bottom)
   - **You > I in the first 3 lines (April + Ryan):** Sell the hole, not the drill. Put the reader's pain or payoff upfront.
   - **Optimize the line right before "Show more" (Denche):** Make the fold line create an open loop that earns the click.
   - **Show it or don't post it (Denche):** Concrete inputs, commands, steps, or receipts only. No vague benefit claims ("saves hours", "10x", "way faster") without a real sourced number.
8. **Clean closer (Tobia X Creator Rewards rule + Ryan Open/Close):** Never trail off. Close intentionally with a crisp 1 to 2 line concrete takeaway, a tease of what's next, or one specific natural action cue that stays compliant with X Creator Rewards:
   - **Reply:** a sharp debate or experience question (`"Which one do you disagree with?"` or `"What broke first when you tried this?"`)
   - **Share (Forward Test):** `"Send this to a friend building on X."`
   - **Sheet cue (only with an attached sheet):** `"Save the image and tag your Grok @Bot."`
   - **Hard ban (never use, even though Ryan lists them):** `"bookmark this"`, `"repost to save"`, `"retweet if"`, `"drop a comment"`, `"comment below"`, `"like if you agree"`, `"follow for more"`, or `"DM me 'X'"` engagement bait. Those risk X Creator Rewards payout throttling and fail `lint-ideas.py`.
9. **Forward Test (Stanley):** Name the exact kind of person a reader would DM this post to. If nobody comes to mind, rewrite the hook 3 ways.
10. **No outbound `http(s)://` URLs in public post text:** Put source links in the sheet footer, `sources` metadata, or self-reply suggestion only.

### Phase B: Visual-First Packaging
- X rewards image posts. Attach a visual wherever it adds genuine lingering-time value (copyable prompt sheet, workflow blueprint, decision matrix, or verified receipt screenshot).
- Every custom sheet MUST be rendered deterministically via `state/sheet_renderer.py` following `rules/images/sheet-design-spec.md` (consistent `#F4F3EF` sheet on `#FFFFFF`, `#121212` dark anchor card, crisp white step cards, dashed scorecard card, source credit footer, and dark `@Ali_Homsi` handle pill).
- Never duplicate the post text inside the image. Post text frames the payoff; the sheet holds the full actionable payload.
- Run `rules/images/lint-images.py` on every visual card before pushing.

### Phase C: Fresh-Context Blind Judge -> Redraft Loop (Tobia)
1. Pass **only the raw draft text + image text** (stripped of author notes, rationales, and hook labels) to a **fresh read-only Blind Judge** (`pi` DeepSeek or fresh read-only context).
2. The Blind Judge scores **0 to 20** across 5 dimensions (0 to 4 each):
   - **Scroll-stop, stacked levers & curiosity gap (/4):** Would a `<5k` builder stop mid-scroll on line 1 and click "Show more"? Does line 1 pull 2 to 3 levers cleanly?
   - **Concrete utility / out-of-the-box value (/4):** Does it give a real setup, prompt, or insight people actually save, or is it generic slop?
   - **Authentic Ali voice & zero AI tells (/4):** Sounds like Ali in `voice-doc.md`? Zero em dashes, zero `"not X, it's Y"`, zero filler (`really`, `very`, `just`, `actually`), zero fake hype?
   - **Mobile rhythm, skimmability & fold line (/4):** 1 to 3 line paragraphs, one thought per line, "you" > "I" opening, strong fold line?
   - **Forward Test & clean closer (/4):** Would someone DM this to a builder friend? Ends cleanly (never trails off) with zero spammy engagement-solicitation?
3. The Blind Judge MUST quote the single **weakest line** and specify the exact fix.
4. **Redraft, never drop good ideas:**
   - **Pass bar:** `score >= 17/20`.
   - **If `< 17/20`:** Do NOT discard the idea. Send the draft + the Blind Judge's weakest-line critique to a fresh redraft pass (`pi` DeepSeek per `RULES.md` §9), fix the weak line(s), and re-judge (up to 3 rounds). Only hold an idea if it still fails `< 17/20` after 3 real redraft rounds or lacks verified source evidence.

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
