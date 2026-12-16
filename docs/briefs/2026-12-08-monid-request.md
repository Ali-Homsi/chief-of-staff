# Request to planner: Monid as the primary X read path

Date: 2026-12-08. Repo: `~/cos-agent` (not a git repo; plain files, no branches, no worktrees).

## Ali's decision (the request)

1. Monid (monid.ai CLI) becomes the **primary X read source** for this Chief of Staff.
2. The **burners stay as fallback** (`xread.py`, forced `X_TRANSPORT=burners`, unchanged).
3. Existing hard rules that must NOT be broken:
   - No X writes of any kind, ever. Reads only, public data only.
   - Never `post_main.py`, `ideas.py bookmarks`, `burner_browser.py import|reset`, never read
     `~/.config/x-creation` / `~/.local/share/x-creation` / `~/.pi/agent/models.json` / browser profiles.
   - Read-only on `~/grokbot-mirror` and `~/Repos/x-creation`.
   - Write only inside `~/cos-agent/state/`, `~/cos-agent/notes/`, `~/cos-agent/rules/` (and the code files here).
   - No deploys, no x-web restarts, no systemd/crontab changes.
   - The 100-a-day shared burner cap and `COS_BURNER_RESERVE=30` stay meaningful for the burner path.

## Installed state (verified this session, do not reinstall anything)

- `monid` CLI v0.2.0 installed globally on node 22.23.2, on PATH.
- API key already added to monid's own local credential store, label `cos-vps`, active.
  `monid whoami` -> workspace "Ali's Workspace" (`a.homsi95@gmail.com`). Balance was $1.00 at setup.
- Skill installed at `~/.pi/agent/skills/monid/SKILL.md` (631 lines, written by `monid skill get`).

## Verified endpoint behaviour (I ran these; treat as facts)

- `monid run -p anyapi -e /twitter.search -i '{"query":"...","route":"giraffe"}' -w 90 -j`
  returns a receipt JSON: `status: COMPLETED`, `cost.value`, `runId`, and `output.data.items[]`, each item with
  `id, url, text, authorId, authorName, authorUsername, authorImage, authorFollowers, authorVerified, createdUtc
  (unix seconds), conversationId, inReplyToId, isReply, lang, likeCount, retweetCount, replyCount, quoteCount,
  bookmarkCount, viewCount, media[{type,url,videoUrl,width,height}]`.
  - Advanced X search operators work on this route: `since_time:<unix>` honoured (0 rows older than the cutoff),
    `conversation_id:<id> filter:replies` honoured, and `(conversation_id:A OR conversation_id:B) filter:replies`
    honoured (that is exactly the query `state/cold_hunt_helper.py replies` builds).
  - 20 items per page, `output.data.nextCursor` for paging.
  - Routes and prices for `/twitter.search`: giraffe $0.00039 (98.6% uptime), bison $0.00046, axolotl $0.0007,
    badger $0.0021 (73.1% uptime, also known to return loose matches). Omit `route` and AnyAPI picks by uptime
    pricing up to `max_cost_usd`.
- `monid run -p anyapi -e /twitter.tweet -i '{"url":"https://x.com/<h>/status/<id>","route":"lynx"}' -w 90 -j`
  returns `output.data` with `id, url, text, authorHandle, authorId, authorName, authorImage, authorFollowers,
  authorVerified, createdUtc, conversationId, inReplyToId, likes, replies, retweets, quotes, bookmarks, views, lang,
  media[]`. Routes lynx/bison/tiger $0.00012, koala $0.00019, badger $0.00025.
- `monid run -p anyapi -e /twitter.profile -i '{"handle":"Ali_Homsi","route":"lynx"}'` -> `output.data` with
  `id, handle, displayName, bio, followers, following, tweets, verified, private, avatarUrl, coverUrl, location,
  website, createdUtc, mediaCount, pinnedPostIds`.
- `monid run -p anyapi -e /twitter.user_posts -i '{"handle":"<h>","route":"giraffe"}'` -> `output.data.tweets[]`
  with `id, url, text, authorHandle, authorId, authorName, authorImage, conversationId, createdUtc, isReply,
  isPinned, lang, likes, replies, retweets, quotes, bookmarks, views, media[]`, plus `nextCursor`.
  Note: no `authorFollowers` on this endpoint (take it from `/twitter.profile`).
- Free tier provider `sft`: `/free/x/search` (bare list body, 20 rows, same-ish fields),
  `/free/x/profile` (bare object), `/free/x/replies`, `/free/x/followers`, all `$0`.
  Shared limits per workspace: **50/hour and 200/day across the sft social tools (x/instagram/youtube/tiktok/reddit/
  linkedin), 300/day across every sft endpoint**. Caveat seen in testing: `/free/x/search` with `since_time:` returned
  `{"error": {"code": "not_found"}}`, i.e. the free tier does not reliably support X search operators, so it must not
  be the path for operator queries.
- `monid balance --json` works and is free. `monid runs get -r <runId> -j` retrieves a finished run.

## Existing code this has to fit into (read it, do not guess)

- `cosctl.py` (714 lines): `run_x(rest)` is the single X read entry point. It currently:
  1. dispatches `search|profile|posts|tweet|status`,
  2. `burner_precheck()` refuses a doomed read before a slot is spent (reserve, burner health),
  3. `acquire_xread_slot()` enforces 12 reads / rolling 10 min + 15s gap with a cross-process flock,
  4. runs `xread.py` in a subprocess and maps `{"error":...}` payloads / non-zero rc to `refused:`,
  5. `main()` exits 2 on `refused:` / `(no output)` / `usage:`.
  `--selfcheck` runs `selfcheck()` (offline, cases (a)..(m)) plus `parallel_selfcheck()`.
