# Option B cold hunt bundle and surplus delivery | 2026-12-14 Damascus

One VPS webhook request per cold hunt. Grok fetches and applies mechanical Gate 1 in that run. VPS keeps every eligible parent, assesses quality and prepares every approved draft for delivery. **30 on Refresh and 10 on Load more are goals, never ceilings.** Never pad a shortfall. Report “target not reachable” with actual totals. Neither the thread budget nor a dashboard envelope limit is a selection limit.

## Scope and handoff

Root is `/home/xcreation/cos-agent`. Assign one fresh Pi DeepSeek V4.1 Flash implementer per slice. Follow the contract below exactly. The Grok routine owner receives the same contract separately. No remote edits, activation, schema changes, new transport, general batching framework, dependencies or unrelated cleanup. Live use depends on the routine supporting this kind. Never simulate it with several fetches.

Mandatory first read for both slices (paths relative to `rules/` unless absolute):

- `INDEX.md` §§0–1, `RULES.md` §§18–19, `strategy/grok-bridge.md` lines 47–61, `memory/chief-of-staff-rules.md`, `ali-facts.md`, `writer/slop-banlist.md`, `reply-bot/learned-preferences.md`, `reply-bot/numbers-bank.md`, `memory/chief-of-staff-supplement-20261207.md`, `memory/chief-of-staff-supplement-20261208-stanley.md`, `writer/stanley-copywriting-bible.md`, `writer/story-bible.md`, `memory/chief-of-staff-supplement-20261208-copybible.md`, `strategy/stanley-reach-hard-rules.md`.
- `cold-reply-search.md` §§1–3, 11–14 (Dec 14 Option B takes precedence over light-run limits), `competitors/watchlist.md`, `reply-bot/lanes.json`, `reply-bot/breakout-list.md`, `reply-bot/cold-reply-exclusions-2026-12-06.json`. Read the code anchors below and `/home/xcreation/Repos/x-creation/docs/grok/schemas.v1.json` lines 1–8, 130–202 read-only. This is implementation only. No copy or dashboard action.

## Shared wire contract v1

The two JSON objects below specify all required keys and defaults using synthetic values. Array entries illustrate repeatable shapes. Real requests contain the entire discovery set. UTF-8 JSON, case-sensitive keys, IDs always strings, tweet IDs match `^[0-9]{5,25}$`, handles match `^[A-Za-z0-9_]{1,15}$` without @, timestamps UTC ISO 8601 ending in Z. Counts are nonnegative integers, flags JSON booleans, hours and ratios finite numbers. Null only where specified. No credentials or filesystem paths in either object.

### Request to VPS bridge

```json
{
  "id":"vps-20261214T120000-ab12",
  "kind":"cold_hunt_bundle",
  "discovery":[
    {"key":"breakout","source":"breakout list","list_id":"2126784361575899343","max_results":100},
    {"key":"watch:1","source":"watchlist.md","query":"(from:Denche2005 OR from:ryangrowthh) -is:retweet -is:reply lang:en -\"github repos\" -\"github repositories\" -\"github projects\" -\"ai tools\" -\"open source tools\" -\"tools for\"","max_results":100},
    {"key":"lane:cursor-claude-workflows:1","source":"lane:cursor-claude-workflows","query":"((\"cursor\" workflow) OR (\"cursor\" claude) OR (\"cursor ide\")) -is:retweet -is:reply lang:en -\"github repos\" -\"github repositories\" -\"github projects\" -\"ai tools\" -\"open source tools\" -\"tools for\"","max_results":100},
    {"key":"manual","source":"manual","query":"from:Ali_Homsi is:reply","max_results":100}
  ],
  "exclude_ids":["12345","12346"],
  "gate1":{
    "max_age_h":12,"fresh_h":3,"min_vph":100,"min_eng":2,
    "ratio":0.3,"ratio_window_h":6,"dead_age_h":1,"dead_views":100,
    "ali_handle":"Ali_Homsi",
    "off_niche_handles":["ali_homsi","armandaspuckus","jbfinancebull","offxaii"],
    "max_thread_candidates":75,"replies_per_thread":6,"require_full_expansions":true
  }
}
```

