# Daily reply analytics from the existing content capture

Target the x-creation repository at `/home/xcreation/Repos/x-creation` in a separate implementation worktree. This is a plan only.

| Plan row | State | Acceptance |
|---|---|---|
| 2026-12-22 · Daily reply analytics | Proposed | A single existing scan yields unchanged original snapshots and independent daily snapshots for confirmed replies. Local export includes the latter by day. Added navigations, clicks, X reads and jobs all equal zero. |

Use the totals X supplies at capture time. A later day gives a later observation. No fixed settlement age, guarantee of complete 90-day coverage, backfill, attribution inference, or extra collection. Consumers can choose a mature snapshot using publication time and `taken_at`. Never sum daily totals for a reply.

## Assignment and limits

Read the target `AGENTS.md`, `~/Repos/agent-rules/README.md`, its agent-loop, models, pi, worktrees, skills, testing and changelog guidance, this brief and the assigned source section first. Use the project's Ponytail, Caveman, planning, API, migration, incremental and security guidance. The available skill copies are in `~/Repos/x-creation-publerfix/.claude/skills` and `.commandcode/skills`, read-only.

Chief of Staff context for each helper, relative to `~/cos-agent/` and mandatory before work: `rules/INDEX.md`, `rules/RULES.md` including §§18–19, `rules/strategy/grok-bridge.md`, `rules/memory/chief-of-staff-rules.md`, `rules/ali-facts.md`, `rules/writer/slop-banlist.md`, `rules/reply-bot/learned-preferences.md`, `rules/reply-bot/numbers-bank.md`, `rules/memory/chief-of-staff-supplement-20261207.md`, `rules/memory/chief-of-staff-supplement-20261208-stanley.md`, `rules/archive/post-rules-v2/stanley-copywriting-bible.md`, `rules/writer/story-bible.md`, `rules/memory/chief-of-staff-supplement-20261208-copybible.md`, `rules/archive/post-rules-v2/stanley-reach-hard-rules.md`. This is infrastructure only. No draft or publishing gate applies.

The orchestrator reviews the plan before assigning work. Each task below gets a fresh Pi `commandcode/deepseek/deepseek-v4.1-flash` agent, including fixes. One file, one task, one progress checkbox and a concise deviation report per agent. Work only in the assigned worktree and scope. No shell writes, commits, pushes, CHANGELOG edits or unrelated exploration by implementers. Track every delegate at 15 minutes. Stop and split any DeepSeek task still running then. Never substitute Neon or change provider settings.

Write the offline failure cases first. **Run no tests, selfchecks, browser or live commands.** No live DB, credentials, profiles, proxy configuration, network, account actions, mail, spend, service changes, deploys or restarts. Never invoke `post_main.py` or `ideas.py bookmarks` for this work. Fixtures use scratch HOME, X_DB, injected fakes and disposable SQLite only. The orchestrator owns compilation and commits in the feature worktree.

## Dependency waves

Tasks in the same wave may proceed independently. Never overlap edits to a file. Each task includes only its named portion and the corresponding offline cases below. Use the named functions as anchors if line numbers shift.

| Wave | Task | Sole file | Scope and dependencies |
|---|---|---|---|
| 1 | D1 | `scripts/db.py` | Add the schema, version step and fresh/upgrade migration cases. |
| 1 | P1 | `scripts/post_main.py` | Extend mapping and parser, adjust S24. Depends only on the existing seven fields. |
| 2 | D1b | `scripts/db.py` | After D1, mechanically update only the current-version assertions and future-version fixture. |
| 2 | P2 | `scripts/post_main.py` | After P1, preserve first eligible original and retry behavior across answers, add pure merge cases. |
| 2 | E1 | `scripts/grok_export.py` | After D1, add local query, old-DB fallback, forced-channel boundary and minimal populated fixture. |
| 2 | V1 | `web/e2e/post_revisions.py` | After D1, change only the scratch schema expectation on line 84 from 57 to 58. |
| 3 | D2 | `scripts/db.py` | After D1b, add the field tuple, atomic saver and validation cases. |
| 3 | E2 | `scripts/grok_export.py` | After E1, complete boundary, cap, failure and restricted-section fixtures. |
| 4 | D3 | `scripts/db.py` | After D2, add isolated identity, overwrite, commit and rollback cases. |
| 4 | J1 | `scripts/ideas.py` | After D2 and P2, wire independent writes and add the mixed-success case. |
| 5 | J2 | `scripts/ideas.py` | After J1, add the failure-isolation cases following the existing assertions. |

