# Option B review fixes

Follow docs/briefs/2026-12-14-option-b-cold-bundle.md and its mandatory reads, hard limits, original gates. No tests, git, bash writes, live actions or remote changes. One file per implementer plus its own docs/briefs/2026-12-14-option-b-cold-bundle-fix1-SLICE-pi-report.md (substitute slice). Keep selfchecks consistent by inspection.

## bridge
Only grok_bridge.py. Fix --wait around 620 and 688. Require exact grokbot-x-api. Count normalized parents list including [], raw parents.data or top-level data list or singleton without .get on list or len(None). Reject missing or ambiguous collections safely. No raw error dumps. Keep ok_wait fixture valid. Include selfcheck coverage for all supported shapes.

## helper
Only state/cold_hunt_helper.py. Correct bundle evidence handling as a single task.
* 1214,1263,1580,1859. Require grokbot-x-api, explicit manual_replies (including valid []), threads map, and parents collection or top-level data. Fail closed on missing/null data, includes-only pages, conflicting manual parents. Validate and apply manual exclusions also within pure parser. Preserve old outputs on refusal.
* 1478-1559,1745. Join shared users then thread includes then nested replies page includes, local wins. Use raw public_metrics.like_count. Require actual direct evidence via matched replied_to, explicit parent, or normalized direct:true, never inferred from absence. Reject contradicting signals, retain unread on incomplete evidence. Preserve legitimate zero-reply parents.
* 2080,2164. Keep provenance checks strict. Tell bundle operators to use matching unpack-bundle --out-tones on missing/foreign metadata, never point to incompatible legacy files. Report batch and all uncertain IDs even on no parsed count, exception, timeout or zero, no replay.
* 2690-2860. Fix fixtures: _bp(0) should have 0 replies, _bp(1) two. Inject now_b into unpack command selfcheck only via optional clock, no CLI bypass. Add compact regression cases for the above. Re-read all altered selfchecks for consistency. No change to public command forms.
