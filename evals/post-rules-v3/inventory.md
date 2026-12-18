# Post writing v3 change record

Baseline e6a8ac15f2b0c708a1de9b66ee84743ec3ab7a0a on origin main. The plan was included in this restore point.

## V3 created

* `evals/post-rules-v3/cases.json`
* `evals/post-rules-v3/inventory.md`
* `evals/post-rules-v3/report.md`
* `evals/post-rules-v3/run_eval.py`
* `evals/post-rules-v3/test_gates.py`
* `rules/archive/post-rules-v2/README.md`
* `rules/writer/POST-ROUTER.md`
* `rules/writer/VOICE-AND-COPY.md`
* `rules/writer/corrections.md`
* `rules/writer/formats/graphic-sheet.md`
* `rules/writer/formats/original-text.md`
* `rules/writer/formats/quote-post.md`
* `rules/writer/formats/thread.md`
* `rules/writer/gate-b-editor.md`
* `rules/writer/gate-c-reader.md`
* `rules/writer/gate_hash.py`
* `rules/writer/voice-examples.md`
* `state/post_gate_runner.py`

## V3 modified

* `.gitignore`
* `AGENTS.md`
* `cos.py`
* `cosctl.py`
* `rules/INDEX.md`
* `rules/RULES.md`
* `rules/ideas/lint-ideas.py`
* `rules/writer/lint-posts.py`
* `rules/writer/vague-claims.py`

## V3 archived with five line redirects

* `rules/hooks/HOOK-RULES.md` to `rules/archive/post-rules-v2/HOOK-RULES.md`
* `rules/hooks/hook-bank.md` to `rules/archive/post-rules-v2/hook-bank.md`
* `rules/ideas/IDEA-RULES.md` to `rules/archive/post-rules-v2/IDEA-RULES.md`
* `rules/strategy/stanley-reach-hard-rules.md` to `rules/archive/post-rules-v2/stanley-reach-hard-rules.md`
* `rules/writer/WRITER-RULES.md` to `rules/archive/post-rules-v2/WRITER-RULES.md`
* `rules/writer/ideation-playbook.md` to `rules/archive/post-rules-v2/ideation-playbook.md`
* `rules/writer/ryan-greg-context.md` to `rules/archive/post-rules-v2/ryan-greg-context.md`
* `rules/writer/stanley-copywriting-bible.md` to `rules/archive/post-rules-v2/stanley-copywriting-bible.md`
* `rules/writer/voice-doc.md` to `rules/archive/post-rules-v2/voice-doc.md`

## Offline verification

Each invocation exited 0. The suite uses temporary receipts and a simulated dashboard callback. The 12 offline unit tests passed. The separate live command `python3 evals/post-rules-v3/run_eval.py` exited 1 because D49 failed the cold reader tone check. Option B remains paused. The regression uses the original local media paths. Fresh checkouts need these assets and the configured Pi provider to reproduce the live run.

```sh
python3 cosctl.py --selfcheck
python3 rules/writer/anti-gaming.py --selfcheck
python3 rules/writer/copybible.py --selfcheck
python3 rules/writer/lint-posts.py --selfcheck
python3 rules/writer/vague-claims.py --selfcheck
python3 rules/ideas/lint-ideas.py --selfcheck
python3 rules/images/lint-images.py --selfcheck
python3 rules/reply-bot/lint-drafts.py --selfcheck
python3 state/idea_hunt_helper.py --selfcheck
python3 state/idea_learn_helper.py --selfcheck
python3 state/cold_hunt_helper.py --selfcheck
python3 -m unittest discover -s evals/post-rules-v3
```

## Baseline inventory

A indicates added and M indicates modified.

```text
M	.gitignore
M	cosctl.py
A	docs/briefs/2026-12-17-grok-cold-speed-spec.md
A	docs/plans/2026-12-18-post-rules-v3-plan.md
M	grok_bridge.py
M	grok_bundle_adapter.py
M	rules/INDEX.md
M	rules/RULES.md
A	rules/archive/voice-audit-2026-12-16.md
M	rules/bots/chief-of-staff/routines.md
M	rules/cold-reply-search.md
M	rules/ideas/IDEA-RULES.md
M	rules/ideas/learned-ideas.md
M	rules/ideas/swipe-file.md
M	rules/memory/chief-of-staff-rules.md
M	rules/memory/chief-of-staff-supplement-20261208-copybible.md
M	rules/replies/REPLY-RULES.md
A	rules/reply-bot/lanes-fast.json
M	rules/reply-bot/learned-preferences.md
M	rules/reply-bot/numbers-bank.md
M	rules/reply-bot/reply-rules.md
M	rules/strategy/grok-bridge.md
M	rules/writer/WRITER-RULES.md
M	rules/writer/ideation-playbook.md
M	rules/writer/stanley-copywriting-bible.md
M	rules/writer/voice-doc.md
M	state/cold_hunt_helper.py
M	state/memory.md
```
