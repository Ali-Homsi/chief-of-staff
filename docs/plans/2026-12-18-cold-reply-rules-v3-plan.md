# Cold replies v3

## Boundaries

Keep search, ranking, dedupe, author grouping, media checks and approval policy.
Use local exports and snapshots only for learning. Never write to X.
The worktree contains the reply changes. The companion patch remains unapplied.
The post router, shared indexes, live importer and runtime services stay untouched.

## Learning

Run `python3 -B state/reply_learn.py sync --backfill-since 2026-11-10`.
Read the dashboard export first. When capped, use the same read-only export API
for just own posts and reply cards, increasing its in-memory row limit until complete.
Join Ali's replies by reply ID and parent ID across own posts, shadowban and voice
snapshots, and manual reply bundles. A missing parent or card with missing draft
history is uncertain. Leave it out. The exporter only supplies the latest draft.
Include old and new text from every logged reply redraft.

Normalize handles, short links, case, punctuation and whitespace. Reject exact,
cosmetic and high-overlap matches against any version. Quarantine these approvals.
For edits, subtract matching spans across all versions and require three distinct
non-filler words. Exclude stitched fragments from retrieval. Keep rejected drafts
in local state for evaluation only. Authorship is mechanical and depends on recorded history.
Ignore administrative bulk cleanups. Store genuine steering immediately on sync.
Default to the individual parent unless Ali explicitly extended the rule.
A blank redraft is a local rejection with no inferred reason.

Mirror facts with eligibility flags. Block stale, disputed and private entries.
Build topic and entity links, rules, voice samples and dated stance events without a row limit.
Supersede comparable preferences only for the same pair of models. Never manufacture a reversal.
Use the summary for evidence gaps. Metrics are daily UTC snapshots per sync.
The denominator is cards with drafts first seen that day. First pass requires a matched
posted approval without logged redraft or heavy edit. Heavy edits are observed substantive
changes. Length counts use the latest draft at 70 or fewer and over 120 characters.
Missing sent text can depress measured first pass and heavy edit rates.

## Drafting

Slice by intent and leading topic while keeping authors together. Retrieve aliases
from parent, quote, source, lane and direct samples. Use up to two hops for voice.
Include all active directly relevant stances and rules. Rank eligible facts by
overlap and available space. Select up to three attributable samples from other parents.
Do not pad sparse packs. Never load the eval directory in drafting.
Read the router, voice, one leaf and the attached pack. Explore three distinct thoughts
privately, including one under 75 characters. Choose the most natural one or skip.

## Four enforcement points

1. Run the gate runner on the complete wave as shown in section 14 of the search guide.
   A checks the batch before any model work. B checks role, fit, specificity, relevance,
   voice and factual safety. C sees only the parent and draft. Each worker stops on failure.
   Dry runs only check A. Treat malformed responses and unavailable reviewers as failures.
2. Push recomputes context, tone proof and the six-field hash. Check registered receipts
   and repeat A before splitting envelopes. Stamp each note. Reject legacy overrides.
3. The companion patch validates local VPS cold envelopes at intake. Cold redrafts use
   the same context and isolated model, compare prior drafts, certify before saving
   and fail without usable thread evidence. Other surfaces keep their existing paths.
4. Run `python3 -B state/reply_gate_audit.py --since 24h` after rollout. Compare the
   latest local cold draft per exported parent with timestamped certification records.
   A nonzero exit means investigate before continuing. Pre-rollout cards lack receipts.

The canonical SHA-256 binds tweet_id, draft, intent, graph_pack_hash, tone_proof_hash
and facts. Tone proof includes parent context and the sampled thread. Receipts expire
after 24 hours. Changing any bound field requires a new review. The append-only log
records outcomes and a digest of the local context snapshot. This assumes trusted local
file ownership. It cannot protect against an administrator rewriting both files.

## Review and rollout

Run the offline checks and live historical replay documented in the report.
The integration tests copy the two target scripts to a temporary directory, check and
apply the patch there, and mock generation and submission. No dashboard delivery occurs.
After independent review, install the worktree changes before applying the companion
patch from the x-creation repository root. Until then the live intake has no v3 lock.
The current importer ignores extra fields on initial cold cards and stores note only on
redrafts. The initial stamp remains in the submitted envelope and local audit record.
Displaying it on new cards requires a separate importer and dashboard change.
