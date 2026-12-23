# Standing writer and visual rules

**Start at `INDEX.md`** (COS-83 parity, Dec 7): it lists, per output type, the files that must be loaded and the gates that must pass. `memory/chief-of-staff-rules.md` holds all standing behavior rules of the Grok Bot Chief of Staff; `bots/` holds every teammate's setup, instructions and routines.

These are the standing rules for every Day 2+ research, draft, reply and visual. They override older guidance. For posts, ideas, articles and hooks, the v3 router replaces all broad loading instructions and older copy rules. Other work retains its own requirements.

Canonical sources stay in the live trees (box: `/workspace/x-growth/`, VPS mirror: `~/grokbot-mirror/x-growth/`). The copies in this folder are the stable standing set the Chief of Staff reads. If a canonical file is newer, refresh the copy here and let the two-way sync carry it to the other side.

## 0. Two-way auto-sync (always on)

Whenever any rule is added, changed or removed on either the local Grok Bot/X setup or this VPS setup, sync it to the other side immediately and automatically, both ways, with no manual trigger. On the VPS: write every rule change into `~/cos-agent/rules/` (never only in chat or memory). On the box: write it into `/workspace/x-growth/rules/`. A rule that lives only in a chat, a memory line or a bot profile is not synced until someone writes it into the rules folder.

## 1. Voice

Follow [voice and copy](writer/VOICE-AND-COPY.md) and section 5. Keep analysis of other creators separate from evidence of Ali's voice.

## 2. Synthesis

Keep the source map private. Follow [the router](writer/POST-ROUTER.md) for source credit and new value.

## 3. Value first

Teach one useful setup. Use Ali's facts only as proof.

## 4. Real numbers

Use Ali's real analytics, framed impressively but honestly, never invented or inflated. If a number has not been read this turn or is not in the files, do not use it.

Canonical: `reply-bot/numbers-bank.md`

## 5. AI-slop banlist and learned reply preferences

Follow `reply-bot/reply-rules.md` and `reply-bot/learned-preferences.md`. Hard bans: "I'd <verb>", "i would", "if I were you"; no em dashes; no hashtags; no private goals (20k followers, $3k/mo); compact numbers. Run `reply-bot/lint-drafts.py` on every draft.

### Learn only from Ali's own writing (Dec 16, 2026 Damascus)

Applies to old and new posts, ideas, replies, redrafts, helper briefs, daily debriefs and weekly reviews. Supersedes any instruction to learn from approvals, published examples or a fixed sample size.

- Use a whole post or reply only with evidence Ali wrote it himself. For assisted text, use only the exact part Ali personally supplied that adds a substantive thought, such as a reason, experience, correction, opinion or specific question. If Ali gave the idea and a model phrased it, keep only the original idea. Never attribute surrounding generated words, rhythm or structure to Ali.
- Include replies Ali sends directly through X even when there is no dashboard card. Start with recent replies from the existing X results as well as dashboard records. Deduplicate by reply ID and match the exact `replied_to` parent, including replies sent while a card was pending. An answered parent is ineligible for another suggestion regardless of authorship. Apply the same authorship check to direct replies.
- Match the parent and final text by ID. Check author evidence such as Ali's own message, a confirmed manual original or a recorded human edit. Compare against the original draft, all generated variants and redrafts, and the last dashboard suggestion across bots. Ignore auto-mentions, link substitutions, whitespace and formatting. If attribution is uncertain or history is incomplete, skip the sample unless Ali directly supplied the relevant part. A missing draft match or a row in `manual_replies` proves nothing about authorship.
- Give unchanged approvals, posted AI rewrites, selections, cuts alone and cosmetic edits (punctuation, spelling, emoji, filler) zero weight. Exclude them from voice examples, style statistics, preferences, templates, drafting recommendations and new claims about Ali. This includes old logs, generated packs and prior summaries. Keep delivery, duplicate checks and performance reporting separate.
- Keep a private source ID, evidence of authorship, draft reference where applicable and exact qualifying excerpt for every new lesson. Count each contribution once. A repeated pattern needs two independent qualifying contributions. Ali's explicit instructions and rejection explanations apply immediately within their scope. No guessing from a status or a silent dismissal. Personal claims still require the facts gate.
- Use up to two verified examples matching the intent. With fewer, use only those available, the conversation and direct instructions. Never fill gaps from the feed, old examples or a bot's writing. Include this restriction in every drafting and review brief.

