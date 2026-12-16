# T6 pi report: `rules/RULES.md` section 19

Task: T6 of `docs/briefs/2026-12-08-monid-primary-x-read.md` (section 10, "T6 `rules/RULES.md`").
Scope: docs edit only, `rules/RULES.md` sole file changed. No code, no tests run, no git.

## Where section 19 sits

- New heading `## 19. X reads: Monid primary, burners as fallback (Ali, Dec 8, 2026)` is inserted immediately
  AFTER section 18 (`## 18. Every implementation job follows ~/Repos/agent-rules (Ali, Dec 8, 2026)`) and
  immediately BEFORE `## Linked files in this folder`.
- Blank-line convention kept: one blank line before the new heading, one blank line after the section's last
  bullet (item 7), before the linked-files heading.
- Text is the exact quoted block from brief section 10 T6: the Ali quote line, then numbered items 1 to 7,
  word for word, including the `` `auto` ``/`` `monid` ``/`` `burners` `` values, the four fallback classes,
  the two budget sets, the nonce-bound handoff sentence, and the "followers unverified" wording (wrapped as in
  the brief, item 7).
- Nothing renumbered: section 19 is the next number after 18; no existing section number changed.

## Confirmations

- **Section 18 untouched.** Its heading, Ali quote, intro paragraph and all nine bullets (loop, models,
  I-do-not-write-code, splitting, no-test-runs, entry points, CHANGELOG, scope-still-wins) are byte-identical
  to before the edit. The edit's `oldText` anchor was only the final "Scope still wins" line plus the
  linked-files heading, so no section 18 content was rewritten.
- **Linked-files list untouched.** `## Linked files in this folder` and every bullet under it are unchanged;
  only the insertion above it changed.
- **`~/Repos/agent-rules` standing requirement still present** (brief section 10.6 check for T6):
  section 18 heading and body still carry it, and `rules/INDEX.md` section 0 still points at it (T7's job, not
  edited here). Nothing in section 18 was reworded or duplicated.
- **No other file changed.** The only write tool call was `rules/RULES.md`, plus this report.

## Deviations

None. Exact text copied, placement and surrounding whitespace per the brief.
