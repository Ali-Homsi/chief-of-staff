# Direct opening B2 report

Target: `rules/ideas/lint-ideas.py`

Changes:
- `content_fails` recognizes exact `hook == "direct"` beside the numeric path.
- Direct cards require the exact nonblank first physical line of `text` among `hooks_tested`, with guards for empty text and malformed arrays.
- The missing-hook diagnostic retains its original substring and adds the direct option.
- `selfcheck` adds direct range, invalid variant, spacing, blank leading line, guard, template, hash and quote cases.
- `process_fails`, `check_legacy_saved`, numeric matching, quote matching and common checks remain unchanged.

Deviations: none.

Note: `rules/writer/gate_hash.py` in this worktree is still the original without the Task A direct branch. The selfcheck template assertions rely on Task A as the brief states. No checks or tests were run.
