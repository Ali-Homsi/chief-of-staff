# Blank cold redrafts, quoted evidence and line boundaries

Read the [approved brief](2026-12-22-cold-blank-redraft.md) and [second corrections](2026-12-22-cold-blank-redraft-fix2.md) with the mandatory context. Compare only the assigned part of the frozen blank-complete-production2.py. The added coverage belongs in the existing offline selfcheck.

### Mandatory implementation context

Read the paths below first, relative to `~/cos-agent/`. This is implementation planning. No live drafts or model evaluation.

`rules/INDEX.md`, `rules/memory/chief-of-staff-rules.md`, `rules/ali-facts.md`, `rules/writer/slop-banlist.md`, `rules/reply-bot/learned-preferences.md`, `rules/reply-bot/numbers-bank.md`, `rules/memory/chief-of-staff-supplement-20261207.md`, `rules/memory/chief-of-staff-supplement-20261208-stanley.md`, `rules/archive/post-rules-v2/stanley-copywriting-bible.md`, `rules/writer/story-bible.md`, `rules/memory/chief-of-staff-supplement-20261208-copybible.md`, `rules/archive/post-rules-v2/stanley-reach-hard-rules.md`, `rules/reply-bot/reply-rules.md`, `rules/archive/post-rules-v2/voice-doc.md`, `rules/bots/copy-humanizer/profile.md`, `rules/replies/REPLY-RULES.md`, `rules/replies/REPLY-ROUTER.md`, `rules/replies/REPLY-VOICE.md`, `rules/replies/intents/*.md`, `rules/cold-reply-search.md`, `rules/reply-bot/lanes.json`, `rules/reply-bot/breakout-list.md`, `rules/reply-bot/pool-README.md`, `rules/competitors/watchlist.md`, `rules/competitors/reply-radar.md`, `rules/reply-bot/cold-reply-exclusions-2026-12-06.json`, `rules/RULES.md`, `rules/strategy/grok-bridge.md`

Output requirement to preserve verbatim where this pipeline delivers a cold reply

| **Cold reply** | Reply files (incl. `rules/archive/post-rules-v2/stanley-copywriting-bible.md`, `rules/archive/post-rules-v2/stanley-reach-hard-rules.md` §2/§4/§5) plus `rules/cold-reply-search.md` (sections 11 to 13), `rules/reply-bot/lanes.json`, `rules/reply-bot/breakout-list.md`, `rules/reply-bot/pool-README.md`, `rules/competitors/watchlist.md`, `rules/competitors/reply-radar.md`, `rules/reply-bot/cold-reply-exclusions-2026-12-06.json` | traction gate and ranking per `rules/cold-reply-search.md` (prefer taking-off / popping); existing-replies tone check (Grok Bot X API first, record actual reads per cold-reply-search.md section 13, `tone: read`); `rules/replies/gate-replies.sh <drafts.json> <candidates.json>` (includes Copy Humanizer pack: learned-preferences and slop-banlist, plus stiff-opener check); send-worthy note; report X reads used |

The named draft gate requires actual tone and review receipts in this repo. Preserve it exactly. Do not execute it for code review. No tests or selfchecks may run. For implementation the orchestrator compiles changes and checks the entry point, then requires independent read-only correctness and adversarial reviews of the same diff. Respond with the exact files, changes, deviations and checks left unrun.

Read both projects’ `AGENTS.md`, `~/Repos/agent-rules/README.md` and linked guidance. Read `docs/briefs/2026-12-18-cold-pi.md`, `docs/plans/2026-12-18-cold-reply-rules-v3-plan.md`, `state/reply_gate_runner.py`, `rules/replies/reply_gate_hash.py`, `rules/replies/lint-replies.py`, stage B and C prompts, and the dashboard’s `scripts/cos_redraft.py`, `scripts/grok_import.py` candidate functions and `web/app/api/run/route.ts` redraft branch. Use Ponytail and Caveman under `~/Repos/x-creation-publerfix/.claude/skills` and matching planning, incremental, security and review guides under its `.commandcode/skills`.

Use fresh Pi agents on `commandcode/deepseek/deepseek-v4.1-flash` for slices. One assigned fragment or file per implementer plus a progress box and deviations report in the assigned T3 worktree. Read, grep, find, ls, edit and write tools only. No shell writes, commits, pushes, builds, tests, selfcheck execution, live state, inbox, DB access, models, X, dashboard actions, secrets, profiles, services, settings, dependencies, deploys or restarts. Never access `~/.config/x-creation`, `~/.local/share/x-creation`, `~/.pi/agent/models.json` or `~/.config/deploy`. No changes to mirror, x-web, systemd or crontab. Only production file in scope is `x-creation/scripts/cos_redraft.py`. No schema, new CLI or other operational changes.

## Third review findings

### F3. Inspect the decoded text first

A JSON draft string consisting of a line with an opening code fence and language, a line asking who approves launch and a closing fence is a multiline draft. The general cleaner strips the outer fence first so the proposal can pass. In blank-F3.pyfrag supply a complete replacement for _blank_parse_writer, preserving all other checks. Before the cleaner, check the trimmed decoded draft string for line boundaries with splitlines. Reject a multiline string even if it is wrapped in a Markdown fence. Preserve the whitespace-flattened original decoded draft as a failed attempt for comparison only. Keep the existing check after cleaning for cases the cleaner unwraps. Do not recover text from other JSON fields or invalid JSON.

### E3. Domain language in quoted evidence

The question “Are mentions down?” can lose its only concrete term, as mentions is a meta word in the explanations. In blank-E3.pyfrag return only a complete _blank_concrete replacement. Include mention and mentions in the existing domain words for source evidence and comparisons. Keep the function-word and generic point or reason checks. Also allow version and versions, since a specific request for the version number has the same issue. Do not relax other generic tokens. No new filter on saved history.
