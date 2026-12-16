# Pi implementer report: 2026-12-17-idea-upgrades-fix2

- [x] Completed: fixed `_collect_early_rows` to select minimum distance to 2 hours and prefer later taken and index on ties; converted `>=` to safe words (`at least`) in `clean_swipe_text` so persisted winning basis lines stay legible on disk; added one disk assertion for the readable winning basis in the offline selfcheck.
- Deviations: none.
- Tests: not run (per instructions).