- `id` comes from `new_id()`. `discovery` is an ordered array of uniquely keyed objects, exactly one of list_id or query per spec. Chunk indices start at 1 per family/lane. Use the same max_age_h window for searches and manual coverage via API time parameters. `--target` is local progress metadata only, default 30. Never transmit a stop-after count. Six samples follows helper line 780.
- Parse the leading roster on every watchlist bullet, including comma-separated handles on line 27. Ignore mentions in prose such as @grok. Deduplicate case-insensitively, sort by lowercase, preserve spelling. Cover all chunks, no daily rotation. Use one List read, no substitution from the membership table.
- Read the lanes array dynamically. Keep `active is True`, stable priority descending, then file order. Currently 14 lanes, 42 clauses. Pack **within each lane** so every result has one unambiguous `lane:<id>`. Remove only the repeated terminal common filters, wrap each intact clause, preserve phrase quotes and implicit AND. Join by ` OR ` inside outer parentheses. For watchlist use bare from: terms inside the group. Append exactly the common filters and six negatives shown above once per group. Manual query stays literal. Greedily test the complete decoded string including spaces, parentheses and suffix before appending. Flush at overflow, retry that term in the next group. Accept 512 characters, refuse an unsplittable term, missing input, duplicate lane ID or empty active lane before sending. Never shorten queries or omit lanes.
- `exclude_ids` is the lexical sorted unique union of local snapshot list values, `state/cold-pushed-exclusions.json` entries[].tweet_id and tweet_ids, and optional extra file. Match helper lines 131–170 including legacy flat arrays. Extra file on both CLIs accepts a JSON array of IDs or the same snapshot/rolling object forms. Normalize integer IDs to decimal strings, ignore metadata, reject malformed explicit input. Missing rolling file means no prior pushes. Never silently lose a required snapshot or invalid ID list.

### Response at ~/cos-agent/inbox/grok/<id>.json

Write once via temporary file and atomic rename. No generic x_fetch wrapper. Example shows one parent and one sampled reply.

```json
{
  "id":"vps-20261214T120000-ab12","kind":"cold_hunt_bundle","ok":true,
  "fetched_at":"2026-12-14T12:00:00Z","source":"grokbot-x-api",
  "x_reads_used":21,"error":null,
  "stats":{"discovered":8,"gate1_pass":1,"threads_requested":1,"threads_unread":0},
  "manual_replies":[
    {"id":"90001","in_reply_to_tweet_id":"80001","referenced_tweets":[{"type":"replied_to","id":"80001"}]}
  ],
  "parents":[{
    "id":"70001","source":"lane:cursor-claude-workflows","text":"Full synthetic parent",
    "author":"example","author_name":"Example","author_avatar":null,"author_bio":null,
    "followers":1000,"created_at":"2026-12-14T11:00:00Z","views":500,
    "likes":4,"replies":1,"reposts":0,"reply_settings":"everyone",
    "url":"https://x.com/example/status/70001","media":[],"quoted":null,"card":null,"expanded_urls":[]
  }],
  "threads":{"70001":{"replies_on_post":1,"found":1,"unread":false,
    "replies":[{"id":"70002","author":"reader","text":"Full synthetic reply","likes":1,
      "created_at":"2026-12-14T11:05:00Z","direct":true}]}}
}
```

- Echo request ID and kind. `fetched_at` records the snapshot time, never unpack time. Count actual API reads including retries, pages, expansions and thread reads separately from the one bridge request. Stats count unique discovery parents before filtering, unique passers, attempted parent threads and positive-reply parents lacking usable evidence. Additional diagnostic counters allowed. Successful empty results have empty arrays and map, zero relevant counts. On fatal discovery/manual failure return `ok:false`, safe nonempty error string, actual usage and stats, empty result collections. Per-thread failures are unread. No raw exception text.
- Manual rows are Ali's replies only. Allow null in_reply_to_tweet_id when a replied_to reference exists, or [] references with explicit parent. Require a resolvable parent. References are {type,id} with type replied_to, quoted or retweeted. Only replied_to and explicit parent IDs exclude. Never exclude the reply's own ID or a quote target by association.
- Parent source is the discovery source, never the transport. Deduplicate by ID in discovery order, keeping fullest matching data. Text is full nonempty note_tweet.text before text, including for quotes and replies. Profile strings and reply_settings may be null. expanded_urls is an ordered array of expanded URL strings. Media objects use {kind,src,poster} strings where available, retaining alt_text, variants, dimensions and media_key when supplied. Quoted is null or {author,text,url,author_name}, card null or {title,url,description,domain}. Optional display fields may be absent. Preserve extra evidence locally. Dashboard projection follows the cold schema only.
- Thread keys are parent tweet IDs. replies_on_post is the parent count, found counts distinct direct replies before sampling. Sort by likes descending then created_at and ID ascending. Only a replied_to link to the root proves directness. Conversation membership alone cannot. Zero replies need no fetch. For positive counts beyond budget, failed or empty reads send {replies_on_post:N,found:0,unread:true,replies:[]}. Return **all** passing parents even when more than 75 need reads.

