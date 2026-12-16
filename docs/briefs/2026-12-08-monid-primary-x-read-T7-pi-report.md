# T7 pi report: `rules/INDEX.md` section 0 pointer

Status: DONE. One edit, one file.

## Change
In `rules/INDEX.md` §0, immediately after the existing bold `rules/RULES.md` section 18 pointer, inserted one bold
pointer, keeping the paragraph's existing comma/period style:

`**rules/RULES.md section 19 (X reads: Monid primary, burners fallback, one nonce-bound handoff, both budgets)**`

No table row added. Nothing else in the file reworded. No git, no bash writes, nothing run.

## Standing `~/Repos/agent-rules` check (brief section 10.6, item 8)
All three are still present after the edit:
- `AGENTS.md` "Hard rules" bullet `IMPLEMENTATION WORK FOLLOWS ~/Repos/agent-rules` (grep count 1).
- `rules/RULES.md` §18 line `Every implementation job follows \`~/Repos/agent-rules\` (Ali, Dec 8, 2026)` (grep match).
- `rules/INDEX.md` §0 still points at §18 (grep count 1) and now also at §19.

## Files touched
- `rules/INDEX.md` (one insertion in §0)
- `docs/briefs/2026-12-08-monid-primary-x-read-T7-pi-report.md` (this report)
