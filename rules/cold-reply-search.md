# Cold reply search strategy (live, as of Dec 6, 2026 8:10 PM Damascus)

**Standing dashboard approval from Ali, Dec 15 Damascus.** Every requested cold reply fetch, hunt, refresh or load more includes drafting, gating and immediately pushing all qualifying replies to the Cold replies dashboard with `push-cold`. No second confirmation is needed unless Ali asks to hold or fetch only. Prioritize expiring candidates and push in waves when needed. Preserve every quality and evidence check, verify the dashboard export and report accepted replies and any shortfall. This does not authorize recurring hunts, extra Grok requests, other dashboard changes or X writes. See RULES.md §19.

Purpose: give the VPS Chief of Staff everything needed to suggest the same cold reply candidates the dashboard's Cold replies Refresh / Load 10 more produce. Reconstructed from the live sources named in each section, not from memory alone. Where code, run history and Ali's saved rules disagree, the section "Disagreements" says so and says which one wins.

Hard rules that apply to everything below: never post, reply, quote, like, repost, follow or DM on X. Draft only. No secrets, keys, cookies or webhook URLs anywhere. Fetch through the connected Grok Bot’s X API first (RULES.md sections 9 and 19). Tailnet only.

## 0. What "Refresh" actually runs

- Settings `grok_cold` and `grok_reply_only` are both `true` on xvps. So Refresh (Cold replies) and Load 10 more do not run the native `scripts/candidates.py` cold fill. They only fire the Grok reply bot webhook: `scripts/grok_reply_hook.py fire refresh` and `... fire load_more` (`web/lib/grok-reply-hook.ts`, `web/lib/grok-cold-more.ts`). The webhook URL and secret live in `~/.config/x-creation` and are never read by anyone but that script.
- The bot searches X, drafts, and drops a `grok.cold.v1` JSON batch. `scripts/grok_import.py` turns each item into a `candidates` row (`kind='cold'`, `source='keyword'`, `query='grok'` or the item's `topic`/`lane`). The list shows bot rows only (`grok_scope`: `grok_item IS NOT NULL`).
- So the search logic below lives in the Grok reply bot's procedure (summarised in `~/grokbot-mirror/docs/routines/chief-of-staff.md`, entry "grok-reply-bot", plus `x-growth/reply-bot/*`), not in repo Python. The repo only shows the button wiring, the import and the card lifecycle.
- The native `candidates.py` path (burners, `fill_cold`, `_cold_ok`, `score`) is the fallback if `grok_cold` is switched off. Its filters are listed in section 9 for reference. It is not what produces today's cards.

## 1. Source order (Refresh and Load more)

**Permanent exclusion, Ali, Dec 14, 2026 Damascus.** Never hunt for cold replies under lists of GitHub repositories or tools. [Ali's example](https://x.com/s4yonnara/status/2132220536012829120) leads with six bots and then lists nine GitHub projects. The rule covers roundups of apps, bots, plugins, libraries and similar tools, including lists with the count spelled out, hidden further down, or omitted. Apply across every source, every batch size and cached pools. It is a format exclusion, not an author ban.

1. Never choose roundup queries or fetch such posts by ID. Add negative phrases such as `-"github repos" -"github repositories" -"github projects" -"ai tools" -"open source tools" -"tools for"` to discovery queries where supported. Do not rely on exact strings alone.
2. Before selection or any follow-up read, check the whole returned text, visible title and quote for a list of tools or repos. Drop matches immediately even if the opening is a story or the engagement is high. No profile lookup, tone read, draft, redraft suggestion or dashboard card for a match. If the post's main value is unclear, skip it. Backfill with a different post. Repeat this check against the actual parent before pushing.
3. A single project demo, real workflow or experience comparing choices can mention tools without being a roundup. A list of tips about one tool is distinct from a list of tools. Counts of users, features or results alone are not exclusions.

Run in this order, stop when the target is met or every source is read:

1. **Pool re-check.** `x-growth/reply-bot/pool.json` (schema in `pool-README.md`). Re-check `watching` posts by id, batches of up to 100 ids per read, skip ids seen in the last few minutes. Pool entries: add when 1 to 12h old with 200+ views, or under 1h old with 50+ views and climbing. Expire at 12h or once surfaced. Cap 1,000 entries.
2. **Breakout List.** Ali's private X List "breakout builders", id `2126784361575899343`, 32 members (members and ids in `x-growth/reply-bot/breakout-list.md`). Read with `get_lists_posts`, up to 100 posts per page, page back until posts are older than the age window. Do not follow, like, post or DM from it.
3. **Watchlist creators.** `x-growth/competitors/watchlist.md`: every `- @handle` bullet (99 handles on Dec 6). Batched into `from:a OR from:b ...` queries of about 20 handles each, original posts only (`-is:reply -is:retweet`), paging each query until empty or past the age window. Rotate the chunks.
4. **Fallback: the 14 active lanes** in `x-growth/reply-bot/lanes.json` (section 3). Only when sources 1 to 3 cannot reach the target. The batch reports watchlist vs fallback counts.

Caps and targets:
- Search cap: **70 searches on Refresh, 25 on Load 10 more** (Ali, Dec 1). This replaced the older "no fixed cap, keep searching until 30 kept" rule from Nov 29 and the 12-search cap before it. Loads of next pages count as searches.
- Target: 30 kept on Refresh, 10 kept on Load 10 more. **Surplus quality candidates rule (Ali, Nov 28 & Dec 14, 2026 Damascus):** if a run ends up with more than the required reply candidates count (usually 30, or 10 on Load more) and the extra candidates pass **all gates** (Gate 1, Gate 2, attachment verification, tone read, lint and fact-check), **keep all of them, draft for all of them, and push all of them to the dashboard**. Never trim or drop qualifying extras. When the total exceeds the 50-item per-file schema cap or the 512 KiB encoded size cap, automatically split into multiple `grok.cold.v1` envelopes (`<= 50` items and `<= 512 KiB` each) and push every envelope. Never relax the value-add filter or pad with generic replies to hit the target; stop and report "target not reachable" instead.
- Every card is tagged with where it came from (`lane:<id>` for fallback cards; `pool`, `breakout list` or `watchlist.md` for the others) in `note`/`topic`.

## 2. Gate 1: traction (every candidate, every source)

A post is kept only if all of these hold:

- Original post only: not a reply, not a retweet, not by Ali (@Ali_Homsi, 471053515), English only (`lang:en` in queries; native code also accepts `und`, `zxx` and `q*` pseudo languages).
- Age: see "Disagreements" item 1. Executed runs used **under 12h**; Ali's saved rule says **under 3h**. Use 12h as the search window and 3h as the "fresh" tier unless Ali confirms one of them.
- Views >= **0.3 x author followers x min(age_h / 6, 1)**. At 6h and older the bar is 0.3x followers; a 3h-old post needs 0.15x; a 1h-old post needs 0.05x.
- **100+ views per hour** (views / age in hours, age floored at a small minimum for brand new posts).
- **2+ combined likes, replies or reposts.**
- **Dead rule:** 1h or older with fewer than 100 views is dead. Drop it.
- Metrics missing from a search result are recovered with one by-id lookup before the post is dropped.
- Author follower counts come from the post's author object, or one batched author lookup (up to about 120 ids per call).

## 3. Fallback lanes (14 active in lanes.json, 38 paused)

Active lane ids and queries (all of them carry `-is:retweet -is:reply lang:en`, shown once):

| lane id | queries |
|---|---|
| indie-saas-growth | "indie saas"; "saas growth"; "bootstrapped saas" |
| shipping-ai-tools | "shipped" "ai tool"; "launched" "ai app"; "built an ai" |
| coding-agents | "coding agent"; "ai coding agent"; "agentic coding" |
| x-creator-growth | "grow on X"; "growing on X"; "X payouts" |
| app-launches | "launched my app"; "just launched" app; "app launch" |
| solo-founder-lessons | "solo founder"; "indie hacker"; "bootstrapped" founder |
| cursor-claude-workflows | "cursor" workflow; "cursor" claude; "cursor ide" |
| build-in-public-updates | buildinpublic; "building in public"; "build in public" |
| app-store-testflight-pain | "app store" review; testflight; "app store" rejection |
| vibe-coding-ai-app-builders | "vibe coding"; lovable app; replit "vibe" |
| distribution-for-builders | "got my first users"; "how I got users"; distribution "indie" |
| small-account-monetization | "small account" monetiz; "creator payouts"; "monetize" "small account" |
| side-projects-9-to-5 | "side project"; "after my 9-5"; "quit my job" built |
| ai-agent-workflows-automation | "ai agent" workflow; "ai agent" automati; "ai agents" built |

The other 38 lanes (including `topup-2026-11-29`, `claude-code-codex-gemini-cli`, `grok-grok-bot-workflows`) are paused. Ali's Nov 29 rule: only the original 14 lanes are searched, because off-niche topics lowered draft quality. Lane order is by `priority` in the file (10 first). Exact JSON is in `~/grokbot-mirror/x-growth/reply-bot/lanes.json`.

## 4. Ranking (boost only, never a filter)

- Authors with roughly **2x to 10x Ali's followers** rank higher. At 1,312 followers that is about 2.6k to 13.1k. Recompute from Ali's current count. Accounts outside the range, including ones that blew past 13k, still qualify through Gate 1.
- Posts **under 15 minutes old** go to the top of the batch.
- Nothing is dropped for size. There is no follower floor (it was removed Nov 28).
- Beyond the two boosts the bot's written procedure has no score formula; order within a batch is not specified further.

## 5. Gate 2, dedupe and exclusions

**Fresh discovery, Ali, Dec 17 Damascus.** For cold hunts, exclude previously fetched posts before requesting thread reads, even if they never made the dashboard. Collect post IDs from successful local results covering the whole search window, including discarded candidates, plus posted, answered and dashboard IDs. Supply the union as `--extra-exclude` for both request and unpack. Check again before delivery. Search pages can overlap, so discard repeats by ID. No repeat parent lookups for missing evidence unless Ali asks. This overrides earlier carryover instructions. Keep checking Ali's recent replies for newly answered parents. For broader discovery, add distinct, relevant searches within the existing topics in the same request. Keep the one-request limit and all quality gates.

- **Author exclusion, Ali, Dec 16 Damascus.** Never suggest cold replies to @AI_Screening. Ali explicitly excluded this author in a dashboard dismissal. Apply this across every source, including watchlist, discovery lanes and carried candidates.

- Skip model showcase previews, including side-by-side demo renders, per Ali's Dec 14 dismissal. See reply-bot/learned-preferences.md.

- **Gate 2, value-add only:** keep a post only if a reply can add real insight, a practical step, a number or an example. Drop generic cheerleading, congrats, simple agreement, sponsored or promo threads, "connect"/"who wants access" bait, memes, jokes, politics or misleading claims, news with no opening, off-niche posts (finance, GDP, stocks, ecommerce/tax: e.g. @jbfinancebull, @ArmandasPuckus, @offxaii were dropped).
- **Mutuals/pod pattern:** drop posts whose engagement is mostly mutual replies (pod/connect-farming patterns).
- **Already replied:** never suggest a post whose id is in Ali's replied parents (`own_posts` with `is_reply=1`, `in_reply_to_tweet_id`). The native code does the same in `_answered()` / `_mark_answered_posted()`.
- **Already surfaced:** never re-suggest an id that already has a bot row (any `grok_items.ext_id`), dismissed, posted or expired included. The bot also dedupes against local `to-humanize-*.json` and `batches/` files. Pool entries are set to `surfaced` and never resurfaced.
- **Snapshot of both id sets:** `rules/reply-bot/cold-reply-exclusions-2026-12-06.json` (public tweet ids only, from `grok_export.py export --since 2026-11-24`, generated 5:01 PM UTC / 8:01 PM Damascus). Warning: the export truncates `grok_items` at 1,000 rows, so the bot-id list is incomplete for older ids. Refresh the snapshot before a real run.
- **Rejected watch accounts and muted words:** native code skips `watch_accounts.status='rejected'` and any post matching Settings `muted_words`. These are in the dashboard database, which the VPS CoS must not read. Treat the dashboard dismissals in the repo (`~/Repos/x-creation/analysis/<date>/input/dismissals.md`, newest date) as the readable proxy.
- **Reply-restricted posts:** no code or written rule filters them. Drafts to reply-restricted posts cannot post. If a read shows reply limits, drop the post and note it.
- **Full parent posts, quotes and cards (Ali, Dec 14 Damascus).** Capture the complete post and quoted text from the same IDs. Prefer the full note over a shortened timeline excerpt, expand t.co links and include the quoted object and up to 4 media per card. The dashboard owns the Read me preview. Never trim a source to the old 1,000-character limit. Compare the source with the full sanitized item from build_cold_item, since dry-run only prints the first 4,000 characters of the envelope. Hold any clipped item. Check the actual encoded size of each envelope against 512 KiB and split oversized batches without shortening posts.
- **Before every cold push, including Grok Bot searches (Ali, Dec 14 Damascus).** Verify attachments for every selected ID, even when note text omits the media link. Missing fields in a search response mean unknown. Batch-fetch the full posts, referenced quotes, author avatars, expanded URLs, link titles/descriptions and media via the connected Grok Bot X API first. Resolve gaps per RULES.md section 19. Keep the actual photos, GIFs and video posters, quote author/text/URL and link previews in the helper's media, quoted and card fields through selection. Check the rendered payload per ID with push-cold --dry-run and compare its rich count with the source before pushing. If any expected field is missing, hold or replace that candidate and fix the mapping. A bare t.co link is insufficient. Verify the import counts and report any display gaps. Duplicate imports skip existing cards and a redraft only changes draft text. The one-time Dec 14 database repair grants no standing access.
- **Replies sent directly through X.** Review the existing bundle's `manual_replies` independently of dashboard cards. Match by reply ID and direct parent ID. Skip already answered parents even if a card remains open. Apply RULES.md section 5 before learning from a direct reply.
- **Standing learning loop, Ali, Dec 16 Damascus.** Before every batch and between waves, check explicit steering, rejection reasons and verified manual contributions under RULES.md section 5. Match parent, sent text and all draft versions by ID. The bridge's `manual_replies` includes approved AI drafts. Never learn from approvals, unchanged redrafts, cosmetic differences or unverified text. Save only attributable new insights and direct feedback in `reply-bot/learned-preferences.md`. A topic skip applies to that topic alone. If history is incomplete, report the gap and skip uncertain samples. Continue the hunt.

## 6. Drafting side (what changes what is suggested)

Before selecting and pushing each wave, run the [Monday reply quality check](replies/REPLY-RULES.md) across the entire hunt, including prior waves. If the post gives no natural opening after reading the thread, use another fresh qualifying parent. Do not spend another request or recycle a previous post to fill a slot.

Full text in `rules/reply-bot/reply-rules.md`, `learned-preferences.md`, `numbers-bank.md`. Run `rules/reply-bot/lint-drafts.py` on every batch. Short version:

- **Tone match:** before drafting on a post that already has replies, read those replies (one conversation search, about 1 X read), find the direction and register, match it, never echo or copy another reply, never recap the post. Keep the tone-match count in the batch log.
- **The 6 reply types, tagged and mixed:** number, example, missing step, respectful disagree, question, one-liner. Put `type: <name>` in `note`. No more than about 40% of one type per batch. A question at most about 1 in 3 drafts.
- **Numbers only from `reply-bot/numbers-bank.md`** for number and example types. If nothing there fits, switch type. Never invent or round up. Never quote current Pura / Superwall / RevenueCat / MRR / campaign download figures (private until Ali posts them).
- **Banlist:** no hype opener with "!", no "people skim/skip/miss" frames, no "the X part/step/bit" frames, no "not X, it's Y", no "here's the thing", no hashtags, no self-promo links, no follow CTA, no private goals, no "<thing> tax" frames, no "step ... is the one that gets skipped".
- **HARD BAN:** "I'd <verb>", "i'd", "I would", "I wouldn't", "if I were you", "I'd probably", "I'd argue". State the tip or observation directly.
- **No em dashes or en dashes.** Use "..", a comma or a period. Casual, mostly lowercase openings, short, spoken.
- Output item for `grok.cold.v1`: `tweet_id`, `author`, `text`, `created_at`, metrics, `followers`, `draft`, `note` = `<source> | outlier: <metrics> | tone: .. | type: ..`. Metrics shown compact (14.6k, 1.2M). Normally Copy Humanizer polishes before the drop; the VPS CoS drafts itself and never drops to the dashboard without Ali's `/push`.

## 7. How the VPS Chief of Staff can run the same search itself

**Primary path, Dec 15 Damascus (fast VPS cadence, Dec 17 Damascus).** For each authorized cold hunt send one `cold_hunt_bundle` via `python3 ~/cos-agent/cosctl.py grok-cold-bundle`. See [the bridge guide](strategy/grok-bridge.md). Run these four steps in order so wall-clock latency stays under ~5 to 6 minutes (or ~3 to 3.5 minutes with Grok-side concurrency):

1. **POST first (~1 to 3s, before reading writing/voice docs):**
   ```sh
   R="state/cold-$(date -u +%Y%m%d-%H%M)"
   mkdir -p "$R"
   python3 -B state/cold_hunt_helper.py prep-exclude --out "$R/exclude.json" --window-h 24
   python3 -B cosctl.py grok-cold-bundle --lanes rules/reply-bot/lanes-fast.json \
     --max-api-reads 150 --max-thread-candidates 250 --target 30 \
     --extra-exclude "$R/exclude.json"
   ```
   `prep-exclude` builds a TTL-bounded exclusion set (live dashboard export + 24h inbox discovered/manual IDs; permanent pushed/snapshot exclusions are merged automatically by `grok-cold-bundle`). `rules/reply-bot/lanes-fast.json` keeps all 14 original active lanes plus 11 packed high-yield expanded lanes (38 total discovery specs instead of 70).
2. **Overlap while Grok runs:** while the async Grok fetch is in flight, load the required writing/reply/voice rules from `rules/INDEX.md`, then wait cleanly with one `python3 -B cosctl.py grok-inbox --wait <id> --timeout 600` (no multi-turn polling loop; a timeout never authorizes a second webhook).
3. **Unpack & slice for parallel drafting:**
   ```sh
   python3 -B state/cold_hunt_helper.py unpack-bundle "inbox/grok/$id.json" \
     --out-candidates "$R/pool.json" --out-tones "$R/tones.json" \
     --out-followup state/cold-next.json --target 30 --extra-exclude "$R/exclude.json"
   python3 -B state/cold_hunt_helper.py slice-pool "$R/pool.json" \
     --tone-file "$R/tones.json" --out-dir "$R/slices" --workers 4
   ```
   `slice-pool` filters to evidence-ready candidates, keeps same-author rows in the same slice so parallel workers never collide on an author, and writes `slice-1.json..slice-N.json`.
4. **Parallel Gate 2 + draft + gate + push:** dispatch 3 to 4 parallel drafting workers (one slice each). Each worker applies Gate 2, drafts all qualifying posts (5 versions, `pick_why`, restored voice, full attachment & tone verification), runs `rules/replies/gate-replies.sh <drafts.json> <slice-k.json>`, and pushes immediately with `python3 -B state/cold_hunt_helper.py push-cold <slice-k.json> <drafts.json> --tone-file "$R/tones.json"` (`record_pushed_exclusions` is flock-locked for safe concurrent pushes). Keep all qualifying surplus. Run one final `grok_export.py` check after workers complete and report accepted counts and any shortfall.

After 15 minutes or new manual activity, hold anything whose freshness and unanswered status cannot be established locally. No extra `grok-fetch`, teammate request or automatic new hunt to fill a gap. Carry eligible unresolved IDs into the next requested bundle when Ali asks. These instructions override the older wave and retry procedures for Option B.

**Carry missing evidence into the next requested hunt.** On each successful unpack include `--out-followup state/cold-next.json --target 30` (10 for Load more). On the next authorized hunt, if that file exists, add `--followup state/cold-next.json` to `grok-cold-bundle` with the latest exclusions. Use separate candidates and tone files per hunt. The follow-up file contains lookup hints only. It never grants permission to start another hunt or to reuse a previous tone read. Fetch the parent again in the new bundle, apply the gates again and report how many retained posts still need evidence. The read limit and the target count serve different purposes. Keep every eligible extra.

**Fallback only.** If the bridge cannot supply required data, follow RULES.md section 19. `python3 ~/cos-agent/cosctl.py x ...` tries Monid first within the fallback path. The burners (HazelChase3s and CarlSteven1e through `xread.py`) are the fallback. `--source monid|burners|auto` picks the lane per call (default `auto`: Monid first, burners only on a Monid failure before it produces a run, announced and tagged `source: burners-fallback`), and both lanes write one shared nonce-bound handoff to `state/last-xread.json`. Commands: `x search <query>`, `x profile <handle>`, `x posts <handle>`, `x tweet <id>`, `x status`. It cannot read X Lists, cannot page beyond one page per search and cannot batch ids.

Budget, VPS side: up to **12 X reads per rolling 10 minutes** with a **15s minimum gap** (auto-slept; `x status` is free and exempt), and `xread.py` refuses when fewer than 30 of the 100 daily burner page actions are left (the dashboard keeps its share). Monid budget, alongside it: 60 reads per rolling hour and 240 per rolling 24 hours, with a $0.10 balance floor (`COS_MONID_MIN_BALANCE`), about $0.00039 per search and $0.00012 per tweet or profile. An empty wallet is a fallback case, not a refusal: nothing can be charged on Monid with no credits, so `auto` spends one burner read instead, and `--source monid` still refuses. An unreadable balance stays terminal. The 12-per-10-minutes pacing applies to the burner lane only. See section 14 for the pacing and the wave cadence; the gate, tone and exclusion rules below are unchanged. Track the Grok bridge request cap and Grok Bot’s X API usage separately. Never infer API usage from the number of bridge calls. For reference, Grok Bot Refresh runs used about 25 to 180 of the 1,000 per run (55 on Dec 1 18:17).

The following source substitutions apply only to the Monid and burner fallback path.
- Pool re-check: `pool.json` in the mirror is stale (last write Dec 1 20:42 Damascus). Skip it, or by-id check a few with `x tweet <id>`.
- Breakout List: no list read. Substitute with `x search "(from:h1 OR from:h2 ... ) -filter:replies -filter:retweets"` using the handles in `breakout-list.md`, about 15 handles per query, 1 read each.
- Watchlist: same `from:` OR queries over one chunk of `watchlist.md` per read; rotate chunks across turns.
- Fallback lanes: 1 query per read from section 3, only if needed.
- Everything else (age math, gates, boosts, exclusions, drafting) is local work on the returned rows and costs no reads.

So a VPS run can approximate the top of the candidate list from at most 3 sources per turn. It cannot reproduce 100% of a Grok Bot Refresh (which reads about 10 to 20 times more). Candidate identity will differ for posts the VPS never read.

Mirror files the VPS reads (read-only): `~/grokbot-mirror/x-growth/reply-bot/{lanes.json,pool.json,pool-README.md,breakout-list.md,run-log.md}`, `~/grokbot-mirror/x-growth/competitors/watchlist.md`.

Report with every run: reads used this turn, burner actions left today (`x status`), kept vs skipped counts with reasons, per-source counts (pool / list substitute / watchlist / lanes), per-type counts.

## 8. Disagreements (code and history vs Ali's saved rules). Code and executed runs win

1. **Age window: 12h executed vs 3h saved.** Ali's saved rule (Nov 29/30): "a cold candidate qualifies only if under 3h old". Every executed cold Refresh from Nov 28 to Dec 1 used a **12h window** ("watchlist-only, 12h window"), `pool-README.md` uses 1 to 12h, and the grok-reply-bot summary in `docs/routines/chief-of-staff.md` says "Gate 1: <12h". The last cards (Dec 1 15:33Z batch) were 5 to 11.7h old. Live behaviour = 12h. The 3h cap does apply to the reply radar parents (Lane C, "parents >3h" skipped) and Ali's kimindiehacker fast-replier lane. **Open question for Ali:** keep 12h, or enforce 3h for Refresh?
2. **Cap on searches:** Nov 29 saved rule "no fixed cap until 30 kept" and 12-search cap are both superseded by **70 / 25** (Dec 1).
3. **Watchlist size:** saved rule says X Competitor Watch adds 20+ creators a day toward about 300. The file has **99 handles** on Dec 6. The pool/search code uses whatever the file holds.
4. **Live dashboard list is empty:** the newest cold bot card landed **Dec 1 18:12Z** (351 bot cold cards total). There are 0 open, unexpired cold cards on Dec 6, so there is no current Refresh list to compare against. Compare against the Dec 1 batches in `run-log.md` and the `candidates` rows instead.
5. **Mismatch in card life:** the dashboard setting `cold_max_age_hours` is 6 (default expiry when an item carries no `ttl_h`); bot cards are imported with their own `ttl_h`, which can be longer than 6h for old-but-hot posts.
6. **Breakout List needs the X API** (`get_lists_posts`). The VPS cannot do this. Substitute searches are an approximation.
7. **Pool is 5 days old** (last write Dec 1). Routines are paused, so nothing refreshes it.

## 9. Native fallback code (only if `grok_cold` is turned off)

`~/Repos/x-creation/scripts/candidates.py`: `_cold_ok` drops replies/retweets, Ali's own posts, rejected accounts, non-English, posts older than `cold_max_age_hours` (6), posts by someone other than the polled watch account, keyword-source authors under 2,000 followers (`KW_MIN_FOLLOWERS`), tweets Ali already answered, and any tweet already in `candidates`. Sources: approved `watch_accounts` first (`WATCH_SHARE = 0.7`, repoll after 20 min), then keyword queries `(k1 OR k2 OR k3 OR k4) lang:en -filter:replies -filter:retweets min_faves:3`. Score = 100 x freshness x size x (0.5 + 0.5 x velocity) x fit (watch 1.0, keyword 0.7). Stops after 3 empty results in a row. One Refresh aims for 15 or more candidates (`PASS_MIN`). `refill` and `more 10` use the same filter.

## 10. Cold reply files map

| what | where |
|---|---|
| this strategy | `rules/cold-reply-search.md` (box `/workspace/x-growth/rules/`) |
| exclusions snapshot | `rules/reply-bot/cold-reply-exclusions-2026-12-06.json` |
| reply rules, learned prefs, numbers, lint | `rules/reply-bot/` |
| lanes, pool, list, watchlist, run log | `~/grokbot-mirror/x-growth/reply-bot/`, `.../competitors/watchlist.md` |
| button wiring | `~/Repos/x-creation/web/lib/grok-reply-hook.ts`, `grok-cold-more.ts`, `scripts/grok_reply_hook.py` |
| import and card creation | `~/Repos/x-creation/scripts/grok_import.py` (`grok.cold.v1`) |
| export (read-only) | `~/Repos/x-creation/scripts/grok_export.py export --since <date>` |

## 11. Gap fixes from the VPS CoS dry run (Dec 6, 8:07 PM Damascus, 3 burner reads)

The dry run read 55 posts, kept 12 (10 if the age cap is 3h) and named the gaps below. Answers and fixed procedure for the VPS side:

1. **Run it as a "light" run and label it.** The VPS cannot match a full Refresh (1 page per search, no List endpoint, no batch by-id check). Every VPS report must say "light run: N reads, sources covered: ..." and must never claim the list equals the dashboard's Refresh. Chain chunks instead of waiting out an artificial 3-read wall, keep the 30 daily actions reserve, and remember the burst cap is 12 per rolling 10 minutes (section 14).
2. **Chrome `TargetClosedError` in the T3 shell:** run `TMPDIR=/tmp python3 ~/cos-agent/cosctl.py x search "..."`. The default T3 TMPDIR path is too long for Chrome's socket.
3. **Quoted-post leaks:** a `from:` search can return quoted tweets by other authors. After each read, drop every row whose author is not in the handle set queried (keep a quoted post only if its own author is a watchlist or List handle and the row stands alone as an original post).
4. **Follower counts for Gate 1 (search output has none):** use the highest count found for the author in `watchlist.md`, `breakout-list.md` or `pool.json` (these lag by days). If a post passes at the listed count but would fail at +50% followers, or fails at the listed count but would pass at -25%, mark it **borderline** and spend one `x profile <handle>` read to settle it only if a read is left; otherwise keep it with the label "followers unverified". Known stale example: @Denche2005 is listed at 6.7k to 7.2k and says he is at about 10k.
5. **Chunking and rotation of `watchlist.md`:** sort the `- @handle` bullets alphabetically (case-insensitive), skip handles already in the breakout List members, split into chunks of 16 handles, and use chunk number = (days since Dec 1, 2026) mod chunk count for the first read of the day; each next read in the same day takes the next chunk. Record the last chunk used with `cosctl.py remember "cold watchlist cursor: chunk N on <date>"` so the next turn continues from there. Breakout List substitute: 2 queries of 16 handles each from `breakout-list.md` (members table).
6. **Order inside a kept batch (tie-break, deterministic):** (1) posts under 15 minutes old, (2) authors in the 2x to 10x band of Ali's followers, (3) everything else; within each tier sort by views per hour descending, then by age ascending. Ali's rule sets only the two boosts; this tie-break is the VPS convention and not a Grok Bot rule.
7. **Tone-match: no longer optional (changed Dec 6, 10:50 PM Damascus, after Ali's audit).** The old "tone: not read" allowance is withdrawn. See section 13. A light run that cannot read replies for a post must leave that post out of the pushed batch, not push it unread.
8. **Exclusions are incomplete by nature:** the snapshot JSON truncates bot ids at 1,000 and the dashboard-only lists (rejected watch accounts, muted words, local to-humanize files) are not readable on the VPS. Before presenting any candidate to Ali, say "not checked against dashboard dismissals/rejected accounts". The Grok Bot side regenerates the snapshot on request.
9. **Reply-restricted posts and unexpanded links:** `xread.py` does not return `reply_settings`, quoted object, media or expanded t.co links. Mark each candidate "reply limits unknown" and skip link-only teasers (the target is hidden, so no value-add test is possible).
10. **Age window decided by Ali (Dec 6, 8:29 PM Damascus):** cut to **under 3 hours** (`< 3h` old) for all cold reply searches. Do not keep 3h to 12h posts.

## 12. Second round of gap fixes (VPS CoS, Dec 6, 8:20 PM Damascus)

1. **12,000-char output cap:** when a search response is cut mid-JSON, parse the complete rows, count the cut tail as 1 "truncated" row, name its author if visible, and list it as "needs a by-id `x tweet <id>` read" only if a read is left. Never guess its metrics. Prefer queries of 12 to 14 handles over 16 when the handles post long essays or URL dumps (for example @julscales, @launch_llama).
2. **Mutuals/pod check without tone reads:** in a light run, label candidates "pod check not run". Do not drop on suspicion. Drop only on visible signs (reply count far above likes with engagement-bait wording like "pick one", "who wants access", "drop your handle").
3. **Reposts missing in rows:** Gate 1's 2+ engagement check uses likes + replies + reposts when present. If reposts are absent, use likes + replies and mark an edge case "reposts unknown" only when the sum is exactly 0 or 1.
4. **Query syntax:** Sections 1 and 3 and `lanes.json` use X API syntax (`-is:retweet -is:reply lang:en`). Burner web search syntax is `-filter:replies -filter:retweets lang:en` (add `min_faves:3` only for lane queries, as in the native code). Translate only when the fallback source requires web syntax. Handle chunks: `(from:a OR from:b OR ...) -filter:replies -filter:retweets`.

## 13. Existing-replies check (mandatory, added Dec 6, 10:50 PM Damascus)

Ali's rule: before drafting a cold reply to a post that already has replies, read those replies, find the direction and tone people are replying with, match that register so the draft reads like a real person in the thread, still add real value, and never copy another reply. The Grok Bot flow does this with one conversation search per post (about 1 X read each) and logs "tone-matched N" per batch. The VPS flow had skipped it (every pushed card said `tone: not read`).

On the VPS first use `cosctl.py grok-fetch --conversation-id <id>` or `--replies-to <id>`. Inspect the actual replies under the correct parent. After reading, record the bridge request ID and direction using `python3 state/cold_hunt_helper.py tone-read <id> "<request ID> <direction>" --replies <count>`. Keep the actual reply samples for drafting. No proof means no draft. Never fabricate a helper response. Only use the network step below for missing data after the bridge cannot fulfill a read. All other quality gates still apply.

**Option B tone proof.** Use the matching bundle's `unpack-bundle --out-tones` file with `push-cold --tone-file`. Only actual direct replies from this run count for a positive-reply parent. Defer unread posts. Never merge unrelated snapshots, manufacture a read or use a tone or fact-check override.

Fallback procedure, inside the burner budget (up to 12 reads per rolling 10 minutes with a 15s gap since Dec 7, 30 actions reserve, 100 a day; sections 13 and 14):
1. After Gate 1 and Gate 2, run `python3 ~/cos-agent/state/cold_hunt_helper.py replies <candidates.json>`. It reads replies for up to 8 posts per read with the query `(conversation_id:A OR conversation_id:B ...) filter:replies` and saves the top replies per post (by likes) in `state/cold-replies-<date>.json`. 30 candidates need about 4 reads, and a wave of 10 needs 1 to 2. Posts with 0 replies need no read.
2. Hand each post's saved replies to the drafter (the `pi` DeepSeek agents) together with the post. The drafter first writes a one-line tone note per post (what people say, how formal, how long, any shared joke or angle), then the reply, which must fit that register and differ from every sample reply.
3. Each draft's `note` must read `tone: read | <direction in 6 words>` or `tone: no replies`. `tone: not read` blocks the push.
4. Human reply angles: from the saved replies, name which angles are already taken (praise, question, own story, disagreement) and draft a different one. Prefer a reply type none of the sampled replies used.
5. If the search operator returns nothing for a post that has replies (X may ignore `conversation_id:`), try once with `x tweet <id>` for that post, otherwise drop the post from the batch. Never fake a tone read. The helper marks such a post `unread` in `state/cold-replies-<date>.json` and `push-cold` refuses it. It retries an `unread` thread at most twice (batch 8 can crowd a busy thread out), then stops retrying and says so. **A post with replies needs positive proof of a read**: either a real entry in the tone file, or a hand read recorded with `python3 ~/cos-agent/state/cold_hunt_helper.py tone-read <tweet_id> "<direction>"`. A `tone: read` note inside the draft is NOT proof and is no longer accepted on its own, because anyone can type it without reading anything. `push-cold` also refuses a note of `tone: no replies` when the post actually has replies, refuses a tone file that is missing or is not a tone document (a candidates or pool file does not count), and takes `--tone-file FILE` when a wave's tone lives somewhere else. `--allow-no-tone` remains the deliberate, whole-batch override.
6. Report per batch: posts with replies, replies read, "tone-matched N of M", reads spent, burner actions left.

Budget reality: the tone read is the biggest cost of a batch. At 8 posts per read, a Refresh-sized pool (30) needs about 4 tone reads and a wave of 10 needs 1 to 2. If the day's budget cannot cover it, push fewer cards (the top 12 to 15) rather than unread ones, and say so.

## 14. Fast wave-of-10 VPS workflow (Dec 7, 2026)

This section adds speed only. **Every rule above stays 100% intact and nothing here overrides it:** Gate 1 (`<3h` age, `views >= 0.3 * followers * min(age_h/6, 1)`, `100+ vph`, `2+ eng`, dead rule `>=1h and <100 views`), Gate 2 value-add, the `<15m` and 2x-10x boosts and the section 11.6 tier order, the mandatory existing-replies tone check (`tone: read`, `tone: not read` refused, and now `unread` refused too), the 6 reply types, `numbers-bank.md`, `lint-drafts.py`, `fact-check-drafts.py`, `REPLY-RULES.md`, Grok Bot X API first, Monid second, burners last (section 7), and `COS_BURNER_RESERVE=30`. The old 3-hour hunt was the limiter, not the rules, and this replaces only the limiter and the bookkeeping.

### 14.1 What got faster
1. **Paced burner cap (`cosctl.py`):** 12 reads per rolling 10 minutes with a 15s minimum gap, auto-slept, `x status` exempt. Still bounded by the 100/day shared cap and the 30-action reserve. A refuse is said up front, before a slot is spent, when the reserve is gone or a burner is not `ok`. Monid is not paced (no browser to serialise); its limit is the hourly cap and the balance floor, and `x status` shows both.
2. **Automatic freshness (`search`):** injects `since_time:` (default `--since-h 3.0`, matching Gate 1; use `--since-h 0.75` for a fresh-first pass, `--since-h 0` to disable). It never double-injects if `since_time:` or `since:` is already in the query. Each day's pool is saved to `state/cold-hunt-YYYY-MM-DD.json` on the **Damascus date**, and the save is locked so two chunks run together cannot overwrite each other.
3. **Live-age wave picking (`select`):** recomputes live `age_h` and `vph` from the cached views (no read), drops stale, dead, under-100-vph, clock-skewed and excluded rows, and ranks strictly by section 11.6. It re-applies Gate 1, it never relaxes it.
4. **Batch-8 tone reads on the wave only (`replies`):** default `--batch 8`, skipping posts with 0 replies and posts already read. A wave of 10 costs 1 to 2 tone reads instead of checking a 30-post pool up front.
5. **Rolling exclusions (`state/cold-pushed-exclusions.json`):** written only after `grok_drop.py` confirms acceptance, never on `--dry-run` or a failure, and merged with the read-only snapshot. If that file is ever unreadable, `push-cold` warns and writes nothing rather than resetting it, because a reset would bring every pushed post back as new.
6. **Failure is never a quiet wave.** A refused read, a burner error and an empty chunk now exit non-zero and say so. `select` refuses to present an empty wave as a result. If `search` reports 0 rows, say which it was: the handles posted nothing inside the window, or the query misfired.

### 14.2 The cadence

Start with the Grok bridge under sections 7 and 13. Network examples in this cadence use the older fallback helper. Run its search and replies calls only for gaps allowed by RULES.md section 19. Never re-fetch successful bridge results merely to populate the helper. Keep selection, tone evidence, lint and push checks for all providers.

1. `python3 ~/cos-agent/cosctl.py x status` (free) and note `spent_today` against the cap.
2. Run 5 to 8 focused search chunks, fresh-first: `python3 ~/cos-agent/state/cold_hunt_helper.py search <source_tag> "<query>" "<handles>" --since-h 0.75`, then `--since-h 3.0` if the pool is thin. Run them one after another, never in parallel.
3. `python3 ~/cos-agent/state/cold_hunt_helper.py select --limit 10 --out state/wave1.json` and read the drop counts. An empty result is an error to explain, not a wave.
4. Gate 2 by hand on the wave.
5. `python3 ~/cos-agent/state/cold_hunt_helper.py replies state/wave1.json` for tone. If a post comes back `NOT READ`, read that one with `x tweet <id>`, record it with `tone-read <id> "<direction>"`, or drop it. Never draft a post whose tone was not read, and remember that a `tone: read` note in the draft is not accepted as proof.
6. Draft, then `rules/replies/gate-replies.sh <drafts.json> <candidates.json>`.
7. Ali's request for candidates is standing approval to `push-cold` with drafts after all gates pass (Dec 14 Damascus, rules/RULES.md). Do not ask again. The accepted IDs are recorded so wave 2 skips them.
8. A pool that is not from this hour is not a pool. `select` on yesterday's file drops almost everything as stale and that is correct, so search and select belong in the same sitting.

## Stanley copywriting bible (Ali, Dec 8, 2026, wins copywriting conflicts except Ali's stricter bans)

Cold-reply drafts follow the bible: 5 versions per reply (`versions_n: 5`, `pick_why`), the 12 AI tells check, only details Ali gave, one concrete thing from the target post, no `[placeholder]` blanks, end on a plain fact. Gate: `replies/gate-replies.sh` (`lint-replies.py` calls `copybible.py`). Canonical rules: `archive/post-rules-v2/stanley-copywriting-bible.md` (also at `rules/archive/post-rules-v2/stanley-copywriting-bible.md` on the box and xvps); story bible: `rules/writer/story-bible.md`. Source: https://x.com/stanleybystan/status/2129954372952244384 .
