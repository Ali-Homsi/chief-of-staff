# Retire the standalone runner, Dec 15

**Cancelled and reverted Dec 15.** Ali reserved Neon for manual selection and excluded it from automatic agent selection only. This brief is historical. Do not execute it.

Mandatory first read: AGENTS.md, ~/Repos/agent-rules/README.md, rules/INDEX.md §§0–1, rules/RULES.md §18 and cosctl.py's cos references. Under rules/ read writer/ryan-greg-context.md, memory/chief-of-staff-rules.md, strategy/grok-bridge.md, ali-facts.md, writer/slop-banlist.md, reply-bot/{learned-preferences,numbers-bank}.md, memory/chief-of-staff-supplement-{20261207,20261208-stanley,20261208-copybible}.md, writer/{stanley-copywriting-bible,story-bible}.md and strategy/stanley-reach-hard-rules.md. Implementation only. No copy gate.

- [ ] One task in `cos.py` only. Remove the Antigravity import, runner path injection, model selection, call loop and standalone web UI/server including health claims. Keep `main()` and its guard. All direct invocations including serve, ask, chat and no arguments must exit 2 with a short stderr notice directing users to T3 Code, before actions, I/O, listening or model calls. No replacement provider or environment override. Remove obsolete runner-only imports and usage text.
- Preserve import safety, `REPO`, shared paths and every helper used by `cosctl.py`, including action handling, locks, claims, drafts and push gates. Leave saved data and all external files intact. No tests, secrets, config, network, X, dashboard, service or host changes. Report changes and deviations in `docs/briefs/2026-12-15-retire-neon-pi-report.md`.
- Orchestrator gate: compile and static review of imports and every former entry point. No selfcheck runs. Changelog draft: Retired the standalone agent and kept the shared T3 helpers available.
