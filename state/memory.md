- 2026-12-06: Standing rules from Ali: bots never post, reply, quote, like or DM on X. No deploy and no x-web restart without his go-ahead. Tell him about cold batches and radar pushes. Images come from X Visual Studio, image first. Every Grok Bot post needs an image. T3-first for coding work (DeepSeek on xvps). Report usage plainly.
- 2026-12-06: Grok Bot Chief of Staff routines have been paused since Dec 1 (rate limit); do not assume they are running.
- 2026-12-06: In flight on the Grok Bot side: 7-day posting plan starting Sun Dec 6 (Ryan hook-led, real numbers, Day 1 shown first, Days 2-7 held for day-by-day approval) and the article "The only Grokbot guide you will ever need" (drafted, 7 fill-in spots, not published).
- 2026-12-06: Real proof numbers Ali has used: vibe coding post 262k impressions (about 200x his 1.3k followers); pinned intro about 11k; one GLM reply 6.2k impressions. Re-check before quoting as current.
- 2026-12-06: HARD RULE (Dec 6 3:45 PM): Never use Grok Bot for any research, drafting or post creation. Do all research and writing yourself or with non-Grok Bot agents (DeepSeek via T3 is fine). Day 1 = Mon Dec 7, Day 2 = Tue Dec 8 (Damascus). Run 5-6 long-form tactical drafts (3+ distinct creator methods merged unattributed, private source map, Ryan hooks, real proof only, image spec) by Ali ONE BY ONE for approval.
- 2026-12-06 5:27 PM Damascus: Standing writer and visual rule pack lives in rules/RULES.md and the files it links. Read it before any research, draft, reply or visual work. It overrides older guidance. Rule 0: two-way auto-sync of rule changes between this VPS and the local Grok Bot setup; write every rule change into ~/cos-agent/rules/.
- 2026-12-06: Dec 6 2026: Built anti-template X Growth & Visual Playbook (rules/research/x-growth-playbook-2026-12-06.md) from 2 weeks of Ryan+Denche posts/images + Stanley's Dec 2 X algo article, updated rules/RULES.md (Rules 1 & 7) to rotate 10 archetypes and 5 long-text lingering-time image vessels instead of repeating 'the play > workflow > rules'.
- 2026-12-06: Cold reply search strategy and VPS light-run rules live in ~/cos-agent/rules/cold-reply-search.md (exclusions in rules/reply-bot/cold-reply-exclusions-2026-12-06.json, mirror lists in ~/grokbot-mirror/x-growth/).
- 2026-12-06: Ali decided Dec 6: cut cold reply age window to under 3 hours (<3h).
- 2026-12-06: cold watchlist cursor: chunk 5 on 2026-12-06 (6 alphabetical chunks of 14 non-breakout handles)
- 2026-12-06: cold watchlist cursor: chunk 2 on 2026-12-06
- 2026-12-06: cold watchlist cursor: chunk 4 on 2026-12-06 (all 6 chunks 0-5 covered)
- 2026-12-08: cold replies need the existing-replies check and numbers-bank fact ids; facts truth is rules/ali-facts.md


<!-- restored 2026-12-08 after an accidental overwrite: this file was rebuilt from state/memory.md.bak-20261206-audit plus one entry recovered from a run log. Any entries added between 2026-12-06 18:55 and 2026-12-08 17:24 are lost. -->

## 2026-12-08 - Monid becomes the primary X read lane, burners the fallback

**What**
X reads now go through Monid first and the burner lane only as a fallback. One entry point is unchanged:
`python3 ~/cos-agent/cosctl.py x search|profile|posts|tweet <arg> [--source monid|burners|auto]`, default `auto`.
- `monidread.py` (new, 1,4xx lines) is the paid primary: the Monid CLI through the `anyapi`, `sft`, `tikhub` and
  `everyinfra` lanes only, never `scrapecreators`, with pinned routes (`giraffe` search, `lynx` tweet/profile). Search
  $0.00039, tweet/profile $0.00012. Budget 60 reads per rolling hour, 240 per rolling 24h, `$0.10` balance floor
  (`COS_MONID_MIN_BALANCE`), usage log `state/monid-runs.json`.
- `xread.py` is the fallback, byte for byte as before (HazelChase3s and CarlSteven1e, `X_TRANSPORT=burners` forced).
  Burner budget unchanged: 12 per rolling 10 minutes, 15s gap, 100 page actions a day shared, reserve 30.
- Both lanes write the full untruncated rows to one shared `state/last-xread.json`, bound to `COS_XREAD_NONCE`, before
  the slim stdout copy. `cold_hunt_helper.py` reads that file, so it needs no knowledge of the source.

**How**
- Fallback happens only when Monid could not produce a billable read: `not_installed`, `auth`, `transport`,
  `run_failed` with no output, and `money` (an empty wallet, Ali's decision this thread: nothing can be charged with no
  credits, so a free burner read answers instead). A run that was already billed never falls back (`billed: true`
  beats the class table). Terminal, never a fallback: 0 rows, a timeout, an unreadable balance, a cap hit, an empty or
  unparsable payload, a route error. `--source monid` never falls back, the empty wallet included.
- In-flight run statuses (`STARTED`, `RUNNING`, `PENDING`, `QUEUED`) are terminal `timeout`, because the run may still
  complete and bill.
- Timeout stack: balance probe 60 + Monid outer 150 + burner precheck 60 + the pacing sleep 120 + xread 300 = 690s, so
  `cold_hunt_helper.HELPER_READ_TIMEOUT_S` went 600 -> 720. `monid_wait_s` clamps to 10..90 with a default of 60, so
  the inner timeout can never exceed the outer 150s cap.
- `rules/INDEX.md` §0 points at the new `rules/RULES.md` §19 (X reads) and §18 (the `~/Repos/agent-rules` loop).
  `AGENTS.md`, `OPERATOR.md` and `rules/cold-reply-search.md` §7/§14 were updated to match.

**Follow-up**
- Ali runs `python3 cosctl.py --selfcheck`, `python3 monidread.py --selfcheck` and
  `python3 state/cold_hunt_helper.py --selfcheck` (all three were green at the end of this thread: 26, 12 and 13
  checks), then one live smoke read. The live paid path has not been exercised yet.
- `M2B`, `M7B` and `M12` exist only in `cosctl.py` and are in no refusal template table, so m11 does not cover them.
- Monid's own `x status` spawns two 60s probes; no cap covers that call if the helper ever makes it.
- The timeout sum is hand-written in two comment blocks. It has already drifted twice (540 -> 570 -> 690). Re-check it
  whenever a hop is added.