- `xread.py` (103 lines): writes the FULL untruncated read to `state/last-xread.json` atomically, `nonce`-bound via
  `COS_XREAD_NONCE`, then prints a 20-row/12k-char `slim()` copy. Callers prefer the full file.
- `state/cold_hunt_helper.py` (1944 lines): reads `state/last-xread.json` through `load_last_xread(nonce)`; builds
  `cmd = ["python3", COSCTL, "x", "search", effective_query]` in `run_search_and_filter` and again in
  `replies_check`; `group_reply_rows` expects `id|in_reply_to_tweet_id|conversation_id|author|text|likes|created_at`;
  `HELPER_READ_TIMEOUT_S = 600`; `read_error()` treats a `refused`-prefixed line as failure.
  It has its own `--selfcheck`-style checks.
- `cos.py` (old web-chat, idle): routes every X read through `cosctl.py x` already.
- `rules/cold-reply-search.md` sections 7, 11-14 document the burner budget and the read path.
- `AGENTS.md` "Hard rules" block (lines ~33-48) documents burners-only, no fallback, 12/10min, reserve 30.
- `OPERATOR.md` sections "X reads: burners only" and "When a burner fails" say there is no fallback.
- `rules/RULES.md` section 0 says every rule change is written into `~/cos-agent/rules/`.
- `rules/INDEX.md` section 0 lists always-load files; a rule change must be reflected there if it changes behaviour.

## Prototype that exists now (judge it, do not trust it)

`~/cos-agent/monidread.py` was written as a first pass by the previous agent. It aims for the same CLI contract as
`xread.py` (search/profile/posts/tweet/status) and the same row shape as `xclient.candidate_row`. It has NOT been
reviewed, its free-tier fallback logic is unproven, and its `posts` path resolves a profile first. Decide whether to
keep, rewrite or delete it; the brief must specify the final design in full either way, and must list what is wrong
with the prototype.

## What the brief must cover

1. **Routing model.** Default read path = Monid. Burners = fallback. Where the switch lives (env var like
   `COS_XREAD_SOURCE=monid|burners|auto`, default `monid`), what `auto` means, and how a caller or a human sees which
   source answered. Must be overridable per call and never ambiguous in the output.
2. **Mapping Monid rows onto the burner row contract** so `cold_hunt_helper.py`, `cos.py` and the cold cards need no
   knowledge of the source: field-by-field table, including `createdUtc`->`created_at` ISO Z, `authorUsername`->
   `author`, `viewCount`->`views`, `media[]`->`[{kind,src,poster}]`, `_normal.`->`_bigger.` avatars, and which fields
   are simply absent (bio, quoted, card) and how downstream code must treat that.
3. **Fallback semantics.** Exact trigger list for falling back to burners (monid not installed, not authenticated,
   balance under floor, non-zero rc, error payload, timeout, 0 rows vs. a real failure, empty page). "0 rows" must
   never silently become a fallback that burns the 100/day cap without being visible. Say which failures are terminal.
4. **Budget.** The burner slot limiter (`acquire_xread_slot`, 12/10min) applies only to burner reads; Monid reads
   are limited by (a) the spend floor and (b) the free-tier 50/hour + 200/day shared caps. Specify a Monid-side
   limiter (suggest: reads/hour and reads/day recorded in `state/`, plus a hard `COS_MONID_MIN_BALANCE` floor), the
   exact refusal messages, and how `x status` reports both budgets.
5. **Full-result handoff.** `state/last-monidread.json` (or reuse a single shared path) must be nonce-bound and
   written before the slim stdout copy, so `cold_hunt_helper.load_last_xread` works unchanged. Decide: one shared
   file for both sources, or a source-tagged file, and update the helper accordingly. Nothing may truncate rows.
6. **Retention/auditability.** A per-read usage log (timestamp, kind, arg, source, rows, cost_usd, run_id) so Ali can
   see what was spent; where it lives and its cap. `x status` must show balance, today's spend, today's reads.
7. **Docs and rules to update** (rule changes belong in `~/cos-agent/rules/`, never only in chat):
   `AGENTS.md` hard rules, `OPERATOR.md`, `rules/RULES.md` (a new numbered section), `rules/INDEX.md` if needed,
   `rules/cold-reply-search.md` sections 7 and 14, and a note that ScrapeCreators-the-provider is still banned as a
   read source even though Monid can front it (Monid's `anyapi`/`sft`/`tikhub`/`everyinfra` lanes are the allowed
   ones; `scrapecreators` endpoints are not).
8. **The new standing implementation requirement** (Ali, today): this Chief of Staff must always follow
   `~/Repos/agent-rules/` for implementation work. Specify where that goes (`AGENTS.md` plus `rules/RULES.md`) and
   the exact wording, and note that those rules require planner -> brief -> implementer -> reviewer + adversarial
   reviewer, and that the "no test runs unless Ali asks" and the CHANGELOG rules apply (this repo has no git and no
   CHANGELOG.md, so say how to satisfy that honestly).

## Constraints on the brief itself

- One brief file: `docs/briefs/2026-12-08-monid-primary-x-read.md`.
- Split into one-file tasks with dependency waves, exact signatures, exact refusal strings, and the selfcheck cases
  each task must keep consistent with the existing `--selfcheck` runners (cosctl's cases (a)-(m) must still pass;
  new cases get new letters).
- List risks, and every decision that is Ali's to make with a recommended default.
- No code in the brief beyond signatures and the smallest necessary fragments.
- Do not run the monid CLI, do not spend balance, do not edit any file except the brief.
