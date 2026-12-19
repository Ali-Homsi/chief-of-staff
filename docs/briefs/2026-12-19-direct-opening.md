# Direct openings for post writing v3

## Decision

Let a writer keep a specific firsthand observation, finding or decision as line one. In the audit, 13 of the 16 drafts from D69 through D84 used a paragraph beginning with "Say". D85 through D88 all tested the same five hook families. These are signs of repetition. They do not measure performance or establish its cause.

The first proposal reduced the minimum to one angle and one opening to discourage filler. Ali clarified that the goal is to apply the creators' growth advice. [Stanley compares five distinct stories or angles](https://x.com/stanleybystan/status/2129954372952244384) and [Ryan recommends testing five to ten openings](https://x.com/ryangrowthh/status/2132853192862085289). That evidence changes the recommendation. Keep the existing ranges and let a plain opening compete with numbered templates.

First sketch five genuinely different answers where real material supports them. Each should change what the reader learns or decides. Record the distinct angles in `angles_tested`. Choose the strongest answer and write the body. Then compare five to ten opening lines for that answer in `hooks_tested`. Avoid invented examples and cosmetic variations to fill either list. These are separate editorial decisions.

Use the literal JSON string `"direct"` in the existing `hook` field if a plain first line wins. Keep numbered Ryan choices available. A missing hook still fails outside the existing source-framed quote exemption. No new option, schema, SQL, settings, dependencies, public metadata, migration or CLI.

## Mandatory context and boundaries

Read `AGENTS.md`, `rules/INDEX.md`, `rules/RULES.md` section 18, `~/Repos/agent-rules/README.md`, `agent-loop.md`, `testing.md`, the read-only Ponytail skill at `~/Repos/x-creation-publerfix/.claude/skills/ponytail/SKILL.md`, this brief, `rules/writer/POST-ROUTER.md` and the assigned target. This is gate implementation only. The post router supersedes old writing checklists.

| Output | Must load | Gate to preserve |
| --- | --- | --- |
| **Post, idea, hook, article or thread** | writer/POST-ROUTER.md | cosctl.py gate then manual chat approval |
| **Repurpose** | writer/POST-ROUTER.md | Keep format and add value. Never use a how cooked frame. |

Preserve `python3 cosctl.py gate D3` for saved cards, followed by manual chat approval of that revision. No draft or gate run in this task. Leave approval, delivery, images, facts, numeric backing, private goals, format locks, evidence and all reply routes intact.

One fresh Pi implementer per task on `commandcode/deepseek/deepseek-v4.1-flash`. Work only in the assigned worktree, one target plus the assigned progress box and report. Use read, grep, find, ls, edit and write only. No shell, tests, builds, selfcheck execution, live state changes, commits, pushes, changelog edits, network, model calls, X, Grok Bot, dashboard, deployments, restarts or delegation. Never select Neon. Leave the mirror, x-creation, x-web, systemd, crontab, providers and browser profiles alone. Never access secrets, `~/.config/x-creation`, `~/.local/share/x-creation`, `~/.pi/agent/models.json` or `~/.config/deploy`. Tick the assigned box and record changes and every deviation in the assigned `<name>-pi-report.md`. Stop on an unexpected scope conflict and report it.

## Wave 1, task A in `rules/writer/gate_hash.py`

Completed. Keep this change as supplied. In `template(d)`, after the existing `quote(d)` exemption and before Ryan lookup, return the nonempty string `"direct"` only for `d.get("hook") == "direct"`. No trimming, case folding, prefix handling or coercion for this branch. Leave the Ryan lookup, bans, missing-template exception and quote validation unchanged. Leave `FIELDS`, `CHECKS`, hash normalization, signatures, validators and receipts untouched. The shared offline coverage for this one branch belongs to task B2.

## Wave 2, task B2 in `rules/ideas/lint-ideas.py`, after A

Start from the original linter in the assigned checkout. Edit only `content_fails(it, ld, path=None)` and `selfcheck()`. Keep both signatures.