Review the integrated diff by reading it. Give fresh Pi correctness and Codex `gpt-6.3-astra` adversarial reviewers the same scoped diff and instructions independently. Split by capture, persistence and export. Include the handoff contracts in each review. Require PASS or numbered findings with file, line, severity, failing input and fix. Consolidate findings, assign focused fixes and repeat to PASS under the canonical outage rules. Report checks left unrun.

## P1 and P2. Preserve the existing capture

The actual entry points are `parse_content_metrics(body, op) -> tuple[list[dict], list[str]] | None` at line 783 and `analytics_phase(page, rng: random.Random, t0: float, guard) -> dict` at 2680. There is no `parse_content_analytics`. Keep both signatures, `CONTENT_OP = "contentPageQuery"`, the nested `data.viewer_v2.user_results.result.tweets_results[]` shape, ID fallback order and `result.organic_metrics_total[]`. The current limits of 5,000 items per answer and 50 distinct names are independent of the number of mapped fields. Leave them alone.

Keep all seven existing mappings verbatim. Append these tuples to `ANALYTIC_KEYS`. Existing `_metric_column(metric_type: str) -> str | None` strips whitespace and lowercases. Update comments that currently describe only post columns.

| Output | Observed spelling | Tuple entries in order |
|---|---|---|
| `likes` | `Likes` | `likes`, `like_count` |
| `bookmarks` | `Bookmark` | `bookmark`, `bookmarks`, `bookmark_count` |
| `reposts` | `Retweets` | `retweets`, `reposts`, `repost_count`, `retweet_count` |
| `replies` | `Replies` | `replies`, `reply_count` |

Keep reposts distinct from shares. Keep the first valid integer per column, including zero. Ignore strings, floats, booleans and negatives. Valid integers beat nulls. Missing fields stay absent. An entirely null or invalid item produces no row. A null mapped field becomes zero when a real integer exists, with one compatibility guard. Before filling zeros, check for a real integer in `db.ANALYTICS_FIELDS`. If none exists, omit all seven legacy keys, including nulls. Still emit real new counters and zero-fill explicit nulls among those four. Otherwise `Likes=2, Impressions=null` would create a new zero-impression original that previously never existed. For that sparse case the old field remains unknown in reply storage.

The parser returns items in order. Deduplication happens in `analytics_phase._take` across all answers. A new-only row must neither claim a legacy ID nor suppress an existing retry. Use a small pure helper `_collect_content_rows(crows: list[dict], rows: list[dict], seen_ids: set[str], pending: dict[str, dict]) -> None` with phase-local `pending` shared across calls. Keep the existing first-wins rule for rows with any legacy key. For an unseen ID with only new keys, retain the first such row in pending without touching `rows` or `seen_ids`. On the first legacy row, remove that pending entry and use the legacy row as received, including its own new counters. Do not mix values from different observations. Ignore later duplicates. Append remaining pending values once after the final answer processing and retry decisions, before computing the final rows note. No new output key. This preserves the previous sequence of legacy IDs at every retry decision.

Keep the exact content URL `https://x.com/i/account_analytics/content?type=all&sort=date&dir=desc&days=90`, GET guard, overview and audience handling, scrolls, idle detection, 110/140-second budgets, reserves, waits, retry count and conditions. No CSV, extra requests, navigation, clicks, listener or new op. Preserve early returns and non-fatal misses. Denied operations still bypass body parsing. Discovery keeps its existing bounded metadata, never row values, IDs, text or raw payloads.