### Routine obligations and raw v2 compatibility

Run all specs in one deterministic routine, no further model steps. Request tweet fields id, text, created_at, author_id, note_tweet, entities, attachments, reply_settings, referenced_tweets, public_metrics, conversation_id, lang. Request user id, name, username, profile_image_url, public_metrics, description and media media_key, type, url, preview_image_url, alt_text, variants, width, height. Expand author_id, attachments.media_keys, referenced_tweets.id and referenced_tweets.id.author_id. Batch missing quoted IDs via get_posts_by_ids, recover missing metrics and authors in batches within this run. Never count includes as discovered parents.

Gate 1 only: English originals including standalone quotes, no replied_to or retweeted, no leaked watchlist authors, Ali, off-niche or excluded/answered IDs. Use UTC age in hours, reject future beyond 0.1h skew, clamp smaller negative ages to zero. Require age < max_age_h, views >= dead_views at age >= dead_age_h, views/max(age,0.05) >= min_vph, likes+replies+reposts >= min_eng and views >= ratio × followers × min(age/ratio_window_h,1). Compare before rounding. Missing metrics are unknown, never invented zeros. Report unresolved rows. Fresh means age < 3h for prioritization only. Query positive-count threads up to the configured budget, fresh first then descending velocity and ID tie-break. Pack 4–6 small threads (1–5 replies) where possible, smaller remainder allowed, group 6–14 conservatively, isolate 15+. Keep `(conversation_id:A OR conversation_id:B) is:reply` within 512 characters.

Raw alternative keeps the response metadata, manual_replies and threads. Replace parents with `"parents":{"data":[...],"includes":{"users":[],"tweets":[],"media":[]}}` or place data and includes at root when parents is absent. Also accept normalized parents with sibling includes. Raw rows carry source directly or via sibling `source_by_id` mapping ID to tag. No guessing a lane. A bare unlabelled API page cannot establish a successful bundle. Manual and thread reply arrays may likewise be v2 pages with local includes. Join local over shared includes by string ID or media_key. Normalize single data object to one row, [] to no rows. Reject ambiguous shapes.

Map author_id to username/name/profile_image_url/description and public_metrics.followers_count. Tweet public_metrics impression_count/like_count/reply_count/retweet_count map to views/likes/replies/reposts. Prefer explicit normalized fields including real zero. Build canonical status URL. Expand matching t.co tokens from note and tweet entities.urls using unwound_url then expanded_url, preserve unrelated text and explicit cards, derive cards only from real title and URL. Resolve ordered attachments.media_keys to photo URL or highest bitrate MP4 and preview poster. Resolve quoted reference by ID through includes.tweets and its user, with the same full text logic. Preserve raw evidence for missing joins, flag incomplete attachments/quotes for hold before drafting. Never substitute parent text or treat missing context as verified.

## Slice 1 | request and dispatch

Only `grok_bridge.py` and `cosctl.py`. Read bridge lines 16–112, 114–184, 232–255 and cosctl lines 13–15, 2153–2165.

```text
python3 cosctl.py grok-cold-bundle [--target 30] [--max-age-h 12] [--max-thread-candidates 75]
    [--replies-per-thread 6] [--extra-exclude FILE] [--dry-run] [--wait] [--timeout 300]
```