* Leave `process_fails(it)` unchanged, including messages. Both direct and numbered ordinary v2 cards require 3 to 5 distinct nonblank strings in `angles_tested` and 5 to 10 in `hooks_tested`. Articles and pillar archetype 10 still need exactly 10 openings when openings are required. Preserve type, normalized uniqueness, point, audience, forward test, legacy `copy_bible`, completeness checks and existing v2 inference.
* Recognize only exact `hook == "direct"` alongside the existing numeric path. Preserve canonical Ryan input handling, bans 4 and 31, and the missing-hook error substring `original post idea needs a Ryan hook #` for the historical eval. Append the direct option to that diagnostic. Never treat missing, null, false or invalid hooks as direct.
* For direct require the nonblank first physical line of `text`, excluding its line terminator, verbatim among the tested strings. A blank leading line, altered spacing, punctuation, case, quote style or a match only in the body fails with `OPENER_UNTESTED:`. Guard empty text and malformed arrays. Retain normalized duplicate detection. Preserve existing smart-quote and whitespace matching for numbered cards. Keep all common checks after hook handling, including prohibited frames, teasing statistics, numbers, visuals and quoted words. No early success return.
* Keep `gh.quote(it)` as the sole exemption. It requires valid attribution and both hook keys absent. A quote with an explicit opening, direct or numbered, still needs its matching tested line and valid quote evidence. Partial fields or a bare URL cannot grant an exemption. Leave `check_legacy_saved` and the standalone legacy linter unchanged.

### Minimal offline cases to write in B2, never run

Keep existing numeric, lower and upper bound, article, pillar, quote and evidence cases intact. Reuse the fixtures and helpers. Avoid `clean()` for changed text because it replaces tested openings.

1. `direct = mut(v2, hook="direct")` passes with the fixture's three angles and five openings. Truncate each list separately to two angles or four openings, retaining the actual first line. Require the corresponding range error.
2. Reject `"Direct"`, `" direct "` and `"#direct"`. Require `OPENER_UNTESTED` for a spacing-only mismatch among five candidates and for a blank leading line.
3. Assert `gh.template(direct) == "direct"` and `gh.draft_hash(direct) != gh.draft_hash(v2)`. A valid quote with direct and the five tested openings passes mechanics without exemption. A quote with direct alone fails. The valid quote with both keys absent retains its null template.

## Integration and risks for the orchestrator

* `cosctl.py` routes all modes through Gate A and adds the legacy supplement when applicable. It stamps new v2 cards. `lint-posts.py` supplies shared helpers on this path. Its standalone quotas remain outside scope. `cos.py` omits hook metadata from the dashboard payload. No importer change.
* `state/post_gate_runner.py` already passes hook and template to B. Only a null template permits `NA`. Gate C sees public text and image text only. `hook` is hash-covered while the candidate arrays remain mechanical evidence. Preserve all seven existing B keys, verbatim public line IDs, quote provenance, receipt semantics and the cold read. No synthetic reviewer approvals.
* Align `POST-ROUTER.md`, the active corrections, affected format leaves and `gate-b-editor.md` before using direct. Under `RYAN_HOOK_MATCH`, require a specific reason to keep reading in the direct first line, cite that line and check the claim against the supplied evidence. Generic promises, fictional scenes and a tool name alone fail. A numbered choice must actually match its Ryan mechanic. Keep payoff, source and voice review. Avoid mandatory rewrites, invented alternatives and a new fixed sentence pattern. Preserve the existing stage budget and manual review pause.
* `evals/post-rules-v3/run_eval.py` matches `needs a Ryan hook #` and `OPENER_UNTESTED` for D18 and D20. `test_gates.py` checks numeric quote normalization and quote omission. Leave historic fixtures, eval reports and expectations untouched. Review the same scoped diff independently for correctness and adversarial inputs under project section 18. Repeat fixes until PASS. No test execution.

## Plan row

| Date | Scope | Dependencies | Acceptance |
| --- | --- | --- | --- |
| 2026-12-19 | Direct opening among tested choices | A complete, then B2 and aligned writing guidance | Direct requires a verbatim opening, existing counts, Gate B evidence and compatible numbered and quote paths |

## Changelog draft for the orchestrator

### 2026-12-19 - Allow direct openings on V3 posts

**What** A plain opening can win alongside numbered templates. Ordinary v2 cards still compare 3 to 5 angles and 5 to 10 openings. Articles and pillars keep the ten-opening requirement.

**How** Added the direct template to `rules/writer/gate_hash.py` and updated first-line checks and offline cases in `rules/ideas/lint-ideas.py`. Separated answer selection from opening selection in the writing guidance. Preserved evidence ranges, signed reviews and manual approval.

**Follow-up** Ali runs tests. No evaluation or delivery is part of this change.
