# Fix 1 task C report

- [x] Task C complete in `state/idea_learn_helper.py`.

Changes:
- Added scoped `clean_swipe_text` sanitization that preserves underscores and exact handles and URLs, keeps dash, markup and secret guards, and does not rewrite genuine opening wording with voice rules. Used it for both swipe sections and swipe winner bullets.
- Carried `median_views` and `median_bookmarks_per_1k` into `publish_timing` and the readable weekly block line.
- Made publish timing ranking require the minimum number of measured samples for the metric used.
- Added independent early snapshot selection closest to 2 hours within 1 to 3 hours per original, separate from latest lifetime dedupe.
- Added focused selfcheck cases for underscore URLs in both swipe sections, preserved opening wording, timing medians, sparse hours, and multiple snapshots with the same tweet ID.

Deviations: none. No tests were run by the implementer.