## 6. The 6 reply types

**Dec 17 Damascus, Monday quality reset.** For own and cold replies, including redrafts and briefs, apply the [Monday reply quality check](replies/REPLY-RULES.md) to each choice. Use Ali's recorded steering for the conversational intent. Never go back to sourcing voice from the most recent published replies. Earlier drafts and other bots' examples are for rejecting repeats and checking attribution only. Preserve the section 5 check even if a rule pack or old memory points to an example list.

Dec 13, Ali rejected the 30 cold drafts for voice. For all reply copy use Ali's actual conversational voice from [learned preferences](reply-bot/learned-preferences.md) ahead of the long-form style in section 1. Read the parent and thread alongside up to two verified contributions with the same intent under section 5. Apply the [manual voice check](replies/REPLY-RULES.md) before approval, even when the automated checks pass. Pick the thought first and tag it afterward. Keep the style evidence out of the public reply. For history, check the latest authorized local post export before paying for live reads.

The 6 reply types are: number, example, missing step, respectful disagree, question, one-liner. Tag each reply with its type and mix types per batch. Number and example replies use only facts from `reply-bot/numbers-bank.md`.

## 7. Visuals

Every image grows out of the post's own content and hook, earns a tap + lingering time (dwell) or proves exact digits, and never repeats the post text. Follow `research/x-growth-playbook-2026-12-06.md` (Part 4: the 5 long-text-in-image lingering-time vessels, 5 proof/system formats, and the text-to-image pairing matrix), plus `research/ryan-denche-media-2026-12-06.md` and `visuals/day1-v2/patterns.md`. For dense 250-600 word payloads, prefer Pointer + Payload (60-150 char post text + dark Apple Notes 2-shot, 2-column white swipe file, dark IDE XML prompt card, horizontal roadmap with dense sub-cards, or zoomable scatter/2x2 chart). Real captures with exact numbers boxed, never redrawn or fabricated data. Grok Bot mascots match `visuals/day1-v2/mascots.md` and `visuals/day1-v2/mascot-sheet.png` (distinct shapes, varied colors, per-mascot patterns, flat fills, slanted pill eyes, never uniform circles) and wrap real proof or bot schedules only where bots are the subject. Every Grok Bot post needs an image.

## 8. Process

**Blank Redraft note (Ali, Dec 17 Damascus).** When Ali explicitly requests a redraft with no steering, an empty note or only whitespace, he disliked the draft and wants a completely different direction. Do not ask for guidance. Reread the source and thread. Keep the assigned subject, verified facts and required format. Choose a different central thought or conversational purpose. Compare the proposed point with the original and every rejected version. If the gist is the same, discard it, even with a new hook, tone, length or phrasing. Each repeat needs a fresh angle. Record only that this approach was rejected for this card. Do not infer a reason, a topic ban or a broader voice preference. Follow any explicit steer when supplied. This applies to posts, ideas, own and cold replies, including delegated briefs.

Ali said “always push with drafts .. don't ask again”. Any request from Ali to fetch or pull reply candidates, including own replies, cold replies, more or a refresh, authorizes pushing the qualifying new cards with gated drafts to the dashboard. Do not ask again. Respect an explicit local-only request. Preserve learning, live manual-answer and duplicate checks, media verification, tone reads and gates. Leave existing cards alone. This is dashboard permission only. No X actions. Other surfaces keep their approval rules.

Manual review applies to all post ideas including scheduled morning runs. Hold each for explicit chat approval. Keep the Saturday 09:00 Damascus analytics review.

Show other ad-hoc drafts one by one and wait for Ali's explicit approval before pushing them to the dashboard. Never post or schedule on X.

## 9. Grok Bot reads and VPS writing responsibilities

**Chief of Staff cold redrafts, Dec 18 Damascus.** Use Pi with Command Code DeepSeek V4.1 Flash (`pi`, `commandcode/deepseek/deepseek-v4.1-flash`) to write the replacement and every retry, including the dashboard's Chief of Staff Redraft button. Keep initial drafting and the selected chat model unchanged. A passing review alone does not establish who wrote the text. Hold the redraft if this writer fails. See [cold reply search section 6](cold-reply-search.md#6-drafting-side-what-changes-what-is-suggested).

