# Pi implementation report: question quality upgrade

- [x] Implemented `state/idea_hunt_helper.py` only, in `_question_clusters`, `_question_profile` and `_selfcheck_upgrades`.

Summary:
- Reply qualification now strips handles and links before topic and intent checks.
- Roster membership alone no longer qualifies a reply; direct tool or growth topic requires practical question intent, while context-dependent setup, pricing, use, growth and debugging questions are allowed under a niche root.
- Context-dependent cluster topics are derived from the substantive parent text so different products stay separate.
- Price question normalization handles possessives and billing filler words, and price variants cluster by product.
- Added regression cases for roster valid question versus non-question, off-topic replies, context-dependent questions, price variants from distinct authors and separate product pricing clusters.

Deviations: none.

Verification: no test runs, per task constraint and Ali's no-test rule.