**Offline cases to write**

- S24 currently treats `bookmarks` as unknown twice. For ID ending 21 expect impressions 100 and bookmarks 5, with both names. For the invalid values case ending 24 substitute `HashtagClicks` for `bookmarks` in input and names, retain empty rows. Also include an unknown alongside a valid metric and prove it appears only in names.
- Exercise all eleven observed spellings together with distinct values. Assert exact keys and ordered names. Check every alias, padded uppercase, repeated aliases, null before and after a valid value, explicit zero, all-null, invalid-only, missing, and `Likes=2, Impressions=null, Bookmark=null` yielding only ID, likes 2 and bookmarks 0. Preserve wrong op, malformed, ID, overflow, names cap, S25 and S26 checks.
- Feed successive batches into the helper. A likes-only ID leaves the retry count input unchanged, then impressions 12 for that ID wins over later impressions 99. A second new-only ID emits once after finalization. A legacy-first ID survives a new-only duplicate. Verify the projection onto the seven keys equals the old rows in order. Use synthetic dictionaries only.

## D1, D1b and V1. Schema 58

`db.py` currently has a literal `PRAGMA user_version` ladder through 57 and no Python `SCHEMA_VERSION`. Introduce `SCHEMA_VERSION = 58` alongside the schema constants. Keep historical steps pinned to literal versions. Add the following SQL to `SCHEMA` near `post_analytics`. The partial index avoids scanning posted candidates for every content item. The day index supports the bounded export. No foreign key to a row that may arrive later.

```sql
CREATE TABLE IF NOT EXISTS reply_analytics (
  tweet_id TEXT NOT NULL,
  day TEXT NOT NULL,
  taken_at TEXT NOT NULL,
  impressions INTEGER CHECK (impressions IS NULL OR impressions >= 0),
  likes INTEGER CHECK (likes IS NULL OR likes >= 0),
  bookmarks INTEGER CHECK (bookmarks IS NULL OR bookmarks >= 0),
  reposts INTEGER CHECK (reposts IS NULL OR reposts >= 0),
  replies INTEGER CHECK (replies IS NULL OR replies >= 0),
  profile_visits INTEGER CHECK (profile_visits IS NULL OR profile_visits >= 0),
  follows INTEGER CHECK (follows IS NULL OR follows >= 0),
  detail_expands INTEGER CHECK (detail_expands IS NULL OR detail_expands >= 0),
  link_clicks INTEGER CHECK (link_clicks IS NULL OR link_clicks >= 0),
  engagements INTEGER CHECK (engagements IS NULL OR engagements >= 0),
  shares INTEGER CHECK (shares IS NULL OR shares >= 0),
  PRIMARY KEY (tweet_id, day)
);
CREATE INDEX IF NOT EXISTS idx_reply_analytics_day
  ON reply_analytics(day DESC, taken_at DESC, tweet_id DESC);
CREATE INDEX IF NOT EXISTS idx_cand_posted_tweet
  ON candidates(posted_tweet_id) WHERE status = 'posted';
```

`init(conn) -> None` already executes `SCHEMA` before reading the version. After the v57 block add a guarded v58 stamp only. For initial `v < 58`, use `BEGIN IMMEDIATE`, re-read `PRAGMA user_version` inside the lock, execute `PRAGMA user_version = 58` only if still below 58, then commit. Roll back and re-raise on failure as v57 does. Never lower a newer version or repeat DDL inside the ladder. A crash before stamping is recoverable on re-init. Keep `web/lib/db.ts` at minimum 57 since the web never reads this table and accepts newer versions. The separate E2E seed asserts exact equality after fresh initialization, hence V1.