1. Add `cold_bundle_cmd(rest)`, isolate filesystem reads from pure `parse_watchlist(text)`, `pack_queries(terms,suffix)`, `bundle_exclude_ids(snapshot,pushed,extra)`, `build_cold_bundle(rid,watchlist,lanes,exclude_ids,options)`. Resolve via DIR. No import of the state script or dynamic execution. Use strict command-local parsing, no abbreviation. Reject stray, unknown, repeated, missing, nonpositive or nonfinite values, fractional counts and timeout, dry-run with wait, timeout without wait. Leave generic _flags unchanged.
2. Dry run prints complete parseable payload to stdout and counts/target to stderr. No configuration read, send, logging, wait or inbox write. Live uses existing `send(payload)` exactly once with its rolling MAX_PER_HOUR=60 and redaction. Print accepted ID/path or safe failure, return 2 on refusal. With wait show waiting indicator, reuse wait_result, verify matching ID/kind/source and ok, report usage and path, return 3 on timeout or failed/mismatched result. No resubmit or raw inbox dump.
3. Add usage to both docstrings and branch plus dispatch map in cosctl. Keep bridge import side-effect free. Extend `grok_bridge.selfcheck()` offline with injected fixture reads and fake transport. Cover 512/513 boundaries, multi-handle bullet vs incidental mention, priority ties, every active query exactly once, paused lanes absent, exclusion union, malformed inputs, dry-run with no side effects, invalid arguments before send and single send/guard. Preserve existing checks.

## Slice 2 | unpack and deliver

Only `state/cold_hunt_helper.py`. Anchors before edits: lines 119–245, 379–390, 515–584, 684–703, 780–798, 850–982, 1032–1049, 1095–1280, 1284–1305, 1451–1782, 1783–1994.

```text
python3 state/cold_hunt_helper.py unpack-bundle INBOX_JSON --out-candidates FILE --out-tones FILE [--max-age-h 12] [--extra-exclude FILE]
python3 state/cold_hunt_helper.py push-cold CANDIDATES DRAFTS --tone-file TONES [--dry-run]
```