- 2026-12-08: 2026-12-08: US SOCKS5 proxy deployed on warmline. Corrected plan assumption: us-acct1 (100.64.0.6) is NOT a separate US box, it is a local sing-box container on warmline joined to self-hosted headscale (control https://headscale.warmline.io), exiting through a US residential socks upstream 135.137.90.82:9315 (Cox Communications, Centreville VA). No SSH to 100.64.0.6, no separate Tailscale node needed. Built /opt/us-proxy: authenticated sing-box socks5 on 0.0.0.0:49152 (users in /opt/us-proxy/.env chmod 600) chained to existing upstream 127.0.0.1:20891, container 'us-proxy' restart unless-stopped, ufw allow 49152/tcp. Warmline host exit node untouched (RouteAll false, no ExitNodeID). All gates pass: unauth and bad-password rejected, authed exits US 135.137.90.82, warmline own IP still DE 37.221.198.102, port 1055 never used. GoLogin: SOCKS5 37.221.198.102:49152.
- 2026-12-08: 2026-12-08 cold wave 2: 23 stale cold cards cleared (snapshot state/cold-cards-cleared-2026-12-08.json) and 12 new ones pushed from a Monid watchlist fetch; all 12 gate-passed, tone-read, facts cited F01/F07/F17/F21/F29
- 2026-12-08: Monid price drift 2026-12-08 20:51Z: anyapi /twitter.search on route giraffe now costs $0.00055, above the $0.00039 cap our body pins, so every search returns 400 max_cost_exceeded (no charge, 0 rows, cost 0). Workaround that needs no code change: COS_MONID_ROUTE=axolotl ($0.0007, http 200, parses fine). /twitter.tweet still $0.00012 and unaffected. Proper fix queued: add max_cost_usd to the search body plus a COS_MONID_MAX_COST_USD cap, and update the price in AGENTS.md.
- 2026-12-09: 2026-12-09 cold wave: 23 cards pushed to dashboard (30 selected, 7 dropped for no tone read after Monid hourly cap). Zero fact repeats across the 23, nine bank ids. Fixed two slice-side repeats (F15 twice, F03 twice) and found that lint fact-check reads 'facts' while drafters write 'fact_ids'.
- 2026-12-09: 2026-12-09: treg set up on the VPS. CLI 1.0.0 at ~/.local/bin/treg, team ali-homsi (owner, a.homsi95@gmail.com), token in ~/.treg/config.json chmod 600. MCP registered into Claude Code + Cursor; treg skill installed for claude-code, cursor, gemini-cli (not pi). Catalog 4300+ tools, balance $0.89 promo credit. Use: treg catalog search / catalog get / call. X read rule unchanged (Monid first) - flag to Ali that treg also sells X reads.
- 2026-12-09: 2026-12-09: Grok Bot iOS app id 6794501026 (X Corp), 4.92 from 32,938 ratings, free. Reviews readable via treg litescrape.app_store.reviews. Top complaint themes from 363 recent US reviews: usage limits (46 mentions, avg 3.4 stars), pricing/value, integrations (iCloud Mail + iPhone Messages asks), forced Face ID/PIN lock (all 1-star), no read-aloud, support loop, vault password access.
- 2026-12-13: 2026-12-13: Second GoLogin SOCKS5 proxy deployed for us-acct2 on warmline. us-acct2 = headscale exit node 100.64.0.9 (approved 0.0.0.0/0), upstream US residential 94.192.124.226:9971 (RCN AS6079, Boston MA). Public authenticated socks5 on 0.0.0.0:49153 -> that upstream, container us-proxy-acct2 (sing-box, network host, restart unless-stopped), ufw allow 49153/tcp. Config and creds in /opt/us-proxy/acct2/ (chmod 600). All gates pass, google/x 200. acct1 on 49152 untouched. Host exit node still unset.
- 2026-12-13: 2026-12-13: Installed Codex CLI 0.177.4 on the VPS via npm global (@openai/codex) and logged in with ChatGPT device auth (account a.homsi95@gmail.com). T3 Code Codex provider now ready with models gpt-6.3-astra, gpt-6.2-sol/astra, gpt-6.1-sol/terra, gpt-6-astra/luna.
- 2026-12-13: Monid CLI on this VPS lives in ~/.nvm/versions/node/v22.23.2/bin. If absent from PATH for cosctl.py x, prepend this existing bin directory for the command only. Balance and tweet reads worked Dec 13.
- 2026-12-13: When Ali gives an X source, handle retrieval independently, including last30days or twscrape if the usual reads fail. Never ask him to paste or upload the missing X material.
- 2026-12-13: Grokbotmaxxing v11. Ali chose a fresh capability-based progression in notes/grokbotmaxxing-v11-outline.md. Each section solves the previous limit, without explicit level labels. Work paragraph by paragraph with Ali, Astra only. Keep D38 as the previous draft.
- 2026-12-13: Grokbotmaxxing v11 paragraph 1 approved verbatim in notes/grokbotmaxxing-v11.md. Weave outline C's diagnostic questions into the capability progression where they fit. Next is paragraph 2.
- 2026-12-13: Ali changed Grokbotmaxxing v11 to chunk-by-chunk review in place of paragraph-by-paragraph. The first sentence remains approved. Four proposed review chunks in notes/grokbotmaxxing-v11-outline.md.
- 2026-12-13: Grokbotmaxxing v11 correction. Show A’s actual Level 0 through Level 6 skill ladder up front with C’s self-assessment at each rung. Examples demonstrate the level. Review in four chunks. Current proposal notes/grokbotmaxxing-v11-part1-ladder.md.
- 2026-12-13: Grokbotmaxxing v11, Dec 13 correction supersedes prior draft pointers. Resume from notes/grokbotmaxxing-v11.md and notes/grokbotmaxxing-v11-outline.md. Only title and first sentence locked. No quote, Sent/Drafts, apology or reminder workflow. Visible skill ladder and self-assessment, four chunks, formatted Markdown, Astra only. Follow rules/writer/ryan-greg-context.md before any copy.
- 2026-12-13: Grokbotmaxxing v11 active review copy replaced in notes/grokbotmaxxing-v11-part1-roadmap.md, with decisions in notes/grokbotmaxxing-v11-outline.md. Earlier Part 1 copies and HTML are obsolete. Only title and first sentence locked. Current proposal uses follow-up messages, separate podcast and documentation examples, then the fresh-chat test. Review by chunk, Astra only.
- 2026-12-13: Grokbotmaxxing v11, Ali approved the Level 0 structure for every level. Start with the shared skill and reader’s general problem before a specific example. Match each roadmap question, demonstrate with a useful prompt, show evidence and a test, and return to the general skill. See notes/grokbotmaxxing-v11-outline.md.
- 2026-12-13: Standing rule for instructional writing, including all Grokbotmaxxing levels and the one-page recap. Every reader can paste the same prompt unchanged. Put the specialized case only in the sample output. No case-specific setup, extra prompts or sample data. See rules/writer/ryan-greg-context.md. Supersedes any earlier example-specific prompt guidance.
- 2026-12-13: cold watchlist cursor: chunk 5 on 2026-12-13 (chunks 0-5 covered). Monid search badger worked after route errors on giraffe, axolotl and bison.
- 2026-12-13: Ali rejected Dec 13 cold batches cold131-1 and cold131-2 for voice. Use rules/reply-bot/learned-preferences.md Dec 13 and state/voice-5d-dec13.json (155 replies, 150 with words). Start history checks with data/shadowban-check-20261213.json and newer local exports before spending reads. Replacements for these 30 stay local per Ali.
- 2026-12-14: Dec 14 Damascus. Ali superseded local-only instruction for Dec 13 cold replies. Updated the 22 open cards with revised voice using cos_redraft. Skipped the 8 already posted. No X writes.
- 2026-12-14: cold watchlist cursor: chunk 5 on 2026-12-14 (rotation 0-5).
- 2026-12-14: ## 2026-12-14 - Grok Bot first for X reads
**What** Ali superseded the old Monid-first and no-Grok-read rules. Always prioritize the connected Grok Bot’s X API.
**How** Follow rules/RULES.md section 19 and rules/strategy/grok-bridge.md. Use grok-fetch or read-only grok-ask, verify grok-inbox, then Monid and only permitted burner fallback for missing reads. No X writes.
**Follow-up** This is a standing operator rule. The x subcommand and cold helper have their own fallback-only routing.
- 2026-12-14: ## 2026-12-14 - Always learn before cold batches. What: Ali wants every redraft and rejection reviewed. How: rules/cold-reply-search.md section 5, rules/reply-bot/learned-preferences.md, numbers-bank F34 corrected for GPT Astra. Follow-up: recheck during each wave and compare actual posted wording. Cold watchlist cursor: chunk 5 on 2026-12-14 (0-5).
- 2026-12-14: ## 2026-12-14 - Preserve complete parent posts and attachments. What: Ali wants images, quotes, previews and expandable long posts on reply cards. How: rules/cold-reply-search.md section 5 now requires full source data and per-ID checks before first import. Follow-up: Dec 14 direct repair permission was for open cards of this batch only. Never deploy with queued or active posting.
- 2026-12-14: Ali, Dec 14 Damascus: always push requested reply candidates with drafts to the dashboard after all checks, own and cold, without asking again. No X writes. Learned from Dec 14 published edits and dismissals, skip model showcase previews, distinguish timing from topic.
- 2026-12-14: Dec 14 Damascus, verified 10 own and 30 cold cards pushed to the dashboard with drafts. Recheck status and manual replies before delivery. Last cold watchlist cursor chunk 5 on 2026-12-14 (0-5). Compare new replies to state/pm14-cold-feedback-baseline.json and state/own14drafts.json in future. Use the existing dashboard envelope helper for gated own cards and verify exact IDs, not relay receipts.
- 2026-12-14: Dec 14 Damascus, 18:26. Pushed and verified 30 new cold cards with drafts. Use state/eve14-cold-feedback-baseline.json for the next learning review. Cold watchlist cursor chunk 5. Updated preferences on addressing the author’s point and using Ali’s actual setup, F45 to F48.
- 2026-12-14: Dec 14 20:01 Damascus. Pushed to the dashboard 30 unique cold drafts in three batches (night14), 30 verified. Baseline state/night14-cold-feedback-baseline.json. Review new feedback incl AddySein2441 (now marked posted) at next hunt. Cold watchlist cursor: chunk 5 on 2026-12-14. Use PATH with node v22.23.2 for x status. Never call x search with --help, it treats that flag as a live query.
- 2026-12-14: Dec 14 20:18 Damascus. Ali approved Cold replies newest original post first and idle-only deployment. x-creation ddaca004 pushed and deployed from isolated build. Both reviews, compile and build passed. Confirmed no posts or jobs running before restart. Verified all 31 live cards ordered by created_at DESC, numeric tweet_id DESC. Scores and filtering unchanged. Prior build retained in state/cold-newest-previous-build. Approval scoped to this change.
- 2026-12-14: ## 2026-12-14 - Automatic Particle fallback
**What** Ali authorized immediate fallback whenever Particle is offline or has issues.
**How** rules/RULES.md section 18 and rules/memory/chief-of-staff-rules.md now direct the remaining work to Pi (pi), Command Code DeepSeek V4.1 Flash Latest (commandcode/deepseek/deepseek-v4.1-flash). Preserve completed work and original checks. No extra approval or paid Particle upgrade.
**Follow-up** Report the reason when the fallback is used.
- 2026-12-14: Dec 14 Damascus. Ali approved syncing shared agent rules. Updated ~/Repos/agent-rules/models.md and pi.md, ran sync-agent-rules.sh, verified all 17 project copies identical. Apply automatic Pi Command Code DeepSeek V4.1 Flash Latest fallback for Particle issues before any same-model retry or outage wait.
- 2026-12-14: ## 2026-12-14 - Tailnet registration on xvps
**What** Installed /usr/local/sbin/tailnet-add for xcreation to register pending devices under ali. See rules/RULES.md section 20 and rules/INDEX.md.
**How** One-time authorized deploy install. Reviewed state/tailnet-add, checked installed hash, visudo, no-argument sudo permission and invalid-input exit 2. Particle free returned 404, DeepSeek implemented and both reviews passed.
**Follow-up** No live registration attempted. Use only for an explicitly authorized pending device. No deploy needed for registration.
- 2026-12-14: Dec 14 21:43 Damascus. Pushed to the dashboard 30 unique cold replies with drafts (late14, 6 waves), verified 30 new and 0 duplicates. Use state/late14-cold-feedback-baseline.json for the next learning review. Cold watchlist cursor: chunk 5 on 2026-12-14. Learned from the posted Neon and clip redrafts. Grok bridge hit 60 requests in the rolling hour. Monid rejected one watchlist route, no burner fallback.
- 2026-12-14: Dec 14, 2026. Deployed x-creation 02fa6d96 at 22:25 Damascus with idle checks. All 30 latest batch avatars and 3 open Own replies avatars decoded through the dashboard cache. Cold, Own, single-post ideas and Quick Post now accept 4 images (10 MB each) or one MP4 (50 MB). Reply selections tied to tweet in local browser, idea selections saved on dashboard. No live uploads, X posts or schedule actions tested. Continue checking idle before any approved deploy.
- 2026-12-14: Dec 14 cold watchlist cursor: chunk 6 on 2026-12-14. Usage measurement vps-20261214T202349-2981, one x_fetch with 19 specs. Ranked 30 new candidates in state/vps-20261214T202349-2981-candidates.json, 25 under 3h at selection. Discovery only, no thread or attachment verification, no dashboard push. Exclude these IDs on future new pulls.
- 2026-12-14: Dec 14 22:40 Damascus. Completed 30 cold candidates ready for drafting in state/vps-20261214T202349-2981-ready.json with matching -tones.json. This supersedes discovery. Three Grok requests 2981/459a/38d6, 50 specs total. 24 under 3h and 6 under 12h outside that tier. Two prior cached candidates included. 165 direct replies on 26 parents, four with none. API media verified by ID, no visual claims. No drafts or push. Exclude ready IDs from future hunts.
- 2026-12-14: Dec 14 22:45 Damascus. Pushed to the dashboard 30 new cold cards with 30 verified matching drafts. 0 duplicate or rejected. Next feedback baseline state/vps-20261214T202349-2981-feedback-baseline.json. Parent export differences are two 2000-character export caps and one decoded ampersand. 3 discovery/context bridge requests plus 1 pre-push refresh, 53 specs. 169 direct samples on 27 cards. No X writes.
- 2026-12-14: ## 2026-12-14 - Option B shared contract and surplus rule
**What** Ali approved one cold_hunt_bundle per cycle with mechanical thread selection only on Grok and all qualifying extras retained.
**How** Added the shared wire contract from docs/briefs/2026-12-14-option-b-cold-bundle.md to rules/strategy/grok-bridge.md. Aligned rules/cold-reply-search.md and rules/memory/chief-of-staff-rules.md on 50 items and 512 KiB per envelope with no cap on qualifying extras.
**Follow-up** Grok reported a truncated brief. Require confirmation of complete webhook access and handler support. VPS review fixes pending. No live activation.
- 2026-12-15: ## 2026-12-15 - Grok reports Option B live
**What** Ali shared Grok confirmation that cold_hunt_bundle is enabled, capped at 50 X API reads per bundle, no paid test.
**How** Clarified rules/strategy/grok-bridge.md for exact gate1.off_niche_handles username comparisons and retaining unread threads at the API limit. VPS rechecks usernames locally. No topic word list.
**Follow-up** Full request and response still unverified in a live hunt. Compare actual usage, search coverage, retained and unread totals.
- 2026-12-15: ## 2026-12-15 - Option B VPS implementation and correctness review
**What** Round 4 static correctness review passed for the one-request cold hunt and surplus delivery. The goal of 30 is not a ceiling or a guaranteed result.
**How** cosctl.py grok-cold-bundle via grok_bridge.py, then state/cold_hunt_helper.py unpack-bundle and gated push-cold. Review snapshot docs/briefs/2026-12-14-option-b-cold-bundle-all.diff SHA prefix 98dc1ee5b425. Compilation and invalid-argument routing checks passed.
**Follow-up** Independent review pending. No selfchecks or live verification run. Grok reports live, 50 reads maximum.
- 2026-12-15: ## 2026-12-15 - Option B VPS review complete
**What** Both round 4 static reviews passed. Grok confirmed its handler live through Ali. No live hunt or selfcheck run for verification.
**How** Regenerated the three-file comparison against state/optb-baseline in memory. SHA256 98dc1ee5b425144fa20c1433edbf739a07fafd295089d8b6cea359ed05ac31fd matched the reviewed diff. Documented tone-read --out and matching --tone-file in rules/cold-reply-search.md section 13. Helper selfcheck can launch the local fact checker in group 17 despite its no-subprocess description.
**Follow-up** On next requested hunt report actual bridge runs, X reads, retained candidates, unread threads and counts passing all gates. No separate paid test.
- 2026-12-15: ## 2026-12-15 - iii provider prerequisites
**What** Installed user-local iii 0.28.0 and eight stock worker binaries for T3, including acp 0.4.3 (binary reports 0.4.2).
**How** Verified official registry SHA256 values and extracted into ~/.local/share/iii-chatgpt/{releases,bin}, linked ~/.local/bin/{iii,iii-acp}, npm install --ignore-scripts --save-exact iii-sdk@0.28.0 under that user-local prefix. No services started.
**Follow-up** Review integration, add standalone T3 provider and complete official ChatGPT consent.
- 2026-12-15: ## 2026-12-15 - iii (ChatGPT) installed and staged in T3
**What** Added only the disabled iiiChatgpt ACP provider, chat and planning only. No account credentials handled or services started.
**How** Ran tools/iii-chatgpt/install-user-local.sh, then Node 22.23.2 register-t3-provider.mjs --stage. All other settings compared equal to ~/.t3/userdata/settings.json.bak.2026-12-15T00-39-09-866Z. Syntax checks and both reviews passed after fixes. No tests.
**Follow-up** User completes personal device login and secure transfer per tools/iii-chatgpt/README.md. Then verify consent without printing secrets, start run-stack.sh, register-t3-provider.mjs --apply. Rollback with --remove.
- 2026-12-15: ## 2026-12-15 - Manual Neon selection
**What** Ali reserves Neon for his own explicit selection across all providers. No automatic Neon delegation, retry or fallback. Codex Astra plans.
**How** Global Codex instructions, AGENTS.md and rules/RULES.md section 18. Restored manual T3 availability, favorite, visibility and the original standalone runner after clarifying scope.
**Follow-up** Leave T3 settings alone. No agents may select Neon automatically.
- 2026-12-15: ## 2026-12-15 - VPS request files and one-request cold hunts
**What** Stage full X fetches and cold bundles privately, webhook ID only. No automatic top-ups. Adapt raw Grok data on the VPS and report evidence-ready counts before editorial gates. Keep all qualifying surplus.
**How** grok_bridge.py, cosctl.py grok-request, grok_bundle_adapter.py, state/cold_hunt_helper.py unpack-bundle --out-followup state/cold-next.json. Use grok-cold-bundle --followup state/cold-next.json on next requested hunt if present. See rules/strategy/grok-bridge.md, rules/cold-reply-search.md and RULES.md section 19. Sender reviews passed, plus small JSON validation fixes. Both unpack reviews passed after source and coverage corrections. All four modules compiled, invalid CLI probes refused. Final diff 0494c81eb86a548031f36b6725ec7b6c5547436b639d8ec020364a9e7814ed59.
**Follow-up** Grok receiver must resolve IDs via grok-request, execute optional followup within the same invocation, and report actual reads. Confirm receiver support before sending. No live actions, selfchecks or paid tests. No usage savings verified yet.
- 2026-12-15: ## 2026-12-15 - Single-request cold hunt and reply preferences
**What** Pushed 17 new cold replies to the dashboard at 15:31 Damascus. Updated rules/reply-bot/learned-preferences.md after reviewing the preceding 23 posted replies and 7 dismissals.
**How** One ID-only bundle vps-20261215T132146-ac04 used 39 X reads. No additional requests. Matched 17 parent texts, authors, URLs and drafts to the dashboard export, 0 duplicates or rejections. Evidence in state/cold-20261215-1521/dashboard-baseline.json and photo-sources.json. The two photo references use source attachment URLs.
**Follow-up** 13 short of 30. Six unresolved quotes carried to the next authorized hunt, subject to freshness. No automatic top-up. Grok usage percentage absent from the response.
- 2026-12-15: ## 2026-12-15 - Deeper watchlist searches and production fetch
**What** Balanced 103 accounts over 11 watchlist searches in grok_bridge.py. Updated receiver guidance in rules/strategy/grok-bridge.md and feedback in rules/reply-bot/learned-preferences.md. Both static reviews passed. Compiled and dry-run checked. No selfcheck.
**How** One ID-only bundle vps-20261215T141916-b15b at 16:19 Damascus. 46 reads, 666 distinct discovery posts. 53 candidates passed the local traction and thread checks after four quote author matches via source URLs. 32 absent from the previous pool, 8 total editorial priorities, 4 more held. Fetch only. See state/cold-20261215-depth/review.md and source-audit.json.
**Follow-up** Grok still capped search at 25 and returned no per-row source. Verified page order, roster and query correspondence locally. Need receiver to preserve _spec, quoted author expansions and full notes, use supported page sizes and optional pages within budget. No second request or automatic retry.
- 2026-12-15: ## 2026-12-15 - iii ChatGPT authorization and local startup
**What** Official direct plan permission active. T3 already enabled iiiChatgpt, no settings changed. 9 openai-siwc models in the router.
**How** Fixed the S5 PID path assignment in tools/iii-chatgpt/run-stack.sh, bash -n and both reviews passed. Launched via setsid --wait tools/iii-chatgpt/run-stack.sh start, verified loopback 127.0.0.1:49134 and provider model listing.
**Follow-up** Manual restart after reboot. Chat only, no live inference test.
- 2026-12-15: ## 2026-12-15 - iii model picker for T3
**What** Replaced the default-only ACP catalog with live discovery and per-session routing. No T3 settings changed.
**How** tools/iii-chatgpt/iii-acp-launcher.sh runs iii-picker.mjs with iii-picker-state.mjs. Both reviewers and static gates passed. ACP setup returned 9 real slugs. Restore docs/briefs/2026-12-15-iii-picker-launcher-before.txt with mode 755 for rollback.
**Follow-up** Existing sessions retain their old launcher. No live prompt tests.
- 2026-12-15: Dec 15, 2026 Damascus. Post ideation uses Ryan’s seven checks and fetch-only Grok Bot. Check cached posts and attachments first, batch necessary gaps and do all analysis on VPS. See rules/writer/ideation-playbook.md and notes/ideas-dec15-ryan.json. Five ideas held for visuals, no push.
- 2026-12-15: Ali rejected all five proposals in notes/ideas-dec15-ryan.json. Exclude these from future selections. No specific reason given.
- 2026-12-15: ## 2026-12-15 - Cold fetch at 19:52 Damascus
**What** One authorized fetch, no dashboard push. 11 shortlisted including 8 absent from the previous pool. Updated learned preferences from two verified posted revisions and a topic dismissal.
**How** vps-20261215T174806-6b4a used 50 reads. 672 unique discovery posts, 105 retained, 38 with evidence, 30 absent from previous pool. Missing source keys recovered on local copy by page matches. See state/cold-20261215-1948/review.md and source-audit.json.
**Follow-up** 62 unread threads, 7 holds, 2 overlapping. Use state/cold-next.json on next authorized fetch. Recheck shortlist before delivery.
- 2026-12-15: Ali chose concrete setups people can copy from his work. Exclude reply 2132846189339181291 from post ideation. Replacement ideas in notes/setups-dec15.json, no push.
- 2026-12-15: ## 2026-12-15 - Hosted cold hunt read limit
**What** Grok CoS confirmed 150 max per hunt within the remaining daily free X allowance, small threads first. Shared bridge instructions updated. Use --max-api-reads 150 --max-thread-candidates 250 explicitly. One wake per hunt.
**How** Ali approved one maintenance request and one new hunt. Maintenance vps-20261215T180404-6f02-reply.json. Production vps-20261215T181619-2465 reported 70 X reads and 12 rate-limit retries, 42/42 thread queries, zero unread among 100 retained. Normalized source labels and keyed includes locally, recovered matching notes and quote author evidence. 30 prioritized, see state/cold-20261215-postfix/review.md, shortlist.json and current-tones.json.
**Follow-up** No push or draft authorized for this fetch. Recheck age, unanswered status, traction and attachments before any later delivery. Unknown reply settings on 15. Account-wide free balance unavailable.
- 2026-12-15: ## 2026-12-15 - Standing approval for cold reply delivery
**What** Ali wants all qualifying cold replies pushed to the dashboard automatically on every requested hunt, fetch, refresh or load more unless he asks to hold.
**How** Follow RULES.md §19 and cold-reply-search.md. Draft, gate, push-cold immediately and verify the dashboard export. No second confirmation, extra wakes, scheduling or X writes.
**Follow-up** Report accepted counts and shortfalls.
- 2026-12-15: ## 2026-12-15 - Cold replies pushed and verified at 20:36 Damascus
**What** 30 unique drafts verified new on the dashboard. No duplicate or rejected imports. Expire Dec 16 at 02:32 to 02:36 Damascus.
**How** One successful Option B hunt vps-20261215T181619-2465 reported 70 X reads. No additional Grok requests for delivery. Six replacements from the same bundle after freshness checks. 13 watchlist, 8 Breakout and 9 lane. 29 thread reads with direct samples and one with no replies. All gates passed in four waves.
**Follow-up** Compare feedback to state/cold-20261215-postfix/dashboard-baseline.json by tweet ID. Continue automatic dashboard delivery for requested cold hunts.
- 2026-12-15: D42 revised Dec 15. Ali disliked the posted lifetime pricing reply and excluded it from this example. Use the Tony views vs follows case instead. Seven posts, graphic, all gates passed. No push.
- 2026-12-15: For D42 Ali explicitly wants a straight guide people can copy with no example, replacing the whole story approach. Stop the new image layout pass. Retain the usable prompt sheet.
- 2026-12-15: ## 2026-12-15 - 30 fresh cold replies verified at 22:33 Damascus
**What** 30 new drafts, 0 duplicates or rejects, no overlap with the previous 30. Expiry Dec 16 at 04:30 to 04:33 Damascus. One Grok request vps-20261215T202615-ab31 reported 61 X reads, 3 rate-limit retries, 664 distinct discovery posts. 15 watchlist, 11 lane, 4 Breakout. 26 with direct reply samples and 4 without replies. Six examples, six one-liners, six questions, five missing steps, four disagreements, three numbers.
**How** Matched 20 of 21 previous sent replies. Ryan 2118723940638138486 through closing and Greg 2128546860163879229 full guide reviewed. Used direct openings and concrete agent workflows with Ali’s own replies taking priority. Matched quote authors to full status URLs by ID. One parent retained a shortened URL alongside its full quote. One older quoted post retained two shortened links. All draft texts verified against export. No X writes.
**Follow-up** Use state/cold-20261215-2226/dashboard-baseline.json for the next feedback review. Outstanding evidence saved in state/cold-next.json.
- 2026-12-15: 2026-12-15 - Pura Growth authorized by Ali. Active operating rules in rules/pura-growth.md. Dedicated T3 project owns all Pura scheduling. 13 scheduled J/K posts returned to Up next through pura_schedule.py unschedule-account, confirmed zero posting. No independent scheduling from Chief of Staff.
- 2026-12-15: 2026-12-15 - Pura Growth. Enabled ongoing App Store Connect analytics for Pura 6814601348 via asc analytics request --access-type ONGOING --reuse-existing. Confirmed one active request, none before. Legacy pura_installs.py only maps TikTok A/IG C. Follow up on daily App Downloads and Discovery alongside Superwall in Pura Growth.
- 2026-12-16: 2026-12-16 - Ali in Pura Growth instructed never to set promotional or ai_generated. No scheduling or publishing pending resolution. Analytics, reporting and conversion work continue. 10:00 recommendations disabled in x-creation main 547261c1. See rules/pura-growth.md.
- 2026-12-16: ## 2026-12-16 - VPS post ideation v2
**What** Built Post Ideation v2 with one staged raw discovery batch, local 4-engine mining (follower pain, Trend Catcher waves, primary-source builder gems, repeating <10k formats), dashboard learning sync, Saturday analytics, deterministic 1-sheet PNG rendering, v2 Blind Judge validation, and two T3 scheduled tasks (daily 08:30 Damascus and Saturday 09:00 Damascus).
**How** Updated rules (sheet-design-spec.md, IMAGE-RULES.md, ideation-playbook.md, IDEA-RULES.md, learned-ideas.md, active-focus.md, RULES.md, INDEX.md) plus grok_bridge.py, cosctl.py, and rules/ideas/lint-ideas.py. Added state/idea_hunt_helper.py mine, state/idea_learn_helper.py sync/weekly/log-visual-edit, and state/sheet_renderer.py render. Particle free failed immediately so implementation fell back to Pi Command Code DeepSeek V4.1 Flash Latest per Dec 14 rule. All six slices compiled cleanly, passed invalid-arg CLI probes, and cleared independent Codex Astra static review (0 critical, 0 major across all six files). Pre-change backups saved under state/backups-20261215-ideation-v2/. Receiver and X write permissions unchanged.
**Superseded Dec 18.** Option B morning post delivery is paused under manual review mode.

- 2026-12-16: ## 2026-12-16 - 30 fresh cold replies verified at 22:34 Damascus
**What** 30 new drafts, 0 duplicates or rejects, no overlap with the previous 30. Expiry Dec 17 at 04:31 to 04:34 Damascus. One Grok request vps-20261216T202400-e68d reported 72 X reads, 0 retries, 651 distinct discovery posts. 20 watchlist, 8 lanes, 2 Breakout. 28 with direct reply samples and 2 without replies. Seven questions, seven missing steps, five examples, five one-liners, five disagreements, one number.
**How** Matched all nine posted replies from last batch, updated learned preferences and recorded two publicly stated facts F55 and F56. Ryan 2118723940638138486 through closing and Greg 2128546860163879229 full guide reviewed. Used direct openings and concrete workflows with Ali’s own replies taking priority. All draft texts verified against export. No X writes.
**Follow-up** Use state/cold-20261216-2223/dashboard-baseline.json for the next feedback review. Outstanding evidence saved in state/cold-next.json.
- 2026-12-16: ## 2026-12-16 - 17 additional cold replies verified at 23:01 Damascus
**What** 17 of 30 requested, 13 short. 17 unique new drafts, 0 duplicates or rejects. Expire Dec 17 at 04:59 to 05:01 Damascus. No @AI_Screening cards. One Grok request vps-20261216T205249-77f0 reported 66 X reads, 6 rate-limit retries, 648 distinct discovery posts and 2 additional lookups. 3 watchlist, 9 lanes, 5 Breakout. 16 read with direct samples, one with no replies. Five missing steps, four questions, four one-liners, two number replies, one disagreement and one example.
**How** Matched 11 of 13 earlier sent replies. Applied the explicit author exclusion. Ryan 2118723940638138486 through closing and Greg 2128546860163879229 full guide reviewed for concise openings and specific workflow detail. Skipped promotions, bait, missing context, roundups, unrelated topics and weak fits. Verified all drafts against export.
**Follow-up** Compare feedback to state/cold-20261216-2252/dashboard-baseline.json and recheck recent late edits. Four unresolved quotes carried to state/cold-next.json. No automatic top-up.
- 2026-12-16: Ali, Dec 16 Damascus. Learn drafting voice only from verified self-written posts and replies, or the exact substantive insight Ali personally contributed. Never learn from approvals, unmodified AI drafts or redrafts, cosmetic edits or unknown authorship. Check all versions under rules/RULES.md section 5. Supersedes older voice notes. Direct feedback still applies.
- 2026-12-16: Ali also replies directly through X. Review recent X replies even without a dashboard card. Skip answered parents, including pending cards. Learn only from verified self-written replies or Ali's own substantive additions. A missing card alone does not establish authorship.
- 2026-12-17: Dec 17, 2026 00:04 Damascus. Pushed and verified 13/30 new cold cards, 17 short. Dashboard IDs and original replies in state/cold-20261216-2355/dashboard-baseline.json. Expiry 06:01 to 06:03 Damascus. One request vps-20261216T215516-a4c1, 55 X reads, 0 retries. 647 unique discovery posts, 570 thread replies. All 25 captured Ali replies matched posted IDs. No new authorship lessons from approvals or uncertain edits. Ryan 2118723940638138486 through closing for short openings and Greg 2128546860163879229 through conclusion for concrete workflows. Excluded repeats, promotions, tool lists, model previews, missing evidence and weak topics. 7 lanes, 4 watchlist, 2 Breakout. Six unresolved quotes carried to state/cold-next.json. No automatic top-up.
- 2026-12-17: Ali, Dec 17 Damascus. Blank steering on a Redraft click means the draft was rejected. Choose a completely different angle from the original and all rejected versions without asking. A paraphrase fails. No wider preference or reason is implied.
- 2026-12-17: Dec 17 Damascus, 01:05. 4 of 30 new cold drafts pushed and verified as new, expiry 07:04 Damascus. Baseline state/cold-20261217-0100/dashboard-baseline.json. vps-20261216T225943-8c55 one Grok request, 66 reported X reads, 16 rate limit retries, 656 distinct discovery posts, 463 thread replies. 34 of 63 local candidates repeated the previous pool. 12 incomplete records carried to state/cold-next.json. Excluded all 25 answered parents, including 8 without matching posted IDs. No unverified voice learning. Blank redraft requests reject the angle. Explicit steering rejects forced personal examples. Ryan 2118723940638138486 through close for direct openings, Greg 2128546860163879229 through conclusion for concrete workflows. One Breakout, one watchlist and two lanes. Do not retry automatically.
- 2026-12-17: Dec 17 Damascus. Ali rejected D51 v1 (agency reporting example and paid workarounds angle). Leave it unpushed. No reason given, no broader topic ban.
- 2026-12-17: ## 2026-12-17 - Post discovery and performance
**What** Added Breakout Builders and visual discovery, active conversations, local question groups, swipe records, hour breakdowns and monthly pin check.
**How** One batch plus cached replies and measured own posts. Local main 63ad227. Four selfchecks and both final reviews passed. No live X reads or writes.
**Follow-up** Verify both response keys on the next normal morning run. Inspect Saturday early data availability. Cache-only replay found no multi-author groups.
- 2026-12-17: Dec 17 08:41 Damascus. Morning ideation v2 pushed D52 to D56 to the dashboard as #881 to #885, 4 images, 3 waves, round 2 scores 19/17/19/18/17. Grok vps-20261217T053100-88a4 returned 18 keys with 25 reads, no fallback. No promotions. Dashboard only. Do not repeat these angles.
- 2026-12-17: Dec 17 Damascus. Ali wants broader cold searches and no repeat fetches. Include the prior discovery IDs across the age window in exclusions before thread reads. Do not retry held IDs unless requested. Current one-run expansion in state/cold-20261217-1135/expanded.json. Keep the same gates and one Grok request.
- 2026-12-17: ## 2026-12-17 - AI model testing in post ideas
**What** Ali rejected #881 and #885. He rarely wants to test AI models.
**How** Updated active-focus.md and learned-ideas.md to skip routine model tests and blind comparisons while keeping practical agent workflows.
**Follow-up** Retire both angles in future selections. No dashboard status change.
- 2026-12-17: ## 2026-12-17 - Morning card decisions
**What** Ali rejected #883 and #884 along with #881 and #885. Keep Lauren Tan as a QT source, retire the writing and premise on #882.
**How** Recorded card decisions in learned-ideas.md.
**Follow-up** Ali explicitly chose Neon for this QT and fresh ideation run only.
- 2026-12-17: Dec 17 2026 11:48 Damascus. Ali asked for broader fresh cold discovery with no repeat fetches. vps-20261217T093623-a929 in state/cold-20261217-1135/ delivered 30 distinct new dashboard drafts, checked against dashboard export, 21 expanded searches, 6 watchlist, 1 breakout, 2 original lanes. One wake, reported 93 X reads, 61 discovery specs, 344 seen IDs resurfaced on search, none selected for thread reads. Keep broader search groups in expanded.json for future hunts, recompute exclusions before each hunt per cold-reply-search §5. Use dashboard-baseline.json and batch1-5 for provenance only, never infer voice from unchanged approvals. Ryan 2118723940638138486 short openings, Greg 2128546860163879229 workflow specifics.
- 2026-12-17: Dec 17 Damascus. Ali wants Monday Dec 14 reply quality back. Use rules/replies/REPLY-RULES.md Monday check and the verified steering in rules/reply-bot/learned-preferences.md for own and cold replies. Never use Monday drafts, voice-5d-dec13 or published examples as a style baseline. Audit of six Dec 14 batches matched 70/180 pick_why references to at least one of 28 prior unchanged generated replies using posted ID, parent, author, timestamps and archived drafts. F51 retired. Reviewed Ryan 2118723940638138486, Greg 2128546860163879229, current dashboard and redraft history. Existing dashboard untouched.
- 2026-12-17: Dec 17 Damascus. Ali requested all current Cold replies redrafted. Updated and verified 25 open cards in place through cos_redraft with Codex, same IDs and expiry, using saved posts and thread reads. Four posted and one dismissed were left alone. All 25 passed reply gates. Before, five versions, pick reasons and after in state/cold-20261217-1135/redo-1232/. All replacements are generated, never voice evidence or a new human steer. No new Grok requests or X actions.
- 2026-12-17: Dec 17 Damascus. Ali said “okay this looks way better already..” after the 25 cold reply redrafts in state/cold-20261217-1135/redo-1232/. Positive feedback on overall quality only. Keep the current review process. No individual draft, wording or inferred voice habit was endorsed.
- 2026-12-17: Dec 17 Damascus 13:48. Ali requested 30 new cold candidates. Pushed and verified 31 including one qualifying extra in state/cold-20261217-1334/dashboard-baseline.json, vps-20261217T113423-bff1. One request 105 reported X reads, 69 searches, 708 unseen parent IDs, 765 search repeats with no repeated thread read. Include this run in later exclusions. Reviewed 25 recent replies plus dashboard, no new attributed voice samples. Used Monday check, Ryan 2118723940638138486 opening and Greg 2128546860163879229 context, no X writes.

## 2026-12-18 Damascus | Post writing v3 and v3.1

**What** Baseline e6a8ac15. Router and staged reviews landed in 24a3a854. Option B post auto-push remains paused, including morning runs. Hold each passing card for explicit approval in chat. Cold reply approval remains separate under RULES.md section 19.

**How** v3.1 signs live gate receipts, binds reviewed image bytes and sources, rechecks all modes and requires explicit approval at push. Tightened claims, quotes and Ryan hooks. Added isolated live diagnostics and dashboard draft IDs for new cards and replacements.

**Follow-up** Keep manual review active pending green checks, independent reviews and Ali lifting the pause.
- 2026-12-18: Ali approved merging Cold Replies v3 after reviewing the dashboard batch.

## 2026-12-18 - Cold Replies v3

**What** Cold replies use topic-specific context, verified writing and explicit feedback. The reply helper requires thread evidence and passing A, B and C receipts before submission. Unedited approvals stay out of voice learning.

**How** Rebased t3/8a73637d from 5aa3417 onto 7ee3fc1. The rebased changes are 7cd55a3, 24d32a5 and dc260b2. Start at rules/replies/REPLY-ROUTER.md and use the certification commands in rules/cold-reply-search.md. Batch vps-cos-cold-20261218T155426-a34a-p1 contained 11 verified dashboard drafts. The positive batch feedback does not mark those drafts as Ali-authored.

**Follow-up** The separate x-creation importer patch remains unapplied. The test recovered 109 unassigned replies from direct parent IDs in a local copy. The bridge still needs that mapping fix.

## 2026-12-18 Damascus | Post rules v3.2

Prepared revision-aware dashboard delivery. An inbox acknowledgement alone cannot mark a card pushed. Reconcile a pending submission with `python3 cosctl.py delivery-status D3` using the saved ID. Review remains manual. The command `/push D3` approves one gated revision. The corresponding CLI requires `--approved-by-ali`. Option B stays paused.

Typed claim evidence, sourced quote identity and stage-specific evaluation now cover the complete mechanical gate. The D49 evaluation reconstructs source context without altering the historical record. The isolated checks passed all 11 C selfchecks and 19 unit tests.

**Release held.** The complete v3.2 eval matched 8 of 11 negatives, 1 of 3 positives and 4 of 5 diagnostic pairs. D66 missed diagnostic C. D23, D49, D903 and D904 stopped at B. No deployment or dashboard delivery. Keep Option B paused.

## 2026-12-18 Damascus | Revised post rules v3.2.1 held

The isolated X candidate passed 7 selfchecks, SQLite v57 integrity, Node 22 typecheck and build, the fixture guard and all 8 Playwright groups. C passed 11 selfchecks and 19 unit tests. The single fresh 19:04 Damascus evaluation exited 1 with 13/14 matches, 11/11 negatives, 2/3 positives, 5/5 audit pairs and both required independent C failures. D49 and D50 passed. D23 failed only VOICE_AND_CORRECTIONS at B on the under 5k threshold. The separate 5k citation is in facts, outside B's inputs. Inventory unchanged. No release scans, commits, deployment or pushes. Manual review remains active and Option B stays paused.

## 2026-12-18 Damascus | Post rules v3.2.1 verbatim evidence

**What** The previous 13/14 run held D23 because the editor added a period to a sheet line. Reviewers now select public lines by ID. The runner resolves each selection before receipt validation. Only the editor sees facts and sources.

**How** All 11 selfchecks and 24 unit tests passed. One fresh two-worker Pi run starting at 20:08 Damascus exited 0 with 14/14 matches, 11/11 negatives, 3/3 positives, 5/5 audit pairs and both required independent cold findings. All 23 reads completed without retries. D23 passed with the original sheet punctuation. See evals/post-rules-v3/report.md.

**Follow-up** This verifies the isolated C candidate only. Manual approval remains active and Option B stays paused. The release operator owns both projects' release checks and deployment.
- 2026-12-18: Ali wants Pi with Command Code DeepSeek V4.1 Flash for Chief of Staff cold redrafts only. Do not suggest @ChadAppDev as a reply target.

## 2026-12-18 - Cold reply redrafts and excluded authors

**What** The dashboard Chief of Staff Redraft action and its lint retry use Pi with commandcode/deepseek/deepseek-v4.1-flash. Leave the initial writer, other redrafts and manual T3 selections alone. Skip @ChadAppDev as the parent author across all cold sources, including cached candidates.

**How** x-creation a36a92a2 selects the cold caller in scripts/cos_redraft.py and refuses excluded cold redrafts. Chief of Staff ae3b37f filters at the bridge, selection and final submission. See rules/RULES.md section 9 and rules/cold-reply-search.md sections 5 and 6. Both independent reviews passed. Python compilation only, no test suite or live redraft.

**Follow-up** A normal cold Redraft click will record the served model in state/redraft-log.jsonl. Existing drafts stay in place.

## 2026-12-18 Damascus | Review follow-up for signed post evidence

**What** The reviewer signs the facts it checked. Changing a citation makes prior receipts stale. Source units must match the stated outcome. Text and image claims are parsed separately. The dashboard preserves an exact rejected CoS idea file's refusal across interrupted moves.

**How** Added tests for interrupted fact edits, stale reservations, metric spacing, reply wording, field boundaries and rejection replay. Corrected the quoted-author selfcheck fixture to use the normalized handle required by the dashboard. No cold delivery changes. The first isolated follow-up held on D49 malformed reviewer JSON. The rebased candidate and the final parser revision each passed an independent complete 14/14 evaluation. The final candidate passed 11 CoS selfchecks and 25 unit tests. The dashboard passed seven selfchecks, typecheck, build and eight browser test groups.

**Follow-up** Manual review remains active. Gate saved cards again before delivery, because old receipts omit signed facts. Option B remains paused. The native Outliers Quote path is still open as task T3.
- 2026-12-19: ## 2026-12-19 - Ground post examples in real work
**What** Ali rejected the hypothetical setups in D81 and D82. The same setup appears in D83 and D84. This is writing feedback, with no change to dashboard status.
**How** Added the active correction to rules/writer/corrections.md, clarified rules/writer/formats/original-text.md and told rules/writer/gate-b-editor.md to fail invented scenes and dialogue in posts and graphics. A usable prompt can stand alone.
**Follow-up** Use verified examples or give readers a direct task with their own material. Drop ideas that require an invented story.
- 2026-12-19: ## 2026-12-19 - Explain the takeaway in the post
**What** Ali rejected D80 because unfamiliar names and a collage did not explain the underlying stories or teach a useful edit.
**How** Added the standalone reader check to rules/writer/corrections.md and clarified ORIGINAL_VALUE_ADD in rules/writer/gate-b-editor.md. Both apply to the public copy and image.
**Follow-up** Verify the reader can use the lesson without opening the sources. Keep meaningful credit and cut irrelevant references.
- 2026-12-19: ## 2026-12-19 - Lead posts with a decision the evidence supports
**What** Ali likes the question behind D80 and wants actual performance. D86 turns a background lead into an empty creator recap.
**How** Updated the post router, voice guide, active corrections and Gate B. Reject removable attribution lines and advice based solely on a count of people using a tactic. Keep necessary credit with specific borrowed work.
**Follow-up** Compare results with a stated baseline, explain the limits and show what the reader can do.
- 2026-12-19: ## 2026-12-19 - Start posts with the reader's question and Ali's answer
**What** Keep the chosen question, compare different supported answers, then compare openings. A plain first line can win. Keep all signed checks, the quote exception and manual approval.
**How** Updated rules/ideas/active-focus.md, the writer router, playbook, format and voice guidance, Gate B and C prompts, rules/writer/gate_hash.py and rules/ideas/lint-ideas.py. The exact direct opening still needs 3 to 5 angles and 5 to 10 openings, 10 for pillars. No dashboard changes.
**Follow-up** At Saturday review distinguish unwanted topics, rewrites and unchanged acceptances across ten decisions. Compare similar published posts at similar ages. No lift claim or change to delivery.
- 2026-12-22: ## 2026-12-22 - Observe published reply performance on each cold hunt
**What** Each requested cold hunt now refreshes a private report of observed impressions, likes, saves, reposts, quotes and replies. Only verified human contributions qualify for performance analysis. Unchanged approvals and uncertain cases stay out. Follower conversion and same-person like/follow matches remain unknown until a source supports them.
**How** After unpacking, run python3 -B state/reply_learn.py sync --backfill-since 2026-11-10 once before slicing. The existing scan uses state/reply_observations.py and state/reply_outcomes.py to replace state/reply-outcomes.json privately. No additional X reads. The initial capability check cost one reported X read. Revert the three-file integration and associated workflow note to reverse. Static review passed. No test suite or selfcheck ran.
**Follow-up** Review the two-week observation period with Ali after Jan 5, 2027 at 16:00 Damascus. Keep age bands, the earlier baseline and selected checks separate. No automatic changes to search or drafting.
- 2026-12-22: ## 2026-12-22 - Reject repeated ideas on blank cold Redraft clicks
**What** A missing or blank note rejects the point of every saved draft on that cold card. Pi DeepSeek V4.1 Flash writes one new point. A separate call compares it with each rejected idea. A content failure gets one retry within a shared four minutes. Missing evidence, a changed card or repeated failure holds the existing draft. Written notes and other routes are unchanged.
**How** Ali approved the cold worker exception. Merged and pushed x-creation 0acf5486042b on main, only scripts/cos_redraft.py and CHANGELOG.md since 66f09e928ee0. The worker uses saved conversation evidence and draft history, checks copies and new angles, calls reply_gate_runner.redraft_check, then rechecks the card and conversation age before one submission. No new X reads, UI changes or restart. Revert that two-file diff to undo. See docs/briefs/2026-12-22-cold-blank-redraft.md and its four fix briefs.
**Follow-up** Compilation, offline CLI usage probe and independent static reviews completed. No test suite, selfcheck or live redraft. The angle decision still depends on model judgment. Concurrent changes after the final check remain possible until import.
- 2026-12-23: ## 2026-12-23 - Collect daily reply analytics in the existing scan
**What** The scheduled content scan can now save daily reply totals, including profile visits and follows where X supplies them. The local export has a separate reply_analytics section. Forced SSH and Pura output stay unchanged. No extra reads or jobs. Keep reporting separate from learning and never sum snapshots.
**How** x-creation main b012d6b32f26 adds schema 58, maps four counters, and saves replies separately. See docs/briefs/2026-12-22-reply-analytics-daily.md and the simplification briefs. To undo, revert the feature diff from 0acf5486 through b012d6b3, leaving schema 58 and the additive objects intact. Both correctness reviews and the supported-path adversarial review passed. The app uses db.connect. Custom Python autocommit modes remain unverified. Compilation only, no suite, live scan, migration command or restart.
**Follow-up** Check the first normal scan for coverage before drawing conclusions. The corrected private Dec 2 to 22 audit includes 282 replies and 7 X-reported follows. No automatic changes to drafting or ranking.
- 2026-12-23: ## 2026-12-23 - Interrupt wasteful reviews
**What** Apply the global review stop rule before commissioning any fix, retry or further review, including after a handoff.
**How** Updated ~/Repos/agent-rules/agent-loop.md, orchestrator.md and README.md. Ran sh ~/Repos/sync-agent-rules.sh and checked 22 local copies. AGENTS.md and rules/RULES.md now point to the rule.
**Follow-up** The single live capture attempt ended with SIGTERM. Verify the next scheduled export before using conversion data. Do not retry the live job under the one-time exception.
- 2026-12-23: ## 2026-12-23 - Correct the manual reply capture record and review assignments
**What** The separately approved 01:35 Damascus retry succeeded for analytics. It stored 309 distinct replies with 13 X-attributed follows across 11 replies. The bookmark importer stopped on its first lookup with 20 unsaved. The subtype was unavailable. Neither manual permission remains active.
**How** The local export for 2026-12-22T22:35:05Z showed missing likes, bookmarks, reposts and replies. Keep gaps unknown, withhold affected rates, separate profile visits from follows and never sum daily snapshots. See rules/RULES.md section 10 and state/capture-20261223/verification.md. AGENTS.md and section 18 now follow the canonical adversarial review assignment.
**Follow-up** Check a fresh batch after 10:00 Damascus. The one-time read-only check is scheduled at 11:00 Damascus. Keep weighting off pending evidence.
- 2026-12-26: ## 2026-12-26 - Report elapsed time for every cold reply fetch
**What** Ali wants the duration in every cold reply summary. Give the total time to the last verified dashboard acceptance, time to the first accepted batch and provider fetch time separately.
**How** Follow the timing rule at the top of rules/cold-reply-search.md. Use Ali’s original request, the provider receipt, the complete result’s arrival and the matching dashboard acceptance times. Mark missing timings and partial results explicitly.
**Follow-up** Apply on the next requested fetch without making extra calls.
- 2026-12-27: ## 2026-12-27 - Sol post reviews
**What** Each post editor and reader now runs separately on GPT-6.2 Sol. All evidence checks and Ali’s exact revision approval stay in place.
**How** Updated state/post_gate_runner.py for isolated Codex execution and rules/writer/gate_hash.py for the Sol model check. The two independent reviews passed by inspection.
**Follow-up** Regate earlier unsent drafts before reuse. Hold if Sol is unavailable.

- 2026-12-29: Post writing update.

## 2026-12-29 - Preserve why readers cared about a source

**What**

Ali wants sourced posts to preserve the original reader interest while adding an independent contribution.

**How**

The ideation playbook and router retain the reader, stakes and reason to care before selecting proof. The editor checks the original promise separately from the evidence. The blind reader identifies what actually earns attention.

**Follow-up**

Revisit narrowed briefs before reuse. Recheck revised cards and obtain approval of the exact revision. Treat likely appeal as a hypothesis.

- 2026-12-29: Post writing update.

## 2026-12-29 - Choose useful questions for founders building with AI

**What**

Ali wants originals that explain why a question drew people in, check what the replies suggest and add a useful answer for a founder.

**How**

Updated the post router, idea playbook, Ryan opening guide, corrections and both reviewer briefs. Check independent demand below 400 followers, the strongest case on each side and Ali's actual experience. Write the answer first. Compare honest openings against the actual payoff.

**Follow-up**

Keep technical tangents and manufactured outrage out. Check raw source IDs manually. Recheck each revision and obtain explicit approval before delivery.
- 2026-12-30: COMPUTE WINS.

## 2026-12-30 - Compact draft startup

**What** Load the index at startup and a full card on demand.

**How** Merge 686c62e. Use cosctl.py show --brief or show --draft D3. Bare show stays unchanged.

**Follow-up** Runtime savings remain unmeasured.
- 2026-12-30: COMPUTE WINS.

## 2026-12-30 - One reply audit scan per stable batch

**What** Verify the full log once per batch while enforcing revocation.

**How** Merge fbc8a5a. In state/reply_gate_runner.py recheck file identity and require the same matches on a stable rescan.

**Follow-up** Runtime savings remain unmeasured.
- 2026-12-30: COMPUTE WINS.

## 2026-12-30 - Agent capacity and recovery

**What** Size batches to shared headroom and resume only missing work.

**How** Merge be9cbb2. Use rules/agent-capacity.md from rules/INDEX.md. Existing review and provider limits apply.

**Follow-up** Runtime savings remain unmeasured.
- 2026-12-30: COMPUTE WINS.

## 2026-12-30 - Single reply evidence traversal

**What** Collect parent text and manual replies together.

**How** Merge a2aae75. In state/reply_learn.py keep source precedence and release the parent map after attribution.

**Follow-up** Runtime savings remain unmeasured.
- 2026-12-30: COMPUTE WINS.

## 2026-12-30 - Bound PNG validation memory

**What** Avoid storing the expanded image during validation.

**How** Merge c70e575. In state/sheet_renderer.py check the zlib stream, expected length and row filters in 64 KiB slices.

**Follow-up** Runtime savings remain unmeasured.
- 2026-12-30: COMPUTE WINS.

## 2026-12-30 - Bound historical reply replay

**What** Stop starting cases after a fatal reviewer exception.

**How** Merge 3dbc7b4. In evals/reply-rules-v3/run_eval.py cap pending cases at five. Keep normal FAIL results and fixture order.

**Follow-up** Runtime savings remain unmeasured.
- 2026-12-30: Post Lab v6 has a separate route for original sources, learning and graph selection.

## 2026-12-30 - Post Lab v6 feedback and original links

**What** Start the v6 record at midnight Damascus on December 30. Prioritize rising posts and enforce a 24-hour limit on original X sources through delivery. The four approved imports used one batch exception. Keep every supporting link with its revision. Prefer a graph when it shows the comparison clearly.

**How** Follow rules/writer/postlab-v6.md before new work. Use cosctl.py v6-card for redrafts and v6-links for confirmed import repairs. Refresh with python -m plv6.founder_feedback sync inside Post Lab v6. Keep unrelated history, unchanged posts, generated alternatives and cuts out of voice examples. Deployed the approved Post Ideas link display from x-creation 1f3bcf0 and verified the restarted x-web service and open cards.

**Follow-up** Refresh before each hunt and review any eligible human additions. Keep normal gates and revision approval. Never resubmit the batch. No X activity or new generation for this delivery.