**Offline cases to write** Replace all 88 current-version `== 57` expectations in Python migration/selfcheck paths with `== SCHEMA_VERSION`. Preserve historical setup numbers. Move the explicit future-version fixture at lines 3165–67 from 58 to 59 for both seed and assertion. Keep the concurrent v56 queue test. Assert a fresh DB has version 58, ordered columns, two-column PK and both indexes. Simulate v57 in scratch by removing the new objects and stamping 57 with populated legacy tables. Reopen, initialize twice and verify legacy rows/settings, version and index presence. Repeat with objects present and stamp 57. Negative values fail each metric CHECK individually, NULL and zero succeed. V1 retains the strict equality check and every other assertion.

## D2 and D3. Confirm identity at write time

Add `REPLY_ANALYTICS_FIELDS = ("impressions", "likes", "bookmarks", "reposts", "replies", "profile_visits", "follows", "detail_expands", "link_clicks", "engagements", "shares")` and `save_reply_analytics(conn, rows, now: datetime | None = None) -> int`.

Use the same clock once per batch as `save_post_analytics`. Default to aware UTC now, derive `day = local_day(now)` in the machine zone and `taken_at = utc_iso(now)` in UTC seconds with Z. Skip non-dicts. Normalize the ID as in the original saver with `str(row.get("tweet_id") or "")`, then require `isdigit()` and length 5 through 25 inclusive. For each allowlisted field accept only a nonnegative integer excluding bool, clamp to `10**12` before binding, and ignore everything else. Require at least one valid field. Bind missing or invalid values as SQL NULL. Never infer counters from other columns.

`replies` is an export section. In SQLite the reply card lives in `candidates`. Its `tweet_id` is the parent. `post_main.mark_posted` at 1846 records the published ID in `posted_tweet_id` with `status='posted'`. Both cold and own-reply cards qualify. Use a single conditional statement per valid input for atomic classification, including the original veto. Bind all named parameters.

```sql
INSERT OR REPLACE INTO reply_analytics
  (tweet_id, day, taken_at, impressions, likes, bookmarks, reposts, replies,
   profile_visits, follows, detail_expands, link_clicks, engagements, shares)
SELECT :tweet_id, :day, :taken_at, :impressions, :likes, :bookmarks, :reposts, :replies,
       :profile_visits, :follows, :detail_expands, :link_clicks, :engagements, :shares
WHERE NOT EXISTS (
  SELECT 1 FROM own_tweets WHERE tweet_id = :tweet_id AND is_reply = 0
)
AND (
  EXISTS (SELECT 1 FROM own_tweets WHERE tweet_id = :tweet_id AND is_reply = 1)
  OR EXISTS (
    SELECT 1 FROM candidates WHERE posted_tweet_id = :tweet_id AND status = 'posted'
  )
);
```

Accumulate the DML cursor's `rowcount` for actual writes. Two matching sources or multiple candidate rows still produce one write per input. Same-day replacement clears omitted columns. A repeated valid input counts again, as in the existing saver. Use one transaction for this batch on the clean job connection. Commit on success and roll back on exception, including commit failure, then propagate to the job's non-fatal handler. The connection context manager fits existing SQLite defaults. Never leave a partial batch for the next helper to commit.

**Decision on originals** Leave `post_analytics`, `ANALYTICS_FIELDS`, `save_post_analytics`, its callers' input and all original queries intact. It intentionally retains unknown IDs and skips known `own_tweets.is_reply=1`. A dashboard-only reply with legacy metrics can already be written there before sync. The new saver also captures it. No deletion, reclassification or historic cleanup. This preserves current counts and `postmetrics.weekly_ids`, which includes unknown post IDs and could otherwise change the weekly read set. `learnboard` explicitly joins originals. After sync the old saver skips subsequent known replies. Cross-table exclusivity before sync requires a separate policy change. No edits to postmetrics, postlab, learnboard or benchmark.

**Offline cases to write** Use disposable fixtures separate from the existing original and account counts.