Use the connected Grok Bot first to retrieve X data under section 19. This read-only exception leaves VPS analysis, drafting, image creation and publication rules unchanged. **Global redraft rule (Ali, Dec 7):** always use `pi` DeepSeek agents (`providerInstanceId: "pi"`, `model: "commandcode/deepseek/deepseek-v4.1-flash"`) for redrafting, with a full `rules/INDEX.md` section 1 brief, then re-run the gates yourself before pushing.

**Images, by side (do not flip these when this file syncs):**
- **Grok Bot side (box):** Ali's image-routing rule is unchanged. Image design for post ideas and drafts goes to X Visual Studio. The Grok Bot Chief of Staff and other Grok Bot bots do not make the images.
- **VPS Chief of Staff:** makes its own post-idea images on the server, following `images/IMAGE-RULES.md` and `images/sheet-design-spec.md` (the same craft rules X Visual Studio follows). It does not call X Visual Studio or Grok Bot to make them. Image-first push still applies: text and image are pushed together; an image-needed card is held until the image exists and `images/lint-images.py` passes.

## 10. Facts about Ali (Dec 6 audit)
Current truth lives in `ali-facts.md` (1,312 followers, Hamburg, Pura launched Nov 14, no public revenue or install figures). It overrides any number about Ali in mirror docs, memory or old drafts. A reply may state a fact about Ali only if it is a `reply-bot/numbers-bank.md` bullet (ids F01+), worded no stronger than the bullet, with the ids in the draft's `facts` field. Dated facts are said as past facts ("pre-launch", "on Nov 9"). Run `reply-bot/fact-check-drafts.py` on every reply batch next to `lint-drafts.py`.

### Reply analytics reporting (Dec 23, 2026)

- Use the sanctioned local export. Group by capture time, check truncation and duplicate IDs, and report distinct replies actually stored. A successful manual run cannot verify an automatic trigger. Filter by timestamp as well as local day.
- Check populated, positive, zero and missing counts per metric. Never infer zero from an exported null. Flag incomplete coverage and withhold affected averages, rates and draft weighting. Keep historical gaps intact. Compare a single similarly aged snapshot per reply. Never add cumulative daily snapshots together.
- Report X-attributed follows separately from profile visits. Neither reveals who followed after a like. Keep unchanged AI approvals out of voice learning regardless of engagement.
- For an authorized job report, separate analytics from bookmark import. Retain status, analytics counts and note flags, bookmark counts, blocked writes and the allowlisted stop class (ReadsOff, CapReached, ScDown, BurnerDown, BurnersDown or NotPossible). Use unknown for any other reason. Never print raw output. Partial status needs explanation even on exit 0. No permission to trigger a job is implied.

## 11. Existing-replies check is mandatory for cold replies (Dec 6 audit)

Exclude @ChadAppDev and @AI_Screening as reply targets across all cold sources and redrafts, including saved candidates. Match the author only. See [cold reply exclusions](cold-reply-search.md).

Before any cold search or follow-up read, apply the permanent repo and tool roundup exclusion in [cold-reply-search.md section 1](cold-reply-search.md). No lists of GitHub repos or tools from any lane, watchlist, breakout list or cached pool. Reject incidental search matches before reading the thread or drafting. Ali, Dec 14 Damascus.
Before any cold reply is drafted, read the replies already on the post, find the direction and tone people use, match that register, add something new and never copy or echo a reply. Read the actual conversation through the Grok bridge first and record the evidence under cold-reply-search.md section 13. Only for unresolved posts after bridge failure, use `python3 ~/cos-agent/state/cold_hunt_helper.py replies <candidates.json>` (saves `state/cold-replies-<date>.json`). The drafter gets each post's replies and writes `tone: read` plus a one-line tone note in the draft's `note`. A draft whose note says `tone: not read` is not pushed (`push-cold` refuses it) unless Ali allows it for that batch. Posts with 0 replies are marked `tone: no replies`. Details: `cold-reply-search.md` section 13.

## 12. Single-niche focus: X growth + Grok Bot / AI agent setups (Ali, Dec 7; refined Dec 15)
Park mobile iOS, Pura app, and TikTok slideshow marketing angles for now. Keep all new post, thread, and article ideas centered on **X growth + Grok Bot / AI agent workflows** (with adjacent AI coding / model drops only when there is a concrete builder workflow angle).

