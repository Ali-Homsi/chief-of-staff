# Dec 17 | Offline verification fixes

Follow the original 2026-12-17-idea-upgrades.md constraints. One file per task. No tests by implementers. Add focused offline checks. Work directly in the assigned file on main. Keep changes small.

## B | state/idea_hunt_helper.py

- In _select_question_roots require usable local replies, ignoring advertised reply counts without local rows. Local replay got only 8 of 20 with any stored replies. Select more than 20 where available (e.g. top 80). Rank only within real builder, Grok Bot, coding agent and X growth topics. Keep tracked creators and meaningful topic evidence, avoid weak generic terms. Filter out irrelevant questions like sourdough, vague banter and joke responses. Keep genuine short questions on tools and practical questions. Add decoy high-view roots with no cached replies in selfcheck. Update existing top 20 assertion for wider selection.
- Require >=2 users to promote a cluster to pain:recurring_need. Check one author on two threads stays unpromoted. Preserve singles. Narrow repeated evidence to distinct authors. Keep nested thread root from threads mapping even when intermediate parent absent.
- Preserve verified visual search evidence in fallback_search when the actual visual key and has:images query are present and attachments omitted. Keep actual media type from parents.includes.media in cold bundles rather than only getting users from parents.includes. Test both. Avoid duplicate work or repeated full scans where straightforward.

## C | state/idea_learn_helper.py

- clean_excerpt breaks every Ali_Homsi URL by stripping underscores. Use scoped sanitization preserving underscores and exact handles/URLs for both swipe sections, maintain marker injection, markup, dash and secret guards. Verify saved text with real underscore URLs. Preserve genuine opening wording (do not rewrite it with voice rules).
- Carry median_views and median_bookmarks_per_1k into publish_timing and the readable line. Only rank hours with enough measured samples for the metric used, never a single observation plus missing data. Select the snapshot closest to two hours per original within 1 to 3 hours for early timing independently from latest lifetime dedupe, so later snapshots cannot hide earlier ones. Check multiple snapshots with same ID and sparse hours. Keep non-early results and other metrics unchanged.