- D2 checks all eleven distinct values, integer and string IDs, lengths 5 and 25, zero-only input, huge int clamping, partially invalid fields becoming NULL, a new-only field qualifying, unknown keys, non-dicts, absent ID, lengths 4 and 26, non-digits, empty metrics, bool, string, float, null and negative-only rows. Seed eligible IDs so invalid metrics are genuinely exercised.
- D3 checks an own reply, posted card before sync, posted card plus known original, known original alone, unknown ID, parent ID, new/dismissed card, null posted ID, two matching cards and both sources together. Use valid required candidate columns and distinct parent IDs. Assert exact saved IDs and count. Verify the original saver still accepts an unknown ID with legacy metrics, rejects known replies and ignores new-only metrics.
- Use a fixed UTC instant around local midnight. Assert day and stamp, replacement that clears missing counters, a second day retained, and visibility after reopening. Force the second write to abort with a scratch-only SQLite trigger, catch the error outside the helper, then commit an unrelated fixture write and verify no partial reply batch survived. Preserve previously committed originals.

## J1 and J2. Isolate the job writes

Keep `bookmarks_job(conn, now, if_due=False, scan=None, client=None, sleep=time.sleep, say=print, agent=None, lock_path=None) -> dict`. At lines 1332–43 initialize reply count to zero and reply error to None. Under the existing list guard, immediately after the complete original try/except, call `db.save_reply_analytics(conn, ana_rows, now)` in a sibling try/except. Use the same list and instant even when the post saver raised. If a failed original write left an open transaction, roll back that uncommitted transaction before starting the reply batch, inside the protected recovery path. Bookmarks have already committed. Keep reply rollback owned by the new saver. Catch `Exception`, record only `type(exc).__name__`, and continue.

Build the current analytics dictionary exactly as before. Add `reply_saved` only for a positive return. Add only `reply_note` on a reply exception. Omit both on zero, missing, malformed or empty input with no error. Preserve original `answers`, `saved`, optional `note`, account and audience fields, content carry, marks, status, requests and finish_run behavior. No logging of raw payloads or exception text.

**Offline cases to write** Leave all existing exact dictionaries and totals at 6316–6414 unchanged. Append fixtures in `_bookmarks_selfcheck(td: Path)` after the last account count and before the B16 import guards. Use fresh dates, fake_scan, FakeX, noop sleep and the existing fake agent. Restore patched helpers in finally.

- J1 supplies one original and one synced reply with new and legacy fields. Assert `saved=1`, `reply_saved=1`, no error fields, correct individual tables, unchanged account/audience/content values and matching persisted run detail. A posted-before-sync reply carrying only likes must return `saved=0`, `reply_saved=1`. Successful zero replies keep the old exact shape.
- J2 forces a reply exception after a successful original. Assert only `reply_note="RuntimeError"` is added, no reply count, no exception message, and intact bookmarks, post, account, audience, content and status. Force a post exception after an uncommitted write with an eligible reply. Assert `saved=0`, `note="RuntimeError"`, `reply_saved=1`, no leaked partial post. Keep the existing post-error fixture with an ID-only input unchanged. Preserve both module separation assertions.

## E1 and E2. Local read-only export

There is **no account analytics query** in this exporter. `account_analytics` and `sqlite_master` are explicitly forbidden. Keep `FORBIDDEN_SQL`, all prior queries, `PURA_SECTIONS`, `PURA_QUERIES`, `export_pura`, `VERSION=1`, forced command allowlist and read-only protections intact. Document the narrow local exception to the module's blanket analytics exclusion. Insert `reply_analytics` immediately after `replies` in both `QUERIES` and `SECTIONS` so their ordering still matches.

```sql
SELECT tweet_id, day, taken_at, impressions, likes, bookmarks, reposts, replies,
       profile_visits, follows, detail_expands, link_clicks, engagements, shares
FROM reply_analytics
WHERE day >= substr(:since, 1, 10)
ORDER BY day DESC, taken_at DESC, tweet_id DESC
LIMIT :cap
```

The existing `resolve_since` normalizes DATE or ISO to UTC ISO, defaults to 30 days and floors at 365 days. Take its date prefix inclusively for this local-day series. A full timestamp includes its entire labeled day. Comparing the date directly with a timestamp would drop the boundary day. Keep the existing binds and `_field_value` path. Normal X export sets `truncated[name] = True` at **len >= ROW_CAP**, including exactly 1,000. Pura's extra-row convention does not apply. Export snapshots individually without joining through potentially missing own tweets or duplicating candidate matches.

