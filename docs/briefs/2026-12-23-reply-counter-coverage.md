# Reply engagement coverage, Dec 23

| Work | Scope | Acceptance |
|---|---|---|
| A | x-creation scripts/post_main.py only | Recognize a named zero on a valid X content row. Preserve unknowns. |

Read the worktree AGENTS.md, ~/Repos/agent-rules/README.md, agent-loop.md, models.md and testing.md first. Also consult ~/cos-agent/rules/INDEX.md section 0 and RULES.md section 18. This is a parser fix only. No copy, publishing, X access, browser, secrets, live data, tests, deploys or service changes. Use read, grep, find, ls, edit and write tools only. No shell writes or other agents. Use your isolated x-creation worktree. Only edit the file above and your progress and report files. No commits. Stop after a concise report.

## Evidence and decision

The Dec 22 UTC manual snapshot had 309 rows. All four new counters were positive or missing, with no zeros. A comparison with Ali's earlier X CSV matched 292 replies. All 136 missing likes, 281 missing bookmarks, 289 missing reposts and 58 missing replies in that overlap had been zero in the CSV. This is supporting evidence, not proof of the wire format or of historical values at a later time. Use the existing X content convention for a listed metric without a value on a populated row. A missing metric object remains unknown.

## Contract

Keep parse_content_metrics signature and output. For likes, bookmarks, reposts and replies, a recognized metric record with no metric_value key means zero only when the same item has a real valid integer for at least one of the seven legacy fields. Collect these names independently until the legacy check. Preserve explicit null behavior and all legacy behavior, including the guard for sparse rows. Never synthesize a field for an absent metric record or an invalid string, boolean, float or negative value. First valid integer wins regardless of ordering. Invalid items and all-empty rows produce no row. Keep shares distinct from reposts. No changes to merging, persistence, reads, scheduling, original posts, or historical data.

Update the parser docstring and the obsolete inline S24 F3 assertion. Add compact offline assertions for all four omitted values with an integer legacy metric, entirely unlisted fields, real values overriding omissions, explicit null, and sparse new-only input with a missing value. Do not execute. No new dependencies.

Create docs/briefs/2026-12-23-counter-progress.md with one checkbox for A, tick it on completion, and docs/briefs/2026-12-23-counter-pi-report.md with deviations. Review gate is a scoped correctness and adversarial read with the global stop rule. Only concrete reachable behavior blocks.

Changelog draft for x-creation: Preserve zero engagement when X lists a reply counter without a value alongside populated legacy metrics. Keep missing metrics unknown. No historical rewrite.

## Review record

The assigned Command Code run was refused for insufficient credits. Ali selected GPT Sol for this task. Sol supplied isolated function and assertion fragments. In round one GPT-6.2 Sol passed correctness and Codex Astra passed the independent adversarial review. Neither identified a reachable blocker. The assembled source compiled in memory. No suite or live job ran. A subsequent scheduled export still needs to demonstrate whether the response contains these named records.