## 13. External proof over scarce personal metrics; retire Nov 10 post (Ali, Dec 7)
Stop referencing the `261.9k` Nov 10 vibe-coding post (rage bait Ali does not want to share). Do not force posts around scarce personal X metrics. Build post value from 4 external-proof engines: teardowns of public hits, repeatable live tests/benchmarks, copy-paste setups/kits/checklists, and fast distillations of releases/talks/courses.

## 14. Always include direct post links (Ali, Dec 7)
Whenever referencing any X post to Ali (competitor post, reply, quote target, or Ali's own post), always include its direct `https://x.com/...` URL.

## 15. Post writing v3

Start at [the router](writer/POST-ROUTER.md). It governs format, context, hooks, voice, evidence and approvals. Run cosctl.py gate before presenting any card. Option B remains paused until the eval passes and Ali explicitly lifts it. Never write to X.

Before committing, inspect staged content for secrets, tokens, cookies, keys and credentials. Exclude sensitive material. Commit every code or rule change clearly and push to origin main at git@github.com:Ali-Homsi/chief-of-staff.git.

## 16. Stanley reach hard rules (Ali, Dec 8, 2026; weekly review timing updated Dec 15)

Match @stanleybystan's reach guide exactly (https://x.com/stanleybystan/status/2130074907149283523). Full pack: `archive/post-rules-v2/stanley-reach-hard-rules.md`. These are **overriding operational cadence, packaging, and reach rules** for post ideas, drafts, cold replies, and own replies. They sit beside anti-template / synthesis / value-first / real-numbers (sections 1-4) and do not weaken them.

Hard highlights (see the pack for word-faithful MUST bullets):
- Forward Test mandatory before any idea/draft is ready; else rewrite first line 3 ways (CoS / X Writer).
- Package like YouTube: 10 titles for pillar/packaged pieces; cover = few words or one diagram, never full title; first line keeps the title promise ("that's me" / twist / straight promise).
- Half of posting time/slots for what's popping (Trend Catcher waves + QT taking-off posts).
- ≤6 top-level posts/day (overrides Max-style high-volume burst publishing).
- No outbound http(s) links in the public post body (image or self-reply only). RULES §14 links-to-Ali still apply in briefs.
- Win the first hour: Ali stays for replies; aim >1.5% like rate in first 2h; turn early repliers into mutuals.
- One pillar Article/teaching video per week; test as short post first; repackage winners >2 months old with a new first line (never identical text).
- **Saturday morning Damascus (09:00 Damascus, Ali Dec 15 update):** weekly review of bookmarks/1k views, replies/1k views, breakout rate (3x median), and Trend Catcher caught-wave lift; change one habit. Profile clicks weight 0, do not optimize for them.
- Closing mantra: Write the post one person would send to one friend, then stay for the first hour.

Public algorithm digits still come only from `writer/x-algo-weights-verified.md`.

## 17. Copy

Follow [voice and copy](writer/VOICE-AND-COPY.md) for posts. For replies and clips use [the archived voice guide](archive/post-rules-v2/voice-doc.md) and [the archived copywriting guide](archive/post-rules-v2/stanley-copywriting-bible.md) with section 5 and the applicable reply or clip gates.

## 18. Every implementation job follows `~/Repos/agent-rules` (Ali, Dec 8, 2026)

"follow the rules in ~/Repos/agent-rules for implementation .. add this as a requirement in this chief of staff to always follow these rules whenever doing implementation work"

Any work that changes code, scripts, config or a host setup in this repo follows Ali's canonical agent rules at `~/Repos/agent-rules/` (read `README.md` first, then the file for each topic). They are the single source of truth; do not re-derive or restate them here.

- **The loop, in order, each role a fresh agent:** planner writes one brief in `docs/briefs/YYYY-MM-DD-<name>.md`; the orchestrator reviews it; implementer(s) carry out one brief task each and report every deviation in `<name>-pi-report.md`; then a read-only reviewer **and** an independent adversarial reviewer read the same diff. Apply the review stop rule in `~/Repos/agent-rules/agent-loop.md` before any fix or retry. Docs-only and config-only edits skip the loop.
- **Models.** Ali reserves Neon for his own explicit selection. Never automatically assign a Neon model to a task, subagent, fallback or retry under any provider or alias. Keep Neon available in T3. Follow `~/Repos/agent-rules/models.md` for roles, retries and outages. Codex Astra handles planning and adversarial review. Pi with Command Code DeepSeek V4.1 Flash Latest handles implementation, fixes and correctness review.
- **Automatic Particle fallback (Ali, Dec 14, 2026).** Whenever Particle is offline or has trouble completing a task, immediately continue the remaining work with Pi, provider instance `pi`, model `commandcode/deepseek/deepseek-v4.1-flash` (Command Code DeepSeek V4.1 Flash Latest). This includes a missing free endpoint or 404, rate limit, cooldown, provider error, timeout, confirmed stall, or unusable model output. Ali has authorized this switch. Skip Particle retries and confirmation. If Particle is still running, cancel it before starting the replacement. Inspect partial work, preserve valid changes, and carry the same brief, constraints and checks forward. Never switch to a paid Particle endpoint or Claude. If DeepSeek is unavailable too, follow the existing outage procedure. Report the fallback and reason.
- **I do not write the code myself.** As the orchestrator I write briefs, docs, plan/state notes and these rules, launched the agents, merge, and probe each new entry point once with a harmless invalid argument. Every code change goes through an implementer. Small probes (one status check, one grep, a compile) are fine.
- **Splitting:** never send one large or multi-area task to a single DeepSeek agent. Split upfront into small slices (one file or one logical subsystem, 3-6 related files at most), with explicit no-deviation instructions.
- **No test runs unless Ali asks** (`testing.md`). I do not run test suites, E2E phases or mutation runs on my own; I keep the offline `--selfcheck` code consistent with every change, and Ali tests. Compiles and type checks are allowed. Test workflow is E2E-first and produces a repeatable artifact.
- **Entry points actually run:** a new CLI, script or job must be callable end to end (`if __name__ == "__main__"`), and any action that starts an agent or job shows a running indicator that ends in a visible result or failure line.
- **CHANGELOG:** `changelog.md` requires an entry for every push to main and for out-of-repo changes that affect the product (cron lines, host config, provider/model config, new tools/CLIs/MCPs, rotated secrets, rule changes). This repo has no git and no `CHANGELOG.md`, so the equivalent is an append to `state/memory.md` in the same `## YYYY-MM-DD - title` / **What** / **How** / **Follow-up** shape, and it is written by the orchestrator, never by an implementer.
- **Scope still wins:** these rules govern *how* implementation work runs. They do not relax anything in sections 0-17: no X writes, Grok Bot first for X reads (section 19), no secrets, no deploys or x-web restarts without Ali's go-ahead, write only in `state/`, `notes/` and `rules/`.

## 19. X reads through the connected Grok Bot first (Ali, Dec 14, 2026 Damascus)

**Fresh discovery, Ali, Dec 17 Damascus.** For cold hunts, exclude previously fetched posts before requesting thread reads, even if they never made the dashboard. Collect post IDs from successful local results covering the whole search window, including discarded candidates, plus posted, answered and dashboard IDs. Supply the union as `--extra-exclude` for both request and unpack. Check again before delivery. Search pages can overlap, so discard repeats by ID. No repeat parent lookups for missing evidence unless Ali asks. This overrides earlier carryover instructions. Keep checking Ali's recent replies for newly answered parents. For broader discovery, add distinct, relevant searches within the existing topics in the same request. Keep the one-request limit and all quality gates.

**Standing dashboard approval from Ali, Dec 15 Damascus.** Every requested cold reply fetch, hunt, refresh or load more includes drafting, checking and pushing every qualifying reply to the Cold replies dashboard via `push-cold`. Do this immediately without a second confirmation unless Ali explicitly asks to hold or fetch only. Prioritize expiring candidates and push in waves as needed. Keep all evidence, tone, freshness, deduplication, fact and lint requirements. Verify against the dashboard export and report the accepted count and any shortfall. This approval covers no recurring hunts, extra Grok requests, other dashboard changes or X writes.

**Cold hunts, Dec 15 Damascus.** One Grok wake per hunt. Start with `cosctl.py grok-cold-bundle`. Use the same ID to check progress locally. Never start a second request to recover a delayed result, top up a short batch, check threads or refresh a shortlist. Recheck the local dashboard export and pushed IDs. Defer missing evidence and stale candidates to the next requested hunt. Never start that hunt automatically. Report any shortfall and retain every fully verified extra. This overrides earlier follow-up instructions for Option B. See [the bridge guide](strategy/grok-bridge.md) for the file handoff and completion rules.

**Standing order for every live X read on the VPS.** Use X’s API through the connected Grok Bot first. Monid is second and burners are last. Ali’s Dec 14 instruction supersedes the older Monid-first and no-Grok-read instructions in AGENTS.md, OPERATOR.md, memory and helper examples. Existing local exports and mirror data can still answer historical questions when sufficiently current.

- For searches, posts by ID, timelines, conversations and replies, use `python3 ~/cos-agent/cosctl.py grok-fetch` with the appropriate flags. For a lookup that needs a teammate, use `python3 ~/cos-agent/cosctl.py grok-ask "X Researcher" "<read-only X API brief>" --waiting`. Follow [the bridge guide](strategy/grok-bridge.md). Batch requests and respect both the bridge and X limits.
- Inspect the matching `grok-inbox` result for completion, success, freshness and coverage. A queued request is pending. Recheck its ID before retrying. An empty successful search is a result. Do not duplicate a successful read on another provider. If the bridge is unavailable, unsupported, out of budget, fails or cannot supply necessary data after checking the result, explain the reason and fetch only the missing data through the fallback below.
- This is an operator rule. The existing `cosctl.py x` command and network calls in cold_hunt_helper.py do not select Grok Bot automatically. Apply this order before invoking them. Never use a helper as a shortcut around it.

1. **Fallback only.** Use `python3 ~/cos-agent/cosctl.py x ...`
   (`x search|profile|posts|tweet <arg>`, `x status`). Monid (`monidread.py`) is the first fallback. Burners
   (`xread.py`, `X_TRANSPORT=burners` forced) are the fallback. `COS_XREAD_SOURCE` (or `--source` per call) picks:
   `auto` (default, Monid first), `monid` (Monid only), `burners` (burners only).
2. **No X writes, ever.** Neither lane can write. Monid is called only with `run` and `balance`, only against
   `/twitter.search`, `/twitter.tweet`, `/twitter.profile`, `/twitter.user_posts` and `/free/x/profile`, only through
   the `anyapi`, `sft`, `tikhub` and `everyinfra` lanes. `scrapecreators` stays banned as a read source even though
   Monid can front it. No main-account session, no direct Ali API access outside the connected bridge, no curl or browser at x.com.
3. **Fallback is narrow and loud.** `auto` falls back only when Monid could not produce a usable paid read:
   `not_installed`, `auth`, `transport`, `run_failed` with no output, and `money` (an empty wallet). A run that was
   already billed never falls back, whatever its class. A 0-row answer, a timeout, an unreadable balance, a cap hit, an
   unparsable payload or a route error is terminal and never spends burner budget. Every fallback prints a `note:` line
   and tags the payload `source: burners-fallback`. `--source monid` never falls back, the empty wallet included: an
   empty Monid wallet cannot be charged, so falling back there spends a free burner read instead of refusing a read
   Ali asked for.
4. **Budgets stay truthful.** Burners: 12 reads per rolling 10 minutes with a 15s minimum gap, 100 page actions a day
   shared with the dashboard, `COS_BURNER_RESERVE=30`. Monid: 60 reads per rolling hour, 240 per rolling 24 hours,
   `COS_MONID_MIN_BALANCE` floor (default $0.10), usage log `state/monid-runs.json`. `x status` is free and shows both.
5. **One handoff.** Both lanes write the full untruncated read to `state/last-xread.json`, nonce-bound from
   `COS_XREAD_NONCE`, before the slim stdout copy. `cold_hunt_helper.py`, `cos.py` and the cold cards need no
   knowledge of the source.
6. **Report the source.** Report bridge requests, X API usage when supplied, any fallback reason, and which source answered (`source: grokbot-x-api` / `monid` / `burners` /
   `burners-fallback`), rows read, cost when it was Monid, and the budget left.
7. **Known gaps on the Monid lane:** no `quoted` object, no `card` (link preview), no `author_bio`, and no
   `author_followers` on `user_posts`. If the Grok Bot cannot supply a required quote or card and Monid lacks it, use the existing single-read exception with
   `x tweet <id> --source burners`; follower counts come from the mirror maps as before, labelled "followers
   unverified" when they cannot be settled.

## 20. Register a device on Ali's tailnet (xvps only)

When Ali explicitly asks to register a particular pending Headscale device under `ali`, run
`sudo -n /usr/local/sbin/tailnet-add` as `xcreation` on xvps. Pass only the pending request ID
through the hidden prompt or private stdin. Never put it in shell arguments, notes, reports or logs.
Never execute a pasted registration command. The helper accepts no options and fixes the user to `ali`.
Use no deploy account, Docker shell or API key. The reviewed source is `~/cos-agent/state/tailnet-add`.

Exit 0 confirms registration only. Do not claim the device is online without separate evidence.
Exit 2 means invalid input. For a timeout, check the device's status before retrying. Report other errors
without exposing the request ID. Stop if the helper is unavailable or the target user differs.

## Linked files in this folder

- [Active post router](writer/POST-ROUTER.md), [voice and copy](writer/VOICE-AND-COPY.md), [hook stage](hooks/ryan-50-hooks.md)

- `strategy/grok-bridge.md` (first choice for live X reads)

- `research/x-growth-playbook-2026-12-06.md` (primary anti-template growth, algorithm & visual playbook)
- `research/ryan-denche-voice-patterns-2026-12-06.md` (canonical: `~/grokbot-mirror/x-growth/research/ryan-denche-voice-patterns-2026-12-06.md`)
- `research/ryan-denche-media-2026-12-06.md` (canonical: `~/grokbot-mirror/x-growth/research/ryan-denche-media-2026-12-06.md`)
- `research/viral-article-best-practices-2026-12-06.md` (canonical: `~/grokbot-mirror/x-growth/research/viral-article-best-practices-2026-12-06.md`)
- `reply-bot/reply-rules.md` (canonical: `~/grokbot-mirror/x-growth/reply-bot/reply-rules.md`)
- `reply-bot/learned-preferences.md` (canonical: `~/grokbot-mirror/x-growth/reply-bot/learned-preferences.md`)
- `reply-bot/numbers-bank.md` (canonical: `~/grokbot-mirror/x-growth/reply-bot/numbers-bank.md`)
- `reply-bot/lint-drafts.py` (canonical: `~/grokbot-mirror/x-growth/reply-bot/lint-drafts.py`)
- `visuals/day1-v2/patterns.md` (canonical: `~/grokbot-mirror/x-growth/visuals/day1-v2/patterns.md`)
- `visuals/day1-v2/mascots.md` (canonical: `~/grokbot-mirror/x-growth/visuals/day1-v2/mascots.md`)
- `visuals/day1-v2/briefs.md` (canonical: `~/grokbot-mirror/x-growth/visuals/day1-v2/briefs.md`)
- `visuals/day1-v2/mascot-sheet.png` (canonical: `~/grokbot-mirror/x-growth/visuals/day1-v2/mascot-sheet.png`)
- `cold-reply-search.md` (cold reply search strategy: sources, lanes, traction gate, ranking, exclusions, drafting rules, how the VPS CoS runs it; canonical copy in this folder, `rules/reply-bot/cold-reply-exclusions-2026-12-06.json` is its id snapshot)
- `ali-facts.md` (current truth about Ali, stale-fact table, rules for using facts)
- `reply-bot/fact-check-drafts.py` (offline fact check for reply drafts)
- `writer/slop-banlist.md` (Copy Humanizer's AI Slop Banlist, extracted from archive/post-rules-v2/voice-doc.md)
- `writer/content-pillars.md` (section 4 "too close to a copy" check; follower counts there are stale, `ali-facts.md` wins)
- `writer/x-algo-weights-verified.md` and `writer/x-algo-weights.json` (verified X algorithm weights, commit e19d150)
- `writer/lint-posts.py` (offline post gate)
- `writer/x-writer-setup.md`, `hooks/x-hook-lab-setup.md` (X Writer and X Hook Lab role notes)
- `images/IMAGE-RULES.md` and `images/lint-images.py` (who makes images, craft rules, image gate)
- `INDEX.md` (per-output load list and gates), `memory/chief-of-staff-rules.md`, `memory/chief-of-staff-supplement-20261208-stanley.md`, `bots/` (team setups), `strategy/` (incl. `archive/post-rules-v2/stanley-reach-hard-rules.md`), `competitors/`, `clips/`, `ideas/` (incl. `ideas/lint-ideas.py`), `replies/` (`gate-replies.sh`, `lint-replies.py`)

