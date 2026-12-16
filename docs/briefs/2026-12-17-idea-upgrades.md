# Dec 17 Damascus | Post ideation upgrades

Plan row: one wake for wider discovery, repeat questions from local threads, measured winners and publish times. Keep all existing engines, budgets and gates. Stay on main. Read AGENTS.md, rules/INDEX.md, rules/RULES.md sections 5, 18 and 19, ~/Repos/agent-rules/README.md and agent-loop.md first. Implement only your one task below with its offline selfcheck cases. No scope deviations, bash writes, test runs, commits, pushes, external reads, dashboard or X actions, secrets, database access, host changes, em or en dashes. No SQL or settings changes. Preserve unrelated edits. Report deviations and completion in docs/briefs/2026-12-17-idea-upgrades-<A,B,C>-pi-report.md.

## Wave 1 | Independent tasks, agreed interfaces

### A | grok_bridge.py

Keep build_idea_bundle signature. In the existing x_fetch fetch.fetches array include exactly one idea_list_01 with list_id COLD_BREAKOUT_LIST_ID (2126784361575899343), max_results, no query. Add exactly one idea_visual_01 query combining builder, Grok Bot, AI agent and X growth topics with has:images and COLD_SUFFIX, format_since and max_results. Keep search length <=512, valid v2 operators, original searches and single send. Preserve missing-key and partial response reporting. Update _idea_bundle_selfcheck including existing all-query/order assumptions, list shape, single call, unique keys, horizons, no min_faves: or min_replies:.

### B | state/idea_hunt_helper.py

Keep read_bundles, score_candidates, score_pool, mine signatures. Carry both keys through ingestion, coverage and provenance, marking list rows as Breakout. Skip list specs in search fallback, preserve cap, visual horizon like format. Retain actual media evidence from raw attachments and matching includes.media or verified visual search, never guess type from link text. Use latest reconciled metrics, keep nulls unknown. Respect duplicate, exclusion, niche and age checks. Return these additional top-level arrays from score_pool and mine even if empty:

1. visual_winners: scored niche media originals within 7 days ranked using bookmarks and views divided by positive followers, deterministic ties. Include as lane in merged candidates too. Keep this explicit array even if another lane owns a duplicate. active_conversations: eligible originals with >=50 replies aged <=48h including first 24h, OR >=500 likes or >=200 bookmarks aged <=168h. Include reason, source ID, canonical URL, author, visual type and exact counters in slices. Do not truncate viral window to default hours.
2. question_clusters: extend Engine 1 with existing normalized local threads only. Keep the thread root even when a nested reply has another immediate parent. Select at least the top 20 by engagement among niche parents with replies when available. Skip own, outgoing, duplicate, promo, rhetorical and empty questions. Normalize handles, links, spelling, product synonyms and intent. Keep unrelated topics apart. Group real questions with distinct author IDs (handle fallback), root counts, representative text and source reply URLs. Sort by distinct users then distinct threads then stable key. Surface recurring needs to pain scoring without losing existing singles. No extra reads or question-bank file.
3. Use C's update_swipe from state.idea_learn_helper with ROOT, "niche" and a dict mapping tweet ID strings to single Markdown bullet lines. After successful production mine output only, record top verified viral and visual winners, skipping incomplete metrics or missing URLs. Include handle, exact followers, views, likes, replies, bookmarks, actual visual type or explicit unknown and canonical URL. Avoid writes in score_pool, mine fixtures, explicit fixture inputs and selfchecks outside temp roots. Protect swipe file and lock from output aliases.
4. Selfcheck new spec coverage and fallback, media, slice boundaries, repeated users and equivalent questions across roots, spam, distinct intents, nested replies, empty pool and persisted pool fields. Exercise niche recording against temp root only.

### C | state/idea_learn_helper.py

Expose update_swipe(root: Path, section: str, entries: dict[str, str]) -> int. Section "own" or "niche" maps to the exact headings below. Under independent file_lock(root / "state" / "idea-swipe.lock") reread root / "rules" / "ideas" / "swipe-file.md", initialize if absent, preserve both sections and existing content, insert new single-line bullet values under matching heading once per valid tweet ID via stable marker, return added count. Use existing atomic_write, no symlinks, alias guards, no nested acquisition of idea-learn.lock. Reject malformed files without overwriting. Sanitize untrusted text, markup and dashes. Prevent collisions with cursor, export or weekly out.

Use shared deduped latest non-reply own_posts logic from _build_metrics, excluding future/invalid records. Use a documented trailing 30 day median for views and bookmarks/1k separately, only valid positive baselines, positive views for rates, no missing-as-zero. Append >=2x in either on sync --apply and weekly --apply, including tweet ID, URL, exact raw metrics, winning basis, format or media_type, Damascus date/hour and opening line as quoted data, never voice training. Preserve preview semantics.

In weekly metrics JSON and readable weekly block include Asia/Damascus publish hour by created_at, sample counts, median views and bookmark rates and best supported hours. Separate actual ~2h snapshots if available (taken_at relative to creation), otherwise label lifetime proxy and insufficient data explicitly. Add Saturday pinned-post reminder with monthly due guidance (first Saturday) to check introduction and strongest proof/playbook. Selfcheck temp-root both writers, idempotence, previews, absent/zero metrics, 2x boundaries, UTC rollover, no fake early lift, pin timing and unsafe aliases.

## Wave 2 | Orchestrator

Seed rules/ideas/swipe-file.md with exactly these headings:

    ## Ali's Winning Posts (2x+ Rolling Median)
    ## Niche Breakout & Visual Winners

Document all new fields and Phase A consultation, Saturday pin audit, sample-aware window suggestions including 15:30 to 19:30 and 20:00 to 22:30 Damascus, and mandatory direct QT URLs in rules/writer/ideation-playbook.md and rules/ideas/learned-ideas.md. Stage only task hunks, excluding preexisting edits. Two independent read-only reviews of same scoped diff, fix and recheck. Run requested offline --selfcheck on cosctl.py, both helpers and grok_bridge.py, check full edited files for forbidden dashes and staged whitespace. Commit locally only.

Changelog draft: 2026-12-17 | Post discovery and performance. What: Visual and list discovery, recurring questions, swipe history and timing evidence. How: one batch, cached replies and existing export. Follow-up: verify both returned keys during next normal run, check Saturday timing evidence and monthly pin.