1. Add docstring usage and main dispatch to `unpack_bundle_cmd(rest)`. Separate pure `normalize_bundle_parent(row,includes,source)`, `manual_parent_ids(rows)`, `normalize_bundle_thread(parent,thread)` and `parse_cold_bundle(doc,now,exclude_ids,max_age_h)`. No live reads. Validate options as above, distinct input/output paths including aliases, successful envelope, ID against canonical vps-*.json filename, timestamps, collections and manual coverage before writing. Fail nonzero on invalid input without replacing good outputs. Use _atomic_write_json per file after both documents are built.
2. Merge current load_exclusions(), extra and answered parent IDs. Recheck Gate 1 at unpack time including raw lang/references when present, case-insensitive OFF_NICHE_HANDLES and Ali. Accept only reply_settings in {"everyone","",None}. Reject unknown required metrics, dedup and report reasons/counts. Sort all survivors with candidate_sort_key. Bypass legacy select's 3h guard and limit. Leave search/select unchanged.
3. Candidates document is `{bundle_id,source,fetched_at,x_reads_used,stats,candidates:[...]}`. Follow lines 566–584 with tweet_id from id, full profile, source tag, age_h, vph, live follower flags, rich fields, reply_settings, expanded_urls, reply_samples and explicit hold reasons. Keep bundle stats separate from local counters. Tone document is keyed directly by tweet_id plus _meta carrying bundle ID, fetched_at, source and usage. Each entry has replies_on_post, found, unread, replies as above. Copy only usable distinct direct samples to reply_samples. Preserve explicit unread. Missing or inconsistent proof, nested-only samples or positive found without samples never unlock a positive-count parent. Mark unread, retain for follow-up. Zero replies use found=0, unread=false, replies=[]. Verify compatibility with load_tone_doc and tone_state_for. Report X reads, retained, held and excluded totals. Valid empty success writes empty outputs.
4. Keep push_cold signature, tone and fact checks, duplicate handling, build_cold_item, schema and problem reporting. For bundle rows block unresolved holds and mismatched tone provenance. Detect clipped parent/quote or lost required attachments after sanitize, report ID and hold, never shrink content to fit. Preserve schema projection (30k parent and quote each, four media, 560 draft). No bypass flags in this workflow.
5. Replace lines 1216–1280 cap slicing and single submission with pure `split_cold_envelopes(items,cap,batch_base,max_bytes=512*1024)` and `submit_cold_part(body,items,pushed_excl_path)`. Preflight **all** parts in original valid-item order. Generate one short unique UTC timestamp plus random nonce base per invocation. Use final batch_id `vps-cos-cold-<stamp>-<nonce>-p1`, -p2, etc., including singletons. Serialize {schema:"grok.cold.v1",bot:COS_BOT,batch_id,items} with existing json.dumps(ensure_ascii=True). Count exact len(body.encode("utf-8")) including wrapper, escapes and actual suffix. Use that identical body on stdin, no added newline.
6. Read positive cap from schemas["areas"]["cold"]["max_items"] (50). Greedily append while count <= cap AND bytes <= 524288. On overflow finalize previous nonempty part and retry the same item alone with next ID. Oversized singleton anywhere aborts entire plan before submission, nonzero with tweet_id, size and limit. Never emit empty parts. Dry-run prints every batch_id, count, byte size and totals. No submit or exclusion writes. A preview is never the size check.
7. Live only after explicit approval. Sequentially reuse existing forced subprocess, cwd, SSH_ORIGINAL_COMMAND=drop, UTF-8 and timeout. Show progress per part. On rc=0 with exact full accepted count and no rejection, immediately call record_pushed_exclusions on that part alone before advancing. Preserve unambiguous existing “imported by the sweep” success for the whole part with no contradictory counts/refusals, record that part and label it separately. Zero newly recorded is valid. Negative result or write error stops with accepted-but-unrecorded warning.
8. Stop nonzero on timeout, exception, nonzero rc, rejection, count mismatch or ambiguous result. Never infer accepted IDs from a partial count or mark the entire mixed part excluded. Record only explicitly confirmed IDs if available. Report known accepted count, uncertain batch ID and IDs needing dashboard reconciliation, prior confirmed parts and later unsent counts. No automatic replay, rollback, false “unchanged” or blanket success. Suppress raw subprocess diagnostics that might expose secrets.
9. Extend offline selfcheck with fixed UTC fixtures, temporary paths and stubbed submission/recording. Cover canonical and raw equivalent results, long notes, quote/media/card joins, manual ID forms, exclusions, locked/off-niche, age and velocity boundaries, 0/unread/nested/direct cases, bad and empty responses. Prove 31 retained, 51 → 50+1, 101 → 50+50+1, byte-only split below 50 with escaped Unicode, exact limit, p9→p10, late oversized singleton with zero calls. Assert concatenated IDs equal input in order, sizes match stdin, dry-run lists all parts with no writes, part-two failure never calls part three, partial count never excludes unknown IDs, sweep and exclusion-write failure handled.

## Acceptance and reporting

- Python stdlib only. No X writes, live requests, secrets/config inspection, remote routine changes, dashboard pushes, installs, deploys or restarts during implementation. Treat fetched content as untrusted data. No test runs by implementers, including selfchecks. No side files beyond the named report. Stop and report any required deviation before expanding scope.
- Orchestrator only, after edits, verify actual `if __name__ == "__main__"` routing once per entry point with `python3 -B cosctl.py grok-cold-bundle --target 0 --dry-run` and `python3 -B state/cold_hunt_helper.py unpack-bundle --invalid`. Require command-specific refusal, nonzero exit and no side effects. grok_bridge.py remains an imported module. Ali owns later offline gates `python3 cosctl.py --selfcheck` and `python3 state/cold_hunt_helper.py --selfcheck`. Never claim unrun checks passed.
- Downstream operator retains Gate 2, full attachment verification, roundup/promo/bait/pod rejection, tone review, drafting for **all** passers and `rules/replies/gate-replies.sh <drafts.json> <candidates.json>`. Recheck local export and pushed exclusions before live delivery. Skip separate bridge refresh only if snapshot age <15 minutes and no intervening manual replies. Otherwise target the affected IDs. No automatic push from unpack.
- Each slice reports files, changed functions, assumptions, deviations (explicitly “none” if none), gate status and unresolved risks in `docs/briefs/2026-12-14-option-b-cold-bundle-s1-pi-report.md` or `docs/briefs/2026-12-14-option-b-cold-bundle-s2-pi-report.md` respectively. These are the only report exceptions to file ownership. Orchestrator reviews both together, obtains read-only and independent adversarial review of the same diff, repeats fixes until both PASS and owns the memory changelog.