Keep `mode=ro`, `query_only`, injected opener and finally-close. Around the individual execute only, catch `sqlite3.OperationalError` solely for section `reply_analytics` and exact message `no such table: reply_analytics`. Supply an empty list and continue without truncation. Re-raise all other failures including missing columns, other missing tables, locks and I/O errors. Never import db.py, migrate, probe metadata or write through the exporter.

**Exposure decision** The requested consumer runs the ordinary local CLI. The same `_run` also serves forced SSH, whose historical contract excludes private analytics. Recommended default is local inclusion and unchanged forced output. Use `export(path, since_iso, opener=None, *, include_reply_analytics=True) -> dict` and `_run(path, since_iso, pura=False, formats_dir=None, *, include_reply_analytics=True) -> int`. Pass False from the accepted forced branch, forward only on the ordinary X path and skip that section before SQL when disabled. No CLI switch, no post-serialization filtering, no global mutation. Local users of the standard export receive this section too. Extending access to remote callers would need Ali's explicit decision.

`~/cos-agent/state/reply_learn.py:12–24` initially calls the local CLI. It reads `own_posts` and `replies`, and only their truncation triggers a retry that narrows `api.SECTIONS` to those two names and doubles `ROW_CAP`. Iterate the active sections exactly. A retry can omit analytics by design. No learner edit or new learning behavior. Any future analytics consumer must handle its own truncation and join by published ID.

**Offline cases to write**

- E1 adds the fourteen columns and composite key to `_SELFCHECK_DDL`. In `_seed`, add one recent snapshot with a long text ID, distinguishable metric values, zero and NULL. Keep every section populated and the existing cap-three assertion exactly `{"ideas": True}`. Assert the precise exported fields, types and values. Keep all SQL, privacy, opener and Pura assertions.
- E2 uses an isolated fixture for more rows. Show that the previous day is absent, the requested day survives both date and midday ISO input, a wider window returns prior snapshots and tied timestamps have deterministic ID order. Patch cap to three and exercise two, three and four eligible snapshots. Check the reply flag is absent below cap and true at and above cap. Restore patched globals in finally.
- Simulate an older scratch DB missing only this table and verify an empty section, intact old sections and no migration. A missing column or missing mandatory table still fails. Verify forced export never queries or emits reply analytics, local mode includes it, Pura remains unchanged, and an active two-section tuple yields only those sections plus normal metadata with no reply analytics truncation flag.

## Risks and handoff

No live coverage claim is possible from source inspection. The page can omit replies or metrics. Unknown replies are skipped until evidence exists in a later capture. A conflicting original veto applies at write time. Replacing a sparse snapshot on the same day can clear earlier fields. A capped export may need a narrower window. The proposed defaults preserve the original pipeline and remote privacy boundary. Recheck that version 58 is still free in the implementation worktree before editing. If another migration claimed it, coordinate the next free version and both fixture updates.

## CHANGELOG draft for the x-creation orchestrator

Place at the top of `/home/xcreation/Repos/x-creation/CHANGELOG.md` on merge, using the actual merge date.

## 2026-12-22 | Capture daily reply analytics from the existing bookmarks scan

**What** Local exports now include daily totals for confirmed replies, including dashboard replies awaiting timeline sync. The scan uses the same browser visits and X requests. Original-post analytics retain their existing fields and eligibility rules.

**How** `scripts/post_main.py` maps four more content counters. `scripts/db.py` installs schema 58 and stores one `reply_analytics` row per reply and local day. `scripts/ideas.py` saves replies independently. `scripts/grok_export.py export --since YYYY-MM-DD` includes the new section locally with the existing row cap. Forced SSH and Pura exports stay unchanged. `web/e2e/post_revisions.py` expects schema 58. Revert the feature changes to stop capture and export. Leave the additive table, indexes and version in place.
