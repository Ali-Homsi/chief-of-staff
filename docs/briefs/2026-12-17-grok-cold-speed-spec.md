# Grok Bot Spec: Faster `cold_hunt_bundle` Execution (Tier 2 Speed Upgrades)

**Target:** Grok-side **VPS bridge** routine (`/workspace/x-growth/vps-bridge/`) handling `kind: "cold_hunt_bundle"`.  
**Goal:** Cut Grok-side wall-clock time on a normal hunt (~38 discovery specs + ~15–25 thread queries ≈ 55–65 X reads) from **4.5–9.6 minutes down to ~1.5–2.0 minutes** inside the same single webhook wake, with **zero loss in candidate quality, evidence completeness, or wire-contract compatibility**.

**Hard invariants (do not change):**
- **Read-only X access.** Never post, reply, quote, like, repost, follow, or DM.
- **Single deterministic run per webhook.** No extra LLM turns, no second wake, no paid overage.
- **Honor `gate1.max_api_reads`** (capped by the hosted routine's 150-read limit and today's remaining free X allowance). Count every X API read, including hydration lookups and retries, in `x_reads_used`.
- **VPS owns Gate 2, ranking, tone analysis, drafting, linting, and dashboard push.** Do not rank editorially, draft replies, or drop ambiguous posts on Grok.
- **Keep `x_fetch` untouched.** These changes apply strictly to `cold_hunt_bundle`.

---

## Measured baseline (why Grok took 9m 36s on `vps-20261217T113423-bff1`)

1. **Sequential X API reads (`~3.1s–5.5s` per read):** `105` reads with `0` rate-limit retries took `568s` (`5.4s/read`).
2. **Pre-Gate-1 hydration waste:** `8` hydration lookups (`quoted_fetched: 39`) ran across `1,473` unique posts even though only `87` (`5.9%`) passed Gate 1 (`186` quoted refs were on non-Gate-1 posts vs only `16` on Gate-1 passers).
3. **5.0 MB bloated response JSON:** Returned all `1,473` discovered parents (`2.93 MB`) and all `1,462` users / `950` media / `584` posts in `includes` (`1.66 MB`), when Gate-1 passers were only `209 KB` (`7.1%`).
4. **Wasted thread reads on deterministic non-starters:** `25` thread queries covered `71` Gate-1 passers, including posts that cannot be replied to (`reply_settings != "everyone"`) or obvious giveaways/tool roundups.

*(Note: VPS Tier 1 changes are already deployed — discovery specs are reduced from `70` to `38` via `rules/reply-bot/lanes-fast.json`, `exclude_ids` is TTL-bounded, and VPS `unpack-bundle` + `prep-exclude` already accept the trimmed response format below.)*

---

## Required Changes (4 focused upgrades)

### 1. Bounded Concurrency for X API Reads (biggest win: `-3m` to `-6m`)

Replace the sequential loop over discovery specs and thread queries with a **bounded thread/async worker pool** inside the deterministic Python runner:

- **Concurrency:** `MAX_WORKERS = 5` (configurable `4..6`).
- **Two concurrent phases (same deterministic order preserved in output):**
  1. **Phase A — Discovery + Manual + Follow-up Posts:** submit all `discovery` specs (and `followup.post_batches` if present) to the pool, collecting results keyed by `spec["key"]`. After joining, iterate results in the **original `discovery` array order** when deduplicating so `_spec` attribution stays deterministic.
  2. **Phase B — Gate 1 + Post-Gate-1 Hydration (see §2 & §4):** runs locally in memory (milliseconds), followed by batched `get_posts_by_ids` / user lookups only for Gate-1 passers.
  3. **Phase C — Thread Queries:** pack thread queries as today (small 1–5 replies up to 6/query, medium 6–14 up to 3/query, busy 15+ isolated 1/query, <=512 chars), then execute the planned thread queries concurrently across `MAX_WORKERS = 5`.
- **Shared budget & rate-limit guard:**
  - Protect the `x_reads_used` counter and `max_api_reads` budget with a lock (reserve 1 slot before dispatching each HTTP call; stop launching new calls once budget hits cap).
  - Add a light pacing floor (e.g., token bucket or minimum `150ms` stagger between launches) and shared backoff on HTTP `429`: if any worker gets `429`, set a shared `pause_until` timestamp (from `x-rate-limit-reset` or exponential backoff `2s, 4s, 8s`), count the retry in `rate_limit_retries` and `x_reads_used`, and let workers wait cleanly without hammering X.
  - Keep connection pooling (`requests.Session` / `httpx.Client` with pool size >= `MAX_WORKERS`) to reuse TLS handshakes.

### 2. Hydrate Quotes, Users & Missing Metrics **After** Gate 1 Only (`-30s` to `-60s`)

Change the order of operations so hydration never runs on posts that fail mechanical Gate 1:

1. Run discovery specs with full v2 expansions (`tweet.fields`, `user.fields`, `media.fields`, `expansions`) exactly as today.
2. Collect `manual_replies` parent IDs and merge with `exclude_ids`.
3. Collect `all_discovered_ids`: sorted unique string IDs of **every** post returned by discovery (before Gate 1 filtering — required by §3 below).
4. **Apply mechanical Gate 1 first** (excluding `exclude_ids`, `manual_replies` parents, `gate1.off_niche_handles` including `ai_screening`, `reply_settings != "everyone"`, replies/retweets, non-English except `und`/`zxx`/`q*`, stale/dead/low-vph/low-eng/low-ratio).
   - *Exception:* if a post's only missing fields are `public_metrics` or `author_id` followers (and it is not excluded, stale, reply/retweet, or off-niche), include its ID in a single batched `get_posts_by_ids` / user lookup before finalizing Gate 1.
