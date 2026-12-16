# Follow-up plan and coverage fixes

Use original mandatory reads and hard limits in docs/briefs/2026-12-15-bridge-id.md. No live activity or tests. One implementer per named file. No unrelated changes. Add synthetic regressions and keep old checks consistent. Report deviations in docs/briefs/2026-12-15-bridge-id-fix2-<slice>-pi-report.md.

## Helper
Only state/cold_hunt_helper.py.
- Preserve source for unread thread rows, even if they have no holds. Include in both plan sections. Compute evidence-ready count by subtracting the UNION of held and unread IDs from retained; do not subtract overlapping IDs twice. Report retained, held, unread, evidence-ready vs target and surplus/shortfall distinctly. No "target met" for 30 retained if any lack evidence. This remains pre-editorial coverage, never proof of approval. Keep all candidates, including surplus and held rows. Update fixture assertions.
- Group 18 is outside the TemporaryDirectory and writes into its cleaned-up path. Give its CLI fixtures their own scoped temporary directory or move group 18 into original context. Check any group 18 assertions for consistency by reading only.
- Include separate retained, unheld and ready counts (4, 3, 2 in group 18), and keep target details. When source is generic "followup" from _spec and the response has a more specific source_by_id use it. Explicit specific source still wins. No guessing a lane. Verify group 18 retains original lane for 76010 in the plan as well.