5. **Only for posts that pass Gate 1:** check `referenced_tweets` for `type == "quoted"` IDs missing from `includes.tweets` (or `includes.posts`), and batch-fetch **only those missing quoted IDs** via `get_posts_by_ids` (up to 100 IDs per call).
   - Expected impact: `quoted_missing` drops from ~40–200 to **<= 15** (~1 lookup instead of 8).

### 3. Trim Response Payload to Gate-1 Passers + `all_discovered_ids` (`-90%` file size)

Currently the inbox JSON ships all ~1,500 discovered parents and all ~3,000 `includes` entries (~5.0 MB), even though the VPS immediately discards the ~94% that failed Gate 1.

- **Return full parent objects only for Gate-1 passers** in `parents.data` (or `parents` list).
- **Prune `includes`** (`users`, `tweets`/`posts`, `media`) to only the IDs / `media_keys` actually referenced by:
  - returned Gate-1 `parents`,
  - their referenced quoted posts,
  - `manual_replies`, and
  - `threads` replies.
- **Add top-level `"all_discovered_ids": ["...", ...]`:** sorted unique list of **every** tweet ID discovered during Phase A (including posts that failed Gate 1 or were excluded).
  - **Why this matters:** The VPS Dec 17 fresh-discovery rule excludes all previously fetched post IDs (even discarded ones) on the next hunt. `state/cold_hunt_helper.py` (`prep-exclude` and `unpack-bundle`) is **already updated** to read `all_discovered_ids` alongside `parents`.
- **Keep `stats` accurate:**
  - `stats.discovery_unique` = total unique posts discovered in Phase A (same meaning as before, matching `len(all_discovered_ids)`).
  - `stats.gate1_passed` = count of returned Gate-1 parents.
  - Add `stats.wall_ms` (optional, helpful for verifying speedup: e.g. `discovery_ms`, `hydrate_ms`, `threads_ms`, `total_ms`).

### 4. Deterministic Pre-Thread Skips (`-20s` to `-40s`)

Before allocating thread-read calls in Phase C, skip thread reads for deterministic non-starters that the VPS will unconditionally drop anyway:

1. **`reply_settings` not `"everyone"`** (when `reply_settings` is present and not `null` / `"everyone"`): already dropped at VPS Gate 1 — never spend a thread read on reply-restricted posts.
2. **Exact `gate1.off_niche_handles` match** (case-insensitive username check, now includes `ai_screening` from the VPS payload): already dropped at Gate 1 — never spend a thread read.
3. **Explicit giveaway / engagement-bait / tool-roundup hard patterns** *(conservative regex only — never touch borderline posts)*:
   - Obvious engagement bait: `comment\s+["']?\w+["']?\s+and\s+i'?ll\s+(dm|send)`, `drop\s+your\s+(handle|link|saas|app)`, `let'?s\s+connect`, `retweet\s+and\s+comment`, `giveaway`, `airdrop`.
   - Obvious multi-tool/repo listicles: `(?:\d+|top|best)\s+(?:open[- ]source\s+)?(?:github\s+repos?|ai\s+tools|mcp\s+servers|chrome\s+extensions)` combined with a numbered/bulleted list (`\n\s*(?:1\.|•|-)\s+` with >= 3 items).
   - **Rule:** When unsure, **do NOT skip** — leave editorial Gate 2 judgment to the VPS. Record count of pre-thread skips in `stats.pre_thread_skipped` (optional) and still keep any Gate-1 passer you didn't skip in `parents`.

---

## Wire Contract Compatibility Checklist (Already Verified on VPS)

Do **not** change any existing v1 / Dec 15 field names or semantics:

- Top-level keys required: `id`, `kind` (`"cold_hunt_bundle"`), `ok`, `fetched_at` (UTC ISO 8601 ending in `Z` or `+00:00`), `source` (`"grokbot-x-api"`), `x_reads_used` (int), `stats` (dict), `manual_replies` (list), `parents` (list or `{"data": [...], "includes": {...}}`), `threads` (dict keyed by parent tweet ID).
- New optional top-level key: `all_discovered_ids` (list of numeric tweet ID strings, `^[0-9]{5,25}$`).
  - Verified compatible with `grok_bundle_adapter.py`, `grok_bridge.py`, and `state/cold_hunt_helper.py` (`unpack-bundle` & `prep-exclude`).
- Every returned parent in `parents` MUST still carry `_spec` (or `source` / `source_by_id`) matching the exact discovery spec key (`breakout`, `watch:<n>`, `lane:<id>:<n>`, `followup:posts:<n>`).
- Atomic write to `~/cos-agent/inbox/grok/<id>.json` (temp file + rename) remains unchanged.

---

## Acceptance Criteria (How to Verify on the First Live Run)

1. **Wall-clock time:** `fetched_at - request_ts` <= **120 seconds** for a ~55–65 X-read bundle (down from 292–576s).
2. **Payload size:** `inbox/grok/<id>.json` <= **800 KB** (down from 3.6–5.0 MB), with `all_discovered_ids` populated and `len(all_discovered_ids) == stats["discovery_unique"]`.
3. **Hydration efficiency:** `hydration_lookups <= 2` and `quoted_missing` counted only across Gate-1 passers.
4. **Zero VPS adapter errors:** `python3 -B state/cold_hunt_helper.py unpack-bundle inbox/grok/<id>.json ...` exits `0` with `held == 0` (or only true upstream-deleted quotes) and reports `all_discovered_ids` cleanly.
5. **Rate-limit safety:** `rate_limit_retries == 0` (or bounded clean backoff without failing discovery specs; `missing_discovery == []`).
